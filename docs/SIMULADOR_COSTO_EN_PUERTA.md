# Simulador de costo en puerta (auditoría Gemini Top 7, 3 dic 2026)

Página `/simulador-costo-en-puerta/`: lo que paga de verdad el comprador
en México por un producto puesto en su casa.

## Qué es el costo en puerta

```
costo en puerta = precio de ficha + envío + impuestos − descuentos verificados
```

Solo cifras verificadas en vivo o ya registradas en `data/products.json`.
Nunca se inventan envíos, impuestos ni cupones. Donde no hay dato, la
página dice «No verificado» con el motivo.

## Fuentes de cada cifra (por producto)

| Línea | Fuente | Notas |
|---|---|---|
| Precio de ficha | `price.amount` (verificado, con `source_date`) | Todos los productos publicables están en MXN. |
| Envío + impuestos (AliExpress) | `checkout_max − ficha` | El total de checkout verificado ya incluye envío e impuestos. Los datos no separan ambos conceptos, así que van juntos en una sola línea y la página lo dice. |
| Descuentos (AliExpress) | `checkout_max − checkout_min` | Descuentos del vendedor + cupones + Perks vigentes el día de la verificación. |
| Total en puerta (AliExpress) | `checkout_min – checkout_max` | Rango: el mínimo con los cupones de ese día, el máximo sin cupones. |
| Envío (Mercado Libre) | «envío gratis» en la nota verificada del producto | 89 de 90 fichas de ML lo confirman en su nota; la décima (kettlebell 12 kg) no, y queda como «No verificado». |
| Total en puerta (Mercado Libre) | `price.amount` | En ML México el precio publicado ya incluye IVA: no se suma nada en checkout. |
| Fecha de verificación | `price.source_date` | Se muestra en la tabla y en el resultado del simulador. |

## Conteos (3 dic 2026, catálogo real)

- 170 productos publicables con precio verificado.
- **169 con costo en puerta verificado** (76 con rango de checkout de
  AliExpress + 93 con envío gratis confirmado en Mercado Libre, incluidas
  las fichas multi-tienda cuya primera tienda es ML).
- **1 sin dato suficiente:** `kettlebell-12kg-hierro` (ML; su nota no
  confirma envío gratis).
- **38 productos con el mínimo logrado con cupones vencidos:** su nota
  menciona MXBF o PJ1B7FVZ044J y el ahorro es mayor que cero. Esos cupones
  del Cyber Monday vencieron el 3 dic 2026 (MXBF a las 19:59 CT;
  PJ1B7FVZ044J a las 17:59 CT), así que el mínimo del rango ya puede no
  aplicar hoy. La página lo advierte en general y el simulador lo avisa
  por producto.

## Invariantes (testeadas en `tests/test_simulador_costo.py`)

- Para todo producto con costo verificado:
  `ficha + envío_impuestos − descuentos == total_min` (redondeo a 2 decimales).
- `envio_impuestos >= 0`, `descuentos >= 0`, `total_min <= total_max`,
  `total_min > 0`, moneda siempre MXN.
- El Meli Dólar es crédito, no descuento: el total de ML es el precio de
  ficha (p. ej. FreeClip: ficha MX$1,925, no MX$1,910).

## Estructura

- `scripts/build.py`: `door_cost(product, stores_by_id)` (desglose por
  producto), `door_cost_rows_html(items)` (tabla ordenada por costo
  ascendente; sin dato al final), página `/simulador-costo-en-puerta/`
  en `build_site()` con lastmod = fecha más reciente de los productos
  publicables, enlace en menú y pie, y enlace en cada ficha
  (`?producto=<id>` preselecciona el producto).
- `src/templates/simulador-costo-en-puerta.html`: hero con conteos y
  aviso de cupones vencidos, simulador (selector + JSON embebido),
  tabla de todo el catálogo, metodología.
- `src/templates/main.js`: `doorCostBreakdown(item)` (lógica pura,
  `window.__gangakaDoorCost`) + `initDoorCost()` (selector por tienda,
  preselección por `?producto=`, render con `textContent`).
- `tests/test_simulador_costo.py` + `tests/fixtures/door_cost.js`
  (harness Node).

## Lo que NO hace (a propósito)

- No toca el medidor de Valor ni el índice de descuento real.
- No separa envío de impuestos en AliExpress (los datos no lo permiten).
- No aplica cupones de `data/coupons.json`: los descuentos ya están
  dentro del total de checkout verificado, y los cupones vigentes se
  consultan en `/cupones/`.
- No estima nada: un producto sin dato muestra el motivo, no un total
  aproximado.
