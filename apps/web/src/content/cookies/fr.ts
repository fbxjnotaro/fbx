import { COMPANY } from "../company";
import { BROWSER_COOKIE_LINKS } from "../legal-links";
import type { LegalDocumentContent } from "../legal-types";

export const cookiesFr: LegalDocumentContent = {
  title: "Politique des cookies",
  blocks: [
    {
      type: "paragraph",
      text: "Dernière mise à jour : 30 décembre 2026",
    },
    { type: "heading", level: 2, text: "Ce que fbx enregistre dans votre navigateur" },
    {
      type: "paragraph",
      text: "fbx enregistre quelques informations dans des cookies et dans le stockage local du navigateur. Ce qui est nécessaire reste actif, car le site ne fonctionne pas sans cela. Les préférences sont facultatives. Vous pouvez les accepter, les refuser ou les adapter, et changer votre choix à tout moment sur cette page.",
    },
    {
      type: "paragraph",
      text: "Il n’y a sur fbx ni cookies publicitaires, ni cookies d’analyse.",
    },
    { type: "heading", level: 2, text: "Nécessaires" },
    {
      type: "paragraph",
      text: "Ces éléments servent à la connexion, à la langue, au paiement et à mémoriser votre choix :",
    },
    {
      type: "list",
      items: [
        "fbx_session : cookie qui vous garde connecté. Il dure 12 heures au maximum.",
        "fbx_google : cookie utilisé pendant la connexion avec Google. Il dure 10 minutes.",
        "NEXT_LOCALE : cookie contenant votre langue. Il dure 1 an.",
        "fbx.cookieConsent.v1 : élément du stockage local contenant votre choix de cookies. Il reste jusqu’à ce que vous l’effaciez.",
        "fbx.returnTo.v1 : élément du stockage local contenant la page de fbx Plus, d’un billet ou d’une commande que vous vouliez ouvrir avant de vous connecter, pour vous y ramener. Il peut contenir la position sur la carte. Il est ignoré après 1 heure.",
        "__stripe_mid et __stripe_sid : cookies que Stripe place contre la fraude à la carte, seulement après l’ouverture du formulaire de carte de fbx Plus ou d’un billet, ou de l’espace vendeur. Ils durent 1 an et 30 minutes.",
      ],
    },
    { type: "heading", level: 2, text: "Préférences" },
    {
      type: "paragraph",
      text: "fbx n’enregistre rien ici pour le moment. Vos centres d’intérêt et votre adresse sont dans votre profil fbx, pas dans le navigateur. D’anciennes versions gardaient les centres d’intérêt sous fbx.mapHome.preferences.v1 ; la carte efface cet élément à l’ouverture.",
    },
    { type: "heading", level: 2, text: "Connexions à d’autres services" },
    {
      type: "paragraph",
      text: "Certaines pages chargent des contenus directement depuis d’autres services. Ceux-ci reçoivent alors votre adresse IP et des informations sur votre navigateur. Les réglages de cette page ne contrôlent pas ces connexions :",
    },
    {
      type: "list",
      items: [
        "Cloudflare Turnstile : protège les formulaires de connexion, d’inscription et de nouveau mot de passe contre les robots.",
        "OpenStreetMap : fournit les images de la carte et trouve les lieux.",
        "Stripe : fournit le formulaire de carte de fbx Plus et des billets, et l’espace vendeur. Les données de carte vont directement à Stripe et n’arrivent jamais chez fbx.",
        "Google : seulement si vous choisissez de vous connecter avec Google ou ouvrez une vidéo YouTube sur la page d’un événement.",
        "Meta (Instagram et Facebook) : seulement si vous ouvrez des photos sur la page d’un événement. Meta et YouTube peuvent alors déposer leurs propres cookies.",
      ],
    },
    { type: "heading", level: 2, text: "Modifier ou effacer" },
    {
      type: "paragraph",
      text: "Changez votre choix avec les réglages de cette page. Vous pouvez aussi bloquer ou effacer les cookies et les données de site dans votre navigateur. Il faudra peut-être ensuite vous reconnecter et choisir à nouveau la langue. Instructions :",
    },
    { type: "externalLinks", items: BROWSER_COOKIE_LINKS },
    { type: "heading", level: 2, text: "Plus d’informations" },
    {
      type: "paragraph",
      text: `Notre Politique de confidentialité explique comment nous utilisons les données personnelles. Des questions ? Écrivez à ${COMPANY.email}.`,
    },
  ],
};
