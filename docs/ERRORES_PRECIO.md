# Errores de precio / ofertas relámpago (P1-17)

El formato más viral de UltraOfertas, adaptado a la regla de Gangaka:
**nada se publica sin verificación en vivo**.

## Qué es una oferta relámpago aquí

Un producto publicado entra a `/errores-de-precio/` solo si cumple
TODO esto, calculado en el build (`flash_deals` en `scripts/build.py`):

1. **Precio verificado** (`price.status == "verified"`).
2. **Descuento ≥ 40% contra el precio de lista.** La lista se lee de la
   nota verificada (`Lista $X (N% OFF)`) y el % se **calcula** del precio
   actual y la lista — no se copia el % de la nota. Si el % de la nota
   difiere más de 2 puntos del calculado, la nota es inconsistente y el
   producto no entra.
3. **Verificación reciente:** `source_date` dentro de los 3 días previos
   a la verificación más reciente del catálogo (determinista: no depende
   de la fecha de la corrida, así el build es reproducible).

Orden: % OFF descendente. La home muestra un teaser con las 4 primeras
(solo si hay ofertas vigentes; si no hay, la home no promete nada).

## Proceso de verificación rápida

1. **Pista:** llega por la ronda diaria, un sondeo de precios o un aviso.
2. **Ficha en vivo:** precio actual, stock y vendedor oficial (nunca
   revendedor).
3. **Checkout (AliExpress):** el total con cupones decide, no la leyenda
   del producto.
4. **Publicación:** la oferta entra con su fecha de verificación y su
   descuento contra lista, calculado de cifras verificadas.
5. **Caducidad:** si en la siguiente verificación el precio subió o se
   acabó el stock, sale de la lista (máximo 3 días desde la verificación
   más reciente del catálogo).

## Estado (2 dic 2026)

11 ofertas vigentes al lanzar la sección (todas verificadas 2 dic 2026;
% calculado del precio actual y la lista, no copiado de la nota):
aiwa-awtwsgprob 58%, anker-soundcore-space-one 58%,
magcubic-hy320pro 56%, anker-soundcore-space-q45 51%, dreame-d15 51%,
ninja-nutri-blender-bn300 47%, ninja-pro-4-en-1-freidora-aire-5qt 47%,
anker-soundcore-boom-go-3i 44%, anker-soundcore-life-q30 44%,
huawei-watch-fit-4 43%, anker-soundcore-select-4-go 40%.
