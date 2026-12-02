# Brief v2 — Rediseño visual/UX de Gangaka (para Gemini Neon en Alto)

> Rediseño visual y de experiencia del andamiaje v1 adjunto. Modifica las
> plantillas y el CSS existentes, no los reescribas desde cero: conserva la
> lógica del generador (`scripts/build.py`: validación, build atómico,
> JSON-LD, sitemap, moneda local por JS) y el contrato de datos
> (`docs/DATA_SCHEMA.md`). El objetivo es que el sitio se vea
> profesional, como una marca propia de ofertas, sin inventar un solo
> dato.

Eres un desarrollador senior con 20 años de experiencia construyendo
productos web mantenibles, y un diseñador de producto con criterio
editorial. Tu trabajo es producir la v2 visual/UX del sitio descrito
abajo, a partir del código v1 adjunto. Lee primero `README.md`,
`docs/ARCHITECTURE.md` y `docs/DATA_SCHEMA.md`, y luego los cinco
archivos de `data/` y las plantillas v1. No improvises datos, links,
precios ni textos: todo el contenido real está en `data/`.

## 1. Producto

Hub de ofertas de **tecnología** y **deporte y fitness** para **toda
Latinoamérica**, monetizado con links de referidos de Amazon (MX + US),
AliExpress (global) y Mercado Libre (MX). Dominio: **gangaka.com** (ya
comprado en Cloudflare). Público: gente hispanohablante en toda
Latinoamérica que busca ofertas reales de tecnología y de deporte/fitness
y quiere saber si el precio de hoy es bueno o no, comparado con el
historial.

El sitio muestra productos con precio **verificado** (contra la tienda o
una compra/venta real), con **historial de precios y mínimo histórico**,
y botones de compra solo cuando existe un link de referido real. Todo el
texto visible en español neutro (nada de modismos mexicanos).

**Referencia de marca:** Xataka — marca propia con identidad fuerte,
secciones claras por nicho, portada editorial — pero enfocada a ofertas:
el precio, el mínimo histórico y el badge de oferta mandan, no el
artículo. El visitante debe entender en 3 segundos: qué producto es,
cuánto cuesta, si es buen momento para comprarlo y dónde comprarlo.

## 2. Estado actual del repo (v1, verificado — no lo reescribas, léelo)

- **Repo local** `~/workspace/gangaka/` (commit `7c2bb62`, andamiaje
  inicial, 1 dic 2026). Sin repo en GitHub todavía, sin deploy.
- **Datos:** `data/` en JSON (indent=2, sort_keys, trailing newline).
  - `data/site.json` — `site_name`: "Gangaka", `domain`: "gangaka.com",
    `h1`: "Ofertas de tecnología y deporte para Latinoamérica",
    `subtitle`: "Ofertas verificadas de tecnología y deporte y fitness,
    con seguimiento real de precios y enlaces de compra para toda
    Latinoamérica.", `tagline` igual al H1, `language`: "es-MX",
    `contact_email`: "cassiel.rom@gmail.com", `updated_note`: "Precios
    revisados a diario contra las APIs oficiales de cada tienda. Los
    enlaces pueden ser de afiliados."
  - `data/products.json` — **18 productos**, todos del nicho `tech`
    (piloto). Categorías: `handhelds`, `juegos`, `audio`, `pc-hardware`.
    **11 con precio verificado, 7 pendientes** (`price.status`:
    `"pending"`, precio en `null`). El nicho `fitness` tiene **0
    productos todavía**. Cada producto: `id` (slug, es la URL
    `/producto/<id>/`), `name`, `niche` (`tech` | `fitness`),
    `category`, `price` (`amount` o `min`/`max` para rangos, `currency`,
    `status` `verified` | `pending`, `source`, `source_date`, `note`),
    `stores` (ids de tiendas) y `links` (`{store_id: url | null}`).
  - `data/stores.json` — **4 programas**, todos con `status`:
    `"pending-link"` y `referral_url` en `null`: `amazon-mx`,
    `amazon-us`, `mercadolibre-mx`, `aliexpress`. Cada uno trae
    `commission` (texto verificado), `cookie`, `countries`,
    `requirements`, `program_url` y `how_to_collect`. **No existe
    ningún link de referido todavía: no hay botones de compra reales
    en ninguna ficha.**
  - `data/price_history.json` — **12 observaciones** (append-only:
    `product_id`, `date`, `store`, `amount`, `currency`, `source`).
    El build calcula el mínimo histórico por producto desde aquí, en
    la misma moneda que el precio del producto.
  - `data/rates.json` — tasas base USD, **18 monedas**, fecha
    `2026-12-01`, fuente ExchangeRate-API (open.er-api.com). Se
    actualiza a diario con `scripts/update_rates.py`.
  - `data/schemas/` — JSON Schema de productos y tiendas.
- **Generador:** `scripts/build.py` (626 líneas, Python 3.11, **solo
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
  (`python3 -m pytest -q`, 0.22 s): funciones puras, validación de
  esquema, reglas de datos (precios verificados coinciden con la
  semilla, ningún link inventado, slugs únicos) y build completo
  (`test_build_genera_21_paginas_y_sitemap`).
- **Plantillas v1** (`src/templates/`, tokens `{{ }}` / `{{{ }}}`):
  - `base.html` (34 líneas) — doctype, `lang="{{ language }}"`, head
    con SEO (title, description, canonical `https://gangaka.com…`,
    Open Graph, Twitter card, `theme-color #0d2137`, CSS con
    `?v={{ css_version }}`), skip-link, `{{{ header_html }}}`,
    contenido, `{{{ footer_html }}}`, `<script src="/main.js">` y
    `<script id="rates-data" type="application/json">` con las tasas.
  - `index.html` (46 líneas, fragmento de home) — hero con `{{ h1 }}`,
    `{{ subtitle }}`, contadores calculados (`{{ products_verified }}`
    ofertas con precio verificado · `{{ products_total }}` productos
    seguidos · `{{ stores_count }}` tiendas), 2 CTA (`/tech/` y
    `/fitness/`), sección "Dos nichos, un solo sitio" (tarjetas de
    nicho con conteo), sección de ofertas con precio verificado
    (tarjetas) y nota de frescura.
  - `niche.html` (13 líneas, fragmento de `/tech/` y `/fitness/`) —
    título y descripción del nicho, conteo, `{{{ empty_state }}}`
    (para fitness: "Este nicho se está armando: los primeros productos
    con precio verificado llegan pronto") y rejilla de tarjetas.
  - `product.html` (19 líneas, fragmento de ficha) — breadcrumb
    (Inicio · nicho), `{{ name }}`, categoría, caja de precio
    (`{{{ price_html }}}` + `{{{ history_html }}}`), `{{{ buy_html }}}`
    y notas ("Lo que sabemos de este producto": `{{ price_note }}` y
    fuente con fecha).
  - `partials/header.html` (14 líneas) — marca "G Gangaka" + nav:
    Inicio / Tecnología / Deporte y fitness (con clase `nav-active`).
  - `partials/footer.html` (21 líneas) — marca, `updated_note`,
    nav del pie, nota de monetización ("Enlaces de afiliados: si
    compras por un enlace de Gangaka, el sitio puede recibir una
    comisión sin costo extra para ti."), disclaimer de verificación de
    precios y contacto.
  - `partials/product_card.html` (8 líneas) — nombre con enlace a la
    ficha, categoría, `{{{ price_html }}}`, `{{{ history_html }}}`,
    `{{{ cta_html }}}`.
  - `main.js` (113 líneas) — muestra el equivalente en moneda local
    junto a cada precio: detecta la moneda por **zona horaria IANA +
    idioma del navegador** (`Intl` + `navigator.language`), sin IP,
    sin backend, sin cookies; lee las tasas de `#rates-data`. Sin JS,
    solo se ven el precio original y el USD.
- **CSS v1** (`src/styles/main.css`, 111 líneas, un solo archivo, sin
  frameworks, tipografía del sistema): paleta heredada de TrabajaIA —
  azul marino `#0d2137` / `#16324f`, verde `#22c55e` / `#16a34a`,
  tinta `#1a2b3c`, gris `#5b6b7c`, borde `#dbe3ea`, fondo blanco y
  `#f2f5f7`. Contenedor 1080 px, header azul marino, tarjetas blancas
  con borde, botones verdes. Diseño correcto pero genérico: parece un
  portal de empleos, no un sitio de ofertas. **Ese es el problema que
  resuelve esta v2.**
- **Assets:** solo `src/assets/favicon.svg` (marca "G" verde sobre azul
  marino). Sin imágenes de producto: las fichas no llevan imagen hasta
  que exista el pipeline de imágenes oficiales de las APIs de los
  marketplaces (nunca hotlink genérico). Sin `og-image.jpg`.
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

## 3. Objetivo de la v2

Que Gangaka se vea como un **sitio profesional de ofertas con marca
propia**, reconocible y confiable, donde el precio y el historial manden
en el diseño:

- **Home editorial:** héroe con el H1 de `site.json`, los dos nichos
  como puertas de entrada claras y una sección de ofertas destacadas
  (productos con precio verificado) que se entienda de un vistazo.
- **Tarjeta de producto** que responda en 3 segundos: nombre, nicho /
  categoría, precio grande en su moneda + USD, badge de oferta cuando
  el precio actual esté en (o cerca de) su mínimo histórico, y estado
  honesto cuando el precio esté pendiente ("Precio por verificar", sin
  cifra inventada).
- **Ficha de producto** que venda la decisión: precio grande, mínimo
  histórico visible con contexto (nº de observaciones y desde cuándo),
  fuente y fecha de verificación, nota honesta del producto y botones
  de compra (o el aviso de "próximamente" mientras no haya links).
- **Dos nichos con identidad propia** dentro de la misma marca: tech
  (piloto, con contenido) y fitness (en armado, con estado vacío
  digno, no una página rota ni vacía). Cada nicho debe sentirse una
  sección, no un filtro.
- **Confianza:** la verificación es el diferencial. Fuente, fecha,
  nº de observaciones y disclaimer deben estar siempre visibles, sin
  esconderlos en letra pequeña.
- **Toda Latinoamérica:** español neutro, precios siempre con moneda
  explícita (nunca un `$` pelado: el bare `$` se lee como pesos en
  México y confunde en el resto de LATAM), y el equivalente local del
  visitante visible junto a cada precio.

## 4. Diseño

- **Referencia:** Xataka (marca propia, secciones por nicho, portada
  editorial, jerarquía clara), adaptada a ofertas: el precio es el
  protagonista, no el titular del artículo.
- **Paleta:** conserva el azul marino `#0d2137` de la v1 como color de
  marca (header, marca, footer) y el verde `#22c55e` como acento de
  oferta/acción. Puedes ajustar matices y añadir un acento cálido
  (ámbar) solo para los badges de oferta/mínimo histórico, siempre que
  el contraste sea bueno y la paleta siga siendo sobria y profesional.
  Nada de gradientes estridentes ni colores de "tienda de saldos".
- **Sin frameworks, sin recursos externos** (nada de Google Fonts ni
  CDNs), sin trackers. Tipografía del sistema. Un solo `main.css`.
- **Responsive (móvil primero):** tarjetas en 1 columna en móvil, 2–3
  en escritorio. El precio y el badge deben leerse bien en móvil sin
  hacer zoom. El héroe se apila en móvil.
- **Sin emojis en la interfaz.** Sin imágenes de producto (no existen
  todavía; no inventes placeholders con imágenes genéricas ni
  hotlinks). La identidad visual se construye con tipografía, color,
  badges y jerarquía, no con fotos.
- **Tarjeta de producto:**
  - Nombre (enlace a la ficha), categoría y nicho.
  - Precio grande en su moneda original con etiqueta de moneda
    explícita (`$18,904 MXN`); equivalente USD en segundo plano
    (`≈ $961 USD`); el JS añade el equivalente local del visitante.
  - Si hay historial: mínimo histórico visible ("Mínimo histórico:
    $X") y, cuando el precio actual sea igual al mínimo histórico,
    badge destacado **"Mínimo histórico"**; cuando esté cerca (a tu
    criterio, define el umbral en el CSS/build y documéntalo en tu
    resumen), badge **"Buen precio"**. Si no hay historial, no se
    muestra badge (nunca un badge inventado).
  - Si `pending`: tarjeta con "Precio por verificar" y sin cifra, sin
    badge de oferta; la tarjeta sigue enlazando a la ficha (la ficha
    explica el estado).
  - CTA: "Ver oferta" → ficha del producto (los botones de compra
    reales viven solo en la ficha, no en la tarjeta).
- **Ficha de producto:**
  - Breadcrumb (Inicio · nicho), nombre grande, categoría y nicho.
  - Caja de precio protagonista: precio actual grande + USD +
    equivalente local (JS) + mínimo histórico con contexto ("N
    observación(es) desde AAAA-MM-DD") + badge si aplica.
  - Sección de compra: botones por tienda (solo con links reales,
    `rel="sponsored nofollow"`) o el aviso honesto de "Enlaces de
    compra próximamente" (conservar el texto actual de `buy_html`).
  - Notas: "Lo que sabemos de este producto" (`price.note`) y fuente
    con fecha (`price.source`, `price.source_date`), siempre visibles.
  - JSON-LD `Product` existente (no lo rompas; ver sección 6).
- **Home:**
  - Héroe con H1 y subtítulo de `site.json`, contadores calculados
    del build (ofertas con precio verificado, productos seguidos,
    tiendas) y 2 CTA a los nichos.
  - Sección de nichos con identidad propia por nicho (tech con
    contenido, fitness en armado con su estado vacío digno).
  - Sección de ofertas destacadas: productos con precio verificado
    (los de mayor descuento frente a su mínimo histórico primero; si
    no hay historial suficiente, los verificados más recientes por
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
  lo mínimo, omítelos y dilo en tu resumen: mejor sin filtros que con
  un build roto.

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
- Disclaimer de precios (footer): "Los precios se verifican contra las
  APIs oficiales de cada tienda. Consulta la tienda antes de comprar:
  el precio puede haber cambiado desde la última revisión."
- No inventes slogans, claims de descuento ("-40%") ni textos de
  urgencia ("¡solo hoy!"). Los descuentos solo existen si se calculan
  desde datos reales (precio actual vs. mínimo histórico o vs. precio
  de lista verificado); si no hay base de comparación, no hay
  porcentaje.

## 6. Generador y compatibilidad (obligatorio)

- **No reescribas `scripts/build.py` desde cero.** La v2 es visual/UX:
  los cambios van en `src/templates/` y `src/styles/main.css` (y en
  `src/templates/main.js` solo si los filtros o la moneda local lo
  exigen). Si un cambio de diseño necesita un dato nuevo en el
  contexto de una plantilla (por ejemplo, "¿está en mínimo histórico?"
  o "descuento vs. mínimo"), añádelo con el cambio mínimo en
  `build.py` (una función pura o un campo más en el contexto), sin
  tocar la validación, la escritura atómica, el CLI ni el sitemap.
  Justifica cada toque a `build.py` en tu resumen final.
- **El build debe seguir generando las mismas 21 páginas** (home + 2
  nichos + 18 fichas) + `sitemap.xml` + `robots.txt`, y copiando
  `main.css`, `main.js` y `favicon.svg` a `site/`.
- **Los 16 tests de `tests/test_build.py` deben seguir en verde.**
  Si tu cambio rompe un test, el cambio está mal, no el test: revierte
  y busca otra forma. No modifiques los tests.
- **No tocar `data/*.json`** (ni `data/schemas/`): los datos son el
  contrato. Si un diseño necesita un campo que no existe, dilo en tu
  resumen en lugar de inventarlo o de modificar los JSON.
- **JSON-LD `Product` en cada ficha** (mismo criterio v1: `offers`
  solo con precio verificado; nunca con precio inventado). Si cambias
  su estructura, que siga siendo `Product` válido con el precio en su
  moneda original.
- **Moneda (igual que TrabajaIA):** el precio se guarda y se muestra
  en su moneda original con etiqueta explícita; el build calcula el
  equivalente USD (`to_usd` con `data/rates.json`, 18 monedas); el JS
  (`main.js`) detecta la moneda local del visitante por zona horaria
  IANA + idioma del navegador (`Intl` + `navigator.language`), sin
  IP, sin backend y sin cookies, usando las tasas incrustadas en
  `#rates-data`. Sin JS, solo se ven el precio original y el USD.
  **Nunca un `$` sin moneda.** El formato de cifra es `es-MX`
  (`$18,904`).
- **No agregar dependencias:** Python stdlib + CSS/JS propios. Sin
  frameworks, sin CDNs, sin Google Fonts, sin trackers.
- **Sin imágenes de producto ni `og-image.jpg`:** no existen y no se
  inventan. Si el diseño prevé un hueco para imagen de producto, que
  sea un bloque neutro (iniciales o categoría) que el futuro pipeline
  de imágenes oficiales pueda reemplazar sin tocar el CSS.
- **Tokens de plantilla:** el motor es `{{ token }}` (escapado) y
  `{{{ token }}}` (crudo); falla si queda un token sin resolver. Todo
  token nuevo que uses en una plantilla debe existir en el contexto
  que construye `build.py`, o el build fallará.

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

- `src/styles/main.css` (rediseño completo)
- `src/templates/base.html` (solo si el diseño lo exige: p. ej. clases
  nuevas en `<body>` o meta extra; si no cambia, dilo y no lo devuelvas)
- `src/templates/index.html` (home v2)
- `src/templates/niche.html` (páginas de nicho v2)
- `src/templates/product.html` (ficha v2)
- `src/templates/partials/header.html` (si cambia la navegación o la
  marca)
- `src/templates/partials/footer.html` (si cambia)
- `src/templates/partials/product_card.html` (tarjeta v2)
- `src/templates/main.js` (solo si añades filtros o cambia la lógica
  de moneda local)
- `scripts/build.py` (solo el cambio mínimo justificado de la
  sección 6, si hace falta; si no hace falta, no lo devuelvas)
- `src/assets/favicon.svg` (solo si cambia; si no, decir que se
  conserva)

**No modificar:** `data/`, `docs/`, `scripts/update_rates.py`,
`tests/`. Solo leerlos. Tampoco toques `.github/workflows/ci.yml`.

## 8. Archivos base que se te entregan

- Este brief, `README.md`, `docs/ARCHITECTURE.md`,
  `docs/DATA_SCHEMA.md`, `docs/RUNBOOK.md`, `docs/REFERIDOS.md`
- `data/site.json`, `data/products.json`, `data/stores.json`,
  `data/price_history.json`, `data/rates.json`
- v1: `scripts/build.py`, `src/templates/base.html`,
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
este brief contradice el código v1 adjunto, el código v1 manda: dilo
en tu resumen y adapta el diseño al código real.

Al final, en texto normal y en español, resume en 10 líneas máximo:
qué archivos cambiaste y por qué, qué decisiones tomaste donde el
brief dejaba margen (umbral de "Buen precio", orden de las ofertas
destacadas, filtros sí/no), y qué debería revisar un humano antes de
aplicarlo. No despliegues nada.
