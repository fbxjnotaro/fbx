import pytest

from fbx_platform.free_offer import mentioned_kinds, split_offer, stated_kinds

CRAWLER_FOOD = [
    "free food",
    "gratis essen",
    "kostenloses essen",
    "gratis verpflegung",
    "comida gratis",
    "comida grátis",
    "nourriture gratuite",
    "cibo gratuito",
]
CRAWLER_DRINK = [
    "free drink",
    "free drinks",
    "gratis getränk",
    "gratis getraenk",
    "freigetränk",
    "freigetraenk",
    "bebida gratis",
    "bebida grátis",
    "boisson gratuite",
    "bevanda gratuita",
]


@pytest.mark.parametrize(
    ("text", "kinds"),
    [
        ("Glühwein gratis", {"drink"}),
        ("Apéro offeriert", {"drink"}),
        ("Neujahrsapéro, offeriert von der Gemeinde", {"drink"}),
        ("Die Gemeinde offeriert allen Gästen einen Apéro.", {"drink"}),
        ("Gratis-Zvieri für Kinder", {"food"}),
        ("Kaffee und Kuchen gratis", {"food", "drink"}),
        ("Gratis Kaffee, Tee und Kuchen", {"food", "drink"}),
        ("Getränke und Snacks sind kostenlos.", {"food", "drink"}),
        ("Free coffee without registration", {"drink"}),
        ("Apéritif offert à tous", {"drink"}),
        ("Cena offerta", set()),
        ("Caffè gratuito per tutti", {"drink"}),
        ("Neujahrsapéro", set()),
        ("Apéro", set()),
        ("Tee und Snacks stehen bereit", set()),
        ("Getränk im Ticketpreis inbegriffen", set()),
        ("Gratis Getränk im Ticketpreis", set()),
        ("Eintritt frei, Apéro", set()),
        ("Eintritt frei, anschliessend Apéro", set()),
        ("Die Teilnahme ist kostenlos und Getränke stehen bereit", set()),
        ("Das Konzert ist gratis und es gibt Getränke an der Bar", set()),
        ("Kostenloses Konzert mit Kaffee zum Kauf", set()),
        ("Free yoga and coffee", set()),
        ("Free entry. Food trucks on site.", set()),
        ("No free food", set()),
        ("Keine gratis Getränke", set()),
        ("Getränke sind nicht gratis", set()),
        ("Alcohol-free drinks and gluten free food", set()),
        ("Kostenlos: Interessen, Komitee, Schwein", set()),
        ("Willkommensdrink gratis", {"drink"}),
        ("Die Weine bleiben auch während des DJ-Sets kostenlos.", {"drink"}),
        ("Gratis Schaumweine", {"drink"}),
        ("Sarà offerto il panettone", {"food"}),
        ("Rinfresco offerto dalla Città", {"food"}),
        ("Die Gemeinde offeriert Glühwein, Punsch und Marroni.", {"food", "drink"}),
        ("Weine zu kaufen, Eintritt frei", set()),
    ],
)
def test_what_counts_as_a_stated_offer(text, kinds):
    assert stated_kinds(text) == kinds


@pytest.mark.parametrize("phrase", CRAWLER_FOOD + CRAWLER_DRINK)
def test_every_crawler_phrase_is_a_stated_offer(phrase):
    kind = "food" if phrase in CRAWLER_FOOD else "drink"
    sentence = f"Am Dorffest gibt es {phrase} beim Eingang"
    assert kind in stated_kinds(phrase)
    assert kind in mentioned_kinds(sentence)


@pytest.mark.parametrize("tag", ["free_food", "free-drink", "freefood", "gratis-essen", "apéro offeriert"])
def test_a_tag_can_state_the_offer(tag):
    assert stated_kinds(tag)


def test_split_moves_only_the_offer_and_its_condition():
    text = "Lauf um den See.\nGlühwein gratis im Ziel. Solange Vorrat reicht. Anmeldung vor Ort."
    split = split_offer(text)
    assert split.public == "Lauf um den See.\nAnmeldung vor Ort."
    assert split.offer == "Glühwein gratis im Ziel. Solange Vorrat reicht."
    assert split.kinds == {"drink"}


def test_split_leaves_other_text_untouched():
    text = "Neujahrsapéro.\n\n  Eintritt frei, solange Plätze frei sind. "
    assert split_offer(text) == (text, "", frozenset())


def test_mentioned_needs_a_free_word():
    assert mentioned_kinds("Apéro im Saal") == frozenset()
    assert mentioned_kinds("Kostenlos für alle Interessen") == frozenset()
    assert mentioned_kinds("Gratis: für alle Besucher warme Suppe") == {"food"}
