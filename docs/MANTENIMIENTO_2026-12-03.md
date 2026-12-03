# Mantenimiento 2026-12-03 — Lote 10

Verificación en vivo 3 dic 02:22–02:26 (Env 1, AliExpress, hasta pantalla de
confirmación, SIN comprar). Segmento `promo-por-vencer` de
`scripts/maintenance_queue.py` + Radar del día.

## Resultado: 5/5 verificados, 0 rotos

Los 4 cupones MXBF siguen aplicando y vencen hoy 3 dic 19:59 CT. En los 5 casos
el total en checkout quedó por debajo del mínimo guardado.

| Producto | Ficha antes → hoy | Checkout antes → hoy | Cupón |
|---|---|---|---|
| AYN Thor Max | $10,616.98 → **$10,534.90** | $9,156.64 → **$9,072.54** | MXBF18 −$1,700 en >$10,000 ✓ |
| AYN Thor Base | $7,372.90 → **$7,314.90** | $6,612.56 → **$6,552.54** | MXBF7 −$1,000 en >$6,200 ✓ |
| UGREEN Caja SSD M.2 20Gbps | $623.90 → **$617.90** | $483.81 → **$477.98** | MXBF2 −$100 en >$600 ✓ |
| 8BitDo Ultimate 2C | $418.09 → **$414.60** | $338.09 (estimación) → **$314.60 verificado** | MXBF15 −$80 en >$400 ✓ |
| Magcubic HY300 Pro | $669.90 → **$670.90** | $712.09 → **$711.58** | Código de cuenta PJ1B7FVZ044J −$118 en >$665 ✓ |

Mínimos de cupón confirmados en checkout (lo que pedía el fix G01): MXBF18
>$10,000, MXBF7 >$6,200, MXBF2 >$600, MXBF15 >$400.

## Detalles por producto

- **Thor Max** (AYN Official Store, 1005010724920508): subtotal $10,534.90
  (antes $11,089.37) − MXBF18 $1,700 − Perks $20 + envío $257.64 = $9,072.54.
  Entrega 18 dic–1 ene.
- **Thor Base** (misma ficha): subtotal $7,314.90 (antes $7,699.89) − MXBF7
  $1,000 − Perks $20 + envío $257.64 = $6,552.54. Entrega 18 dic–1 ene.
- **UGREEN Caja SSD**: subtotal $617.90 (antes $1,065.34) − descuento del
  vendedor $19.92 − MXBF2 $100 − Perks $20, envío gratis = $477.98.
  Entrega 20–31 dic.
- **8BitDo Ultimate 2C** (8Bitdo Official Store, 1005005470604431): subtotal
  $414.60 (antes $1,394.21) − MXBF15 $80 − Perks $20, envío gratis =
  $314.60. El checkout ya no es estimación: verificado hoy. Entrega 13–22 dic.
- **Magcubic HY300 Pro** (Radar del día, Magcubic Projectors Store,
  1005012326042028): ficha $670.90 (lista $2,233.74, 70% OFF) − código de
  cuenta PJ1B7FVZ044J $118 (vigente hasta 3 dic 17:59:59 según AE) − Perks
  $20 + impuestos $178.68 = $711.58. El código de cuenta es mejor que MXBF2
  ($100) o MXBF15 ($80). Solo quedan 3 unidades. Entrega 6–14 dic.

## Efecto colateral: cambia el Radar del día

El Magcubic subió $1.00 sobre su mínimo ($670.90 vs $669.90) y su Valor bajó
de 88 a 84 (34/50 precio + 25 descuento + 25 calidad). El nuevo destacado es
el **QCY MeloBuds Pro** (Valor 88, 64.86% OFF). El Top 5 no cambia de orden
(Magcubic sigue #1 con 69.97% real), pero su sección en el post se actualizó
a las cifras de hoy ($670.90, lista $2,233.74, checkout $711.58–849.58).

## Pendiente

- 20:05: el cron `gangaka-cupones-vencidos-3dic` verifica que MXBF18/MXBF7/
  MXBF2/MXBF15 desaparezcan de /cupones/, la calculadora, /errores-de-precio/
  y las fichas tras vencer a las 19:59 CT. Tras el vencimiento, los checkout
  de Thor Max/Base, UGREEN y 8BitDo subirán (sin cupón) y habrá que
  re-verificarlos en el siguiente lote.
- El código de cuenta del Magcubic (PJ1B7FVZ044J) también vence hoy.

price_history.json: 270 → 280 observaciones (208 de precio publicado + 72 de
checkout).
