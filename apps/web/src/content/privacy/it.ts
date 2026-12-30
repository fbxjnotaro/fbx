import { COMPANY } from "../company";
import { PROVIDER_PRIVACY_LINKS } from "../legal-links";
import type { LegalDocumentContent } from "../legal-types";

export const privacyIt: LegalDocumentContent = {
  title: "Informativa privacy",
  blocks: [
    {
      type: "paragraph",
      text: "Ultimo aggiornamento: 30 dicembre 2026",
    },
    { type: "heading", level: 2, text: "In breve" },
    {
      type: "list",
      items: [
        "Usiamo i tuoi dati per far funzionare fbx: il tuo account, la mappa, gli eventi e fbx Plus.",
        "Su fbx non ci sono pubblicità né servizi di analisi o di tracciamento. Non vendiamo i tuoi dati.",
        "Stripe elabora i pagamenti con carta. fbx non riceve mai i dati della tua carta.",
        `Puoi chiederci in qualsiasi momento quali dati abbiamo su di te e farli correggere o cancellare: ${COMPANY.email}.`,
      ],
    },
    { type: "heading", level: 2, text: "1. Chi è responsabile" },
    {
      type: "paragraph",
      text: `Il responsabile (titolare) del trattamento dei dati su functionalbox.com è ${COMPANY.name}. Per qualsiasi domanda sui tuoi dati scrivi a ${COMPANY.email}. L’indirizzo postale si trova nella sezione 1 dei nostri Termini e condizioni.`,
    },
    {
      type: "paragraph",
      text: "Si applica la legge federale svizzera sulla protezione dei dati (LPD). Quando per te vale il regolamento generale dell’UE sulla protezione dei dati (GDPR), rispettiamo anche quello.",
    },
    { type: "heading", level: 2, text: "2. Quali dati usiamo e perché" },
    { type: "heading", level: 3, text: "Quando apri fbx" },
    {
      type: "paragraph",
      text: "Il nostro server riceve il tuo indirizzo IP, la data e l’ora, la pagina o l’indirizzo richiesto e informazioni sul tuo browser. Per la mappa, l’indirizzo richiesto può contenere la posizione che stai guardando. Ci serve per mostrare il sito, trovare i guasti e impedire gli abusi.",
    },
    { type: "heading", level: 3, text: "Il tuo account" },
    {
      type: "paragraph",
      text: "Salviamo il tuo indirizzo e-mail, la tua password in una forma che non permette di rileggerla (un hash), il tuo nome se lo indichi, la tua lingua e quando ti sei registrato e hai effettuato l’accesso. Ci serve per darti un account e proteggerlo.",
    },
    { type: "heading", level: 3, text: "Accesso con Google" },
    {
      type: "paragraph",
      text: "Se lo scegli, Google ci invia il numero del tuo account Google, il tuo indirizzo e-mail e il tuo nome. Non riceviamo la tua password di Google né l’accesso ai tuoi dati di Google. Google viene a sapere che accedi a fbx.",
    },
    { type: "heading", level: 3, text: "Mappa e posizione" },
    {
      type: "list",
      items: [
        "Posizione esatta: il tuo browser ti chiede prima il permesso. Se accetti, la posizione va al nostro server per trovare gli eventi vicini e a OpenStreetMap per ottenere il nome del luogo. Non la salviamo nel tuo account. Puoi revocare il permesso nel browser.",
        "Immagini della mappa e ricerca di luoghi: il tuo browser carica la mappa da OpenStreetMap, che riceve il tuo indirizzo IP, la parte di mappa che vedi e i luoghi che cerchi.",
      ],
    },
    { type: "heading", level: 3, text: "I tuoi interessi e il tuo indirizzo" },
    {
      type: "paragraph",
      text: "Se scegli degli interessi o salvi un indirizzo, li conserviamo nel tuo profilo, l’indirizzo con le sue coordinate. Li usiamo per la mappa e, con fbx Plus, per le e-mail sugli eventi vicini. Per trovare le coordinate, il nostro server invia l’indirizzo a OpenStreetMap, senza il tuo nome né il tuo indirizzo e-mail. Puoi cambiare o togliere entrambi in qualsiasi momento.",
    },
    { type: "heading", level: 3, text: "Eventi" },
    {
      type: "paragraph",
      text: "Salviamo gli eventi che crei o importi. Gli eventi pubblici sono visibili a tutti, con tutto quello che vi scrivi, anche un indirizzo e-mail di contatto. Riprendiamo anche eventi da fonti pubbliche, per esempio dai siti degli organizzatori. Possono contenere il nome e i contatti di un organizzatore. Se riguardano te, puoi chiederci di correggerli o toglierli.",
    },
    { type: "heading", level: 3, text: "Foto sulla pagina di un evento" },
    {
      type: "paragraph",
      text: "Gli organizzatori possono inserire link a post pubblici su Instagram, Facebook o YouTube. Salviamo il link, non la foto. Da lì non viene caricato nulla finché non premi il pulsante che mostra le foto. Il tuo browser si collega allora direttamente a Instagram o Facebook (Meta) o a YouTube (Google). Questi ricevono il tuo indirizzo IP, informazioni sul tuo browser e il fatto che arrivi da fbx, possono impostare cookie e collegare tutto questo al tuo account presso di loro. I tuoi dati possono arrivare negli Stati Uniti e in altri paesi la cui protezione dei dati potrebbe non essere riconosciuta come adeguata dalla Svizzera o dall’UE.",
    },
    {
      type: "paragraph",
      text: "Se segnali la pagina di un evento, salviamo il motivo e il tuo testo, ma non chi sei. Cancelliamo la segnalazione quando è risolta.",
    },
    { type: "heading", level: 3, text: "fbx Plus" },
    {
      type: "paragraph",
      text: "Stripe riscuote il tuo pagamento e riceve i dati della tua carta, il tuo indirizzo IP e informazioni sul tuo dispositivo, anche per impedire le frodi. Diamo a Stripe un numero di account interno, ma non il tuo nome né il tuo indirizzo e-mail. Salviamo il tuo abbonamento, il suo stato, la data di rinnovo e i numeri di riferimento di Stripe. Possiamo vedere il circuito, le ultime quattro cifre e la scadenza della tua carta.",
    },
    { type: "heading", level: 3, text: "Vendere su fbx" },
    {
      type: "paragraph",
      text: "Se ti iscrivi come venditore, salviamo il nome della tua attività, la sua forma giuridica, il tuo indirizzo e-mail, il numero dell’account Stripe e lo stato di questo account. Trasmettiamo a Stripe il nome, la forma giuridica e l’indirizzo e-mail. È Stripe a chiedere i dati di identità e bancari richiesti dalla legge. Per proteggere l’area venditori, salviamo in forma cifrata la chiave della tua app di autenticazione.",
    },
    { type: "heading", level: 3, text: "E-mail e messaggi" },
    {
      type: "paragraph",
      text: "Inviamo e-mail che riguardano il tuo account o fbx Plus, per esempio conferme, link per la password, pagamenti e nuovi eventi vicino a te. Per non ricevere più le e-mail sugli eventi, togli il tuo indirizzo. Non inviamo pubblicità. Se ci scrivi, usiamo il tuo messaggio per risponderti.",
    },
    { type: "heading", level: 3, text: "Protezione dai bot" },
    {
      type: "paragraph",
      text: "I moduli per l’accesso, la registrazione e la nuova password usano Cloudflare Turnstile. Il servizio controlla il tuo indirizzo IP e informazioni tecniche del tuo browser per distinguere le persone dai bot.",
    },
    { type: "heading", level: 2, text: "3. Devi darci i tuoi dati?" },
    {
      type: "paragraph",
      text: "No. Senza un indirizzo e-mail, però, non possiamo darti un account, e senza dati di pagamento non puoi acquistare fbx Plus. Tutto il resto è facoltativo.",
    },
    {
      type: "paragraph",
      text: "Non prendiamo decisioni automatizzate che abbiano per te effetti giuridici o di gravità simile. Stripe controlla automaticamente i pagamenti contro le frodi e può rifiutarne uno. Scrivici se ti succede.",
    },
    { type: "heading", level: 2, text: "4. Basi giuridiche secondo il GDPR" },
    {
      type: "paragraph",
      text: "Quando si applica il GDPR, ci basiamo su:",
    },
    {
      type: "list",
      items: [
        "il contratto con te, per l’account, fbx Plus e la vendita (art. 6, par. 1, lett. b);",
        "il nostro interesse legittimo ad avere un sito sicuro e funzionante e a mostrare eventi pubblici (art. 6, par. 1, lett. f);",
        "il tuo consenso, per la tua posizione esatta e per caricare foto da Instagram, Facebook o YouTube (art. 6, par. 1, lett. a). Puoi revocarlo in qualsiasi momento;",
        "obblighi di legge, per esempio tenere la contabilità (art. 6, par. 1, lett. c).",
      ],
    },
    { type: "heading", level: 2, text: "5. Chi riceve i dati" },
    {
      type: "paragraph",
      text: "Diamo i dati solo ai servizi di cui fbx ha bisogno, e alle autorità se la legge ci obbliga:",
    },
    {
      type: "list",
      items: [
        "Contabo, Germania: hosting del sito e della banca dati.",
        "Backblaze, Stati Uniti: copie di sicurezza cifrate della banca dati, conservate nei Paesi Bassi. Backblaze non ha la chiave per leggerle.",
        "Resend, Stati Uniti: invio delle nostre e-mail. Riceve il tuo indirizzo e-mail e il contenuto dell’e-mail.",
        "Stripe, Irlanda e Stati Uniti: pagamenti e account dei venditori.",
        "Google, Irlanda e Stati Uniti: solo se accedi con Google o apri un video di YouTube sulla pagina di un evento.",
        "Meta (Instagram e Facebook), Irlanda e Stati Uniti: solo se apri le foto sulla pagina di un evento.",
        "Cloudflare, Stati Uniti: protezione dei moduli dai bot.",
        "OpenStreetMap Foundation, Regno Unito e Paesi Bassi: immagini della mappa e ricerca di luoghi. Le immagini della mappa arrivano da server in tutto il mondo.",
      ],
    },
    {
      type: "paragraph",
      text: "Alcuni di questi servizi usano i dati anche per scopi propri, per esempio per impedire le frodi. In quel caso valgono le loro informative:",
    },
    { type: "externalLinks", items: PROVIDER_PRIVACY_LINKS },
    { type: "heading", level: 2, text: "6. Dati all’estero" },
    {
      type: "paragraph",
      text: "La Svizzera riconosce come adeguata la protezione dei dati dei paesi dell’UE e del Regno Unito. Per gli Stati Uniti questo vale solo per le aziende certificate secondo lo Swiss-U.S. Data Privacy Framework. Stripe, Google, Cloudflare e Backblaze sono certificate. Con Resend valgono le clausole contrattuali tipo dell’UE, adattate al diritto svizzero. Puoi chiedercene una copia.",
    },
    {
      type: "paragraph",
      text: "Il tuo browser carica le immagini della mappa direttamente dalla OpenStreetMap Foundation. Il server che risponde dipende da dove ti trovi e può essere in un paese la cui protezione dei dati non è riconosciuta come adeguata dalla Svizzera. Riceve il tuo indirizzo IP, le solite informazioni sul tuo browser e la parte di mappa che vedi, ma nulla del tuo account.",
    },
    { type: "heading", level: 2, text: "7. Per quanto tempo conserviamo i dati" },
    {
      type: "list",
      items: [
        "Account, profilo ed eventi: finché non li elimini. Puoi eliminare l’account da solo in qualsiasi momento su functionalbox.com/account. Il tuo profilo, i dati di accesso e i tuoi eventi vengono allora cancellati subito.",
        "Se dal tuo account dipendono clienti o vendite, per esempio perché vendi su fbx, scrivici. Ce ne occupiamo a mano e cancelliamo entro 30 giorni ciò che possiamo cancellare.",
        "Pagamenti: 10 anni, perché lo richiede il diritto svizzero. Se hai eliminato l’account, questi dati contengono solo un numero di account interno e i numeri di riferimento di Stripe, non il tuo nome né il tuo indirizzo e-mail. Stripe conserva le fatture e cancella la carta salvata.",
        "Copie di sicurezza: ogni notte facciamo una copia cifrata della banca dati e la cancelliamo dopo circa 30 giorni. Fino ad allora, i dati che hai eliminato restano in queste copie. Perché una copia ripristinata non riporti un account eliminato, conserviamo il suo numero interno per circa 90 giorni, senza il tuo nome né il tuo indirizzo e-mail.",
        "Log del server: solo finché ci servono per il funzionamento e la sicurezza.",
        "Una registrazione con Google che non completi: il tuo indirizzo e-mail e il tuo nome possono restare salvati finché non ripuliamo questi dati. Se lo chiedi, li cancelliamo prima.",
        "E-mail che abbiamo inviato: una copia può restare per un certo tempo nel log di Resend.",
        "Messaggi che ci invii: finché servono per la tua richiesta.",
      ],
    },
    {
      type: "paragraph",
      text: "I dati possono restare più a lungo se una legge lo richiede o se ci servono per una controversia legale.",
    },
    { type: "heading", level: 2, text: "8. I tuoi diritti" },
    {
      type: "paragraph",
      text: "Puoi chiederci di:",
    },
    {
      type: "list",
      items: [
        "dirti quali dati abbiamo su di te e dartene una copia;",
        "correggere dati sbagliati;",
        "cancellare i tuoi dati;",
        "limitare l’uso dei tuoi dati o interrompere un uso a cui ti opponi;",
        "consegnarti i tuoi dati in un formato elettronico comune.",
      ],
    },
    {
      type: "paragraph",
      text: `Scrivi a ${COMPANY.email}. Di regola è gratuito, e rispondiamo entro 30 giorni. Possiamo chiederti di dimostrare che sei la persona interessata.`,
    },
    {
      type: "paragraph",
      text: "Puoi rivolgerti anche all’autorità: in Svizzera all’Incaricato federale della protezione dei dati e della trasparenza (IFPDT, edoeb.admin.ch), nell’UE all’autorità per la protezione dei dati del luogo in cui abiti.",
    },
    { type: "heading", level: 2, text: "9. Bambini" },
    {
      type: "paragraph",
      text: "fbx non si rivolge ai bambini sotto i 13 anni. Se un bambino ci ha dato dei dati, scrivici e li cancelliamo.",
    },
    { type: "heading", level: 2, text: "10. Cookie" },
    {
      type: "paragraph",
      text: "La nostra Policy cookie elenca ciò che fbx salva nel tuo browser.",
    },
    { type: "heading", level: 2, text: "11. Modifiche" },
    {
      type: "paragraph",
      text: "Se cambiamo il modo in cui usiamo i dati, aggiorniamo questa pagina. Se hai un account, ti informiamo per e-mail delle modifiche importanti.",
    },
    {
      type: "paragraph",
      text: "Questa informativa esiste in italiano, tedesco, francese, inglese e spagnolo.",
    },
  ],
};
