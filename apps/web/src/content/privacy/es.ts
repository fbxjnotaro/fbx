import { COMPANY } from "../company";
import { PROVIDER_PRIVACY_LINKS } from "../legal-links";
import type { LegalDocumentContent } from "../legal-types";

export const privacyEs: LegalDocumentContent = {
  title: "Política de privacidad",
  blocks: [
    {
      type: "paragraph",
      text: "Última actualización: 30 de diciembre de 2026",
    },
    { type: "heading", level: 2, text: "En resumen" },
    {
      type: "list",
      items: [
        "Usamos tus datos para que fbx funcione: tu cuenta, el mapa, los eventos y fbx Plus.",
        "En fbx no hay publicidad ni servicios de análisis o de seguimiento. No vendemos tus datos.",
        "Stripe procesa los pagos con tarjeta. fbx nunca recibe los datos de tu tarjeta.",
        `Puedes preguntarnos en cualquier momento qué datos tenemos sobre ti, y pedir que los corrijamos o los borremos: ${COMPANY.email}.`,
      ],
    },
    { type: "heading", level: 2, text: "1. Quién es responsable" },
    {
      type: "paragraph",
      text: `${COMPANY.name} es responsable del tratamiento de los datos en functionalbox.com. Para cualquier pregunta sobre tus datos, escribe a ${COMPANY.email}. La dirección postal está en la sección 1 de nuestros Términos y condiciones.`,
    },
    {
      type: "paragraph",
      text: "Se aplica la ley federal suiza de protección de datos (LPD). Cuando se te aplica el Reglamento General de Protección de Datos de la UE (RGPD), también lo cumplimos.",
    },
    { type: "heading", level: 2, text: "2. Qué datos usamos y para qué" },
    { type: "heading", level: 3, text: "Cuando abres fbx" },
    {
      type: "paragraph",
      text: "Nuestro servidor recibe tu dirección IP, la fecha y la hora, la página o la dirección solicitada e información sobre tu navegador. En el mapa, la dirección solicitada puede contener la posición que estás viendo. Lo necesitamos para mostrar el sitio, encontrar fallos e impedir abusos.",
    },
    { type: "heading", level: 3, text: "Tu cuenta" },
    {
      type: "paragraph",
      text: "Guardamos tu dirección de correo, tu contraseña en una forma que no permite volver a leerla (un hash), tu nombre si lo indicas, tu idioma y cuándo te registraste e iniciaste sesión. Lo necesitamos para darte una cuenta y protegerla.",
    },
    { type: "heading", level: 3, text: "Iniciar sesión con Google" },
    {
      type: "paragraph",
      text: "Si lo eliges, Google nos envía el número de tu cuenta de Google, tu dirección de correo y tu nombre. No recibimos tu contraseña de Google ni acceso a tus datos de Google. Google sabe que inicias sesión en fbx.",
    },
    { type: "heading", level: 3, text: "Mapa y ubicación" },
    {
      type: "list",
      items: [
        "Ubicación exacta: tu navegador te pide permiso antes. Si aceptas, la posición va a nuestro servidor para encontrar eventos cercanos, y a OpenStreetMap para obtener el nombre del lugar. No la guardamos en tu cuenta. Puedes retirar el permiso en tu navegador.",
        "Imágenes del mapa y búsqueda de lugares: tu navegador carga el mapa desde OpenStreetMap, que recibe tu dirección IP, la parte del mapa que ves y los lugares que buscas.",
      ],
    },
    { type: "heading", level: 3, text: "Tus intereses y tu dirección" },
    {
      type: "paragraph",
      text: "Si eliges intereses o guardas una dirección, los conservamos en tu perfil, la dirección junto con sus coordenadas. Los usamos para el mapa y, con fbx Plus, para los correos sobre eventos cercanos. Para encontrar las coordenadas, nuestro servidor envía la dirección a OpenStreetMap, sin tu nombre ni tu dirección de correo. Puedes cambiar o quitar ambos en cualquier momento.",
    },
    { type: "heading", level: 3, text: "Eventos" },
    {
      type: "paragraph",
      text: "Guardamos los eventos que creas o importas. Todo el mundo puede ver los eventos públicos, con todo lo que escribas en ellos, también una dirección de correo de contacto. Además tomamos eventos de fuentes públicas, como los sitios de los organizadores. Pueden contener el nombre y los datos de contacto de un organizador. Si se trata de ti, puedes pedirnos que los corrijamos o los quitemos.",
    },
    { type: "heading", level: 3, text: "Fotos en la página de un evento" },
    {
      type: "paragraph",
      text: "Los organizadores pueden enlazar publicaciones públicas de Instagram, Facebook o YouTube. Guardamos el enlace, no la foto. No se carga nada de allí hasta que pulsas el botón que muestra las fotos. Entonces tu navegador se conecta directamente con Instagram o Facebook (Meta) o con YouTube (Google). Reciben tu dirección IP, información sobre tu navegador y el hecho de que vienes de fbx, pueden guardar cookies y asociarlo a la cuenta que tengas con ellos. Tus datos pueden llegar a EE. UU. y a otros países cuya protección de datos quizá no reconozcan como adecuada Suiza o la UE.",
    },
    {
      type: "paragraph",
      text: "Si denuncias la página de un evento, guardamos el motivo y tu texto, pero no quién eres. Borramos la denuncia cuando está resuelta.",
    },
    { type: "heading", level: 3, text: "fbx Plus" },
    {
      type: "paragraph",
      text: "Stripe cobra tu pago y recibe los datos de tu tarjeta, tu dirección IP e información sobre tu dispositivo, también para impedir fraudes. Damos a Stripe un número de cuenta interno, pero no tu nombre ni tu dirección de correo. Guardamos tu plan, su estado, la fecha de renovación y los números de referencia de Stripe. Podemos ver la marca, las cuatro últimas cifras y la fecha de caducidad de tu tarjeta.",
    },
    { type: "heading", level: 3, text: "Vender en fbx" },
    {
      type: "paragraph",
      text: "Si te registras como vendedor, guardamos el nombre de tu negocio, su forma jurídica, tu dirección de correo, el número de la cuenta de Stripe y el estado de esa cuenta. Pasamos a Stripe el nombre, la forma jurídica y la dirección de correo. Es Stripe quien pide los datos de identidad y bancarios que exige la ley. Para proteger la zona de vendedores, guardamos cifrada la clave de tu aplicación de autenticación.",
    },
    { type: "heading", level: 3, text: "Correos y mensajes" },
    {
      type: "paragraph",
      text: "Enviamos correos relacionados con tu cuenta o con fbx Plus, como confirmaciones, enlaces de contraseña, pagos y eventos nuevos cerca de ti. Para dejar de recibir los correos sobre eventos, quita tu dirección. No enviamos publicidad. Si nos escribes, usamos tu mensaje para responderte.",
    },
    { type: "heading", level: 3, text: "Protección contra bots" },
    {
      type: "paragraph",
      text: "Los formularios para iniciar sesión, registrarse y cambiar la contraseña usan Cloudflare Turnstile. El servicio comprueba tu dirección IP y datos técnicos de tu navegador para distinguir a las personas de los bots.",
    },
    { type: "heading", level: 2, text: "3. ¿Tienes que darnos tus datos?" },
    {
      type: "paragraph",
      text: "No. Pero sin una dirección de correo no podemos darte una cuenta, y sin datos de pago no puedes comprar fbx Plus. Todo lo demás es voluntario.",
    },
    {
      type: "paragraph",
      text: "No tomamos decisiones automatizadas que tengan para ti efectos jurídicos o de gravedad parecida. Stripe comprueba automáticamente si hay fraude en los pagos y puede rechazar alguno. Escríbenos si te ocurre.",
    },
    { type: "heading", level: 2, text: "4. Bases jurídicas según el RGPD" },
    {
      type: "paragraph",
      text: "Cuando se aplica el RGPD, nos basamos en:",
    },
    {
      type: "list",
      items: [
        "el contrato contigo, para la cuenta, fbx Plus y la venta (art. 6.1.b);",
        "nuestro interés legítimo en tener un sitio seguro que funcione y en mostrar eventos públicos (art. 6.1.f);",
        "tu consentimiento, para tu ubicación exacta y para cargar fotos de Instagram, Facebook o YouTube (art. 6.1.a). Puedes retirarlo en cualquier momento;",
        "obligaciones legales, por ejemplo llevar la contabilidad (art. 6.1.c).",
      ],
    },
    { type: "heading", level: 2, text: "5. Quién recibe datos" },
    {
      type: "paragraph",
      text: "Solo damos datos a los servicios que fbx necesita, y a las autoridades si la ley nos obliga:",
    },
    {
      type: "list",
      items: [
        "Contabo, Alemania: alojamiento del sitio y de la base de datos.",
        "Backblaze, EE. UU.: copias de seguridad cifradas de la base de datos, guardadas en los Países Bajos. Backblaze no tiene la clave para leerlas.",
        "Resend, EE. UU.: envío de nuestros correos. Recibe tu dirección de correo y el contenido del correo.",
        "Stripe, Irlanda y EE. UU.: pagos y cuentas de vendedores.",
        "Google, Irlanda y EE. UU.: solo si inicias sesión con Google o abres un vídeo de YouTube en la página de un evento.",
        "Meta (Instagram y Facebook), Irlanda y EE. UU.: solo si abres las fotos en la página de un evento.",
        "Cloudflare, EE. UU.: protección de los formularios contra bots.",
        "OpenStreetMap Foundation, Reino Unido y Países Bajos: imágenes del mapa y búsqueda de lugares. Las imágenes del mapa vienen de servidores de todo el mundo.",
      ],
    },
    {
      type: "paragraph",
      text: "Algunos de estos servicios también usan datos para sus propios fines, por ejemplo para impedir fraudes. Para eso valen sus propias políticas de privacidad:",
    },
    { type: "externalLinks", items: PROVIDER_PRIVACY_LINKS },
    { type: "heading", level: 2, text: "6. Datos en el extranjero" },
    {
      type: "paragraph",
      text: "Suiza reconoce como adecuada la protección de datos de los países de la UE y del Reino Unido. En EE. UU. esto vale solo para las empresas certificadas según el Swiss-U.S. Data Privacy Framework. Stripe, Google, Cloudflare y Backblaze están certificadas. Con Resend se aplican las cláusulas contractuales tipo de la UE, adaptadas al derecho suizo. Puedes pedirnos una copia.",
    },
    {
      type: "paragraph",
      text: "Tu navegador carga las imágenes del mapa directamente de la OpenStreetMap Foundation. El servidor que responde depende de dónde estés y puede estar en un país cuya protección de datos Suiza no reconoce como adecuada. Recibe tu dirección IP, la información habitual sobre tu navegador y la parte del mapa que ves, pero nada de tu cuenta.",
    },
    { type: "heading", level: 2, text: "7. Cuánto tiempo guardamos los datos" },
    {
      type: "list",
      items: [
        "Cuenta, perfil y eventos: hasta que los elimines. Puedes eliminar tu cuenta tú mismo en cualquier momento en functionalbox.com/account. Tu perfil, tus datos de acceso y tus eventos se borran entonces de inmediato.",
        "Si de tu cuenta dependen clientes o ventas, por ejemplo porque vendes en fbx, escríbenos. Lo resolvemos a mano y borramos en un plazo de 30 días lo que podamos borrar.",
        "Pagos: 10 años, porque lo exige el derecho suizo. Si has eliminado tu cuenta, estos datos solo contienen un número de cuenta interno y los números de referencia de Stripe, no tu nombre ni tu dirección de correo. Stripe conserva las facturas y borra tu tarjeta guardada.",
        "Copias de seguridad: cada noche hacemos una copia cifrada de la base de datos y la borramos después de unos 30 días. Los datos que hayas eliminado siguen en esas copias hasta entonces. Para que una copia restaurada no recupere una cuenta eliminada, guardamos su número interno durante unos 90 días, sin tu nombre ni tu dirección de correo.",
        "Registros del servidor: solo mientras los necesitemos para el funcionamiento y la seguridad.",
        "Un registro con Google que no terminas: tu dirección de correo y tu nombre pueden quedar guardados hasta que limpiemos esos datos. Si lo pides, los borramos antes.",
        "Correos que hemos enviado: una copia puede quedar un tiempo en el registro de Resend.",
        "Mensajes que nos envías: mientras hagan falta para tu consulta.",
      ],
    },
    {
      type: "paragraph",
      text: "Los datos pueden guardarse más tiempo si una ley lo exige o si los necesitamos para un litigio.",
    },
    { type: "heading", level: 2, text: "8. Tus derechos" },
    {
      type: "paragraph",
      text: "Puedes pedirnos que:",
    },
    {
      type: "list",
      items: [
        "te digamos qué datos tenemos sobre ti y te demos una copia;",
        "corrijamos datos incorrectos;",
        "borremos tus datos;",
        "limitemos el uso de tus datos o dejemos de hacer un uso al que te opones;",
        "te entreguemos tus datos en un formato electrónico habitual.",
      ],
    },
    {
      type: "paragraph",
      text: `Escribe a ${COMPANY.email}. Por regla general es gratis, y respondemos en un plazo de 30 días. Podemos pedirte que demuestres que eres la persona afectada.`,
    },
    {
      type: "paragraph",
      text: "También puedes acudir a la autoridad: en Suiza, el Comisionado Federal de Protección de Datos y Transparencia (EDÖB/PFPDT, edoeb.admin.ch); en la UE, la autoridad de protección de datos del lugar donde vives.",
    },
    { type: "heading", level: 2, text: "9. Menores" },
    {
      type: "paragraph",
      text: "fbx no está pensado para menores de 13 años. Si un menor nos ha dado datos, escríbenos y los borramos.",
    },
    { type: "heading", level: 2, text: "10. Cookies" },
    {
      type: "paragraph",
      text: "Nuestra Política de cookies indica lo que fbx guarda en tu navegador.",
    },
    { type: "heading", level: 2, text: "11. Cambios" },
    {
      type: "paragraph",
      text: "Si cambiamos la forma en que usamos los datos, actualizamos esta página. Si tienes una cuenta, te avisamos por correo de los cambios importantes.",
    },
    {
      type: "paragraph",
      text: "Esta política existe en español, alemán, francés, italiano e inglés.",
    },
  ],
};
