import type { LegalDocumentContent } from "./legal-types";

/** Matches production / Flutter `cookies_policy_screen.dart` */
export const cookiesDocument: LegalDocumentContent = {
  title: "Cookie Policy",
  blocks: [
    {
      type: "heading",
      level: 2,
      text: "Definition and uses of cookies in this site",
    },
    {
      type: "paragraph",
      text: "A cookie is a small text file that's stored on your computer or mobile device when you visit a website. We use them to:",
    },
    {
      type: "list",
      items: [
        "Remember your preferences.",
        "Tailor our sites to your interests.",
      ],
    },
    {
      type: "heading",
      level: 2,
      text: "What kind of cookies does this website use?",
    },
    {
      type: "paragraph",
      text: "First party cookies: These are set by the website when you login. Only that website can read them.",
    },
    {
      type: "paragraph",
      text: "Session cookies: These are stored while you're browsing. They get deleted from your device when you close your browser e.g. Internet Explorer or Safari.",
    },
    {
      type: "paragraph",
      text: "Third party cookies (Google Analytics): These are set by someone other than the owner of the website you're visiting. Google Analytics is the tool which helps website and the owners of applications to understand the way in which their visitors interact with them. GA can use some cookies to collect statistical information regarding the user behaviour without personally identifying the users.",
    },
    {
      type: "heading",
      level: 2,
      text: "Rejection or elimination of cookies",
    },
    {
      type: "paragraph",
      text: "You can allow, block or delete the cookies installed on your computer through your browser's settings options, in which case you may not be able to access certain areas of the website. If you wish to know how to manage your browser's cookies, please access the following links:",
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
