# Brief v3 — Rediseño "El Radar" de Gangaka (para Gemini Neon en Alto)

> Rediseño visual de la v2 aplicada (ver §2) hacia la identidad "El
> Radar", definida en `docs/IDENTIDAD_EL_RADAR.md`. Modifica las
> plantillas y el CSS existentes, no los reescribas desde cero:
> conserva la lógica del generador (`scripts/build.py`) y el contrato
> de datos (`docs/DATA_SCHEMA.md`). El objetivo es que el sitio deje
> de parecerse a un portal genérico y tenga identidad propia: oscuro,
> preciso, con el historial de precios como protagonista. Sin inventar
> un solo dato.

Eres un desarrollador senior con 20 años de experiencia construyendo
productos web mantenibles, y un diseñador de producto con criterio
editorial. Tu trabajo es producir la v3 visual/UX del sitio descrito
abajo, a partir del código v2 adjunto. Lee primero `README.md`,
`docs/ARCHITECTURE.md`, `docs/DATA_SCHEMA.md` y
`docs/IDENTIDAD_EL_RADAR.md`, y luego los cinco archivos de `data/` y
las plantillas v2. No improvises datos, links, precios ni textos:
todo el contenido real está en `data/`.

## 1. Producto

Hub de ofertas de **tecnología** y **deporte y fitness** para **toda
Latinoamérica**, monetizado con links de referidos de Amazon (MX + US),
AliExpress (global) y Mercado Libre (MX). Dominio: **gangaka.com** (en
vivo desde el 1 dic 2026). Público: gente hispanohablante en toda
Latinoamérica que busca ofertas reales de tecnología y de deporte/fitness
y quiere saber si el precio de hoy es bueno o no, comparado con el
historial.

El sitio muestra productos con precio **verificado** (contra la tienda o
una compra/venta real), con **historial de precios y mínimo histórico**,
y botones de compra solo cuando existe un link de referido real. Todo el
texto visible en español neutro (nada de modismos mexicanos).

**Identidad (decidida por el dueño, 1 dic 2026): "El Radar".** Gangaka
no es una tienda, es un radar de precios: oscuro, preciso, en vivo. La
competencia (Chollometro, Promodescuentos, Slickdeals, Picodi) usa la
misma plantilla de tarjetas con solo el color cambiado; Gangaka hace lo
contrario: pocas decisiones, pero propias, y convierte su único
diferenciador real —el historial de precios con mínimo histórico— en el
elemento visual protagonista. El visitante debe entender en 3 segundos:
qué producto es, cuánto cuesta, si es buen momento para comprarlo y
dónde comprarlo. El gráfico de precio es la imagen de marca.

## 2. Estado actual del repo (v2 aplicada y desplegada — no la reescribas, léela)

- **Repo** `~/workspace/gangaka/`, público en
  https://github.com/JCassiel/gangaka (HEAD `d90d261`, 1 dic 2026).
  **Desplegado en vivo en https://gangaka.com/** (Cloudflare Pages,
  deploy `59904324`; www con CNAME + regla 301 al ápice).
- **Datos:** `data/` en JSON (indent=2, sort_keys, trailing newline).
  - `data/site.json` — `site_name`: "Gangaka", `domain`:
    "gangaka.com", `h1`: "Ofertas de tecnología y deporte para
    Latinoamérica", `subtitle`: "Ofertas verificadas de tecnología y
    deporte y fitness, con seguimiento real de precios y enlaces de
    compra para toda Latinoamérica.", `tagline` igual al H1,
    `language`: "es-MX", `contact_email`:
    "cassiel.rom@gmail.com", `updated_note`: "Precios verificados
    contra la tienda o contra una compra o venta real, con fuente y
    fecha visibles en cada ficha."
  - `data/products.json` — **18 productos**, todos del nicho `tech`
    (piloto). Categorías: `handhelds`, `juegos`, `audio`, `pc-hardware`.
    **11 con precio verificado, 7 pendientes** (`price.status`:
    `"pending"`, precio en `null`). El nicho `fitness` tiene **0
    productos todavía**. Cada producto: `id` (slug, es la URL
    `/producto/<id>/`), `name`, `niche` (`tech` | `fitness`),
    `category`, `price` (`amount` o `min`/`max` para rangos, `currency`,
    `status` `verified` | `pending`, `source`, `source_date`, `note`),
    `stores` (ids de tiendas) y `links` (`{store_id: url | null}`).
    **Hoy todos los `links` de producto están en `null`**: los links
    por producto aún no se han recogido; las fichas muestran el aviso
    de "Enlaces de compra próximamente".
  - `data/stores.json` — **4 programas**: `amazon-mx` **activo** (tag
    `gangaka-20`, link general
    `https://www.amazon.com.mx/?tag=gangaka-20`; el sitio
    gangaka.com está registrado en la cuenta; ⚠️ información fiscal
    incompleta, pagos bloqueados hasta que el dueño la complete),
    `aliexpress` **activo** (link general
    `https://s.click.aliexpress.com/e/_c3Z6j9mH`), `mercadolibre-mx`
    **activo** (link de perfil, sin link general de home: los links
    son por producto), `amazon-us` **pendiente** (sin verificar; el
    dueño lo revisa). Cada uno trae `commission`, `cookie`,
    `countries`, `requirements`, `program_url` y `how_to_collect`.
  - `data/price_history.json` — **12 observaciones** (append-only:
    `product_id`, `date`, `store`, `amount`, `currency`, `source`).
    El build calcula el mínimo histórico por producto desde aquí, en
    la misma moneda que el precio del producto.
  - `data/rates.json` — tasas base USD, **18 monedas**, fecha
    `2026-12-01`, fuente ExchangeRate-API (open.er-api.com). Se
    actualiza a diario con `scripts/update_rates.py`.
  - `data/schemas/` — JSON Schema de productos y tiendas.
- **Generador:** `scripts/build.py` (~600 líneas, Python 3.11, **solo
  stdlib**, sin dependencias). Motor de plantillas mínimo propio:
  `{{ token }}` escapado en HTML, `{{{ token }}}` en crudo; **falla si
  queda un token sin resolver**. Valida esquema + reglas de calidad
  (verificado exige precio + fuente + fecha; pendiente prohíbe
  cualquier precio; rango con `min > max` es error; todo link debe ser
  `https://` o `null`). Funciones puras: `slugify`, `format_money`
  (`$18,904 MXN`), `to_usd`, `price_history_stats` (mínimo histórico),
  `price_html`, `history_html`, `buy_html`, `product_jsonld`.
  Escritura atómica (temp + swap) y CLI `python3 scripts/build.py`
  / `--check` (solo valida, no escribe) / `--out DIR`.
- **Páginas que genera (21 en total):** `index.html` (home) +
  `/tech/index.html` + `/fitness/index.html` + **18 fichas**
  `/producto/<slug>/index.html` + `sitemap.xml` + `robots.txt`. Copia
  a `site/`: `main.css`, `main.js`, `favicon.svg` y `og-image.jpg`
  solo si existe (hoy **no existe** `og-image.jpg`).
- **Tests:** `tests/test_build.py` — **16 tests en verde**
  (`python3 -m pytest -q`): funciones puras, validación de esquema,
  reglas de datos (precios verificados coinciden con la semilla,
  ningún link inventado, slugs únicos) y build completo
  (`test_build_genera_21_paginas_y_sitemap`, que hoy exige el texto
  "11 con precio verificado" en la home: **la home v3 debe seguir
  mostrando ese texto**).
- **Plantillas v2** (`src/templates/`, tokens `{{ }}` / `{{{ }}}`):
  - `base.html` — doctype, `lang="{{ language }}"`, head con SEO
    (title, description, canonical `https://gangaka.com…`, Open Graph,
    Twitter card, `theme-color`, CSS con `?v={{ css_version }}`),
    skip-link, `{{{ header_html }}}`, contenido,
    `{{{ footer_html }}}`, `<script src="/main.js">` y
    `<script id="rates-data" type="application/json">` con las tasas.
    El `theme-color` actual es de la v2 (azul marino): **debe pasar a
    `#0E1513`**.
  - `index.html` — héroe con `{{ h1 }}`, `{{ subtitle }}`,
    contadores calculados (`{{ products_verified }}` ofertas con
    precio verificado · `{{ products_total }}` productos seguidos ·
    `{{ stores_count }}` tiendas), 2 CTA (`/tech/` y `/fitness/`),
    sección "Dos nichos, un solo criterio" (tarjetas de nicho con
    conteo), sección de ofertas con precio verificado (tarjetas) y
    nota de frescura.
  - `niche.html` — título y descripción del nicho, conteo,
    `{{{ empty_state }}}` (para fitness: "Este nicho se está armando:
    los primeros productos con precio verificado llegan pronto") y
    rejilla de tarjetas.
  - `product.html` — breadcrumb (Inicio · nicho), `{{ name }}`,
    categoría, caja de precio (`{{{ price_html }}}` +
    `{{{ history_html }}}`), `{{{ buy_html }}}` y notas ("Lo que
    sabemos de este producto": `{{ price_note }}` y fuente con
    fecha). La v2 trae un hueco de imagen honesto ("Imagen oficial
    pendiente del pipeline de APIs de tiendas"): **consérvalo como
    bloque neutro, sin inventar imagen**.
  - `partials/header.html` — marca "G Gangaka" + nav: Inicio /
    Tecnología / Deporte y fitness (con clase `nav-active`).
  - `partials/footer.html` — marca, `updated_note`, nav del pie,
    nota de monetización ("Enlaces de afiliados: si compras por un
    enlace de Gangaka, el sitio puede recibir una comisión sin costo
    extra para ti."), disclaimer de verificación de precios y
    contacto.
  - `partials/product_card.html` — nombre con enlace a la ficha,
    categoría, `{{{ price_html }}}`, `{{{ history_html }}}`,
    `{{{ cta_html }}}`.
  - `main.js` — muestra el equivalente en moneda local junto a cada
    precio: detecta la moneda por **zona horaria IANA + idioma del
    navegador** (`Intl` + `navigator.language`), sin IP, sin backend,
    sin cookies; lee las tasas de `#rates-data`. Sin JS, solo se ven
    el precio original y el USD.
- **CSS v2** (`src/styles/main.css`, un solo archivo, sin frameworks,
  tipografía del sistema): paleta azul marino `#0d2137` / verde
  `#22c55e`. Diseño correcto pero genérico: parece un portal, no un
  radar de precios. **Ese es el problema que resuelve esta v3.**
- **Assets:** solo `src/assets/favicon.svg` (marca "G" verde sobre azul
  marino — **debe cambiar a la identidad El Radar**: lima sobre
  `#0E1513`). Sin imágenes de producto. Sin `og-image.jpg`.
- **Qué genera cada pieza hoy (comportamiento a conservar):**
  - `price_html`: si `pending` → "Precio por verificar" (sin cifra);
    si verificado → precio en su moneda original (`$18,904 MXN`) +
    equivalente USD en el build (`≈ $961 USD`) + gancho
    `data-price-amount` / `data-price-currency` para el JS de moneda
    local. Rangos se muestran `min–max`.
  - `history_html`: "Mínimo histórico: $X · N observación(es) desde
    AAAA-MM-DD" (solo si hay observaciones en la misma moneda; si no,
    no se muestra nada).
  - `buy_html`: botones "Comprar en <tienda>" solo con links reales,
    con `rel="sponsored nofollow"`; si no hay ninguno (hoy: todos los
    productos) → "Enlaces de compra próximamente. Los links de
    referido de este producto se están recogiendo de las cuentas de
    Cassiel; el precio ya está verificado, el botón llega cuando el
    link exista."
  - `product_jsonld`: JSON-LD `Product` con `offers` solo si el
    precio está verificado (nunca con precio inventado).

## 3. Objetivo de la v3

Que Gangaka se vea como **un radar de precios con marca propia**,
inconfundible a primera vista, donde el historial mande en el diseño:

- **Home con radar:** el héroe es el "radar" del producto del día
  (ver §4): línea de precio dibujándose, mínimo histórico señalado,
  veredicto en una frase con cifras reales. Debajo, los dos nichos
  como puertas de entrada y las ofertas con precio verificado.
- **Tarjeta de producto** que responda en 3 segundos: nombre, nicho /
  categoría, precio grande en su moneda + USD, **sparkline SVG del
  historial con el mínimo marcado**, badge "Mínimo histórico" cuando
  el precio actual sea el mínimo y "Buen precio" cuando esté cerca, y
  estado honesto cuando el precio esté pendiente ("Precio por
  verificar", sin cifra inventada).
- **Ficha de producto** que venda la decisión: precio grande, mínimo
  histórico visible con contexto (nº de observaciones y desde cuándo),
  sparkline grande del historial, fuente y fecha de verificación, nota
  honesta del producto y botones de compra (o el aviso de
  "próximamente" mientras no haya links).
- **Dos nichos con identidad propia** dentro de la misma marca oscura:
  tech (piloto, con contenido) y fitness (en armado, con estado vacío
  digno, no una página rota ni vacía).
- **Confianza:** la verificación es el diferencial. Fuente, fecha,
  nº de observaciones y disclaimer siempre visibles, sin esconderlos
  en letra pequeña.
- **Toda Latinoamérica:** español neutro, precios siempre con moneda
  explícita (nunca un `$` pelado), y el equivalente local del
  visitante visible junto a cada precio.

## 4. Diseño — "El Radar" (obligatorio, ver `docs/IDENTIDAD_EL_RADAR.md`)

- **Tokens (usar tal cual):** fondo `#0E1513` · superficie `#141D19`
  · tinta crema `#F2EFE6` · tinta secundaria `#A8B5AC` · línea
  `rgba(242,239,230,0.14)` · acento lima `#C8F542` (mínimos y caídas)
  · alerta coral `#FF5C38` (subidas / "no compres aún"). **Toda la
  página es oscura; no hay modo claro.** `theme-color: #0E1513`.
- **Tipografía (Google Fonts, 2 familias variables, `display=swap`,
  con fallback de sistema):** Space Grotesk (500/700) para titulares
  y UI, tracking -0,03em en titulares; IBM Plex Mono (400/600) para
  precios, fechas y etiquetas de datos; etiquetas en mayúscula con
  tracking +0,15em. **Nada de Inter/Roboto como fuente principal.**
- **Sin frameworks, sin CDNs salvo Google Fonts**, sin trackers. Un
  solo `main.css` con los tokens en `:root`.
- **Responsive (móvil primero):** tarjetas en 1 columna en móvil, 2–3
  en escritorio. El precio, el badge y el sparkline deben leerse bien
  en móvil sin hacer zoom. El héroe se apila en móvil.
- **Sin emojis en la interfaz.** Sin imágenes de producto (no existen
  todavía; no inventes placeholders con imágenes genéricas ni
  hotlinks). La identidad se construye con tipografía, color,
  sparklines y jerarquía, no con fotos.
- **El sparkline (pieza central):** línea SVG del historial de
  precios del producto, con el punto de mínimo histórico marcado en
  lima `#C8F542` y el precio actual como último punto. Solo existe
  cuando hay observaciones reales; sin historial, no hay línea (nunca
  inventada). La línea se dibuja al cargar con CSS
  (`stroke-dashoffset`), respetando `prefers-reduced-motion`.
  **Tú defines el SVG que esperas; Manolo lo genera en `build.py`
  (ver §6).**
- **Un solo momento de movimiento:** reveal escalonado de las
  tarjetas al cargar + el sparkline dibujándose. Nada más. Solo
  `transform` y `opacity` (150–300ms).
- **Tarjeta de producto:**
  - Nombre (enlace a la ficha), categoría y nicho (etiqueta mono
    mayúscula, p. ej. "TECH · HANDHELDS").
  - Precio grande en mono en su moneda original con etiqueta de
    moneda explícita (`$18,904 MXN`); equivalente USD en segundo
    plano (`≈ $961 USD`); el JS añade el equivalente local del
    visitante.
  - Sparkline con mínimo marcado (si hay historial). Badge
    **"Mínimo histórico"** (lima) cuando el precio actual sea el
    mínimo; **"Buen precio"** cuando esté cerca (define el umbral en
    tu resumen y documéntalo; sugerencia: dentro del 5% por encima
    del mínimo). Si no hay historial, no se muestra badge (nunca un
    badge inventado).
  - Si `pending`: tarjeta con "Precio por verificar" y sin cifra, sin
    badge y sin sparkline; la tarjeta sigue enlazando a la ficha.
  - CTA: "Ver oferta" → ficha del producto (los botones de compra
    reales viven solo en la ficha, no en la tarjeta).
- **Ficha de producto:**
  - Breadcrumb (Inicio · nicho), nombre grande, categoría y nicho.
  - Caja de precio protagonista: precio actual grande en mono + USD +
    equivalente local (JS) + mínimo histórico con contexto ("N
    observación(es) desde AAAA-MM-DD") + sparkline grande + badge si
    aplica.
  - Sección de compra: botones por tienda (solo con links reales,
    `rel="sponsored nofollow"`) o el aviso honesto de "Enlaces de
    compra próximamente" (conservar el texto actual de `buy_html`).
  - Notas: "Lo que sabemos de este producto" (`price.note`) y fuente
    con fecha (`price.source`, `price.source_date`), siempre visibles.
  - JSON-LD `Product` existente (no lo rompas; ver §6).
- **Home:**
  - Héroe "radar": producto del día con su sparkline grande, mínimo
    histórico señalado y **veredicto en una frase con cifras reales**
    (formato: "Hoy está $X bajo su mínimo de N días" o "Está en su
    mínimo histórico" o "Está $X sobre su mínimo: espera"). El
    producto del día y el veredicto los calcula el build desde datos
    reales (ver §6); tú defines el formato exacto del texto.
  - H1 y subtítulo de `site.json`, contadores calculados del build
    (ofertas con precio verificado — **el texto "11 con precio
    verificado" debe seguir presente** —, productos seguidos,
    tiendas) y 2 CTA a los nichos.
  - Sección de nichos con identidad propia por nicho (tech con
    contenido, fitness en armado con su estado vacío digno).
  - Sección de ofertas destacadas: productos con precio verificado
    (los de mayor caída frente a su mínimo histórico primero; si no
    hay historial suficiente, los verificados más recientes por
    `price.source_date`).
  - Nota de frescura (`updated_note`) y nota de monetización visibles
    antes del footer.
- **Navegación común:** header con marca + Inicio / Tecnología /
  Deporte y fitness (con estado activo), footer con nota de
  monetización, disclaimer de verificación y contacto. Rutas
  absolutas desde raíz (`/tech/`, `/fitness/`, `/producto/<slug>/`).
- **Filtros (solo si no complican el build):** en las páginas de
  nicho, filtros en el cliente por categoría y por estado de precio
  (verificado / por verificar). Los controles empiezan `hidden` y
  `main.js` los revela; la página funciona sin JS (mismo patrón que
  TrabajaIA v2). Si añadirlos obliga a tocar `build.py` más allá de
  lo mínimo, omítelos y dilo en tu resumen.

## 5. Copy exacto (español neutro, usar tal cual salvo ajustes mínimos)

- H1 y subtítulo: los de `data/site.json` (no los reescribas).
- Badge de mínimo histórico: "Mínimo histórico"
- Badge de precio cercano al mínimo: "Buen precio"
- Estado sin precio: "Precio por verificar"
- Aviso sin links (conservar el texto actual de `buy_html`):
  "Enlaces de compra próximamente. Los links de referido de este
  producto se están recogiendo de las cuentas de Cassiel; el precio ya
  está verificado, el botón llega cuando el link exista."
- Estado vacío de fitness (conservar el texto actual del build):
  "Este nicho se está armando: los primeros productos con precio
  verificado llegan pronto"
- Nota de monetización (footer): "Enlaces de afiliados: si compras por
  un enlace de Gangaka, el sitio puede recibir una comisión sin costo
  extra para ti."
- Disclaimer de precios (footer, conservar el texto honesto actual):
  "Precios verificados contra la tienda o contra una compra o venta
  real, con fuente y fecha visibles en cada ficha."
- Veredicto del radar (formato a definir por ti, con cifras reales del
  build; ejemplos): "Hoy está $210 bajo su mínimo de 90 días" /
  "Está en su mínimo histórico" / "Está $180 sobre su mínimo: espera".
- No inventes slogans, claims de descuento ("-40%") ni textos de
  urgencia ("¡solo hoy!"). Los descuentos solo existen si se calculan
  desde datos reales (precio actual vs. mínimo histórico); si no hay
  base de comparación, no hay porcentaje.

## 6. Generador y compatibilidad (obligatorio)

- **No reescribas `scripts/build.py` desde cero y no lo devuelvas
  modificado.** La v3 es visual/UX: los cambios van en
  `src/templates/`, `src/styles/main.css`, `src/assets/favicon.svg` (y
  en `src/templates/main.js` solo si los filtros o la moneda local lo
  exigen). **Los datos nuevos que el diseño necesita (sparkline SVG,
  producto del día, veredicto) los define el diseño y los implementa
  Manolo en `build.py`:** en tu resumen final, especifica con
  exactitud los tokens nuevos que esperas y el formato exacto de cada
  uno, así:
  - `{{{ card_sparkline }}}`: SVG inline que esperas por tarjeta
    (ancho/alto, clases, qué marca el mínimo, qué pasa sin
    historial: cadena vacía).
  - `{{{ featured_sparkline }}}`, `{{{ featured_name }}}`,
    `{{{ featured_verdict }}}`: lo que esperas en el héroe y cómo se
    elige el producto del día (criterio con datos reales) y cómo se
    construye el veredicto (fórmula con cifras reales).
  - Cualquier otro token nuevo, con su formato exacto.
  Si un token nuevo no existe en el contexto que construye `build.py`,
  el build fallará: por eso Manolo los implementa antes de aplicar
  tus plantillas. Justifica cada token en tu resumen.
- **El build debe seguir generando las mismas 21 páginas** (home + 2
  nichos + 18 fichas) + `sitemap.xml` + `robots.txt`, y copiando
  `main.css`, `main.js` y `favicon.svg` a `site/`.
- **Los 16 tests de `tests/test_build.py` deben seguir en verde.**
  Si tu cambio rompe un test, el cambio está mal, no el test: revierte
  y busca otra forma. No modifiques los tests. (Recuerda: la home
  debe seguir mostrando "11 con precio verificado".)
- **No tocar `data/*.json`** (ni `data/schemas/`): los datos son el
  contrato. Si un diseño necesita un campo que no existe, dilo en tu
  resumen en lugar de inventarlo o de modificar los JSON.
- **JSON-LD `Product` en cada ficha** (mismo criterio v2: `offers`
  solo con precio verificado; nunca con precio inventado).
- **Moneda (igual que TrabajaIA):** el precio se guarda y se muestra
  en su moneda original con etiqueta explícita; el build calcula el
  equivalente USD (`to_usd` con `data/rates.json`, 18 monedas); el JS
  (`main.js`) detecta la moneda local del visitante por zona horaria
  IANA + idioma del navegador (`Intl` + `navigator.language`), sin
  IP, sin backend y sin cookies, usando las tasas incrustadas en
  `#rates-data`. Sin JS, solo se ven el precio original y el USD.
  **Nunca un `$` sin moneda.** El formato de cifra es `es-MX`
  (`$18,904`).
- **Dependencias:** Python stdlib + CSS/JS propios + **Google Fonts
  (Space Grotesk + IBM Plex Mono, variables, `display=swap`)**. Nada
  más: sin frameworks, sin CDNs adicionales, sin trackers.
- **Sin imágenes de producto ni `og-image.jpg`:** no existen y no se
  inventan. El hueco de imagen de la ficha sigue siendo un bloque
  neutro que el futuro pipeline de imágenes oficiales pueda
  reemplazar sin tocar el CSS.
- **Tokens de plantilla:** el motor es `{{ token }}` (escapado) y
  `{{{ token }}}` (crudo); falla si queda un token sin resolver. Todo
  token nuevo que uses en una plantilla debe estar definido en tu
  resumen (§6) para que Manolo lo implemente en `build.py`, o el
  build fallará.

## 7. Archivos a devolver (completos, sin truncar, sin placeholders)

Devuelve SOLO los archivos que cambian, cada uno en su propio bloque de
código con cerco, con la ruta exacta del repo como primera línea del
bloque, así:

```html
<!-- src/templates/index.html -->
...contenido completo...
```

```css
/* src/styles/main.css */
...contenido completo...
```

No abrevies con "..." ni con comentarios del tipo `/* resto del
archivo */`. El código debe estar completo y listo para guardarse tal
cual. Si un archivo es muy largo, divídelo en varios bloques con la
misma ruta indicada en cada uno, en orden.

Archivos que se espera que cambien (ajusta la lista a lo que realmente
toques y explica cualquier desviación en tu resumen):

- `src/styles/main.css` (rediseño completo "El Radar")
- `src/templates/base.html` (solo si el diseño lo exige: `theme-color
  #0E1513`, fuentes de Google Fonts, clases nuevas en `<body>`; si no
  cambia, dilo y no lo devuelvas)
- `src/templates/index.html` (home v3 con radar)
- `src/templates/niche.html` (páginas de nicho v3)
- `src/templates/product.html` (ficha v3 con sparkline grande)
- `src/templates/partials/header.html` (si cambia la navegación o la
  marca)
- `src/templates/partials/footer.html` (si cambia)
- `src/templates/partials/product_card.html` (tarjeta v3 con
  sparkline)
- `src/templates/main.js` (solo si añades filtros o cambia la lógica
  de moneda local; el reveal y el dibujo del sparkline van en CSS,
  no en JS, salvo que sea imprescindible)
- `src/assets/favicon.svg` (nueva marca: lima sobre `#0E1513`)

**No modificar:** `data/`, `docs/`, `scripts/`, `tests/`. Solo
leerlos. Tampoco toques `.github/workflows/ci.yml`.

## 8. Archivos base que se te entregan

- Este brief, `README.md`, `docs/ARCHITECTURE.md`,
  `docs/DATA_SCHEMA.md`, `docs/RUNBOOK.md`, `docs/REFERIDOS.md`,
  `docs/IDENTIDAD_EL_RADAR.md`
- `data/site.json`, `data/products.json`, `data/stores.json`,
  `data/price_history.json`, `data/rates.json`
- v2: `scripts/build.py`, `src/templates/base.html`,
  `src/templates/index.html`, `src/templates/niche.html`,
  `src/templates/product.html`, `src/templates/partials/header.html`,
  `src/templates/partials/footer.html`,
  `src/templates/partials/product_card.html`,
  `src/templates/main.js`, `src/styles/main.css`,
  `src/assets/favicon.svg`

## 9. Flujo de entrega (importante)

**Tú entregas, no aplicas.** Devuelve los archivos en tu respuesta
según la sección 7. No despliegues nada, no crees cuentas, no toques
credenciales, no hagas commits ni pushes. El resultado vuelve a Manolo
(el orquestador), que lo verifica (build + 16 tests + revisión visual
de las 21 páginas generadas) antes de aplicarlo al repo. Si algo de
este brief contradice el código v2 adjunto, el código v2 manda: dilo
en tu resumen y adapta el diseño al código real.

Al final, en texto normal y en español, resume en 10 líneas máximo:
qué archivos cambiaste y por qué, qué decisiones tomaste donde el
brief dejaba margen (umbral de "Buen precio", orden de las ofertas
destacadas, filtros sí/no), los tokens nuevos que esperas con su
formato exacto (§6), y qué debería revisar un humano antes de
aplicarlo. No despliegues nada.
