import { COMPANY } from "../company";
import { BROWSER_COOKIE_LINKS } from "../legal-links";
import type { LegalDocumentContent } from "../legal-types";

export const cookiesEs: LegalDocumentContent = {
  title: "Política de cookies",
  blocks: [
    {
      type: "paragraph",
      text: "Última actualización: 30 de diciembre de 2026",
    },
    { type: "heading", level: 2, text: "Qué guarda fbx en tu navegador" },
    {
      type: "paragraph",
      text: "fbx guarda unos pocos datos en cookies y en el almacenamiento local del navegador. Lo necesario sigue activo, porque sin ello el sitio no funciona. Las preferencias son opcionales. Puedes aceptarlas, rechazarlas o ajustarlas, y cambiar tu elección en cualquier momento en esta página.",
    },
    {
      type: "paragraph",
      text: "En fbx no hay cookies publicitarias ni de análisis.",
    },
    { type: "heading", level: 2, text: "Necesarias" },
    {
      type: "paragraph",
      text: "Estos elementos hacen falta para iniciar sesión, para el idioma, para el pago y para recordar tu elección:",
    },
    {
      type: "list",
      items: [
        "fbx_session: cookie que mantiene tu sesión abierta. Dura 12 horas como máximo.",
        "fbx_google: cookie que se usa mientras inicias sesión con Google. Dura 10 minutos.",
        "NEXT_LOCALE: cookie con tu idioma. Dura 1 año.",
        "fbx.cookieConsent.v1: elemento del almacenamiento local con tu elección de cookies. Se queda hasta que lo borres.",
        "fbx.returnTo.v1: elemento del almacenamiento local con la página de fbx Plus, de una entrada o de un pedido que querías abrir antes de iniciar sesión, para que vuelvas a ella. Puede contener la posición en el mapa. Se ignora después de 1 hora.",
        "__stripe_mid y __stripe_sid: cookies que Stripe usa contra el fraude con tarjetas, solo después de que abras el formulario de tarjeta de fbx Plus o de una entrada, o la zona de vendedores. Duran 1 año y 30 minutos.",
      ],
    },
    { type: "heading", level: 2, text: "Preferencias" },
    {
      type: "paragraph",
      text: "Ahora mismo fbx no guarda nada aquí. Tus intereses y tu dirección están en tu perfil de fbx, no en el navegador. Las versiones anteriores guardaban los intereses en fbx.mapHome.preferences.v1; el mapa borra ese elemento al abrirse.",
    },
    { type: "heading", level: 2, text: "Conexiones con otros servicios" },
    {
      type: "paragraph",
      text: "Algunas páginas cargan contenido directamente de otros servicios, que reciben así tu dirección IP e información sobre tu navegador. Los controles de esta página no afectan a estas conexiones:",
    },
    {
      type: "list",
      items: [
        "Cloudflare Turnstile: protege contra bots los formularios para iniciar sesión, registrarse y cambiar la contraseña.",
        "OpenStreetMap: entrega las imágenes del mapa y encuentra lugares.",
        "Stripe: ofrece el formulario de tarjeta de fbx Plus y de las entradas, y la zona de vendedores. Los datos de la tarjeta van directamente a Stripe y nunca llegan a fbx.",
        "Google: solo si eliges iniciar sesión con Google o abres un vídeo de YouTube en la página de un evento.",
        "Meta (Instagram y Facebook): solo si abres las fotos en la página de un evento. Meta y YouTube pueden entonces guardar sus propias cookies.",
      ],
    },
    { type: "heading", level: 2, text: "Cambiar o borrar" },
    {
      type: "paragraph",
      text: "Cambia tu elección con los controles de esta página. También puedes bloquear o borrar las cookies y los datos de sitios en tu navegador. Después quizá tengas que volver a iniciar sesión y elegir el idioma. Instrucciones:",
    },
    { type: "externalLinks", items: BROWSER_COOKIE_LINKS },
    { type: "heading", level: 2, text: "Más información" },
    {
      type: "paragraph",
      text: `Nuestra Política de privacidad explica cómo usamos los datos personales. ¿Preguntas? Escribe a ${COMPANY.email}.`,
    },
  ],
};
