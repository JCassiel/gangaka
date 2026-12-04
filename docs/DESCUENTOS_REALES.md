# Descuentos reales — índice Anti-Fake-Discount (auditoría Gemini Top 3, 3 dic 2026)

## El problema

Muchos listados anuncian descuentos enormes contra un precio de lista
inflado. Caso documentado: 8BitDo Ultimate 2, lista MX$9,940.13 contra
precio vivo MX$806.04 (el "−92%" es falso). El medidor de Valor ya
puntúa el descuento contra lista; este índice es distinto: mide LA
HONESTIDAD DEL PRECIO DE LISTA, no el valor de la oferta.

## Qué es

En cada ficha, el bloque «Descuento real» compara el precio actual
contra el MÍNIMO OBSERVADO en la tienda (serie "listing" de
`price_history.json`), no contra la lista. La página
`/descuentos-reales/` ordena los productos por ese descuento honesto.

## Reglas y umbrales

- **Mínimo corroborado, no "histórico".** La regla de "mínimo
  histórico" (>= 7 observaciones, `MIN_OBSERVATIONS_HISTORICO`)
  sigue intacta: nada se llama "histórico" sin 7 observaciones.
  Aquí se habla de "mínimo observado", y solo se afirma algo cuando
  el mínimo está corroborado: `REAL_DISCOUNT_MIN_OBS = 2`
  observaciones en `REAL_DISCOUNT_MIN_DAYS = 2` días distintos. Con
  1 sola observación el "mínimo" es trivialmente el precio actual y
  no se puede afirmar nada: la ficha dice "Sin historial suficiente"
  y la página no incluye el producto (sin inventarle un cero).
- **% sobre el mínimo.** `(actual − mínimo) / mínimo × 100`,
  ROUND_HALF_UP (misma regla G04). 0% = hoy está en su mínimo.
- **Lista inflada.** `LISTA_INFLADA_RATIO = 5.0`: el precio de lista
  declarado es >= 5 veces el mínimo observado. Una lista 5 veces el
  precio que se ha visto en la tienda no es una referencia real.
  El umbral es conservador a propósito: a 3x caería también el
  Magcubic HY300 Pro (3.3x); a 5x solo cae el caso evidente
  (Ultimate 2, 12.4x).
- **Precio de lista declarado.** `list_price_only()` extrae la lista
  de la nota verificada con las mismas redacciones que
  `list_discount`, pero SIN exigir el % OFF ni validar consistencia.
  Se usa SOLO para comparar la lista contra el mínimo observado.
  Publicar un % OFF a partir de ahí está prohibido: el % OFF
  publicado solo sale de `list_discount` (validado, tolerancia 2
  puntos). Por eso el Ultimate 2 muestra su lista ($9,940.13) y la
  bandera de inflada, pero ningún % OFF: su nota no declara %.
- **Sin historial, no hay índice.** Sin precio verificado no hay
  bloque; sin mínimo corroborado no hay % ni bandera, solo el texto
  honesto con el conteo de observaciones.

## Dónde vive

- `scripts/build.py`: `list_price_only()`, `real_discount()`,
  `real_discount_html()`, `real_discount_ranking()`,
  `real_discount_rows_html()`.
- Ficha: bloque en `.product-history-box`, tras el medidor de valor
  (`src/templates/product.html`, token `real_discount_html`).
- Página: `src/templates/descuentos-reales.html`, enlazada en menú
  ("Descuentos reales", tras Eventos) y pie (tras Grandes descuentos).
  Ranking: % sobre el mínimo ascendente, desempate por Valor desc y
  luego id. Incluye el conteo de productos sin historial suficiente.
- CSS: `.real-discount`, `.real-discount-flag` (ámbar, como
  `.product-warning`), `.real-discount-table`.

## Estado al lanzar (3 dic 2026)

21 productos en el ranking (de 170 publicados); 149 aún sin
historial suficiente. La única lista inflada es la del 8BitDo
Ultimate 2 (12.3x). El ranking se llena solo a medida que el
historial crece: cada producto entra al corroborar su mínimo en 2
observaciones en 2 días distintos.

Actualización 4 dic 2026: la lista del Ultimate 2 subió a
MX$10,031.30 y su ratio a 12.4x; sigue siendo la única lista
inflada. Su precio vivo también subió (MX$912.87, un 13% sobre su
mínimo de MX$806.04).

## Qué NO hace

No cambia el medidor de Valor ni su fórmula (la etapa 2 sigue
pendiente de decisión de Cassiel). No toca `list_discount`,
`price_history_stats` ni `featured_verdict`: los reutiliza.
No promete ahorros ni alertas: es un índice informativo, no un
sistema de avisos (las alertas por umbral son el Top 10 de la
misma auditoría, bloqueado en parte).
