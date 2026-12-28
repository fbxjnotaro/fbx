import type { LegalDocumentContent } from "./legal-types";

export const cookiesDocument: LegalDocumentContent = {
  title: "Cookie Policy",
  blocks: [
    {
      type: "heading",
      level: 2,
      text: "Storage this site uses",
    },
    {
      type: "paragraph",
      text: "fbx stores a small amount of information in cookies and in the browser. Necessary storage stays on so the service you ask for can run. Preference storage is optional. You can accept, reject non-essential storage, or customize the choice, and you can change it later on this page or from the cookies control.",
    },
    {
      type: "heading",
      level: 2,
      text: "Necessary cookies and storage",
    },
    {
      type: "paragraph",
      text: "These items are required for sign-in, language, and remembering the consent choice. They stay on.",
    },
    {
      type: "list",
      items: [
        "fbx_session: HttpOnly session cookie set after sign-in. It lasts 12 hours.",
        "fbx_google: HttpOnly cookie used during Google sign-in on /v1/auth/google. It lasts 10 minutes.",
        "NEXT_LOCALE: language cookie written by the site and the language switcher. It lasts 1 year.",
        "fbx.cookieConsent.v1: localStorage record of your consent choice, including whether Preferences are allowed.",
        "fbx.returnTo.v1: localStorage record of the fbx Plus plan or ticket page you chose before signing in, so you return to it. It is ignored after 1 hour and removed when you open that page.",
        "__stripe_mid and __stripe_sid: cookies that Stripe sets on this site to prevent card fraud, only after you open the fbx Plus or ticket card form. They last 1 year and 30 minutes.",
      ],
    },
    {
      type: "heading",
      level: 2,
      text: "Preferences",
    },
    {
      type: "paragraph",
      text: "Preferences are optional, and fbx stores nothing under them right now. Map Home interests and the address you add are saved to your fbx profile, not in the browser. Earlier versions kept interests in the localStorage key fbx.mapHome.preferences.v1; Map Home deletes that key when it opens.",
    },
    {
      type: "heading",
      level: 2,
      text: "Third-party requests",
    },
    {
      type: "paragraph",
      text: "These are network requests to other services. They are not cookie categories on this site, and this policy does not treat them as optional cookie switches.",
    },
    {
      type: "list",
      items: [
        "Cloudflare Turnstile: the sign-in, sign-up, password recovery, and password reset forms load the Turnstile script so the site can check the submission.",
        "OpenStreetMap tiles: the map loads tiles from tile.openstreetmap.org so the map can be drawn.",
        "Stripe: the fbx Plus and ticket card forms load their script and card fields from js.stripe.com. Card details go straight to Stripe and never reach fbx.",
      ],
    },
    {
      type: "heading",
      level: 2,
      text: "Changing or deleting storage",
    },
    {
      type: "paragraph",
      text: "Use the controls on this page to change Preferences. You can also block or delete cookies and site data in the browser. If you do that, you may need to sign in again or choose a language again. Browser cookie settings:",
    },
    {
      type: "externalLinks",
      items: [
        {
          label: "Google Chrome",
          href: "https://support.google.com/chrome/answer/95647",
        },
        {
          label: "Firefox",
          href: "https://support.mozilla.org/en-US/kb/clear-cookies-and-site-data-firefox",
        },
        {
          label: "Safari",
          href: "https://support.apple.com/guide/safari/manage-cookies-sfri11471",
        },
        {
          label: "Microsoft Edge",
          href: "https://support.microsoft.com/en-us/microsoft-edge/delete-cookies",
        },
        {
          label: "Opera",
          href: "https://help.opera.com/en/latest/web-preferences/#cookies",
        },
      ],
    },
    { type: "heading", level: 2, text: "More information" },
    {
      type: "paragraph",
      text: "If you wish to have more information regarding the use of cookies on this site, you can contact us. See also our Privacy Policy for how we handle personal data.",
    },
  ],
};
