# Boletín semanal (P0-10)

## Estado: formulario preparado, lista NO activa

La home tiene la sección del boletín con el formulario listo (email +
botón). **No recoge correos todavía**: `NEWSLETTER_ENDPOINT` está vacío
en `src/templates/main.js`, así que el submit no envía ni guarda nada y
muestra «El boletín todavía no está activo: no se guardó tu correo».
La propia home lo dice: «El boletín todavía no está activo: este
formulario aún no recoge correos».

## Para activarlo (cuando Cassiel dé el correo remitente + primer envío)

1. Crear la cuenta en Buttondown (plan gratuito) con el correo remitente
   que dé Cassiel.
2. En Buttondown, copiar la URL del formulario de suscripción (el
   endpoint POST del formulario embebido).
3. Poner esa URL en `NEWSLETTER_ENDPOINT` en `src/templates/main.js`.
4. Quitar el párrafo `.newsletter-soon` de `src/templates/index.html`
   («El boletín todavía no está activo…»).
5. Probar el alta de principio a fin con un correo real y confirmar que
   llega el correo de confirmación de Buttondown.
6. Actualizar este documento y la fila P0-10 del plan.

## Reglas

- Nunca cablear un endpoint inventado o de pruebas: solo la URL real de
  Buttondown.
- Nunca prometer el boletín como activo mientras el endpoint esté vacío.
- El correo del suscriptor solo se envía al servicio de boletín, nunca se
  guarda en localStorage ni se registra en el Worker.
