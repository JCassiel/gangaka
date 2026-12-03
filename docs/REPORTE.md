# Reporte estructurado de problemas (G-REPORT, 3 dic 2026)

## Qué es

Cada ficha lleva, bajo el medidor de Valor y el voto comunitario, un
formulario "REPORTAR UN PROBLEMA": el visitante elige qué pasó
(Agotado, El precio cambió, Enlace roto, Producto equivocado, Otro),
puede añadir un comentario opcional y al enviar se abre su correo con
el mensaje ya escrito (mailto a contacto@gangaka.com) con producto,
tipo, precio publicado y página.

## Lo que NO es

Sin backend y sin sistema de tickets: es un correo. La propia ficha
lo dice ("No es un sistema de tickets: el aviso llega por correo a
Gangaka y prioriza la re-verificación de la oferta"). Nunca se
promete un aviso automático, un seguimiento del reporte ni una
respuesta en un plazo.

## Sin JS

El formulario no aparece (atributo `hidden` en el HTML del build;
`initReport` en main.js lo muestra) y queda el enlace mailto de
siempre ("Reportar un problema con esta oferta", asunto
"Problema con la oferta: <id>") como respaldo.

## Implementación

- `scripts/build.py`: `REPORT_TYPES` + `report_form_html(p, site)`
  (cableado en el contexto de la ficha como `report_form_html`).
  El precio del cuerpo del correo sale de `current_amount()` +
  `format_money()`; sin precio, "sin precio publicado".
- `src/templates/product.html`: `{{{ report_form_html }}}` antes del
  enlace mailto de siempre.
- `src/templates/main.js`: `reportMailto(data)` (lógica pura, hook
  `window.__gangakaReport`) + `initReport()` (muestra el formulario,
  valida que se haya elegido un tipo — si no, muestra la pista
  "Elige qué pasó antes de enviar" — y abre el mailto con
  `window.location.href`).
- `src/styles/main.css`: `.report-box` y compañía, mismos tokens que
  el voto y el seguimiento local (legible en claro/oscuro, tech/fitness).

## Tests

- `test_fichas_con_reporte_estructurado`: cada ficha trae el
  formulario (hidden), los 5 tipos, el producto rellenado, la nota
  honesta y el enlace mailto de respaldo.
- `test_reporte_estructurado_nodo` + `tests/fixtures/report.js`:
  el mailto lleva asunto, tipo, precio, comentario y página; el
  comentario vacío queda en "—"; un "&" en el comentario no rompe la
  query; sin tipo, correo o id devuelve null.

## Verificación en vivo

Ficha con el formulario visible tras `initReport` y mailto
prefillado al enviar; sin JS solo el enlace mailto.
