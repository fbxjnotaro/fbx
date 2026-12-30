import { COMPANY } from "../company";
import { PROVIDER_PRIVACY_LINKS } from "../legal-links";
import type { LegalDocumentContent } from "../legal-types";

export const privacyFr: LegalDocumentContent = {
  title: "Politique de confidentialité",
  blocks: [
    {
      type: "paragraph",
      text: "Dernière mise à jour : 30 décembre 2026",
    },
    { type: "heading", level: 2, text: "En bref" },
    {
      type: "list",
      items: [
        "Nous utilisons vos données pour faire fonctionner fbx : votre compte, la carte, les événements et fbx Plus.",
        "Il n’y a sur fbx ni publicité, ni service d’analyse ou de suivi. Nous ne vendons pas vos données.",
        "Stripe traite les paiements par carte. fbx ne reçoit jamais les données de votre carte.",
        `Vous pouvez à tout moment nous demander ce que nous avons sur vous, et le faire corriger ou effacer : ${COMPANY.email}.`,
      ],
    },
    { type: "heading", level: 2, text: "1. Qui est responsable" },
    {
      type: "paragraph",
      text: `${COMPANY.name} est responsable du traitement des données sur functionalbox.com. Pour toute question sur vos données, écrivez à ${COMPANY.email}. L’adresse postale figure à la section 1 de nos Conditions générales.`,
    },
    {
      type: "paragraph",
      text: "La loi fédérale suisse sur la protection des données (LPD) s’applique. Lorsque le règlement général de l’UE sur la protection des données (RGPD) s’applique à vous, nous le respectons aussi.",
    },
    { type: "heading", level: 2, text: "2. Quelles données nous utilisons, et pourquoi" },
    { type: "heading", level: 3, text: "Quand vous ouvrez fbx" },
    {
      type: "paragraph",
      text: "Notre serveur reçoit votre adresse IP, la date et l’heure, la page ou l’adresse demandée et des informations sur votre navigateur. Pour la carte, l’adresse demandée peut contenir la position que vous regardez. Nous en avons besoin pour afficher le site, trouver les pannes et empêcher les abus.",
    },
    { type: "heading", level: 3, text: "Votre compte" },
    {
      type: "paragraph",
      text: "Nous enregistrons votre adresse e-mail, votre mot de passe sous une forme qui ne permet pas de le relire (un hachage), votre nom si vous le donnez, votre langue et les dates de votre inscription et de vos connexions. Nous en avons besoin pour vous fournir un compte et le protéger.",
    },
    { type: "heading", level: 3, text: "Connexion avec Google" },
    {
      type: "paragraph",
      text: "Si vous la choisissez, Google nous transmet votre numéro de compte Google, votre adresse e-mail et votre nom. Nous ne recevons ni votre mot de passe Google, ni l’accès à vos données Google. Google apprend que vous vous connectez à fbx.",
    },
    { type: "heading", level: 3, text: "Carte et position" },
    {
      type: "list",
      items: [
        "Position exacte : votre navigateur vous demande d’abord votre accord. Si vous acceptez, la position est envoyée à notre serveur pour trouver les événements proches, et à OpenStreetMap pour obtenir le nom du lieu. Nous ne l’enregistrons pas dans votre compte. Vous pouvez retirer l’autorisation dans votre navigateur.",
        "Images de la carte et recherche de lieux : votre navigateur charge la carte depuis OpenStreetMap, qui reçoit votre adresse IP, la partie de la carte affichée et les lieux que vous cherchez.",
      ],
    },
    { type: "heading", level: 3, text: "Vos centres d’intérêt et votre adresse" },
    {
      type: "paragraph",
      text: "Si vous choisissez des centres d’intérêt ou enregistrez une adresse, nous les gardons dans votre profil, l’adresse avec ses coordonnées géographiques. Nous les utilisons pour la carte et, avec fbx Plus, pour les e-mails sur les événements proches. Pour trouver les coordonnées, notre serveur envoie l’adresse à OpenStreetMap, sans votre nom ni votre adresse e-mail. Vous pouvez modifier ou supprimer les deux à tout moment.",
    },
    { type: "heading", level: 3, text: "Événements" },
    {
      type: "paragraph",
      text: "Nous enregistrons les événements que vous créez ou importez. Les événements publics sont visibles par tous, avec tout ce que vous y indiquez, y compris une adresse e-mail de contact. Nous reprenons aussi des événements de sources publiques, comme les sites des organisateurs. Ils peuvent contenir le nom et les coordonnées d’un organisateur. Si cela vous concerne, vous pouvez nous demander de les corriger ou de les retirer.",
    },
    { type: "heading", level: 3, text: "Photos sur la page d’un événement" },
    {
      type: "paragraph",
      text: "Les organisateurs peuvent mettre un lien vers des publications publiques sur Instagram, Facebook ou YouTube. Nous enregistrons le lien, pas la photo. Rien n’est chargé depuis ces services tant que vous n’appuyez pas sur le bouton qui montre les photos. Votre navigateur se connecte alors directement à Instagram ou Facebook (Meta) ou à YouTube (Google). Ils reçoivent votre adresse IP, des informations sur votre navigateur et le fait que vous venez de fbx, peuvent déposer des cookies et relier cela à votre compte chez eux. Vos données peuvent aller aux États-Unis et dans d’autres pays dont la Suisse ou l’UE ne reconnaissent peut-être pas la protection des données comme adéquate.",
    },
    {
      type: "paragraph",
      text: "Si vous signalez la page d’un événement, nous enregistrons le motif et votre texte, mais pas qui vous êtes. Nous supprimons le signalement une fois l’affaire réglée.",
    },
    { type: "heading", level: 3, text: "fbx Plus" },
    {
      type: "paragraph",
      text: "Stripe encaisse votre paiement et reçoit les données de votre carte, votre adresse IP et des informations sur votre appareil, aussi pour empêcher la fraude. Nous donnons à Stripe un numéro de compte interne, mais ni votre nom ni votre adresse e-mail. Nous enregistrons votre abonnement, son état, la date de renouvellement et les numéros de référence de Stripe. Nous pouvons voir la marque, les quatre derniers chiffres et la date d’expiration de votre carte.",
    },
    { type: "heading", level: 3, text: "Vendre sur fbx" },
    {
      type: "paragraph",
      text: "Si vous vous inscrivez comme vendeur, nous enregistrons le nom de votre entreprise, sa forme juridique, votre adresse e-mail, le numéro du compte Stripe et l’état de ce compte. Nous transmettons le nom, la forme juridique et l’adresse e-mail à Stripe. Stripe demande lui-même les informations d’identité et bancaires exigées par la loi. Pour protéger l’espace vendeur, nous enregistrons sous forme chiffrée la clé de votre application d’authentification.",
    },
    { type: "heading", level: 3, text: "E-mails et messages" },
    {
      type: "paragraph",
      text: "Nous envoyons des e-mails liés à votre compte ou à fbx Plus, par exemple des confirmations, des liens de mot de passe, des paiements et de nouveaux événements près de chez vous. Pour ne plus recevoir les e-mails sur les événements, supprimez votre adresse. Nous n’envoyons pas de publicité. Si vous nous écrivez, nous utilisons votre message pour y répondre.",
    },
    { type: "heading", level: 3, text: "Protection contre les robots" },
    {
      type: "paragraph",
      text: "Les formulaires de connexion, d’inscription et de nouveau mot de passe utilisent Cloudflare Turnstile. Ce service vérifie votre adresse IP et des informations techniques de votre navigateur pour distinguer les personnes des robots.",
    },
    { type: "heading", level: 2, text: "3. Devez-vous nous donner vos données ?" },
    {
      type: "paragraph",
      text: "Non. Sans adresse e-mail, nous ne pouvons toutefois pas vous fournir de compte, et sans données de paiement vous ne pouvez pas acheter fbx Plus. Tout le reste est facultatif.",
    },
    {
      type: "paragraph",
      text: "Nous ne prenons pas de décisions automatisées qui ont pour vous des effets juridiques ou d’une gravité comparable. Stripe contrôle automatiquement les paiements contre la fraude et peut en refuser un. Écrivez-nous si cela vous arrive.",
    },
    { type: "heading", level: 2, text: "4. Bases légales selon le RGPD" },
    {
      type: "paragraph",
      text: "Lorsque le RGPD s’applique, nous nous fondons sur :",
    },
    {
      type: "list",
      items: [
        "le contrat avec vous, pour le compte, fbx Plus et la vente (art. 6, par. 1, let. b) ;",
        "notre intérêt légitime à avoir un site sûr qui fonctionne et à montrer des événements publics (art. 6, par. 1, let. f) ;",
        "votre consentement, pour votre position exacte et pour le chargement de photos depuis Instagram, Facebook ou YouTube (art. 6, par. 1, let. a). Vous pouvez le retirer à tout moment ;",
        "des obligations légales, par exemple tenir une comptabilité (art. 6, par. 1, let. c).",
      ],
    },
    { type: "heading", level: 2, text: "5. Qui reçoit des données" },
    {
      type: "paragraph",
      text: "Nous ne transmettons des données qu’aux services dont fbx a besoin, et aux autorités si la loi nous y oblige :",
    },
    {
      type: "list",
      items: [
        "Contabo, Allemagne : hébergement du site et de la base de données.",
        "Backblaze, États-Unis : copies de sauvegarde chiffrées de la base de données, stockées aux Pays-Bas. Backblaze n’a pas la clé pour les lire.",
        "Resend, États-Unis : envoi de nos e-mails. Reçoit votre adresse e-mail et le contenu de l’e-mail.",
        "Stripe, Irlande et États-Unis : paiements et comptes de vendeur.",
        "Google, Irlande et États-Unis : seulement si vous vous connectez avec Google ou ouvrez une vidéo YouTube sur la page d’un événement.",
        "Meta (Instagram et Facebook), Irlande et États-Unis : seulement si vous ouvrez des photos sur la page d’un événement.",
        "Cloudflare, États-Unis : protection des formulaires contre les robots.",
        "OpenStreetMap Foundation, Royaume-Uni et Pays-Bas : images de la carte et recherche de lieux. Les images de la carte viennent de serveurs du monde entier.",
      ],
    },
    {
      type: "paragraph",
      text: "Certains de ces services utilisent aussi des données pour leurs propres besoins, par exemple pour empêcher la fraude. Leurs propres politiques de confidentialité s’appliquent alors :",
    },
    { type: "externalLinks", items: PROVIDER_PRIVACY_LINKS },
    { type: "heading", level: 2, text: "6. Données à l’étranger" },
    {
      type: "paragraph",
      text: "La Suisse reconnaît comme adéquate la protection des données des pays de l’UE et du Royaume-Uni. Pour les États-Unis, cela ne vaut que pour les entreprises certifiées selon le Swiss-U.S. Data Privacy Framework. Stripe, Google, Cloudflare et Backblaze sont certifiés. Avec Resend, les clauses contractuelles types de l’UE s’appliquent, adaptées au droit suisse. Vous pouvez nous en demander une copie.",
    },
    {
      type: "paragraph",
      text: "Votre navigateur charge les images de la carte directement auprès de l’OpenStreetMap Foundation. Le serveur qui répond dépend de l’endroit où vous êtes et peut se trouver dans un pays dont la Suisse ne reconnaît pas la protection des données comme adéquate. Il reçoit votre adresse IP, les informations habituelles sur votre navigateur et la partie de la carte affichée, mais rien de votre compte.",
    },
    { type: "heading", level: 2, text: "7. Combien de temps nous gardons les données" },
    {
      type: "list",
      items: [
        "Compte, profil et événements : jusqu’à ce que vous les supprimiez. Vous pouvez supprimer votre compte vous-même à tout moment sur functionalbox.com/account. Votre profil, vos données de connexion et vos événements sont alors effacés immédiatement.",
        "Si des clients ou des ventes dépendent de votre compte, par exemple parce que vous vendez sur fbx, écrivez-nous. Nous réglons cela à la main et effaçons dans les 30 jours ce que nous pouvons effacer.",
        "Paiements : 10 ans, car le droit suisse l’exige. Si vous avez supprimé votre compte, ces données ne contiennent qu’un numéro de compte interne et les numéros de référence de Stripe, ni votre nom ni votre adresse e-mail. Stripe garde les factures et efface votre carte enregistrée.",
        "Copies de sauvegarde : chaque nuit, nous faisons une copie chiffrée de la base de données et l’effaçons après environ 30 jours. Les données que vous avez supprimées restent dans ces copies jusque-là. Pour qu’une copie restaurée ne ramène pas un compte supprimé, nous gardons son numéro interne pendant environ 90 jours, sans votre nom ni votre adresse e-mail.",
        "Journaux du serveur : seulement tant que nous en avons besoin pour le fonctionnement et la sécurité.",
        "Une inscription avec Google que vous ne terminez pas : votre adresse e-mail et votre nom peuvent rester enregistrés jusqu’à ce que nous nettoyions ces données. Nous les effaçons plus tôt si vous le demandez.",
        "E-mails que nous avons envoyés : une copie peut rester un certain temps dans le journal de Resend.",
        "Messages que vous nous envoyez : aussi longtemps que votre demande l’exige.",
      ],
    },
    {
      type: "paragraph",
      text: "Des données peuvent être gardées plus longtemps si une loi l’exige ou si nous en avons besoin pour un litige.",
    },
    { type: "heading", level: 2, text: "8. Vos droits" },
    {
      type: "paragraph",
      text: "Vous pouvez nous demander :",
    },
    {
      type: "list",
      items: [
        "de vous dire quelles données nous avons sur vous et de vous en donner une copie ;",
        "de corriger des données fausses ;",
        "d’effacer vos données ;",
        "de limiter l’utilisation de vos données, ou de cesser une utilisation à laquelle vous vous opposez ;",
        "de vous remettre vos données dans un format électronique courant.",
      ],
    },
    {
      type: "paragraph",
      text: `Écrivez à ${COMPANY.email}. C’est en principe gratuit, et nous répondons dans les 30 jours. Nous pouvons vous demander de montrer que vous êtes bien la personne concernée.`,
    },
    {
      type: "paragraph",
      text: "Vous pouvez aussi vous adresser à l’autorité : en Suisse, le Préposé fédéral à la protection des données et à la transparence (PFPDT, edoeb.admin.ch) ; dans l’UE, l’autorité de protection des données de votre lieu de résidence.",
    },
    { type: "heading", level: 2, text: "9. Enfants" },
    {
      type: "paragraph",
      text: "fbx ne s’adresse pas aux enfants de moins de 13 ans. Si un enfant nous a donné des données, écrivez-nous et nous les effaçons.",
    },
    { type: "heading", level: 2, text: "10. Cookies" },
    {
      type: "paragraph",
      text: "Notre Politique des cookies indique ce que fbx enregistre dans votre navigateur.",
    },
    { type: "heading", level: 2, text: "11. Modifications" },
    {
      type: "paragraph",
      text: "Si nous changeons notre façon d’utiliser les données, nous mettons cette page à jour. Si vous avez un compte, nous vous informons des changements importants par e-mail.",
    },
    {
      type: "paragraph",
      text: "Cette politique existe en français, allemand, italien, anglais et espagnol.",
    },
  ],
};
