import { COMPANY } from "../company";
import type { LegalDocumentContent } from "../legal-types";

export const termsFr: LegalDocumentContent = {
  title: "Conditions générales",
  blocks: [
    {
      type: "paragraph",
      text: "Dernière mise à jour : 29 décembre 2026",
    },
    { type: "heading", level: 2, text: "1. Qui nous sommes" },
    {
      type: "paragraph",
      text: "fbx (Functional Box) est une carte d’événements de sport, de fitness, de bien-être et de vie locale, sur functionalbox.com. Elle est exploitée par :",
    },
    { type: "list", items: [COMPANY.name, COMPANY.address, COMPANY.uid, COMPANY.email] },
    {
      type: "paragraph",
      text: "Ces conditions s’appliquent lorsque vous utilisez fbx. La section 5 ne s’applique que si vous achetez fbx Plus.",
    },
    { type: "heading", level: 2, text: "2. Votre compte" },
    {
      type: "paragraph",
      text: "Vous pouvez consulter la carte sans payer. Certaines fonctions demandent un compte gratuit. Donnez des informations exactes, gardez votre mot de passe pour vous et prévenez-nous si quelqu’un d’autre utilise votre compte.",
    },
    {
      type: "paragraph",
      text: "Si vous avez moins de 18 ans, il vous faut l’accord d’un parent ou de votre représentant légal pour acheter fbx Plus.",
    },
    {
      type: "paragraph",
      text: "Vous pouvez supprimer votre compte vous-même à tout moment sur functionalbox.com/account. Vous confirmez avec un code reçu par e-mail, puis nous supprimons définitivement le compte et vos événements. Si vous avez fbx Plus, il s’arrête immédiatement et vous n’êtes plus débité. Nous ne remboursons pas la période restante, sauf si la section 5 vous donne droit à un remboursement. Si des clients ou des ventes dépendent de votre compte, écrivez-nous.",
    },
    { type: "heading", level: 2, text: "3. Événements" },
    {
      type: "paragraph",
      text: "Les événements viennent des organisateurs, des utilisateurs et de sources publiques. L’organisateur est responsable de l’événement, de son prix et de ce qui y est offert. Les informations peuvent changer ou être fausses : vérifiez auprès de l’organisateur avant de vous déplacer.",
    },
    { type: "heading", level: 2, text: "4. Ce que vous publiez" },
    {
      type: "paragraph",
      text: "Vous êtes responsable des événements et des autres contenus que vous publiez. Ne publiez que ce qui est vrai, licite et que vous avez le droit de publier. Vous gardez vos droits. Vous nous autorisez, gratuitement, à afficher, traduire et raccourcir ces contenus sur fbx tant qu’ils sont publiés.",
    },
    {
      type: "paragraph",
      text: "Nous pouvons retirer un contenu ou bloquer un compte qui enfreint la loi ou ces conditions.",
    },
    { type: "heading", level: 2, text: "5. fbx Plus" },
    { type: "heading", level: 3, text: "Ce que vous obtenez" },
    {
      type: "list",
      items: [
        "Vous voyez quels événements offrent à manger ou à boire, ce qui est offert et à quelles conditions.",
        "Vous pouvez filtrer la carte selon la nourriture offerte et les boissons offertes.",
        "Si vous enregistrez une adresse, nous vous écrivons par e-mail quand un nouvel événement avec à manger ou à boire offert apparaît à moins de 50 km.",
      ],
    },
    {
      type: "paragraph",
      text: "Les organisateurs décident de ce qu’ils offrent. Nous ne promettons pas un nombre d’événements près de chez vous, ni qu’une offre soit encore disponible à votre arrivée.",
    },
    { type: "heading", level: 3, text: "Qui peut l’acheter" },
    {
      type: "paragraph",
      text: "Pour le moment, nous vendons fbx Plus uniquement aux personnes qui habitent en Suisse. Il vous faut un compte fbx.",
    },
    { type: "heading", level: 3, text: "Prix et paiement" },
    {
      type: "list",
      items: [
        "Abonnement mensuel : CHF 4.90 par mois.",
        "Abonnement annuel : CHF 39.00 par an.",
      ],
    },
    {
      type: "paragraph",
      text: "Ce sont les prix finaux. Vous payez d’avance, par carte. Stripe traite le paiement ; fbx ne reçoit jamais les données de votre carte.",
    },
    {
      type: "paragraph",
      text: "Vous choisissez un abonnement, vous le vérifiez sur la page de paiement et vous saisissez votre carte. Tant que vous n’avez pas appuyé sur le bouton de paiement, vous pouvez tout corriger ou quitter la page. En appuyant, vous passez une commande ferme. Le contrat commence quand le paiement est confirmé. fbx Plus est alors activé et vous recevez une confirmation par e-mail avec le montant et le numéro de la facture.",
    },
    { type: "heading", level: 3, text: "Renouvellement automatique" },
    {
      type: "paragraph",
      text: "L’abonnement se renouvelle de lui-même pour un mois ou pour un an, au même prix, jusqu’à ce que vous résiliiez. Nous débitons la carte enregistrée à la date de renouvellement. Vous voyez toujours cette date sur functionalbox.com/plus.",
    },
    { type: "heading", level: 3, text: "Résiliation" },
    {
      type: "paragraph",
      text: "Vous pouvez résilier à tout moment sur functionalbox.com/plus, sans motif et sans préavis. Si vous résiliez avant la date de renouvellement, plus rien n’est débité.",
    },
    {
      type: "paragraph",
      text: "Vous gardez fbx Plus jusqu’à la fin de la période payée. Votre compte devient ensuite un compte gratuit. Jusqu’à ce jour, vous pouvez annuler la résiliation sur la même page. Nous confirmons la résiliation par e-mail.",
    },
    { type: "heading", level: 3, text: "Si le paiement d’un renouvellement échoue" },
    {
      type: "paragraph",
      text: "Votre compte fonctionne comme un compte gratuit tant que le renouvellement n’est pas payé. La carte peut être débitée à nouveau automatiquement. Sur functionalbox.com/plus, vous pouvez payer avec une autre carte ou résilier. Si vous résiliez à ce moment-là, fbx Plus s’arrête aussitôt et vous ne devez pas le renouvellement impayé. Si toutes les tentatives échouent, l’abonnement prend fin.",
    },
    { type: "heading", level: 3, text: "Remboursement dans les 14 jours" },
    {
      type: "paragraph",
      text: "fbx Plus ne vous convient pas ? Nous vous remboursons la totalité, sans motif, si vous nous écrivez dans les 14 jours qui suivent :",
    },
    {
      type: "list",
      items: [
        "votre premier paiement, ou",
        "un renouvellement de l’abonnement annuel.",
      ],
    },
    {
      type: "paragraph",
      text: `Écrivez à ${COMPANY.email} depuis l’adresse e-mail de votre compte. Il suffit d’envoyer le message dans les 14 jours. Nous remboursons la carte utilisée pour le paiement dans les 14 jours suivant votre message, et fbx Plus prend fin au moment du remboursement. Pour le premier paiement, cela vaut une fois par personne.`,
    },
    { type: "heading", level: 3, text: "Autres remboursements" },
    {
      type: "paragraph",
      text: "Sinon, nous ne remboursons pas une période commencée, même si vous résiliez pendant celle-ci. Nous remboursons en revanche :",
    },
    {
      type: "list",
      items: [
        "les montants débités par erreur ;",
        "la partie non utilisée de la période, si nous arrêtons fbx Plus ou mettons fin à votre abonnement sans que vous ayez enfreint ces conditions ;",
        "tout ce à quoi la loi vous donne droit.",
      ],
    },
    { type: "heading", level: 3, text: "Changements de prix ou de service" },
    {
      type: "paragraph",
      text: "Nous vous prévenons par e-mail au moins 30 jours avant qu’un prix plus élevé ou une réduction importante de fbx Plus s’applique à vous. Un nouveau prix s’applique au plus tôt à votre prochain renouvellement. Si vous n’êtes pas d’accord, résiliez avant.",
    },
    { type: "heading", level: 2, text: "6. Disponibilité et responsabilité" },
    {
      type: "paragraph",
      text: "Nous faisons en sorte que fbx fonctionne et soit exact, mais nous ne pouvons pas promettre qu’il soit toujours disponible ou sans erreur.",
    },
    {
      type: "paragraph",
      text: "Nous répondons sans limite du dol et de la faute grave, des dommages corporels et dans tous les cas où la loi n’admet pas de limite. Pour le reste, notre responsabilité est exclue dans la mesure permise par la loi. Nous ne répondons pas des actes des organisateurs ni de ce qui se passe à leurs événements.",
    },
    { type: "heading", level: 2, text: "7. Protection des données" },
    {
      type: "paragraph",
      text: "Notre Politique de confidentialité et notre Politique des cookies expliquent comment nous utilisons vos données.",
    },
    { type: "heading", level: 2, text: "8. Modification de ces conditions" },
    {
      type: "paragraph",
      text: "Nous pouvons modifier ces conditions. La version actuelle se trouve toujours sur cette page. Si vous avez fbx Plus, nous vous annonçons les changements importants par e-mail au moins 30 jours avant. Si vous n’êtes pas d’accord, vous pouvez résilier avant leur entrée en vigueur.",
    },
    { type: "heading", level: 2, text: "9. Droit et tribunaux" },
    {
      type: "paragraph",
      text: "Le droit suisse s’applique. Si vous habitez dans un autre pays, vous gardez les droits impératifs que la loi de ce pays accorde aux consommateurs.",
    },
    {
      type: "paragraph",
      text: "Les tribunaux prévus par la loi sont compétents. En tant que consommateur, vous pouvez toujours agir au lieu de votre domicile. Écrivez-nous d’abord : la plupart des problèmes se règlent ainsi.",
    },
    {
      type: "paragraph",
      text: "Ces conditions existent en français, allemand, anglais, italien et espagnol. Si les versions diffèrent, celle de la langue dans laquelle vous avez acheté fbx Plus s’applique à vous.",
    },
  ],
};
