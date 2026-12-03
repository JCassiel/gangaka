# Envío de ofertas por usuarios (G-USER, 3 dic 2026)

## Qué es

La página `/enviar-oferta/` permite que un visitante proponga una
oferta: nombre del producto, enlace de la tienda, precio que vio y
tienda (solo AliExpress y Mercado Libre, las dos con productos
verificados y publicables). Al enviar se abre su correo con el mensaje
ya escrito (mailto a contacto@gangaka.com) con producto, tienda,
enlace, precio visto y comentario opcional.

## Lo que NO es

Sin backend y sin publicación automática: es un correo. La propia
página lo dice ("Nada se publica automáticamente" y "No es un sistema
de tickets ni una publicación automática: cada propuesta se revisa a
mano y solo se publica si cumple las reglas del sitio"). Nunca se
promete una publicación inmediata, un plazo de revisión ni una
respuesta.

## Revisión editorial

Una propuesta se publica solo si cumple las reglas del sitio:

- **Vendedor oficial.** La tienda lleva el nombre de la marca (o es
  la tienda oficial de la propia tienda). Nada de revendedores.
- **Precio verificado en vivo.** El equipo lo comprueba en la tienda
  antes de publicar; no se copia de otra página.
- **Enlace de referido funcionando.** Cada oferta publicada lleva el
  enlace de afiliado de Gangaka.
- **Entrega a México.** Basta con que el producto entregue a México;
  en AliExpress, aún más amplio.

No se publican ofertas de revendedores, precios sin verificar,
enlaces rotos o de tiendas sin programa de afiliado, ni productos
fuera del nicho de tecnología y deporte/fitness.

## Sin JS

El formulario no aparece (atributo `hidden` en el HTML del build;
`initSubmitOffer` en main.js lo muestra) y queda el enlace mailto de
la página ("Escríbenos directamente a contacto@gangaka.com", asunto
"Propuesta de oferta para Gangaka") como respaldo.

## Implementación

- `scripts/build.py`: `SUBMIT_STORES` (solo las dos tiendas vivas) +
  `submit_offer_form_html(site)` (cableado en el contexto de la
  página como `submit_form_html`) + registro de
  `pages["/enviar-oferta/"]` con breadcrumb JSON-LD y `lastmod`.
  La clave de navegación es `enviar_oferta` (los tokens del render
  no admiten guiones); la página pasa `active="enviar-oferta"` y
  `render_header_footer` la normaliza, como ya hace con los países.
- `src/templates/enviar-oferta.html`: hero, cómo funciona (3 pasos),
  `{{{ submit_form_html }}}`, enlace mailto de respaldo y reglas.
- `src/templates/partials/header.html` y `footer.html`: enlace
  "Enviar una oferta" en el menú hamburguesa y en el pie.
- `src/templates/main.js`: `submitOfferMailto(data)` (lógica pura,
  hook `window.__gangakaSubmitOffer`) + `initSubmitOffer()` (muestra
  el formulario, valida que nombre, enlace, precio y tienda estén
  completos — si no, muestra la pista "Completa nombre, enlace,
  precio y tienda antes de enviar" — y abre el mailto con
  `window.location.href`). El enlace debe empezar por http(s) y la
  tienda debe ser una de las dos vivas; si no, no hay mailto.
- `src/styles/main.css`: `.submit-box` y compañía, mismos tokens que
  el reporte, legibles en claro y oscuro y en los dos acentos.
- `tests/fixtures/submit_offer.js`: harness Node del mailto.
- Conteos: 372 páginas (371 + /enviar-oferta/).
