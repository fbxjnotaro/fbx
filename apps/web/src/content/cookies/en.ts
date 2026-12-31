import { COMPANY } from "../company";
import { BROWSER_COOKIE_LINKS } from "../legal-links";
import type { LegalDocumentContent } from "../legal-types";

export const cookiesEn: LegalDocumentContent = {
  title: "Cookie Policy",
  blocks: [
    {
      type: "paragraph",
      text: "Last updated: 30 December 2026",
    },
    { type: "heading", level: 2, text: "What fbx stores in your browser" },
    {
      type: "paragraph",
      text: "fbx stores a few details in cookies and in the browser's local storage. What is necessary stays on, because the site does not work without it. Preferences are optional. You can accept, reject or adjust them, and change your choice at any time on this page.",
    },
    {
      type: "paragraph",
      text: "There are no advertising or analytics cookies on fbx.",
    },
    { type: "heading", level: 2, text: "Necessary" },
    {
      type: "paragraph",
      text: "These entries are needed for signing in, for the language, for payment and to remember your choice:",
    },
    {
      type: "list",
      items: [
        "fbx_session: cookie that keeps you signed in. It lasts at most 12 hours.",
        "fbx_google: cookie used while you sign in with Google. It lasts 10 minutes.",
        "NEXT_LOCALE: cookie with your language. It lasts 1 year.",
        "fbx.cookieConsent.v1: entry in local storage with your cookie choice. It stays until you delete it.",
        "fbx.returnTo.v1: entry in local storage with the fbx Plus, ticket or order page you wanted to open before signing in, so that you return to it. It can contain the position on the map. It is ignored after 1 hour.",
        "__stripe_mid and __stripe_sid: cookies that Stripe sets to prevent card fraud, only after you open the fbx Plus or ticket card form or the seller area. They last 1 year and 30 minutes.",
      ],
    },
    { type: "heading", level: 2, text: "Preferences" },
    {
      type: "paragraph",
      text: "fbx stores nothing here at present. Your interests and your address are in your fbx profile, not in the browser. Earlier versions kept interests under fbx.mapHome.preferences.v1; the map deletes that entry when it opens.",
    },
    { type: "heading", level: 2, text: "Connections to other services" },
    {
      type: "paragraph",
      text: "Some pages load content directly from other services. Those services then receive your IP address and details of your browser. The switches on this page do not control these connections:",
    },
    {
      type: "list",
      items: [
        "Cloudflare Turnstile: protects the forms for signing in, signing up and resetting a password against bots.",
        "OpenStreetMap: delivers the map images and finds places.",
        "Stripe: provides the card form of fbx Plus and tickets and the seller area. Card details go straight to Stripe and never reach fbx.",
        "Google: only if you choose to sign in with Google or open a YouTube video on an event page.",
        "Meta (Instagram and Facebook): only if you open photos on an event page. Meta and YouTube can then set their own cookies.",
      ],
    },
    { type: "heading", level: 2, text: "Changing or deleting" },
    {
      type: "paragraph",
      text: "Change your choice with the controls on this page. You can also block or delete cookies and site data in your browser. You may then have to sign in and choose your language again. Instructions:",
    },
    { type: "externalLinks", items: BROWSER_COOKIE_LINKS },
    { type: "heading", level: 2, text: "More information" },
    {
      type: "paragraph",
      text: `Our Privacy Policy explains how we use personal data. Questions? Write to ${COMPANY.email}.`,
    },
  ],
};
