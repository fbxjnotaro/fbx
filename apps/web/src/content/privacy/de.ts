import { COMPANY } from "../company";
import { PROVIDER_PRIVACY_LINKS } from "../legal-links";
import type { LegalDocumentContent } from "../legal-types";

export const privacyDe: LegalDocumentContent = {
  title: "Datenschutzerklärung",
  blocks: [
    {
      type: "paragraph",
      text: "Zuletzt aktualisiert: 30. Dezember 2026",
    },
    { type: "heading", level: 2, text: "Kurz gesagt" },
    {
      type: "list",
      items: [
        "Wir verwenden deine Daten, um fbx zu betreiben: dein Konto, die Karte, die Events und fbx Plus.",
        "Auf fbx gibt es keine Werbung und keinen Analyse- oder Trackingdienst. Wir verkaufen deine Daten nicht.",
        "Stripe verarbeitet Kartenzahlungen. fbx erhält deine Kartendaten nie.",
        `Du kannst uns jederzeit fragen, was wir über dich gespeichert haben, und es berichtigen oder löschen lassen: ${COMPANY.email}.`,
      ],
    },
    { type: "heading", level: 2, text: "1. Wer verantwortlich ist" },
    {
      type: "paragraph",
      text: `Verantwortlich für die Datenbearbeitung auf functionalbox.com ist ${COMPANY.name}. Bei allen Fragen zu deinen Daten schreib an ${COMPANY.email}. Die Postadresse steht in Abschnitt 1 unserer Allgemeinen Geschäftsbedingungen.`,
    },
    {
      type: "paragraph",
      text: "Es gilt das Schweizer Datenschutzgesetz (DSG). Wo für dich die Datenschutz-Grundverordnung der EU (DSGVO) gilt, halten wir auch diese ein.",
    },
    { type: "heading", level: 2, text: "2. Welche Daten wir verwenden und wofür" },
    { type: "heading", level: 3, text: "Wenn du fbx öffnest" },
    {
      type: "paragraph",
      text: "Unser Server erhält deine IP-Adresse, Datum und Uhrzeit, die aufgerufene Seite oder Adresse und Angaben zu deinem Browser. Bei der Karte kann die aufgerufene Adresse die Position enthalten, die du gerade ansiehst. Wir brauchen das, um die Website auszuliefern, Fehler zu finden und Missbrauch zu verhindern.",
    },
    { type: "heading", level: 3, text: "Dein Konto" },
    {
      type: "paragraph",
      text: "Wir speichern deine E-Mail-Adresse, dein Passwort in einer nicht zurücklesbaren Form (als Hash), deinen Namen, falls du ihn angibst, deine Sprache und wann du dich registriert und angemeldet hast. Wir brauchen das, um dir ein Konto zu geben und es zu schützen.",
    },
    { type: "heading", level: 3, text: "Anmeldung mit Google" },
    {
      type: "paragraph",
      text: "Wenn du das wählst, schickt uns Google deine Google-Kontonummer, deine E-Mail-Adresse und deinen Namen. Dein Google-Passwort und deine Google-Daten bekommen wir nicht. Google erfährt, dass du dich bei fbx anmeldest.",
    },
    { type: "heading", level: 3, text: "Karte und Standort" },
    {
      type: "list",
      items: [
        "Genauer Standort: Dein Browser fragt dich vorher. Stimmst du zu, geht die Position an unseren Server, um Events in der Nähe zu finden, und an OpenStreetMap, um den Ortsnamen zu erhalten. In deinem Konto speichern wir sie nicht. Du kannst die Erlaubnis im Browser zurücknehmen.",
        "Kartenbilder und Ortssuche: Dein Browser lädt die Karte von OpenStreetMap. OpenStreetMap erhält dabei deine IP-Adresse, den angezeigten Kartenausschnitt und die Orte, die du suchst.",
      ],
    },
    { type: "heading", level: 3, text: "Deine Interessen und deine Adresse" },
    {
      type: "paragraph",
      text: "Wenn du Interessen auswählst oder eine Adresse speicherst, legen wir sie in deinem Profil ab, die Adresse zusammen mit ihren Koordinaten. Wir verwenden sie für die Karte und bei fbx Plus für E-Mails über Events in der Nähe. Um die Koordinaten zu finden, schickt unser Server die Adresse an OpenStreetMap, ohne deinen Namen oder deine E-Mail-Adresse. Du kannst beides jederzeit ändern oder entfernen.",
    },
    { type: "heading", level: 3, text: "Events" },
    {
      type: "paragraph",
      text: "Wir speichern die Events, die du erstellst oder importierst. Öffentliche Events sind für alle sichtbar, mit allem, was du dort einträgst, auch einer Kontakt-E-Mail-Adresse. Wir übernehmen auch Events aus öffentlichen Quellen, zum Beispiel von Websites der Veranstalter. Sie können Namen und Kontaktdaten eines Veranstalters enthalten. Geht es dabei um dich, kannst du verlangen, dass wir die Angaben berichtigen oder entfernen.",
    },
    { type: "heading", level: 3, text: "Fotos auf der Eventseite" },
    {
      type: "paragraph",
      text: "Veranstalter können öffentliche Beiträge auf Instagram, Facebook oder YouTube verlinken. Wir speichern den Link, nicht das Foto. Von dort wird nichts geladen, bis du auf die Schaltfläche für die Fotos drückst. Dann verbindet sich dein Browser direkt mit Instagram oder Facebook (Meta) oder mit YouTube (Google). Diese erhalten deine IP-Adresse, Angaben zu deinem Browser und die Information, dass du von fbx kommst, können Cookies setzen und das mit deinem dortigen Konto verknüpfen. Deine Daten können in die USA und in andere Länder gelangen, deren Datenschutz die Schweiz oder die EU möglicherweise nicht als angemessen anerkennt.",
    },
    {
      type: "paragraph",
      text: "Wenn du eine Eventseite meldest, speichern wir den Grund und deinen Text, aber nicht, wer du bist. Wir löschen die Meldung, sobald sie erledigt ist.",
    },
    { type: "heading", level: 3, text: "fbx Plus" },
    {
      type: "paragraph",
      text: "Stripe nimmt deine Zahlung entgegen und erhält deine Kartendaten, deine IP-Adresse und Angaben zu deinem Gerät, auch um Betrug zu verhindern. Wir geben Stripe eine interne Kontonummer, aber weder deinen Namen noch deine E-Mail-Adresse. Wir speichern dein Abo, seinen Status, das Verlängerungsdatum und die Referenznummern von Stripe. Wir können die Marke, die letzten vier Ziffern und das Ablaufdatum deiner Karte sehen.",
    },
    { type: "heading", level: 3, text: "Verkaufen auf fbx" },
    {
      type: "paragraph",
      text: "Wenn du dich als Verkäufer anmeldest, speichern wir den Namen deines Geschäfts, seine Rechtsform, deine E-Mail-Adresse, die Kontonummer bei Stripe und den Status dieses Kontos. Name, Rechtsform und E-Mail-Adresse geben wir an Stripe weiter. Die gesetzlich verlangten Angaben zu Identität und Bankkonto erhebt Stripe selbst. Zum Schutz des Verkäuferbereichs speichern wir verschlüsselt den Schlüssel deiner Authenticator-App.",
    },
    { type: "heading", level: 3, text: "E-Mails und Nachrichten" },
    {
      type: "paragraph",
      text: "Wir schicken E-Mails, die zu deinem Konto oder zu fbx Plus gehören, zum Beispiel Bestätigungen, Passwort-Links, Zahlungen und neue Events in deiner Nähe. Die Event-E-Mails stoppst du, indem du deine Adresse entfernst. Werbung verschicken wir nicht. Wenn du uns schreibst, verwenden wir deine Nachricht, um sie zu beantworten.",
    },
    { type: "heading", level: 3, text: "Schutz vor Bots" },
    {
      type: "paragraph",
      text: "Die Formulare für Anmeldung, Registrierung und neues Passwort verwenden Cloudflare Turnstile. Der Dienst prüft deine IP-Adresse und technische Angaben zu deinem Browser, um Menschen von Bots zu unterscheiden.",
    },
    { type: "heading", level: 2, text: "3. Musst du uns deine Daten geben?" },
    {
      type: "paragraph",
      text: "Nein. Ohne E-Mail-Adresse können wir dir aber kein Konto geben, und ohne Zahlungsdaten kannst du fbx Plus nicht kaufen. Alles andere ist freiwillig.",
    },
    {
      type: "paragraph",
      text: "Wir treffen keine automatisierten Entscheidungen, die für dich rechtliche oder ähnlich schwere Folgen haben. Stripe prüft Zahlungen automatisch auf Betrug und kann eine Zahlung ablehnen. Schreib uns, wenn dir das passiert.",
    },
    { type: "heading", level: 2, text: "4. Rechtsgrundlagen nach der DSGVO" },
    {
      type: "paragraph",
      text: "Wo die DSGVO gilt, stützen wir uns auf:",
    },
    {
      type: "list",
      items: [
        "den Vertrag mit dir, für das Konto, fbx Plus und das Verkaufen (Art. 6 Abs. 1 lit. b);",
        "unser berechtigtes Interesse an einer sicheren, funktionierenden Website und daran, öffentliche Events zu zeigen (Art. 6 Abs. 1 lit. f);",
        "deine Einwilligung, für deinen genauen Standort und für das Laden von Fotos von Instagram, Facebook oder YouTube (Art. 6 Abs. 1 lit. a). Du kannst sie jederzeit widerrufen;",
        "gesetzliche Pflichten, zum Beispiel zur Buchführung (Art. 6 Abs. 1 lit. c).",
      ],
    },
    { type: "heading", level: 2, text: "5. Wer Daten erhält" },
    {
      type: "paragraph",
      text: "Wir geben Daten nur an die Dienste weiter, die fbx braucht, und an Behörden, wenn das Gesetz uns dazu verpflichtet:",
    },
    {
      type: "list",
      items: [
        "Contabo, Deutschland: Hosting der Website und der Datenbank.",
        "Backblaze, USA: verschlüsselte Sicherungskopien der Datenbank, gespeichert in den Niederlanden. Den Schlüssel zum Lesen hat Backblaze nicht.",
        "Resend, USA: Versand unserer E-Mails. Erhält deine E-Mail-Adresse und den Inhalt der E-Mail.",
        "Stripe, Irland und USA: Zahlungen und Verkäuferkonten.",
        "Google, Irland und USA: nur wenn du dich mit Google anmeldest oder auf einer Eventseite ein YouTube-Video öffnest.",
        "Meta (Instagram und Facebook), Irland und USA: nur wenn du auf einer Eventseite Fotos öffnest.",
        "Cloudflare, USA: Schutz der Formulare vor Bots.",
        "OpenStreetMap Foundation, Vereinigtes Königreich und Niederlande: Kartenbilder und Ortssuche. Die Kartenbilder kommen von Servern auf der ganzen Welt.",
      ],
    },
    {
      type: "paragraph",
      text: "Einige dieser Dienste verwenden Daten auch für eigene Zwecke, zum Beispiel um Betrug zu verhindern. Dafür gelten ihre eigenen Datenschutzerklärungen:",
    },
    { type: "externalLinks", items: PROVIDER_PRIVACY_LINKS },
    { type: "heading", level: 2, text: "6. Daten im Ausland" },
    {
      type: "paragraph",
      text: "Die Schweiz anerkennt den Datenschutz der EU-Länder und des Vereinigten Königreichs als angemessen. Bei den USA gilt das nur für Unternehmen, die nach dem Swiss-U.S. Data Privacy Framework zertifiziert sind. Stripe, Google, Cloudflare und Backblaze sind zertifiziert. Mit Resend gelten die Standardvertragsklauseln der EU, angepasst an das Schweizer Recht. Du kannst bei uns eine Kopie verlangen.",
    },
    {
      type: "paragraph",
      text: "Die Kartenbilder lädt dein Browser direkt von der OpenStreetMap Foundation. Welcher Server antwortet, hängt davon ab, wo du bist. Er kann in einem Land stehen, dessen Datenschutz die Schweiz nicht als angemessen anerkennt. Er erhält deine IP-Adresse, die üblichen Angaben zu deinem Browser und den angezeigten Kartenausschnitt, aber nichts aus deinem Konto.",
    },
    { type: "heading", level: 2, text: "7. Wie lange wir Daten aufbewahren" },
    {
      type: "list",
      items: [
        "Konto, Profil und Events: bis du sie löschst. Dein Konto kannst du jederzeit selbst löschen: functionalbox.com/account. Dein Profil, deine Anmeldedaten und deine Events werden dann sofort gelöscht.",
        "Hängen Kunden oder Verkäufe von deinem Konto ab, zum Beispiel weil du auf fbx verkaufst, schreib uns. Wir regeln das von Hand und löschen innerhalb von 30 Tagen, was wir löschen dürfen.",
        "Zahlungen: 10 Jahre, weil das Schweizer Recht es verlangt. Hast du dein Konto gelöscht, enthalten diese Einträge nur eine interne Kontonummer und die Referenznummern von Stripe, nicht deinen Namen oder deine E-Mail-Adresse. Stripe behält die Rechnungen und löscht deine gespeicherte Karte.",
        "Sicherungskopien: Jede Nacht erstellen wir eine verschlüsselte Kopie der Datenbank und löschen sie nach etwa 30 Tagen. Daten, die du gelöscht hast, bleiben bis dahin in diesen Kopien. Damit eine wiederhergestellte Kopie kein gelöschtes Konto zurückbringt, behalten wir dessen interne Nummer etwa 90 Tage, ohne deinen Namen oder deine E-Mail-Adresse.",
        "Server-Protokolle: nur so lange, wie wir sie für Betrieb und Sicherheit brauchen.",
        "Eine Registrierung mit Google, die du nicht abschließt: Deine E-Mail-Adresse und dein Name können gespeichert bleiben, bis wir diese Einträge bereinigen. Auf Wunsch löschen wir sie früher.",
        "E-Mails, die wir verschickt haben: Eine Kopie kann eine Zeit lang im Protokoll von Resend bleiben.",
        "Nachrichten an uns: so lange, wie wir sie für dein Anliegen brauchen.",
      ],
    },
    {
      type: "paragraph",
      text: "Daten können länger gespeichert bleiben, wenn ein Gesetz es verlangt oder wir sie für einen Rechtsstreit brauchen.",
    },
    { type: "heading", level: 2, text: "8. Deine Rechte" },
    {
      type: "paragraph",
      text: "Du kannst von uns verlangen, dass wir:",
    },
    {
      type: "list",
      items: [
        "dir sagen, welche Daten wir über dich haben, und dir eine Kopie geben;",
        "falsche Daten berichtigen;",
        "deine Daten löschen;",
        "die Verwendung deiner Daten einschränken oder eine Verwendung beenden, der du widersprichst;",
        "dir deine Daten in einem gängigen elektronischen Format herausgeben.",
      ],
    },
    {
      type: "paragraph",
      text: `Schreib an ${COMPANY.email}. Das ist in der Regel kostenlos, und wir antworten innerhalb von 30 Tagen. Wir können dich bitten zu belegen, dass du die betroffene Person bist.`,
    },
    {
      type: "paragraph",
      text: "Du kannst dich auch an die Behörde wenden: in der Schweiz an den Eidgenössischen Datenschutz- und Öffentlichkeitsbeauftragten (EDÖB, edoeb.admin.ch), in der EU an die Datenschutzbehörde an deinem Wohnort.",
    },
    { type: "heading", level: 2, text: "9. Kinder" },
    {
      type: "paragraph",
      text: "fbx richtet sich nicht an Kinder unter 13 Jahren. Hat uns ein Kind Daten gegeben, schreib uns, und wir löschen sie.",
    },
    { type: "heading", level: 2, text: "10. Cookies" },
    {
      type: "paragraph",
      text: "Was fbx in deinem Browser speichert, steht in unserer Cookie-Richtlinie.",
    },
    { type: "heading", level: 2, text: "11. Änderungen" },
    {
      type: "paragraph",
      text: "Wenn wir Daten anders verwenden, passen wir diese Seite an. Über wichtige Änderungen informieren wir dich per E-Mail, wenn du ein Konto hast.",
    },
    {
      type: "paragraph",
      text: "Diese Erklärung gibt es auf Deutsch, Englisch, Französisch, Italienisch und Spanisch.",
    },
  ],
};
