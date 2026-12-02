# Alertas de bajada de precio (P0-6)

## Lo que existe hoy: seguimiento local (HECHO 2 dic 2026)

Cada ficha de producto tiene un botón **«Seguir este precio»** que guarda
`{id, precio, fecha}` en el `localStorage` del navegador (clave
`gangaka-seguimientos`). La página **/seguimientos/** compara cada precio
guardado con el precio actual verificado de `/buscar.json` y dice si bajó,
subió o sigue igual, con la fecha de verificación.

Regla de honestidad: **nada promete avisos**. El texto de la ficha dice
«Sin cuenta y sin correo. No te vamos a avisar por ningún canal: todavía
no hay canal de avisos». No hay backend, no hay correo, no se guarda nada
en el servidor. El seguimiento vive solo en ese navegador y se borra si se
limpian los datos del sitio. Los tests verifican que ningún texto del
sitio construido prometa avisos («te avisaremos», «te avisamos cuando
baje»).

## Lo que falta: canales de aviso (BLOQUEADO)

- **WhatsApp:** el canal lo crea Cassiel desde su teléfono. Sin canal no
  hay avisos por WhatsApp. Cuando lo cree, el CTA podrá ofrecer unirse al
  canal; hasta entonces la ficha no menciona WhatsApp como vía de aviso.
- **Telegram:** no existe canal. Crearlo requiere la cuenta de Cassiel;
  no se puede crear desde la VM. Pendiente de su decisión/setup.
- **Correo:** la newsletter (P0-10, Buttondown) está bloqueada por falta
  del correo remitente y del primer envío de Cassiel. Cuando exista, las
  alertas por correo serían una opción, pero hoy no se promete nada.

## Cuando se desbloquee un canal

1. Crear el canal y publicar su enlace en el pie de página.
2. Cambiar el texto del CTA de la ficha para ofrecer unirse al canal
   (sin quitar el seguimiento local, que sigue funcionando).
3. Actualizar este documento y quitar la frase «todavía no hay canal
   de avisos» de la ficha.
4. No prometer avisos por un canal que no se ha publicado todavía.
