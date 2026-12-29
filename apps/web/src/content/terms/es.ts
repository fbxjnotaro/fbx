import { COMPANY } from "../company";
import type { LegalDocumentContent } from "../legal-types";

export const termsEs: LegalDocumentContent = {
  title: "Términos y condiciones",
  blocks: [
    {
      type: "paragraph",
      text: "Última actualización: 29 de diciembre de 2026",
    },
    { type: "heading", level: 2, text: "1. Quiénes somos" },
    {
      type: "paragraph",
      text: "fbx (Functional Box) es un mapa de eventos de deporte, fitness, bienestar y comunidad en functionalbox.com. Lo gestiona:",
    },
    { type: "list", items: [COMPANY.name, COMPANY.address, COMPANY.uid, COMPANY.email] },
    {
      type: "paragraph",
      text: "Estos términos se aplican cuando usas fbx. La sección 5 solo se aplica si compras fbx Plus.",
    },
    { type: "heading", level: 2, text: "2. Tu cuenta" },
    {
      type: "paragraph",
      text: "Puedes ver el mapa sin pagar. Algunas funciones necesitan una cuenta gratuita. Da datos correctos, guarda tu contraseña para ti y avísanos si otra persona usa tu cuenta.",
    },
    {
      type: "paragraph",
      text: "Si tienes menos de 18 años, necesitas el consentimiento de tu madre, tu padre o tu representante legal para comprar fbx Plus.",
    },
    {
      type: "paragraph",
      text: "Puedes eliminar tu cuenta tú mismo en cualquier momento en functionalbox.com/account. Lo confirmas con un código que recibes por correo y después eliminamos para siempre la cuenta y tus eventos. Si tienes fbx Plus, termina de inmediato y no se te cobra nada más. No reembolsamos el tiempo restante, salvo cuando la sección 5 te da derecho a un reembolso. Si de tu cuenta dependen clientes o ventas, escríbenos.",
    },
    { type: "heading", level: 2, text: "3. Eventos" },
    {
      type: "paragraph",
      text: "Los eventos vienen de organizadores, de usuarios y de fuentes públicas. El organizador es responsable del evento, de su precio y de lo que se ofrece allí. Los datos pueden cambiar o ser incorrectos, así que compruébalos con el organizador antes de ir.",
    },
    { type: "heading", level: 2, text: "4. Lo que publicas" },
    {
      type: "paragraph",
      text: "Eres responsable de los eventos y demás contenidos que publicas. Publica solo lo que sea cierto, legal y tengas derecho a publicar. Conservas tus derechos. Nos permites, de forma gratuita, mostrar, traducir y acortar esos contenidos en fbx mientras estén publicados.",
    },
    {
      type: "paragraph",
      text: "Podemos retirar un contenido o bloquear una cuenta que infrinja la ley o estos términos.",
    },
    { type: "heading", level: 2, text: "5. fbx Plus" },
    { type: "heading", level: 3, text: "Qué obtienes" },
    {
      type: "list",
      items: [
        "Ves qué eventos tienen comida o bebida gratis, qué es gratis y con qué condiciones.",
        "Puedes filtrar el mapa por comida gratis y bebida gratis.",
        "Si guardas una dirección, te escribimos un correo cuando aparece un evento nuevo con comida o bebida gratis a menos de 50 km.",
      ],
    },
    {
      type: "paragraph",
      text: "Los organizadores deciden lo que ofrecen. No prometemos un número de eventos en tu zona ni que una oferta siga disponible cuando llegues.",
    },
    { type: "heading", level: 3, text: "Quién puede comprarlo" },
    {
      type: "paragraph",
      text: "Por ahora vendemos fbx Plus solo a personas que viven en Suiza. Necesitas una cuenta de fbx.",
    },
    { type: "heading", level: 3, text: "Precio y pago" },
    {
      type: "list",
      items: [
        "Plan mensual: CHF 4.90 al mes.",
        "Plan anual: CHF 39.00 al año.",
      ],
    },
    {
      type: "paragraph",
      text: "Estos son los precios finales. Pagas por adelantado con tarjeta. Stripe procesa el pago; fbx nunca recibe los datos de tu tarjeta.",
    },
    {
      type: "paragraph",
      text: "Eliges un plan, lo revisas en la página de pago e introduces tu tarjeta. Hasta que pulses el botón de pago puedes corregirlo todo o salir. Al pulsarlo haces un pedido vinculante. El contrato empieza cuando se confirma el pago. Entonces se activa fbx Plus y recibes una confirmación por correo con el importe y el número de la factura.",
    },
    { type: "heading", level: 3, text: "Renovación automática" },
    {
      type: "paragraph",
      text: "El plan se renueva solo por otro mes u otro año, al mismo precio, hasta que canceles. Cobramos en la tarjeta guardada en la fecha de renovación. Siempre ves esa fecha en functionalbox.com/plus.",
    },
    { type: "heading", level: 3, text: "Cancelación" },
    {
      type: "paragraph",
      text: "Puedes cancelar en cualquier momento en functionalbox.com/plus, sin dar motivos y sin plazo de preaviso. Si cancelas antes de la fecha de renovación, no se te cobra nada más.",
    },
    {
      type: "paragraph",
      text: "Conservas fbx Plus hasta el final del periodo pagado. Después tu cuenta pasa a ser gratuita. Hasta ese día puedes deshacer la cancelación en la misma página. Confirmamos la cancelación por correo.",
    },
    { type: "heading", level: 3, text: "Si falla el pago de una renovación" },
    {
      type: "paragraph",
      text: "Tu cuenta funciona como una cuenta gratuita hasta que se pague la renovación. Es posible que se vuelva a cobrar en la tarjeta de forma automática. En functionalbox.com/plus puedes pagar con otra tarjeta o cancelar. Si cancelas en ese momento, fbx Plus termina de inmediato y no debes la renovación pendiente. Si fallan todos los intentos, la suscripción termina.",
    },
    { type: "heading", level: 3, text: "Devolución en 14 días" },
    {
      type: "paragraph",
      text: "¿No te convence fbx Plus? Te devolvemos todo el importe, sin dar motivos, si nos escribes en los 14 días siguientes a:",
    },
    {
      type: "list",
      items: [
        "tu primer pago, o",
        "una renovación del plan anual.",
      ],
    },
    {
      type: "paragraph",
      text: `Escribe a ${COMPANY.email} desde la dirección de correo de tu cuenta. Basta con enviar el mensaje dentro de los 14 días. Devolvemos el dinero a la tarjeta con la que pagaste en los 14 días siguientes a tu mensaje, y fbx Plus termina con la devolución. Para el primer pago, esto vale una vez por persona.`,
    },
    { type: "heading", level: 3, text: "Otras devoluciones" },
    {
      type: "paragraph",
      text: "En los demás casos no devolvemos un periodo ya empezado, tampoco si cancelas durante ese periodo. Sí devolvemos:",
    },
    {
      type: "list",
      items: [
        "los importes cobrados por error;",
        "la parte no usada del periodo, si dejamos de ofrecer fbx Plus o terminamos tu suscripción sin que hayas incumplido estos términos;",
        "todo aquello a lo que tengas derecho por ley.",
      ],
    },
    { type: "heading", level: 3, text: "Cambios de precio o de servicio" },
    {
      type: "paragraph",
      text: "Te avisamos por correo al menos 30 días antes de que se te aplique un precio más alto o una reducción importante de fbx Plus. Un precio nuevo se aplica como muy pronto desde tu próxima renovación. Si no estás de acuerdo, cancela antes.",
    },
    { type: "heading", level: 2, text: "6. Disponibilidad y responsabilidad" },
    {
      type: "paragraph",
      text: "Trabajamos para que fbx funcione y sea correcto, pero no podemos prometer que esté siempre disponible o sin errores.",
    },
    {
      type: "paragraph",
      text: "Respondemos sin límite por dolo y negligencia grave, por daños a las personas y siempre que la ley no permita un límite. En lo demás, nuestra responsabilidad queda excluida en la medida en que la ley lo permita. No respondemos de lo que hacen los organizadores ni de lo que ocurre en sus eventos.",
    },
    { type: "heading", level: 2, text: "7. Privacidad" },
    {
      type: "paragraph",
      text: "Nuestra Política de privacidad y nuestra Política de cookies explican cómo usamos tus datos.",
    },
    { type: "heading", level: 2, text: "8. Cambios en estos términos" },
    {
      type: "paragraph",
      text: "Podemos cambiar estos términos. La versión actual está siempre en esta página. Si tienes fbx Plus, te avisamos de los cambios importantes por correo al menos 30 días antes. Si no estás de acuerdo, puedes cancelar antes de que se apliquen.",
    },
    { type: "heading", level: 2, text: "9. Ley y tribunales" },
    {
      type: "paragraph",
      text: "Se aplica el derecho suizo. Si vives en otro país, conservas los derechos que la ley de ese país da a los consumidores y a los que no se puede renunciar.",
    },
    {
      type: "paragraph",
      text: "Son competentes los tribunales que establece la ley. Como consumidor siempre puedes demandar donde vives. Escríbenos primero: la mayoría de los problemas se resuelven así.",
    },
    {
      type: "paragraph",
      text: "Estos términos existen en español, alemán, francés, italiano e inglés. Si las versiones difieren, para ti vale la del idioma en el que compraste fbx Plus.",
    },
  ],
};
