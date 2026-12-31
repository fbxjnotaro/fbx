import { COMPANY } from "../company";
import { PROVIDER_PRIVACY_LINKS } from "../legal-links";
import type { LegalDocumentContent } from "../legal-types";

export const privacyEn: LegalDocumentContent = {
  title: "Privacy Policy",
  blocks: [
    {
      type: "paragraph",
      text: "Last updated: 30 December 2026",
    },
    { type: "heading", level: 2, text: "In short" },
    {
      type: "list",
      items: [
        "We use your data to run fbx: your account, the map, the events and fbx Plus.",
        "There is no advertising and no analytics or tracking service on fbx. We do not sell your data.",
        "Stripe processes card payments. Your card details never reach fbx.",
        `You can ask us at any time what we have about you, and have it corrected or deleted: ${COMPANY.email}.`,
      ],
    },
    { type: "heading", level: 2, text: "1. Who is responsible" },
    {
      type: "paragraph",
      text: `${COMPANY.name} is responsible for the data processing on functionalbox.com. For anything about your data, write to ${COMPANY.email}. The postal address is in section 1 of our Terms and Conditions.`,
    },
    {
      type: "paragraph",
      text: "The Swiss Federal Act on Data Protection (FADP) applies. Where the EU General Data Protection Regulation (GDPR) applies to you, we follow it too.",
    },
    { type: "heading", level: 2, text: "2. Which data we use, and what for" },
    { type: "heading", level: 3, text: "When you open fbx" },
    {
      type: "paragraph",
      text: "Our server receives your IP address, the date and time, the page or address requested and details of your browser. On the map, the requested address can contain the position you are looking at. We need this to deliver the site, find faults and stop abuse.",
    },
    { type: "heading", level: 3, text: "Your account" },
    {
      type: "paragraph",
      text: "We store your e-mail address, your password in a form that cannot be read back (a hash), your name if you give it, your language and when you signed up and signed in. We need this to give you an account and keep it secure.",
    },
    { type: "heading", level: 3, text: "Sign in with Google" },
    {
      type: "paragraph",
      text: "If you choose this, Google sends us your Google account number, your e-mail address and your name. We do not get your Google password or access to your Google data. Google learns that you sign in to fbx.",
    },
    { type: "heading", level: 3, text: "Map and location" },
    {
      type: "list",
      items: [
        "Exact location: your browser asks you first. If you agree, the position goes to our server to find events nearby, and to OpenStreetMap to get the name of the place. We do not save it in your account. You can withdraw the permission in your browser.",
        "Map images and place search: your browser loads the map from OpenStreetMap. It receives your IP address, the part of the map you see and the places you search for.",
      ],
    },
    { type: "heading", level: 3, text: "Your interests and your address" },
    {
      type: "paragraph",
      text: "If you choose interests or save an address, we store them in your profile, the address with its coordinates. We use them for the map and, with fbx Plus, for e-mails about events nearby. To find the coordinates, our server sends the address to OpenStreetMap, without your name or e-mail address. You can change or remove both at any time.",
    },
    { type: "heading", level: 3, text: "Events" },
    {
      type: "paragraph",
      text: "We store the events you create or import. Public events can be seen by everyone, with everything you enter in them, including a contact e-mail address. We also take events from public sources, such as organizers' websites. They can contain the name and contact details of an organizer. If this is about you, you can ask us to correct or remove it.",
    },
    { type: "heading", level: 3, text: "Photos on the event page" },
    {
      type: "paragraph",
      text: "Organizers can link to public posts on Instagram, Facebook or YouTube. We store the link, not the photo. Nothing is loaded from there until you press the button to show the photos. Your browser then connects directly to Instagram or Facebook (Meta) or to YouTube (Google). They receive your IP address, details of your browser and the fact that you come from fbx, can set cookies and may link this to your account with them. Your data can go to the USA and other countries whose data protection Switzerland or the EU may not recognize as adequate.",
    },
    {
      type: "paragraph",
      text: "If you report an event page, we store the reason and your text, but not who you are. We delete the report once it is settled.",
    },
    { type: "heading", level: 3, text: "fbx Plus" },
    {
      type: "paragraph",
      text: "Stripe takes your payment and receives your card details, your IP address and details of your device, also to prevent fraud. We give Stripe an internal account number, but not your name or e-mail address. We store your plan, its status, the renewal date and Stripe's reference numbers. We can see the brand, the last four digits and the expiry date of your card.",
    },
    { type: "heading", level: 3, text: "Selling on fbx" },
    {
      type: "paragraph",
      text: "If you apply as a seller, we store the name of your business, its legal form, your e-mail address, Stripe's account number and the status of the account. We pass the name, legal form and e-mail address to Stripe. Stripe itself asks for the identity and bank details that the law requires. To protect the seller area, we store the encrypted key of your authenticator app.",
    },
    { type: "heading", level: 3, text: "E-mails and messages" },
    {
      type: "paragraph",
      text: "We send e-mails that belong to your account or to fbx Plus, such as confirmations, password links, payments and new events near you. You stop the event e-mails by removing your address. We do not send advertising. If you write to us, we use your message to answer it.",
    },
    { type: "heading", level: 3, text: "Protection against bots" },
    {
      type: "paragraph",
      text: "The forms for signing in, signing up and resetting a password use Cloudflare Turnstile. It checks your IP address and technical details of your browser to tell people from bots.",
    },
    { type: "heading", level: 2, text: "3. Do you have to give us your data?" },
    {
      type: "paragraph",
      text: "No. Without an e-mail address, however, we cannot give you an account, and without payment details you cannot buy fbx Plus. Everything else is optional.",
    },
    {
      type: "paragraph",
      text: "We do not take automated decisions with legal or similarly serious effects for you. Stripe checks payments for fraud automatically and can refuse one. Write to us if that happens to you.",
    },
    { type: "heading", level: 2, text: "4. Legal grounds under the GDPR" },
    {
      type: "paragraph",
      text: "Where the GDPR applies, we rely on:",
    },
    {
      type: "list",
      items: [
        "the contract with you, for the account, fbx Plus and selling (Art. 6(1)(b));",
        "our legitimate interest in a secure site that works and in showing public events (Art. 6(1)(f));",
        "your consent, for your exact location and for loading photos from Instagram, Facebook or YouTube (Art. 6(1)(a)). You can withdraw it at any time;",
        "legal duties, for example to keep accounts (Art. 6(1)(c)).",
      ],
    },
    { type: "heading", level: 2, text: "5. Who receives data" },
    {
      type: "paragraph",
      text: "We give data only to the services that fbx needs, and to authorities if the law obliges us to:",
    },
    {
      type: "list",
      items: [
        "Contabo, Germany: hosting of the site and the database.",
        "Backblaze, USA: encrypted backups of the database, stored in the Netherlands. Backblaze does not have the key to read them.",
        "Resend, USA: sending our e-mails. Receives your e-mail address and the content of the e-mail.",
        "Stripe, Ireland and USA: payments and seller accounts.",
        "Google, Ireland and USA: only if you sign in with Google or open a YouTube video on an event page.",
        "Meta (Instagram and Facebook), Ireland and USA: only if you open photos on an event page.",
        "Cloudflare, USA: protection of the forms against bots.",
        "OpenStreetMap Foundation, United Kingdom and Netherlands: map images and place search. The map images come from servers around the world.",
      ],
    },
    {
      type: "paragraph",
      text: "Some of these services also use data for their own purposes, for example to prevent fraud. Their own privacy policies apply to that:",
    },
    { type: "externalLinks", items: PROVIDER_PRIVACY_LINKS },
    { type: "heading", level: 2, text: "6. Data abroad" },
    {
      type: "paragraph",
      text: "Switzerland recognizes the data protection of the EU countries and the United Kingdom as adequate. For the USA this is true only of companies certified under the Swiss-U.S. Data Privacy Framework. Stripe, Google, Cloudflare and Backblaze are certified. With Resend, the standard contractual clauses of the EU apply, adapted to Swiss law. You can ask us for a copy.",
    },
    {
      type: "paragraph",
      text: "Your browser loads the map images directly from the OpenStreetMap Foundation. Which server answers depends on where you are, and it can be in a country whose data protection Switzerland does not recognize as adequate. It receives your IP address, the usual details of your browser and the part of the map you see, but nothing from your account.",
    },
    { type: "heading", level: 2, text: "7. How long we keep data" },
    {
      type: "list",
      items: [
        "Account, profile and events: until you delete them. You can delete your account yourself at any time at functionalbox.com/account. Your profile, your sign-in data and your events are then deleted at once.",
        "If customers or sales depend on your account, for example because you sell on fbx, write to us. We settle that by hand and delete what we may delete within 30 days.",
        "Payments: 10 years, because Swiss law requires it. If you have deleted your account, these records contain only an internal account number and Stripe's reference numbers, not your name or e-mail address. Stripe keeps the invoices and deletes your saved card.",
        "Backups: we make an encrypted copy of the database every night and delete it after about 30 days. Data you have deleted stays in these copies until then. So that a restored copy does not bring back a deleted account, we keep its internal number for about 90 days, without your name or e-mail address.",
        "Server logs: only as long as we need them for operation and security.",
        "A sign-up with Google that you do not finish: your e-mail address and name can stay stored until we clean up these records. We delete them earlier if you ask.",
        "E-mails we have sent: a copy can stay in Resend's log for some time.",
        "Messages to us: as long as we need them for the matter.",
      ],
    },
    {
      type: "paragraph",
      text: "Data can stay longer if a law requires it or if we need it for a legal dispute.",
    },
    { type: "heading", level: 2, text: "8. Your rights" },
    {
      type: "paragraph",
      text: "You can ask us to:",
    },
    {
      type: "list",
      items: [
        "tell you which data we have about you and give you a copy;",
        "correct wrong data;",
        "delete your data;",
        "limit how we use your data, or stop a use you object to;",
        "hand over your data in a common electronic format.",
      ],
    },
    {
      type: "paragraph",
      text: `Write to ${COMPANY.email}. This is free of charge as a rule, and we answer within 30 days. We may ask you to show that you are the person concerned.`,
    },
    {
      type: "paragraph",
      text: "You can also complain to the authority: in Switzerland the Federal Data Protection and Information Commissioner (FDPIC, edoeb.admin.ch), in the EU the data protection authority where you live.",
    },
    { type: "heading", level: 2, text: "9. Children" },
    {
      type: "paragraph",
      text: "fbx is not meant for children under 13. If a child has given us data, write to us and we delete it.",
    },
    { type: "heading", level: 2, text: "10. Cookies" },
    {
      type: "paragraph",
      text: "Our Cookie Policy lists what fbx stores in your browser.",
    },
    { type: "heading", level: 2, text: "11. Changes" },
    {
      type: "paragraph",
      text: "If we change how we use data, we update this page. We tell you about important changes by e-mail if you have an account.",
    },
    {
      type: "paragraph",
      text: "This policy exists in English, German, French, Italian and Spanish.",
    },
  ],
};
