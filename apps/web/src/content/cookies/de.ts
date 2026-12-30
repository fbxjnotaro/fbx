import { COMPANY } from "../company";
import { BROWSER_COOKIE_LINKS } from "../legal-links";
import type { LegalDocumentContent } from "../legal-types";

export const cookiesDe: LegalDocumentContent = {
  title: "Cookie-Richtlinie",
  blocks: [
    {
      type: "paragraph",
      text: "Zuletzt aktualisiert: 30. Dezember 2026",
    },
    { type: "heading", level: 2, text: "Was fbx in deinem Browser speichert" },
    {
      type: "paragraph",
      text: "fbx speichert einige wenige Angaben in Cookies und im lokalen Speicher des Browsers. Was notwendig ist, bleibt an, weil die Website sonst nicht funktioniert. Präferenzen sind freiwillig. Du kannst sie akzeptieren, ablehnen oder anpassen und deine Wahl jederzeit auf dieser Seite ändern.",
    },
    {
      type: "paragraph",
      text: "Werbe- oder Analyse-Cookies gibt es auf fbx nicht.",
    },
    { type: "heading", level: 2, text: "Notwendig" },
    {
      type: "paragraph",
      text: "Diese Einträge braucht es für die Anmeldung, die Sprache, die Zahlung und um deine Wahl zu speichern:",
    },
    {
      type: "list",
      items: [
        "fbx_session: Cookie, das dich angemeldet hält. Es gilt höchstens 12 Stunden.",
        "fbx_google: Cookie während der Anmeldung mit Google. Es gilt 10 Minuten.",
        "NEXT_LOCALE: Cookie mit deiner Sprache. Es gilt 1 Jahr.",
        "fbx.cookieConsent.v1: Eintrag im lokalen Speicher mit deiner Cookie-Wahl. Er bleibt, bis du ihn löschst.",
        "fbx.returnTo.v1: Eintrag im lokalen Speicher mit der Seite von fbx Plus, eines Tickets oder einer Bestellung, die du vor der Anmeldung öffnen wolltest, damit du dorthin zurückkommst. Er kann die Position auf der Karte enthalten. Nach 1 Stunde wird er ignoriert.",
        "__stripe_mid und __stripe_sid: Cookies, die Stripe gegen Kartenbetrug setzt, erst wenn du das Kartenformular von fbx Plus oder für ein Ticket oder den Verkäuferbereich öffnest. Sie gelten 1 Jahr und 30 Minuten.",
      ],
    },
    { type: "heading", level: 2, text: "Präferenzen" },
    {
      type: "paragraph",
      text: "Derzeit speichert fbx hier nichts. Deine Interessen und deine Adresse stehen in deinem fbx-Profil, nicht im Browser. Frühere Versionen speicherten Interessen unter fbx.mapHome.preferences.v1; die Karte löscht diesen Eintrag beim Öffnen.",
    },
    { type: "heading", level: 2, text: "Verbindungen zu anderen Diensten" },
    {
      type: "paragraph",
      text: "Einige Seiten laden Inhalte direkt von anderen Diensten. Diese erhalten dabei deine IP-Adresse und Angaben zu deinem Browser. Die Schalter auf dieser Seite steuern diese Verbindungen nicht:",
    },
    {
      type: "list",
      items: [
        "Cloudflare Turnstile: schützt die Formulare für Anmeldung, Registrierung und neues Passwort vor Bots.",
        "OpenStreetMap: liefert die Kartenbilder und findet Orte.",
        "Stripe: stellt das Kartenformular von fbx Plus und für Tickets und den Verkäuferbereich bereit. Kartendaten gehen direkt an Stripe und erreichen fbx nie.",
        "Google: nur wenn du dich mit Google anmeldest oder auf einer Eventseite ein YouTube-Video öffnest.",
        "Meta (Instagram und Facebook): nur wenn du auf einer Eventseite Fotos öffnest. Meta und YouTube können dann eigene Cookies setzen.",
      ],
    },
    { type: "heading", level: 2, text: "Ändern oder löschen" },
    {
      type: "paragraph",
      text: "Deine Wahl änderst du mit den Schaltern auf dieser Seite. Du kannst Cookies und Websitedaten auch im Browser blockieren oder löschen. Danach musst du dich vielleicht neu anmelden und die Sprache neu wählen. Anleitungen:",
    },
    { type: "externalLinks", items: BROWSER_COOKIE_LINKS },
    { type: "heading", level: 2, text: "Weitere Informationen" },
    {
      type: "paragraph",
      text: `Wie wir Personendaten verwenden, steht in unserer Datenschutzerklärung. Fragen? Schreib an ${COMPANY.email}.`,
    },
  ],
};
