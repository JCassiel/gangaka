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

---

## Lote 11 — G7 SE, Ultimate 2, Miyoo (verificado en vivo 3 dic 10:17–10:19, AE Env 1)

Precios de Cyber Monday (vencen hoy 19:59 CT).

- **GameSir G7 SE** (GameSir Official Store, item del catálogo **1005005708451590**): ficha MX$858.56 → **MX$768.52**; checkout MX$703.49 → **MX$615.18** (descuento MX$153.34; variante White; entrega 16–28 dic en checkout). 4.9/5 (959 reseñas), +4,000 vendidos. La nota ya NO cita precio de lista: el verificador no reportó la lista vigente de este listing y no se inventa.
- **8BitDo Ultimate 2** (8Bitdo Official Store, 1005004698856770, 2.4G con base): ficha MX$812.85 → **MX$806.04**; checkout MX$674.85 → **MX$668.04** (PJ1B7FVZ044J −MX$118 + Perks −MX$20). Lista inflada hoy MX$9,940.13 (antes $10,024.01). 4.9/5 (1,214 reseñas), +5,000 vendidos. Entrega 11–22 dic.
- **Miyoo Mini Plus** (MIYOO Official Store, 1005005215387485): **sigue sin stock** (mismo mensaje que 1 dic). Rango mostrado MX$1,201.91–1,295.90. El link de referido existe (_c3xrcZTj) pero no sirve sin stock. Sigue pendiente.

### Corrección: el verificador confundió el listing del G7 SE

El reporte decía que el listing del catálogo era el item 1005005973354168 (ficha $852.98, checkout $697.85, 28 reseñas, 156 vendidos). **Falso:** el catálogo apunta al 1005005708451590 — lo prueba la resolución del link `_mMnKWqr` (redirige a ese item) y la nota (952 reseñas, +4,000 vendidos, variante White, que coinciden con ese listing: 959 reseñas hoy). Las cifras $852.98/$697.85 son de un SEGUNDO listing oficial del mismo producto, **más caro** que el del catálogo ($768.52/$615.18). No hay cambio de listing; el catálogo ya tenía el mejor. El segundo listing queda anotado, no se carga como producto aparte (duplicado).

price_history.json: 293 → 297 observaciones (217 de precio publicado + 80 de checkout).

## Rotación de mantenimiento por importancia — 3 dic 2026

Código generado por Gemini (Neon, esfuerzo máximo) a partir del brief de Manolo y aplicado con correcciones (ver abajo). A partir de hoy la cola de `scripts/maintenance_queue.py` ya no rota todo el catálogo con la misma cadencia: los productos más importantes se revisan más seguido.

### Regla

| Segmento | Quién entra | Cadencia |
| --- | --- | --- |
| promo-por-vencer | Productos de cupones vigentes que caducan en ≤ 2 días | Urgente, siempre primero |
| top (Tier A) | Los ~30 productos más importantes | Cada 2 días |
| resto (Tier B) | Todos los demás productos | 1 vez por semana (7 días) |

Un producto entra en su tier cuando no se verificó en los últimos 2 días (top) o 7 días (resto); el límite es inclusivo: verificado hace exactamente 2 días (top) o 7 días (resto) ya entra. Sin fecha de verificación válida, entra siempre. Cada producto sale una sola vez en la cola, en su segmento de mayor prioridad, y dentro de cada tier van primero los más vencidos.

### Cómo se define el top (30)

Orden de importancia descendente, con desempate determinista:

1. El destacado del día (`featured_id`): siempre en el top.
2. Más reseñas, con `parse_rating` sobre la nota en `price["note"]`.
3. Más clics salientes (`--clicks`, API en vivo); sin clics, este criterio vale 0 para todos.
4. Mejor valor (`value_score(product, history)["total"]`, 0–100).
5. Mejor rating, solo como desempate.
6. Nombre e id ascendentes.

El valor se usa de forma defensiva: si no se puede calcular (producto sintético sin precio real), vale 0 y nunca rompe la cola.

### CLI

```bash
python3 scripts/maintenance_queue.py --limit 12
python3 scripts/maintenance_queue.py --limit 12 --clicks
python3 scripts/maintenance_queue.py --limit 12 --tier A
python3 scripts/maintenance_queue.py --limit 12 --tier B
```

`--tier A|B` filtra a top o resto; las promos por vencer se muestran siempre primero en ambos casos. La salida imprime la cadencia de cada producto (`cada 2 días`, `cada 7 días` o `urgente · vence en ≤2 días`).

### Tests

`tests/test_maintenance_queue.py` cubre: top con 3 días entra, top verificado ayer queda fuera, resto con 8 días entra, resto con 3 días queda fuera, promo por vencer sigue primera, sin duplicados, top por reseñas, top por clics, destacado siempre en el top, top por valor, límite del top por defecto en 30, límites de cadencia inclusivos y producto sin fecha de verificación. `tests/test_build.py` actualizó sus dos pruebas de cola al nuevo modelo (la de priorización y la de datos reales).

```bash
python3 -m pytest tests/test_maintenance_queue.py -v
```

### Correcciones de Manolo al aplicar el código de Gemini

1. **La nota vive en `price["note"]`, no en el nivel superior.** Gemini leía `producto.get("note")`, que en los productos reales no existe: todas las reseñas salían 0 y el top se ordenaba solo por clics y nombre. Corregido en `_nota()` (lee `price["note"]` primero).
2. **El valor sí se usa.** Gemini no llamó a `value_score` porque no conocía su firma; Manolo la verificó (`value_score(product, history) -> dict` con `"total"` 0–100) y la integró como 4.º criterio, defensivo con try/except.
3. **Formato de nota en el test de reseñas.** Gemini usaba `"4.9 (1500 reseñas)"`, pero `parse_rating` exige el formato `"4.9/5 (1500 reseñas)"`: sin el `/5` devuelve (None, None) y el test pasaba por el desempate de nombre, no por las reseñas. Corregido el formato.
4. **Tests sintéticos con `currency` y nota en `price`.** `value_score` exige `price["currency"]` y lee la nota de `price["note"]`; el helper `_producto` del test ahora los incluye como los productos reales.
5. **Las dos pruebas viejas de `tests/test_build.py`** afirmaban los tiers viejos (`radar-del-dia`, `con-clics`, `estable`): reescritas al nuevo modelo (top/resto) con `tamano_top=2` en la de priorización, y en la de datos reales el destacado (QCY MeloBuds Pro, verificado el 2 dic) queda FUERA de la cola por estar dentro de su cadencia de 2 días — eso es correcto, no un fallo.
