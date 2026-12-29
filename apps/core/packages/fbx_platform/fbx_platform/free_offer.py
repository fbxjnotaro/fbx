"""When a text says that food or drink is free or offered. "Apéro" alone does not; "Apéro offeriert" does."""

from __future__ import annotations

import re
from typing import Literal, NamedTuple

Kind = Literal["food", "drink"]

_FOOD = (
    r"(?:foods?|snacks?|meals?|lunch|dinner|breakfast|brunch|buffet|barbecue|bbq|cakes?|cookies|pizza"
    r"|(?:mittag|abend|nacht)?essen|verpflegung|zvieri|znüni|zmorge|zmittag|znacht|imbiss|häppchen|kuchen"
    r"|wurst|würste|suppe|raclette|fondue|frühstück|guetzli"
    r"|nourriture|repas|collation|goûter|gâteaux?|petit-déjeuner|déjeuner|dîner|soupe"
    r"|marroni|salzgebäck|cibo|pranzo|cena|colazione|merenda|spuntino|rinfresco|panettone|castagne|torta|torte"
    r"|comida|almuerzo|desayuno|merienda|tapas|pastel)"
)
_DRINK = (
    r"(?:drinks?|coffee|tea|wine|beer|juice|getränke?n?|getraenke?n?|kaffee|tee|glühwein|gluehwein"
    r"|(?:bio|rot|schaum|weiss)?wein(?:e|en)?|wein(?:degustation(?:en)?|vielfalt)"
    r"|punsch|bier|sirup|ap[ée]ros?|ap[ée]ritifs?|aperitiv[oi]|boissons?|cafés?|thé|vin|bière"
    r"|bevand[ae]|caffè|tè|vino|birra|bebidas?|té|cerveza)"
)
_FREE = (
    r"(?:free|complimentary|offered|gratis|grátis|kostenlos(?:e[mnrs]?)?|kostenfrei(?:e[mnrs]?)?"
    r"|gratuite?s?|offerte?s?|gratuit[oaie]|offert[oi]|gratuit[oa]s)"
)
_GIVEN = r"(?:offeriert|offerieren|spendiert|spendieren)"
_ENTRY = (
    r"(?:eintritt|zutritt|teilnahme|anmeldung|parkplätze?|parken|entry|entrance|admission|participation"
    r"|registration|parking|entrée|inscription|accès|ingresso|entrata|partecipazione|parcheggio"
    r"|entrada|acceso|inscripción|participación|aparcamiento)"
)
_COPULA = {"ist", "sind", "is", "are", "est", "sont", "è", "sono", "es", "son"}
_BREAKS = {
    "mit", "und", "für", "im", "in", "am", "beim", "with", "and", "for", "at", "avec", "et", "pour",
    "con", "e", "per", "y", "para", "of", "from",
}  # fmt: skip
_NEGATIONS = {
    "kein", "keine", "keinen", "nicht", "ohne", "no", "not", "without", "pas", "sans", "non", "senza", "sin", "sem",
}  # fmt: skip

_WORD = re.compile(r"[^\W_]+(?:'[^\W_]+)?")
_FREE_WORD = re.compile(rf"{_FREE}|{_GIVEN}")
_FREE_COMPOUND = re.compile(rf"(?:gratis|frei|free)(?:(?P<food>{_FOOD})|(?P<drink>{_DRINK}))")
_ITEM = re.compile(
    rf"(?P<food>{_FOOD}|[^\W_]+(?:verpflegung|kuchen|suppe|buffet|frühstück|brunch|imbiss|snacks?|wurst|würste))"
    rf"|(?P<drink>{_DRINK}|[^\W_]+(?:apéros?|getränke?n?|kaffee|glühwein|punsch|drinks?))"
)
_FREE_FROM = re.compile(r"\b\w+-free\b|\b(?:alcohol|gluten|sugar|lactose|dairy) free\b|\bfree (?:of|from)\b")
_FREE_ENTRY = re.compile(
    rf"\b{_ENTRY}\b(?:\W+\w+){{0,2}}?\W+(?:{_FREE}|frei)\b|\b(?:{_FREE}|freier?)\W+(?:\w+\W+)?{_ENTRY}\b"
)
_PAID = re.compile(
    r"ticketpreis|ticket price|im preis|in the price|included in the|prix du billet|prezzo del biglietto"
    r"|precio de la entrada|zum verkauf|zu kaufen|zum kauf|for sale|to buy|à acheter|en vente|in vendita|a la venta"
)
_CLAUSE = re.compile(rf"[,;:()–—](?!\s*(?:{_GIVEN}|offerte?s?|offert[oi]|offered)\b)")
_SENTENCE = re.compile(r"((?<=[.!?])\s+|\s*[\n•|]\s*)")
_CONDITION = re.compile(
    r"\s*(?:solange|so lange|while (?:stocks?|supplies)|dans la limite|jusqu'à épuisement"
    r"|fino a(?:d)? esaurimento|hasta agotar)",
    re.IGNORECASE,
)


class SplitText(NamedTuple):
    public: str
    offer: str
    kinds: frozenset[Kind]


def stated_kinds(text: str) -> frozenset[Kind]:
    """Food or drink that one clause of `text` says is free or offered."""
    kinds: set[Kind] = set()
    for sentence in _SENTENCE.split(text)[::2]:
        kinds |= _sentence_kinds(sentence)
    return frozenset(kinds)


def mentioned_kinds(text: str) -> frozenset[Kind]:
    """Looser reading for a phrase someone already picked as the offer: a free word and an item anywhere."""
    words = _words(text)
    if not any(_FREE_WORD.fullmatch(word) or _FREE_COMPOUND.fullmatch(word) for word in words):
        return frozenset()
    return frozenset(kind for word in words if (kind := _item(word)))


def split_offer(description: str) -> SplitText:
    """Take the sentences that state the offer, and their "while supplies last", out of a description."""
    pieces = _SENTENCE.split(description)
    kept: list[str] = []
    offer: list[str] = []
    kinds: set[Kind] = set()
    after_offer = False
    for index in range(0, len(pieces), 2):
        sentence = pieces[index]
        found = _sentence_kinds(sentence)
        if found or (after_offer and _CONDITION.match(sentence)):
            kinds |= found
            offer.append(sentence.strip())
            after_offer = True
            continue
        after_offer = after_offer and not sentence.strip()
        kept.append(sentence + (pieces[index + 1] if index + 1 < len(pieces) else ""))
    if not kinds:
        return SplitText(description, "", frozenset())
    return SplitText("".join(kept).strip(), " ".join(offer), frozenset(kinds))


def _sentence_kinds(sentence: str) -> set[Kind]:
    folded = _FREE_ENTRY.sub(" , ", _FREE_FROM.sub(" ", _fold(sentence)))
    clauses = [clause for clause in _CLAUSE.split(folded) if not _PAID.search(clause)]
    kinds: set[Kind] = set()
    for clause in clauses:
        kinds |= _clause_kinds(_WORD.findall(clause))
    if kinds:
        # "Gratis Kaffee, Tee und Kuchen": short clauses that follow are the rest of the list.
        for clause in clauses:
            words = _WORD.findall(clause)
            if len(words) <= 4 and not _NEGATIONS.intersection(words):
                kinds |= {kind for word in words if (kind := _item(word))}
    return kinds


def _clause_kinds(words: list[str]) -> set[Kind]:
    kinds: set[Kind] = set()
    for at, word in enumerate(words):
        compound = _FREE_COMPOUND.fullmatch(word)
        if compound:
            if not _negated(words, at, at):
                kinds.add("food" if compound["food"] else "drink")
            continue
        if not _FREE_WORD.fullmatch(word):
            continue
        for other in range(max(0, at - 7), at):
            if (kind := _item(words[other])) and not _negated(words, other, at):
                kinds.add(kind)
        if at and words[at - 1] in _COPULA:
            continue
        reach = 4 if re.fullmatch(_GIVEN, word) else 2
        for other in range(at + 1, min(len(words), at + 2 + reach)):
            if kind := _item(words[other]):
                if not _negated(words, at, other):
                    kinds.add(kind)
                    kinds |= {k for w in words[other + 1 : other + 4] if (k := _item(w))}
                break
            if words[other] in _BREAKS:
                break
    return kinds


def _negated(words: list[str], first: int, last: int) -> bool:
    return bool(_NEGATIONS.intersection(words[max(0, first - 2) : last + 1]))


def _item(word: str) -> Kind | None:
    match = _FREE_COMPOUND.fullmatch(word) or _ITEM.fullmatch(word)
    if match is None:
        return None
    return "food" if match["food"] else "drink"


def _words(text: str) -> list[str]:
    return _WORD.findall(_FREE_ENTRY.sub(" ", _FREE_FROM.sub(" ", _fold(text))))


def _fold(text: str) -> str:
    return " ".join(text.lower().replace("_", " ").replace("’", "'").split())
