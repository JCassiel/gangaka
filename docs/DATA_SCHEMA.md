# Gangaka — Esquema de datos

## Convenciones

- Todos los JSON de `data/` son **listas de nivel superior** (salvo
  `site.json` y `rates.json`, que son objetos), con `indent=2`,
  `sort_keys=True` y salto de línea final.
- Los ids son slugs: `^[a-z0-9]+(?:-[a-z0-9]+)*$`.
- Las fechas son `YYYY-MM-DD`.
- Las monedas son códigos ISO 4217 (`MXN`, `USD`, `COP`…).

## data/products.json

| Campo | Tipo | Reglas |
|---|---|---|
| `id` | string | Slug único. Es la URL: `/producto/<id>/`. |
| `name` | string | Nombre visible, en español neutro. |
| `niche` | string | `tech` o `fitness`. |
| `category` | string | Tech: `handhelds`, `juegos`, `audio`, `pc-hardware`, `cocina`, `hogar-inteligente`. Fitness: `suplementos`, `equipo`, `wearables`. |
| `price.amount` | number \| null | Precio único verificado. `null` si es rango o pendiente. |
| `price.checkout_min` / `price.checkout_max` | number \| null | Rango del precio final verificado en checkout (con envío, tras cupones): solo AliExpress, donde el total varía por cuenta. `null` en el resto. Si uno existe, el otro también; `checkout_min` ≤ `checkout_max`. Valores verificados 1 dic 2026: Thor Base MX$6,612.56–7,632.56, Thor Max MX$9,156.64–10,876.64. |
| `price.min` / `price.max` | number \| null | Rango verificado (p. ej. usadas con precios distintos). |
| `price.currency` | string | Moneda del precio (`MXN`, `USD`…). |
| `price.status` | string | `verified` (con fuente y fecha) o `pending` (sin precio). |
| `price.source` | string \| null | Dónde se verificó ("ASUS.com (precio de lista)", "Compra de Cassiel en Amazon MX"…). Obligatorio si `verified`. |
| `price.source_date` | string \| null | Fecha de verificación `YYYY-MM-DD`. Obligatoria si `verified`. |
| `price.note` | string | Contexto honesto (umbral de Cassiel, "precio de su propia venta", "mejor efectivo visto"…). |
| `stores` | string[] | Ids de `stores.json` donde se consigue. Cada uno debe tener entrada en `links` (aunque sea `null`). |
| `links` | objeto | `{store_id: url \| null}`. `null` = link pendiente de recoger del navegador de Cassiel. Nunca inventar una URL. |
| `external_ids` | objeto | Opcional. `{store_id: id}`. Id del anuncio/producto en la tienda para el sondeo diario por API (`mercadolibre-mx`: `MLM...`, `aliexpress`: id numérico del producto). Sin él, esa tienda no se sondea aunque tenga link. Ver `docs/PLAN_POLLING_PRECIOS.md`. |
| `image` | string \| null | Foto real del producto, sacada de su listing oficial: `src/assets/productos/<id>.jpg`, **JPEG 1200×900 (4:3), calidad 85, sin EXIF**. `null` = foto pendiente (ver `data/pending_photos.json`). Nunca una foto genérica de stock ni generada. |

**Fotos de producto (estándar 1200×900):**

- La ficha muestra la foto arriba, `<img src="/productos/<id>.jpg" alt="<nombre>" width="1200" height="900">`, y la usa como `og:image` (1200×900). El build copia `src/assets/productos/*.jpg` al sitio.
- Regla: un producto publicado (con link activo) debe tener `image` no nulo **o** estar registrado en `data/pending_photos.json` con su motivo y su `listing_url`; el test `test_product_images.py` lo exige. Si `image` está puesto, el archivo debe existir y medir 1200×900 o el build falla.
- Para estandarizar una foto descargada del listing: `python3 scripts/standardize_product_image.py <imagen-origen> <product-id>` (recorta al centro a 4:3, redimensiona a 1200×900, JPEG q85 sin EXIF, y verifica las dimensiones). Después: poner `"image": "<id>.jpg"` en `products.json` y quitar la entrada en `data/pending_photos.json`.
- Nota: el build **no** copia `src/assets/blog/` al sitio (las fotos de los posts aún no se renderizan); solo `src/assets/productos/` se copia.

**Reglas de calidad (las hace cumplir `build.py`, el build falla si se
rompen):**

- `verified` exige precio (único o rango) + fuente + fecha válida.
- `pending` prohíbe cualquier precio (ni `amount`, ni `min`, ni `max`).
- Rango con `min > max` es error.
- Todo link debe ser `https://` o `null`.

## data/stores.json

| Campo | Tipo | Reglas |
|---|---|---|
| `id` | string | `amazon-mx`, `amazon-us`, `mercadolibre-mx`, `aliexpress`. |
| `name` | string | Nombre visible del programa. |
| `commission` | string | Texto de la comisión **verificada** (con tope y condiciones). |
| `cookie` | string | Duración de la cookie del programa. |
| `countries` | string[] | Países que cubre (`MX`, `LATAM`…). |
| `requirements` | string | Requisitos para cobrar (ventas mínimas, fiscal, W-8BEN…). |
| `program_url` | string | URL pública del programa (no es link de referido). |
| `referral_url` | string \| null | Link de referido de Cassiel. `null` hasta recogerlo. |
| `status` | string | `pending-link` (sin link) o `active` (con link). `active` sin link es error. |
| `how_to_collect` | string | De dónde se recoge el link (navegador de Cassiel). |

## data/price_history.json

Append-only. Una fila por observación:

| Campo | Tipo | Reglas |
|---|---|---|
| `product_id` | string | Debe existir en `products.json`. |
| `date` | string | `YYYY-MM-DD` de la observación. |
| `store` | string | Id de tienda, o `facebook-marketplace` para referencias manuales de usados. |
| `amount` | number | Precio observado, mayor que 0. |
| `currency` | string | Moneda de la observación. |
| `source` | string | `verificacion-manual`, `polling-ml-api` (sondeo diario ML), `polling-aliexpress-api` (sondeo diario AliExpress) o `polling-amazon-paapi` (futuro; hoy bloqueada). |

**Moneda de las filas de sondeo:** la fila se guarda en la moneda del
producto, para que el mínimo histórico y el sparkline la cuenten (el build
solo cuenta observaciones en la moneda del producto). Mercado Libre ya
cotiza en MXN; AliExpress cotiza en USD y el script convierte con
`data/rates.json` antes de guardar. Ver `scripts/poll_prices.py`.

El build calcula el mínimo histórico por producto desde estas filas (misma
moneda que el precio del producto).

## data/rates.json

```json
{"base": "USD", "date": "2026-12-01",
 "rates": {"MXN": 19.66, "...": 0},
 "source": "ExchangeRate-API (open.er-api.com)"}
```

18 monedas. Se actualiza a diario con `scripts/update_rates.py`. Si la
descarga falla, se conserva el archivo de ayer y el build sigue con esas
tasas (con warning).

## data/site.json

`domain`, `site_name`, `h1`, `subtitle`, `tagline`, `language`,
`contact_email`, `updated_note`.
