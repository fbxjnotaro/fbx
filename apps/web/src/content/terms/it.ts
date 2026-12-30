import { COMPANY } from "../company";
import type { LegalDocumentContent } from "../legal-types";

export const termsIt: LegalDocumentContent = {
  title: "Termini e condizioni",
  blocks: [
    {
      type: "paragraph",
      text: "Ultimo aggiornamento: 29 dicembre 2026",
    },
    { type: "heading", level: 2, text: "1. Chi siamo" },
    {
      type: "paragraph",
      text: "fbx (Functional Box) è una mappa di eventi di sport, fitness, benessere e comunità su functionalbox.com. È gestita da:",
    },
    { type: "list", items: [COMPANY.name, COMPANY.address, COMPANY.uid, COMPANY.email] },
    {
      type: "paragraph",
      text: "Questi termini valgono quando usi fbx. La sezione 5 vale solo se acquisti fbx Plus.",
    },
    { type: "heading", level: 2, text: "2. Il tuo account" },
    {
      type: "paragraph",
      text: "Puoi guardare la mappa senza pagare. Per alcune funzioni serve un account gratuito. Fornisci dati corretti, tieni la password per te e avvisaci se qualcun altro usa il tuo account.",
    },
    {
      type: "paragraph",
      text: "Se hai meno di 18 anni, per acquistare fbx Plus ti serve il consenso di un genitore o del tuo rappresentante legale.",
    },
    {
      type: "paragraph",
      text: "Puoi eliminare l’account da solo in qualsiasi momento su functionalbox.com/account. Confermi con un codice ricevuto via e-mail, poi eliminiamo per sempre l’account e i tuoi eventi. Se hai fbx Plus, termina subito e non ti viene addebitato più nulla. Non rimborsiamo il periodo restante, salvo dove la sezione 5 ti dà diritto a un rimborso. Se dal tuo account dipendono clienti o vendite, scrivici.",
    },
    { type: "heading", level: 2, text: "3. Eventi" },
    {
      type: "paragraph",
      text: "Gli eventi provengono da organizzatori, utenti e fonti pubbliche. L’organizzatore è responsabile dell’evento, del suo prezzo e di ciò che vi viene offerto. Le informazioni possono cambiare o essere sbagliate, quindi verifica con l’organizzatore prima di andare.",
    },
    { type: "heading", level: 2, text: "4. Cosa pubblichi" },
    {
      type: "paragraph",
      text: "Sei responsabile degli eventi e degli altri contenuti che pubblichi. Pubblica solo ciò che è vero, lecito e che hai il diritto di pubblicare. I tuoi diritti restano tuoi. Ci autorizzi, gratuitamente, a mostrare, tradurre e abbreviare i contenuti su fbx finché sono pubblicati.",
    },
    {
      type: "paragraph",
      text: "Possiamo rimuovere un contenuto o bloccare un account che viola la legge o questi termini.",
    },
    { type: "heading", level: 2, text: "5. fbx Plus" },
    { type: "heading", level: 3, text: "Cosa ottieni" },
    {
      type: "list",
      items: [
        "Vedi quali eventi hanno cibo o bevande gratis, che cosa è gratis e a quali condizioni.",
        "Puoi filtrare la mappa per cibo gratis e bevande gratis.",
        "Se salvi un indirizzo, ti scriviamo un’e-mail quando appare un nuovo evento con cibo o bevande gratis entro 50 km.",
      ],
    },
    {
      type: "paragraph",
      text: "Sono gli organizzatori a decidere che cosa offrire. Non promettiamo un numero di eventi nella tua zona, né che un’offerta sia ancora disponibile quando arrivi.",
    },
    { type: "heading", level: 3, text: "Chi può acquistarlo" },
    {
      type: "paragraph",
      text: "Per ora vendiamo fbx Plus solo a chi abita in Svizzera. Ti serve un account fbx.",
    },
    { type: "heading", level: 3, text: "Prezzo e pagamento" },
    {
      type: "list",
      items: [
        "Abbonamento mensile: CHF 4.90 al mese.",
        "Abbonamento annuale: CHF 39.00 all’anno.",
      ],
    },
    {
      type: "paragraph",
      text: "Questi sono i prezzi finali. Paghi in anticipo con carta. Stripe gestisce il pagamento; fbx non riceve mai i dati della tua carta.",
    },
    {
      type: "paragraph",
      text: "Scegli un abbonamento, lo controlli nella pagina di pagamento e inserisci la carta. Finché non premi il pulsante di pagamento puoi correggere tutto o uscire. Premendolo fai un ordine vincolante. Il contratto inizia quando il pagamento è confermato. fbx Plus viene allora attivato e ricevi una conferma via e-mail con l’importo e il numero della fattura.",
    },
    { type: "heading", level: 3, text: "Rinnovo automatico" },
    {
      type: "paragraph",
      text: "L’abbonamento si rinnova da solo per un altro mese o un altro anno, allo stesso prezzo, finché non disdici. Addebitiamo la carta salvata alla data di rinnovo. Trovi sempre la data su functionalbox.com/plus.",
    },
    { type: "heading", level: 3, text: "Disdetta" },
    {
      type: "paragraph",
      text: "Puoi disdire in qualsiasi momento su functionalbox.com/plus, senza motivo e senza preavviso. Se disdici prima della data di rinnovo, non viene addebitato più nulla.",
    },
    {
      type: "paragraph",
      text: "Tieni fbx Plus fino alla fine del periodo pagato. Poi il tuo account diventa gratuito. Fino a quel giorno puoi annullare la disdetta nella stessa pagina. Confermiamo la disdetta via e-mail.",
    },
    { type: "heading", level: 3, text: "Se il pagamento di un rinnovo non riesce" },
    {
      type: "paragraph",
      text: "Il tuo account funziona come un account gratuito finché il rinnovo non è pagato. La carta può essere addebitata di nuovo automaticamente. Su functionalbox.com/plus puoi pagare con un’altra carta oppure disdire. Se disdici in quel momento, fbx Plus termina subito e non devi il rinnovo non pagato. Se tutti i tentativi falliscono, l’abbonamento termina.",
    },
    { type: "heading", level: 3, text: "Rimborso entro 14 giorni" },
    {
      type: "paragraph",
      text: "fbx Plus non fa per te? Ti restituiamo l’intero importo, senza motivo, se ci scrivi entro 14 giorni:",
    },
    {
      type: "list",
      items: [
        "dal tuo primo pagamento, oppure",
        "da un rinnovo dell’abbonamento annuale.",
      ],
    },
    {
      type: "paragraph",
      text: `Scrivi a ${COMPANY.email} dall’indirizzo e-mail del tuo account. Basta inviare il messaggio entro i 14 giorni. Rimborsiamo la carta usata per il pagamento entro 14 giorni dal tuo messaggio e fbx Plus termina con il rimborso. Per il primo pagamento, questo vale una volta per persona.`,
    },
    { type: "heading", level: 3, text: "Altri rimborsi" },
    {
      type: "paragraph",
      text: "Negli altri casi non rimborsiamo un periodo già iniziato, nemmeno se disdici nel frattempo. Rimborsiamo invece:",
    },
    {
      type: "list",
      items: [
        "gli importi addebitati per errore;",
        "la parte non utilizzata del periodo, se interrompiamo fbx Plus o chiudiamo il tuo abbonamento senza che tu abbia violato questi termini;",
        "tutto ciò che ti spetta per legge.",
      ],
    },
    { type: "heading", level: 3, text: "Modifiche di prezzo o servizio" },
    {
      type: "paragraph",
      text: "Ti avvisiamo via e-mail almeno 30 giorni prima che valgano per te un prezzo più alto o una riduzione importante di fbx Plus. Un nuovo prezzo vale al più presto dal tuo prossimo rinnovo. Se non sei d’accordo, disdici prima.",
    },
    { type: "heading", level: 2, text: "6. Disponibilità e responsabilità" },
    {
      type: "paragraph",
      text: "Facciamo il possibile perché fbx funzioni e sia corretto, ma non possiamo promettere che sia sempre disponibile o senza errori.",
    },
    {
      type: "paragraph",
      text: "Rispondiamo senza limiti per dolo e colpa grave, per danni alle persone e in tutti i casi in cui la legge non ammette limiti. Per il resto la nostra responsabilità è esclusa nella misura consentita dalla legge. Non rispondiamo di ciò che fanno gli organizzatori né di ciò che accade ai loro eventi.",
    },
    { type: "heading", level: 2, text: "7. Privacy" },
    {
      type: "paragraph",
      text: "L’Informativa privacy e la Policy cookie spiegano come usiamo i tuoi dati.",
    },
    { type: "heading", level: 2, text: "8. Modifiche di questi termini" },
    {
      type: "paragraph",
      text: "Possiamo modificare questi termini. La versione attuale è sempre in questa pagina. Se hai fbx Plus, ti comunichiamo le modifiche importanti via e-mail almeno 30 giorni prima. Se non sei d’accordo, puoi disdire prima che entrino in vigore.",
    },
    { type: "heading", level: 2, text: "9. Diritto e tribunali" },
    {
      type: "paragraph",
      text: "Si applica il diritto svizzero. Se abiti in un altro paese, mantieni i diritti che la legge di quel paese riconosce ai consumatori e a cui non si può rinunciare.",
    },
    {
      type: "paragraph",
      text: "Sono competenti i tribunali previsti dalla legge. Come consumatore puoi sempre agire nel luogo in cui abiti. Scrivici prima: la maggior parte dei problemi si risolve così.",
    },
    {
      type: "paragraph",
      text: "Questi termini esistono in italiano, tedesco, francese, inglese e spagnolo. Se le versioni differiscono, per te vale quella nella lingua in cui hai acquistato fbx Plus.",
    },
  ],
};
