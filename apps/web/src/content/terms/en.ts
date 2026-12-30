import { COMPANY } from "../company";
import type { LegalDocumentContent } from "../legal-types";

export const termsEn: LegalDocumentContent = {
  title: "Terms and Conditions",
  blocks: [
    {
      type: "paragraph",
      text: "Last updated: 29 December 2026",
    },
    { type: "heading", level: 2, text: "1. Who we are" },
    {
      type: "paragraph",
      text: "fbx (Functional Box) is a map of sport, fitness, wellness and community events at functionalbox.com. It is run by:",
    },
    { type: "list", items: [COMPANY.name, COMPANY.address, COMPANY.uid, COMPANY.email] },
    {
      type: "paragraph",
      text: "These terms apply when you use fbx. Section 5 applies only if you buy fbx Plus.",
    },
    { type: "heading", level: 2, text: "2. Your account" },
    {
      type: "paragraph",
      text: "You can look at the map without paying. Some features need a free account. Give correct details, keep your password to yourself and tell us if someone else uses your account.",
    },
    {
      type: "paragraph",
      text: "If you are under 18, you need the consent of a parent or guardian to buy fbx Plus.",
    },
    {
      type: "paragraph",
      text: "You can delete your account yourself at any time at functionalbox.com/account. We confirm it with a code by e-mail, then delete the account and your events for good. If you have fbx Plus, it ends at once and you are not charged again. We do not refund the remaining time, except where section 5 gives you money back. If customers or sales depend on your account, write to us.",
    },
    { type: "heading", level: 2, text: "3. Events" },
    {
      type: "paragraph",
      text: "Events come from organizers, from users and from public sources. The organizer is responsible for the event, its price and what is offered there. Details can change or be wrong, so check with the organizer before you go.",
    },
    { type: "heading", level: 2, text: "4. What you publish" },
    {
      type: "paragraph",
      text: "You are responsible for the events and other content you publish. Publish only what is true, lawful and yours to publish. You keep your rights. You allow us, free of charge, to show, translate and shorten the content on fbx for as long as it is published.",
    },
    {
      type: "paragraph",
      text: "We may remove content or block an account that breaks the law or these terms.",
    },
    { type: "heading", level: 2, text: "5. fbx Plus" },
    { type: "heading", level: 3, text: "What you get" },
    {
      type: "list",
      items: [
        "You see which events have free food or drinks, what is free and on which conditions.",
        "You can filter the map by free food and free drinks.",
        "If you save an address, we e-mail you when a new event with free food or drinks appears within 50 km of it.",
      ],
    },
    {
      type: "paragraph",
      text: "Organizers decide what they offer. We do not promise a number of events in your area, or that an offer is still available when you arrive.",
    },
    { type: "heading", level: 3, text: "Who can buy it" },
    {
      type: "paragraph",
      text: "At present we sell fbx Plus only to people who live in Switzerland. You need an fbx account.",
    },
    { type: "heading", level: 3, text: "Price and payment" },
    {
      type: "list",
      items: [
        "Monthly plan: CHF 4.90 per month.",
        "Yearly plan: CHF 39.00 per year.",
      ],
    },
    {
      type: "paragraph",
      text: "These are the full prices. You pay in advance by card. Stripe processes the payment, and your card details never reach fbx.",
    },
    {
      type: "paragraph",
      text: "You choose a plan, check it on the payment page and enter your card. Until you press the pay button you can correct everything or leave. Pressing it is your binding order. The contract starts when the payment is confirmed. fbx Plus is then switched on and we send you a confirmation by e-mail with the amount and the invoice number.",
    },
    { type: "heading", level: 3, text: "Automatic renewal" },
    {
      type: "paragraph",
      text: "The plan renews by itself for another month or another year, at the same price, until you cancel. We charge the saved card on the renewal date. You always see that date at functionalbox.com/plus.",
    },
    { type: "heading", level: 3, text: "Cancelling" },
    {
      type: "paragraph",
      text: "You can cancel at any time at functionalbox.com/plus, without giving a reason and without a notice period. Cancel before the renewal date and you are not charged again.",
    },
    {
      type: "paragraph",
      text: "You keep fbx Plus until the end of the period you have paid for. Then your account becomes a free account. Until that day you can undo the cancellation on the same page. We confirm the cancellation by e-mail.",
    },
    { type: "heading", level: 3, text: "If a renewal payment fails" },
    {
      type: "paragraph",
      text: "Your account works as a free account until the renewal is paid. The card may be charged again automatically. You can pay with another card at functionalbox.com/plus, or cancel there. If you cancel then, fbx Plus ends at once and you do not owe the unpaid renewal. If all attempts fail, the subscription ends.",
    },
    { type: "heading", level: 3, text: "Money back within 14 days" },
    {
      type: "paragraph",
      text: "Not happy with fbx Plus? You get the full amount back, without giving a reason, if you write to us within 14 days of:",
    },
    {
      type: "list",
      items: [
        "your first payment, or",
        "a renewal of the yearly plan.",
      ],
    },
    {
      type: "paragraph",
      text: `Write to ${COMPANY.email} from the e-mail address of your account. It is enough to send the message within the 14 days. We refund the card you paid with within 14 days of your message, and fbx Plus ends when we refund it. For the first payment, this applies once per person.`,
    },
    { type: "heading", level: 3, text: "Other refunds" },
    {
      type: "paragraph",
      text: "Otherwise we do not refund a period that has started, including when you cancel during it. We do refund:",
    },
    {
      type: "list",
      items: [
        "amounts charged by mistake;",
        "the unused part of the period, if we stop fbx Plus or end your subscription without you having broken these terms;",
        "whatever the law entitles you to.",
      ],
    },
    { type: "heading", level: 3, text: "Changes to price or service" },
    {
      type: "paragraph",
      text: "We tell you by e-mail at least 30 days before a higher price or a significant reduction of fbx Plus applies to you. A new price applies from your next renewal at the earliest. If you do not agree, cancel before then.",
    },
    { type: "heading", level: 2, text: "6. Availability and liability" },
    {
      type: "paragraph",
      text: "We work to keep fbx running and correct, but we cannot promise that it is always available or free of errors.",
    },
    {
      type: "paragraph",
      text: "We are liable without limit for intent and gross negligence, for injury to people, and wherever the law does not allow a limit. Otherwise our liability is excluded as far as the law allows. We are not liable for what organizers do or for what happens at their events.",
    },
    { type: "heading", level: 2, text: "7. Privacy" },
    {
      type: "paragraph",
      text: "Our Privacy Policy and Cookie Policy explain how we use your data.",
    },
    { type: "heading", level: 2, text: "8. Changes to these terms" },
    {
      type: "paragraph",
      text: "We may change these terms. The current version is always on this page. If you have fbx Plus, we tell you about important changes by e-mail at least 30 days before. If you do not agree, you can cancel before they apply.",
    },
    { type: "heading", level: 2, text: "9. Law and courts" },
    {
      type: "paragraph",
      text: "Swiss law applies. If you live in another country, you keep the consumer rights that the law of that country gives you and that cannot be waived.",
    },
    {
      type: "paragraph",
      text: "The courts named by law are responsible. As a consumer you can always bring a case where you live. Please write to us first, most problems can be solved that way.",
    },
    {
      type: "paragraph",
      text: "These terms exist in English, German, French, Italian and Spanish. If the versions differ, the one in the language in which you bought fbx Plus applies to you.",
    },
  ],
};
