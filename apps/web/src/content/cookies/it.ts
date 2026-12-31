import { COMPANY } from "../company";
import { BROWSER_COOKIE_LINKS } from "../legal-links";
import type { LegalDocumentContent } from "../legal-types";

export const cookiesIt: LegalDocumentContent = {
  title: "Policy cookie",
  blocks: [
    {
      type: "paragraph",
      text: "Ultimo aggiornamento: 30 dicembre 2026",
    },
    { type: "heading", level: 2, text: "Che cosa salva fbx nel tuo browser" },
    {
      type: "paragraph",
      text: "fbx salva poche informazioni nei cookie e nella memoria locale del browser. Ciò che è necessario resta attivo, perché senza il sito non funziona. Le preferenze sono facoltative. Puoi accettarle, rifiutarle o adattarle, e cambiare la tua scelta in qualsiasi momento su questa pagina.",
    },
    {
      type: "paragraph",
      text: "Su fbx non ci sono cookie pubblicitari o di analisi.",
    },
    { type: "heading", level: 2, text: "Necessari" },
    {
      type: "paragraph",
      text: "Questi elementi servono per l’accesso, la lingua, il pagamento e per ricordare la tua scelta:",
    },
    {
      type: "list",
      items: [
        "fbx_session: cookie che mantiene il tuo accesso. Dura al massimo 12 ore.",
        "fbx_google: cookie usato durante l’accesso con Google. Dura 10 minuti.",
        "NEXT_LOCALE: cookie con la tua lingua. Dura 1 anno.",
        "fbx.cookieConsent.v1: elemento della memoria locale con la tua scelta sui cookie. Resta finché non lo cancelli.",
        "fbx.returnTo.v1: elemento della memoria locale con la pagina di fbx Plus, di un biglietto o di un ordine che volevi aprire prima dell’accesso, per riportarti lì. Può contenere la posizione sulla mappa. Dopo 1 ora viene ignorato.",
        "__stripe_mid e __stripe_sid: cookie che Stripe imposta contro le frodi con carta, solo dopo che apri il modulo della carta di fbx Plus o di un biglietto, o l’area venditori. Durano 1 anno e 30 minuti.",
      ],
    },
    { type: "heading", level: 2, text: "Preferenze" },
    {
      type: "paragraph",
      text: "Al momento fbx non salva nulla qui. I tuoi interessi e il tuo indirizzo sono nel tuo profilo fbx, non nel browser. Le versioni precedenti salvavano gli interessi in fbx.mapHome.preferences.v1; la mappa cancella questo elemento quando si apre.",
    },
    { type: "heading", level: 2, text: "Collegamenti ad altri servizi" },
    {
      type: "paragraph",
      text: "Alcune pagine caricano contenuti direttamente da altri servizi, che ricevono così il tuo indirizzo IP e informazioni sul tuo browser. Le impostazioni di questa pagina non controllano questi collegamenti:",
    },
    {
      type: "list",
      items: [
        "Cloudflare Turnstile: protegge dai bot i moduli per l’accesso, la registrazione e la nuova password.",
        "OpenStreetMap: fornisce le immagini della mappa e trova i luoghi.",
        "Stripe: fornisce il modulo della carta di fbx Plus e dei biglietti, e l’area venditori. I dati della carta vanno direttamente a Stripe e non arrivano mai a fbx.",
        "Google: solo se scegli di accedere con Google o apri un video di YouTube sulla pagina di un evento.",
        "Meta (Instagram e Facebook): solo se apri le foto sulla pagina di un evento. Meta e YouTube possono allora impostare i propri cookie.",
      ],
    },
    { type: "heading", level: 2, text: "Modificare o cancellare" },
    {
      type: "paragraph",
      text: "Cambia la tua scelta con i comandi di questa pagina. Puoi anche bloccare o cancellare i cookie e i dati dei siti nel browser. Dopo potresti dover accedere e scegliere la lingua di nuovo. Istruzioni:",
    },
    { type: "externalLinks", items: BROWSER_COOKIE_LINKS },
    { type: "heading", level: 2, text: "Altre informazioni" },
    {
      type: "paragraph",
      text: `La nostra Informativa privacy spiega come usiamo i dati personali. Domande? Scrivi a ${COMPANY.email}.`,
    },
  ],
};
