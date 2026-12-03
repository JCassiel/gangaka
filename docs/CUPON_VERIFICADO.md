# Sello "Cupón verificado en checkout" (G-SELL, 3 dic 2026)

## Qué es

Un cupón puede aparecer en Gangaka de tres formas, y el visitante no las
distinguía: visto en la ficha del producto, visto en la página de Cupones
de la tienda, o **aplicado de verdad en el checkout** (llegar hasta el
total a pagar, sin comprar). El sello marca solo el tercer caso:

- **En la ficha**, junto a la caja de compra: `✓ Cupón verificado en
  checkout` + código + descuento + fecha de verificación.
- **En /cupones/**, en la tarjeta del cupón: la insignia sola (el código
  y el descuento ya están en la tarjeta).

El sello **no** es una promesa de que el cupón siga aplicando mañana:
desaparece solo cuando el cupón vence (los vencidos no se muestran ni
entran en la calculadora).

## Puerta de evidencia (no se puede marcar sin probar)

El campo que manda es `verified_in: "checkout"` en `data/coupons.json`.
`validate_coupons()` (en `scripts/build.py`) rompe el build si un cupón
marcado así no cumple **las dos**:

1. `min_purchase` confirmado (no null): una verificación en checkout
   siempre establece la compra mínima — es la lección G01 de la
   auditoría ChatGPT del 3 dic 2026.
2. La `note` narra la verificación (contiene "checkout").

Para marcar un cupón nuevo como verificado hay que: llegar al checkout
en vivo con ese código, anotar el mínimo confirmado y la fecha, y
escribirlo en la nota (por ejemplo: "Verificado en checkout el 3 dic
2026 (lote 10): -$100 en pedidos mayores a $600.").

## Cupones verificados en checkout (3 dic 2026)

| Código | Descuento | Mínimo | Verificado | Vence |
|---|---|---|---|---|
| MXBF18 | −$1,700 | $10,000+ | 3 dic 2026 (lote 10) | 3 dic 19:59 CT |
| MXBF7 | −$1,000 | $6,200+ | 3 dic 2026 (lote 10) | 3 dic 19:59 CT |
| MXBF2 | −$100 | $600+ | 3 dic 2026 (lote 10) | 3 dic 19:59 CT |
| MXBF15 | −$80 | $400+ | 3 dic 2026 (lote 10) | 3 dic 19:59 CT |
| PJ1B7FVZ044J | −$118 | $665+ | 3 dic 2026 (lote 10 y 11) | 3 dic 17:59:59 |

Detalle de la evidencia: `docs/MANTENIMIENTO_2026-12-03.md` (lote 10 y
lote 11). Los 5 vencen el 3 dic: el cron `gangaka-cupones-vencidos-3dic`
(20:05) verifica que desaparezcan de /cupones/, la calculadora,
/errores-de-precio/ y las fichas. El sello es un mecanismo durable: el
próximo cupón que se verifique en checkout (por ejemplo en el 12/12 o
en Navidad) lo recibe automáticamente al marcarlo con evidencia.

## Qué NO lleva sello

- Códigos vistos solo en la ficha (`verified_in: "listing"`).
- Promos vistas solo en la página de Cupones de la tienda
  (`verified_in: "cupones-page"`, por ejemplo las de Mercado Libre).
- El cupón del artículo RG DDS (PZGJMQY0GLFY, −$995): se verificó en
  checkout el 3 dic, pero no hay ficha de ese producto — el artículo de
  noticias ya documenta la verificación y el cupón no entra en
  `coupons.json` (sus `source_products` deben ser productos del
  catálogo).

## Implementación

- `scripts/build.py`: `coupon_seal_html()` (variantes ficha/tarjeta),
  `coupons_for_product()`, `product_coupon_seal_html()`,
  `format_date_es()` ("2026-12-03" → "3 dic 2026"), puerta de
  evidencia en `validate_coupons()`, sello en `coupons_list_html()` y
  clave `coupon_seal_html` en el contexto de la ficha.
- `src/templates/product.html`: `{{{ coupon_seal_html }}}` tras el
  `{{{ buy_html }}}` de la sección de compra.
- `src/styles/main.css`: `.coupon-seal`, `.coupon-seal__badge`
  (acento del tema), `.coupon-seal__code`.
- Tests: `test_cupon_verificado_en_checkout_exige_evidencia`,
  `test_sello_cupon_verificado_en_checkout` (anclados al 3 dic 2026,
  como el resto de la suite de cupones).
