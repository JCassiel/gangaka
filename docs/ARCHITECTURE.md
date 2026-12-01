# Gangaka — Arquitectura

Documento vivo del proyecto. Si cambia una decisión, se actualiza aquí
antes que en ningún otro sitio.

## 0. Principios

- **Todo escala y se mantiene:** la misma disciplina de TrabajaIA — repo real,
  datos en JSON como contrato, build reproducible, un cambio por commit,
  documentación de cada cambio. El proyecto debe sobrevivir a cualquier
  agente: se entiende leyendo el README, no la memoria de nadie.
- **Nada inventado:** precios, links y comisiones solo existen si fueron
  verificados. Lo no verificado es `null` + `pending`, visible como
  "por verificar" en el sitio, nunca como un dato falso.
- **Sin scraping:** el seguimiento de precios usa APIs oficiales. Si una API
  no da el dato, el producto queda pendiente; no se raspa la web.

## 1. Stack

| Capa | Tecnología | Por qué |
|---|---|---|
| Sitio | Estático, HTML generado | $0 de hosting, rápido, sin backend que mantener |
| Generador | Python 3.11+ stdlib (`scripts/build.py`) | Sin dependencias; el build corre en cualquier lado |
| Datos | JSON en `data/` (indent=2, sort_keys, trailing newline) | Legible, versionable, el contrato del proyecto |
| Validación | JSON Schema + reglas propias en `build.py` | El build falla antes de publicar un dato malo |
| Tests | pytest (`tests/`) | Funciones puras + reglas de datos + build completo |
| Hosting | Cloudflare Pages (pendiente: dominio en compra) | Gratis, mismo playbook que TrabajaIA |
| Tasas | ExchangeRate-API, `data/rates.json` (18 monedas) | Actualización diaria por `scripts/update_rates.py` |

## 2. Secciones: subdirectorios, no subdominios (SEO)

El hub vive en un solo dominio, **gangaka.com**, con un subdirectorio por
nicho:

- `/` — home: hero, los dos nichos, ofertas con precio verificado.
- `/tech/` — tecnología (piloto): handhelds, consolas, juegos, audio, PC.
- `/fitness/` — deporte y fitness: suplementos, equipo, wearables.
- `/producto/<slug>/` — ficha de cada producto (precio, historial, tiendas).

**Por qué subdirectorios:** Google trata cada subdominio como un sitio
separado que debe construir autoridad desde cero; los subdirectorios
comparten la autoridad del dominio. Cada sección tiene su identidad y su
contenido, pero la autoridad se acumula en un solo dominio. Un nicho solo
merece su propio subdominio/dominio cuando lo desborda (tráfico y contenido
propio sostenido).

## 3. Modelo de datos

- `data/site.json` — nombre, dominio, h1, subtítulo, contacto.
- `data/products.json` — lista de productos. Cada uno: `id` (slug),
  `name`, `niche` (`tech` | `fitness`), `category` (`handhelds` | `juegos` |
  `audio` | `pc-hardware` — las categorías de fitness se agregan cuando el
  nicho arranque), `price` (`amount` | `min`/`max` para rangos, `currency`,
  `status` `verified` | `pending`, `source`, `source_date`, `note`),
  `stores` (ids de tiendas donde se consigue), `links` (url de afiliado
  por tienda, o `null` si está pendiente).
- `data/stores.json` — los 4 programas: `amazon-mx`, `amazon-us`,
  `mercadolibre-mx`, `aliexpress`. Cada uno: comisión verificada, cookie,
  países, requisitos, `referral_url` (`null` hasta recogerlo del navegador
  de Cassiel) y `how_to_collect`.
- `data/price_history.json` — observaciones de precio: `product_id`,
  `date`, `store`, `amount`, `currency`, `source`. Append-only: el sondeo
  diario agrega filas, nunca reescribe el pasado. El build calcula el
  mínimo histórico por producto desde aquí.
- `data/rates.json` — tasas base USD (18 monedas), fecha y fuente.

Detalle de campos en `docs/DATA_SCHEMA.md`.

## 4. Precios: USD + moneda local, detección de país

**El problema:** un visitante de Colombia no debe leer un precio en MXN
como si fueran pesos colombianos, y un bare `$` sin moneda es ambiguo.

**La solución (misma técnica que TrabajaIA):**

1. El precio se guarda y se muestra en su moneda original (`$18,904 MXN`).
2. El build calcula el equivalente en **USD** y lo muestra junto al precio
   (`≈ $961 USD`).
3. El JS (`src/templates/main.js`) detecta la moneda local del visitante
   por **zona horaria IANA + idioma del navegador** (`Intl` +
   `navigator.language`), sin IP, sin backend y sin cookies, y agrega el
   equivalente local (`≈ $3,900,000 COP`) usando las tasas de
   `data/rates.json` incrustadas en la página. Sin JS, solo se ven el
   precio original y el USD.

**Español neutro** en todo el sitio: nada de modismos mexicanos. Los
precios se muestran con formato `es-MX` (`$18,904`) por convención, pero
los textos no usan jerga local.

## 5. Seguimiento de precios (historial + mínimo histórico)

- **Fuentes oficiales, por tienda:**
  - Mercado Libre: API pública (sin clave para datos públicos).
  - AliExpress: Portals Affiliate API (necesita la clave API de Cassiel).
  - Amazon: PA-API (necesita cuenta Associates en buen estado; solo
    precio actual → el historial se construye sondeando a diario).
- **Sondeo diario** (cron, por construir): por cada producto con tienda
  activa, consulta el precio actual y agrega una fila a
  `data/price_history.json`. Nunca reescribe filas viejas.
- **Lo que muestra el sitio por producto:** precio actual, **mínimo
  histórico** (desde las observaciones), número de observaciones y fecha
  de la primera. Cuando haya suficiente historial: badge "mínimo
  histórico" y, más adelante, alertas de bajada de precio.
- **Productos sin API** (p. ej. usados de Facebook Marketplace): no se
  sondean; su precio es una referencia verificada manualmente con fecha
  y fuente, y se marca como tal. Nunca se presentan como oferta de tienda.

## 6. Monetización (links de referido)

- Cada ficha muestra botones de compra **solo** con links reales. Sin
  link, la ficha dice "Enlaces de compra próximamente" — el precio ya
  verificado no se esconde por falta de link.
- Divulgación de afiliados en el pie de cada página (lo exigen Amazon y
  Mercado Libre): "si compras por un enlace de Gangaka, el sitio puede
  recibir una comisión sin costo extra para ti".
- Los botones llevan `rel="sponsored nofollow"`.
- Estado de cada programa en `docs/REFERIDOS.md`.

## 7. Límites conocidos (andamiaje inicial)

- Sin repo en GitHub, sin deploy, sin dominio activo (compra en curso).
- Sin imágenes de producto: solo se usarán las oficiales de la API del
  marketplace, nunca hotlink genérico. Las fichas no llevan imagen hasta
  que exista ese pipeline.
- Sin `og-image.jpg`: la plantilla lo incluye solo si el archivo existe.
- Sin blog todavía (sección `/guias/` o `/blog/` cuando el piloto tech
  tenga tracción; mismo motor que el blog de TrabajaIA si se decide).
- Sin sondeo diario todavía: `price_history.json` arranca con las
  observaciones manuales de la lista semilla.
- `build.py` es mínimo (~600 líneas): sin paginación de nicho, sin
  búsqueda, sin filtros. Esas piezas llegan cuando el catálogo lo pida.
- Un solo CSS, JSON como base de datos (igual que TrabajaIA en Fase A).
  Si el catálogo pasa de ~200 productos, evaluar DuckDB + Prefect como
  en `FASE_B_DISENO.md` de TrabajaIA.
