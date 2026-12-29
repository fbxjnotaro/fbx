"""The two e-mails of a closed account, in the language of the page it was closed on."""

from __future__ import annotations

from typing import NamedTuple

from fbx_platform.locales import resolve_locale
from fbx_platform.mailer import send_email

CONTACT = "nucleus@functionalbox.eu"


class _Texts(NamedTuple):
    code_subject: str
    code: str
    done_subject: str
    done: str
    plus: str
    payments: str
    contact: str


_TEXTS = {
    "en": _Texts(
        "Functional Box: code to delete your account",
        "Your code to delete your fbx account: {code}\n\n"
        "It expires in {minutes} minutes. Entering it deletes your account and your events for good.\n\n"
        "If you did not ask for this, do not share the code. Someone is signed in to your account: "
        "change your password now.",
        "Functional Box: your account has been deleted",
        "Your fbx account is closed. We have deleted your profile, your sign-in details and your events.",
        "fbx Plus has ended. You will not be charged again.",
        "We keep the payment records for 10 years because the law requires it. "
        "They do not contain your name or e-mail address.",
        "This is our last e-mail to you. If you did not close the account yourself, write to {contact}.",
    ),
    "de": _Texts(
        "Functional Box: Code zum Löschen deines Kontos",
        "Dein Code zum Löschen deines fbx-Kontos: {code}\n\n"
        "Er gilt {minutes} Minuten. Wenn du ihn eingibst, werden dein Konto und deine Events endgültig gelöscht.\n\n"
        "Du hast das nicht angefordert? Dann gib den Code nicht weiter. Jemand ist in deinem Konto angemeldet: "
        "Ändere jetzt dein Passwort.",
        "Functional Box: Dein Konto wurde gelöscht",
        "Dein fbx-Konto ist geschlossen. Wir haben dein Profil, deine Anmeldedaten und deine Events gelöscht.",
        "fbx Plus ist beendet. Dir wird nichts mehr belastet.",
        "Die Zahlungsbelege bewahren wir 10 Jahre auf, weil das Gesetz es verlangt. "
        "Sie enthalten weder deinen Namen noch deine E-Mail-Adresse.",
        "Das ist unsere letzte E-Mail an dich. Hast du das Konto nicht selbst geschlossen, "
        "schreib an {contact}.",
    ),
    "fr": _Texts(
        "Functional Box : code pour supprimer votre compte",
        "Votre code pour supprimer votre compte fbx : {code}\n\n"
        "Il est valable {minutes} minutes. Si vous le saisissez, votre compte et vos événements sont "
        "supprimés définitivement.\n\n"
        "Vous n’avez rien demandé ? Ne communiquez pas ce code. Quelqu’un est connecté à votre compte : "
        "changez votre mot de passe maintenant.",
        "Functional Box : votre compte a été supprimé",
        "Votre compte fbx est fermé. Nous avons supprimé votre profil, vos données de connexion et vos événements.",
        "fbx Plus est terminé. Vous ne serez plus débité.",
        "Nous conservons les justificatifs de paiement pendant 10 ans, car la loi l’exige. "
        "Ils ne contiennent ni votre nom ni votre adresse e-mail.",
        "C’est notre dernier e-mail. Si vous n’avez pas fermé le compte vous-même, écrivez à {contact}.",
    ),
    "it": _Texts(
        "Functional Box: codice per eliminare il tuo account",
        "Il tuo codice per eliminare l’account fbx: {code}\n\n"
        "Vale {minutes} minuti. Se lo inserisci, il tuo account e i tuoi eventi vengono eliminati per sempre.\n\n"
        "Non l’hai chiesto tu? Non dare il codice a nessuno. Qualcuno è connesso al tuo account: "
        "cambia subito la password.",
        "Functional Box: il tuo account è stato eliminato",
        "Il tuo account fbx è chiuso. Abbiamo eliminato il tuo profilo, i dati di accesso e i tuoi eventi.",
        "fbx Plus è terminato. Non ti verrà addebitato più nulla.",
        "Conserviamo i documenti dei pagamenti per 10 anni, perché la legge lo richiede. "
        "Non contengono il tuo nome né il tuo indirizzo e-mail.",
        "Questa è la nostra ultima e-mail. Se non hai chiuso tu l’account, scrivi a {contact}.",
    ),
    "es": _Texts(
        "Functional Box: código para eliminar tu cuenta",
        "Tu código para eliminar tu cuenta de fbx: {code}\n\n"
        "Sirve durante {minutes} minutos. Si lo introduces, tu cuenta y tus eventos se eliminan para siempre.\n\n"
        "¿No lo has pedido tú? No compartas el código. Alguien tiene abierta tu cuenta: "
        "cambia tu contraseña ahora.",
        "Functional Box: tu cuenta se ha eliminado",
        "Tu cuenta de fbx está cerrada. Hemos eliminado tu perfil, tus datos de acceso y tus eventos.",
        "fbx Plus ha terminado. No se te cobrará nada más.",
        "Guardamos los comprobantes de pago durante 10 años porque la ley lo exige. "
        "No contienen tu nombre ni tu correo electrónico.",
        "Este es nuestro último correo. Si no cerraste la cuenta tú, escribe a {contact}.",
    ),
}


def send_code(to: str, locale: str, code: str, minutes: int) -> None:
    lang = resolve_locale(locale)
    texts = _TEXTS[lang]
    send_email(to, texts.code_subject, texts.code.format(code=code, minutes=minutes), lang)


def send_done(to: str, locale: str, had_plus: bool, keeps_payments: bool) -> None:
    lang = resolve_locale(locale)
    texts = _TEXTS[lang]
    parts = [texts.done]
    if had_plus:
        parts.append(texts.plus)
    if keeps_payments:
        parts.append(texts.payments)
    parts.append(texts.contact.format(contact=CONTACT))
    send_email(to, texts.done_subject, "\n\n".join(parts), lang)
