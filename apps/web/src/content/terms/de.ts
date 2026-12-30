import { COMPANY } from "../company";
import type { LegalDocumentContent } from "../legal-types";

export const termsDe: LegalDocumentContent = {
  title: "Allgemeine Geschäftsbedingungen",
  blocks: [
    {
      type: "paragraph",
      text: "Zuletzt aktualisiert: 29. Dezember 2026",
    },
    { type: "heading", level: 2, text: "1. Wer wir sind" },
    {
      type: "paragraph",
      text: "fbx (Functional Box) ist eine Karte mit Sport-, Fitness-, Wellness- und Community-Events auf functionalbox.com. Betreiberin ist:",
    },
    { type: "list", items: [COMPANY.name, COMPANY.address, COMPANY.uid, COMPANY.email] },
    {
      type: "paragraph",
      text: "Diese Bedingungen gelten, wenn du fbx nutzt. Abschnitt 5 gilt nur, wenn du fbx Plus kaufst.",
    },
    { type: "heading", level: 2, text: "2. Dein Konto" },
    {
      type: "paragraph",
      text: "Die Karte kannst du ansehen, ohne zu bezahlen. Für einige Funktionen brauchst du ein kostenloses Konto. Mach richtige Angaben, behalte dein Passwort für dich und sag uns Bescheid, wenn jemand anderes dein Konto nutzt.",
    },
    {
      type: "paragraph",
      text: "Wenn du unter 18 bist, brauchst du für den Kauf von fbx Plus die Zustimmung deiner Eltern oder deiner gesetzlichen Vertretung.",
    },
    {
      type: "paragraph",
      text: "Du kannst dein Konto jederzeit selbst löschen: functionalbox.com/account. Du bestätigst es mit einem Code per E-Mail. Dann löschen wir das Konto und deine Events endgültig. Hast du fbx Plus, endet es sofort und dir wird nichts mehr belastet. Die restliche Zeit erstatten wir nicht, außer wo dir Abschnitt 5 Geld zurückgibt. Hängen Kunden oder Verkäufe von deinem Konto ab, schreib uns.",
    },
    { type: "heading", level: 2, text: "3. Events" },
    {
      type: "paragraph",
      text: "Die Events stammen von Veranstaltern, von Nutzerinnen und Nutzern und aus öffentlichen Quellen. Für das Event, seinen Preis und das Angebot vor Ort ist der Veranstalter verantwortlich. Angaben können sich ändern oder falsch sein. Frag deshalb beim Veranstalter nach, bevor du hingehst.",
    },
    { type: "heading", level: 2, text: "4. Was du veröffentlichst" },
    {
      type: "paragraph",
      text: "Du bist für die Events und anderen Inhalte verantwortlich, die du veröffentlichst. Veröffentliche nur, was wahr und erlaubt ist und was du veröffentlichen darfst. Deine Rechte behältst du. Du erlaubst uns, die Inhalte kostenlos auf fbx zu zeigen, zu übersetzen und zu kürzen, solange sie veröffentlicht sind.",
    },
    {
      type: "paragraph",
      text: "Wir dürfen Inhalte entfernen oder ein Konto sperren, wenn sie gegen das Gesetz oder diese Bedingungen verstoßen.",
    },
    { type: "heading", level: 2, text: "5. fbx Plus" },
    { type: "heading", level: 3, text: "Was du bekommst" },
    {
      type: "list",
      items: [
        "Du siehst, bei welchen Events es gratis Essen oder Getränke gibt, was gratis ist und zu welchen Bedingungen.",
        "Du kannst die Karte nach gratis Essen und gratis Getränken filtern.",
        "Wenn du eine Adresse speicherst, schreiben wir dir eine E-Mail, sobald im Umkreis von 50 km ein neues Event mit gratis Essen oder Getränken dazukommt.",
      ],
    },
    {
      type: "paragraph",
      text: "Was angeboten wird, entscheiden die Veranstalter. Wir versprechen keine bestimmte Zahl von Events in deiner Nähe und auch nicht, dass ein Angebot noch verfügbar ist, wenn du ankommst.",
    },
    { type: "heading", level: 3, text: "Wer es kaufen kann" },
    {
      type: "paragraph",
      text: "Zurzeit verkaufen wir fbx Plus nur an Personen, die in der Schweiz wohnen. Du brauchst ein fbx-Konto.",
    },
    { type: "heading", level: 3, text: "Preis und Zahlung" },
    {
      type: "list",
      items: [
        "Monatsabo: CHF 4.90 pro Monat.",
        "Jahresabo: CHF 39.00 pro Jahr.",
      ],
    },
    {
      type: "paragraph",
      text: "Das sind die Endpreise. Du zahlst im Voraus mit Karte. Stripe verarbeitet die Zahlung, fbx erhält deine Kartendaten nie.",
    },
    {
      type: "paragraph",
      text: "Du wählst ein Abo, prüfst es auf der Zahlungsseite und gibst deine Karte ein. Bis du auf den Bezahlknopf drückst, kannst du alles korrigieren oder abbrechen. Mit dem Klick bestellst du verbindlich. Der Vertrag beginnt, wenn die Zahlung bestätigt ist. Dann wird fbx Plus freigeschaltet, und du bekommst eine Bestätigung per E-Mail mit dem Betrag und der Rechnungsnummer.",
    },
    { type: "heading", level: 3, text: "Automatische Verlängerung" },
    {
      type: "paragraph",
      text: "Das Abo verlängert sich von selbst um einen weiteren Monat oder ein weiteres Jahr, zum gleichen Preis, bis du kündigst. Am Verlängerungsdatum belasten wir die gespeicherte Karte. Das Datum siehst du jederzeit auf functionalbox.com/plus.",
    },
    { type: "heading", level: 3, text: "Kündigung" },
    {
      type: "paragraph",
      text: "Du kannst jederzeit auf functionalbox.com/plus kündigen, ohne Grund und ohne Kündigungsfrist. Kündigst du vor dem Verlängerungsdatum, wird nichts mehr belastet.",
    },
    {
      type: "paragraph",
      text: "Du behältst fbx Plus bis zum Ende der bezahlten Zeit. Danach wird dein Konto zu einem kostenlosen Konto. Bis zu diesem Tag kannst du die Kündigung auf derselben Seite rückgängig machen. Wir bestätigen die Kündigung per E-Mail.",
    },
    { type: "heading", level: 3, text: "Wenn die Zahlung der Verlängerung fehlschlägt" },
    {
      type: "paragraph",
      text: "Dein Konto funktioniert wie ein kostenloses Konto, bis die Verlängerung bezahlt ist. Die Karte kann automatisch erneut belastet werden. Auf functionalbox.com/plus kannst du mit einer anderen Karte bezahlen oder kündigen. Kündigst du in diesem Fall, endet fbx Plus sofort, und du schuldest die offene Verlängerung nicht. Scheitern alle Versuche, endet das Abo.",
    },
    { type: "heading", level: 3, text: "Geld zurück innerhalb von 14 Tagen" },
    {
      type: "paragraph",
      text: "Nicht zufrieden mit fbx Plus? Du bekommst den ganzen Betrag ohne Angabe von Gründen zurück, wenn du uns innerhalb von 14 Tagen schreibst, und zwar nach:",
    },
    {
      type: "list",
      items: [
        "deiner ersten Zahlung oder",
        "einer Verlängerung des Jahresabos.",
      ],
    },
    {
      type: "paragraph",
      text: `Schreib an ${COMPANY.email}, von der E-Mail-Adresse deines Kontos. Es genügt, wenn du die Nachricht innerhalb der 14 Tage abschickst. Wir erstatten den Betrag innerhalb von 14 Tagen nach deiner Nachricht auf die Karte, mit der du bezahlt hast. Mit der Erstattung endet fbx Plus. Für die erste Zahlung gilt das einmal pro Person.`,
    },
    { type: "heading", level: 3, text: "Andere Erstattungen" },
    {
      type: "paragraph",
      text: "Sonst erstatten wir eine angefangene Laufzeit nicht, auch nicht, wenn du währenddessen kündigst. Wir erstatten aber:",
    },
    {
      type: "list",
      items: [
        "irrtümlich belastete Beträge;",
        "den nicht genutzten Teil der Laufzeit, wenn wir fbx Plus einstellen oder dein Abo beenden, ohne dass du gegen diese Bedingungen verstoßen hast;",
        "alles, was dir von Gesetzes wegen zusteht.",
      ],
    },
    { type: "heading", level: 3, text: "Änderungen von Preis oder Leistung" },
    {
      type: "paragraph",
      text: "Wir informieren dich mindestens 30 Tage im Voraus per E-Mail, bevor für dich ein höherer Preis oder eine wesentliche Einschränkung von fbx Plus gilt. Ein neuer Preis gilt frühestens ab deiner nächsten Verlängerung. Bist du nicht einverstanden, kündige vorher.",
    },
    { type: "heading", level: 2, text: "6. Verfügbarkeit und Haftung" },
    {
      type: "paragraph",
      text: "Wir bemühen uns, dass fbx läuft und stimmt. Wir können aber nicht versprechen, dass es immer verfügbar oder fehlerfrei ist.",
    },
    {
      type: "paragraph",
      text: "Wir haften unbeschränkt für Absicht und grobe Fahrlässigkeit, für Personenschäden und überall dort, wo das Gesetz keine Beschränkung erlaubt. Im Übrigen ist unsere Haftung ausgeschlossen, soweit das Gesetz es zulässt. Für das Verhalten der Veranstalter und für das, was an ihren Events geschieht, haften wir nicht.",
    },
    { type: "heading", level: 2, text: "7. Datenschutz" },
    {
      type: "paragraph",
      text: "Wie wir deine Daten verwenden, steht in unserer Datenschutzerklärung und in der Cookie-Richtlinie.",
    },
    { type: "heading", level: 2, text: "8. Änderungen dieser Bedingungen" },
    {
      type: "paragraph",
      text: "Wir können diese Bedingungen ändern. Die aktuelle Fassung steht immer auf dieser Seite. Wenn du fbx Plus hast, informieren wir dich über wichtige Änderungen mindestens 30 Tage vorher per E-Mail. Bist du nicht einverstanden, kannst du kündigen, bevor sie gelten.",
    },
    { type: "heading", level: 2, text: "9. Recht und Gerichte" },
    {
      type: "paragraph",
      text: "Es gilt schweizerisches Recht. Wohnst du in einem anderen Land, behältst du die Konsumentenrechte, die dir das Recht dieses Landes zwingend gibt.",
    },
    {
      type: "paragraph",
      text: "Zuständig sind die gesetzlich vorgesehenen Gerichte. Als Konsumentin oder Konsument kannst du immer an deinem Wohnort klagen. Schreib uns bitte zuerst, die meisten Probleme lassen sich so lösen.",
    },
    {
      type: "paragraph",
      text: "Diese Bedingungen gibt es auf Deutsch, Englisch, Französisch, Italienisch und Spanisch. Weichen die Fassungen voneinander ab, gilt für dich die Sprache, in der du fbx Plus gekauft hast.",
    },
  ],
};
