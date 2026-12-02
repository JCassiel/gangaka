# Gangaka — Análisis de competencia y backlog de mejoras

**Fecha:** 2 dic 2026 · **Autor:** investigación (subagente) · **Alcance:** solo
investigación — no se modificó código, no hay commits ni deploys.

**Fuentes verificadas hoy:** repo `~/workspace/gangaka` (README, `docs/`,
`data/products.json`, `data/price_history.json`, `data/stores.json`,
`scripts/build.py`, `src/templates/`), sitio en vivo https://gangaka.com/
(home, ficha `/producto/samsung-galaxy-s26-fe/` y comprobación de soft-404),
y webs de la competencia vía búsqueda y lectura directa (Promodescuentos,
UltraOfertas, JoDi Promos, Picodi, Keepa/CamelCamelCamel/MeliTrack).

---

## 0. Resumen ejecutivo

Gangaka tiene, a 2 dic 2026, **la mejor base de confianza del mercado
mexicano de ofertas**: cada precio está verificado en tienda con fuente y
fecha, solo se publica vendedor oficial, y el SEO técnico (JSON-LD
Product/Article, sitemap con lastmod real e imágenes, RSS, OG/Twitter)
está por encima de sus competidores directos. **Pero su promesa central —
"El Radar", el mínimo histórico — hoy no tiene dientes**: 127 de 132
productos tienen **una sola observación de precio**, así que "mínimo
histórico" significa "el precio de ayer". Y el sitio todavía no tiene lo
que convierte visitas en visitas recurrentes: ni alertas de bajada, ni
búsqueda, ni cupones/promos bancarias, ni medición de clics.

La competencia se divide en tres modelos, y Gangaka no compite en ninguno
todavía:

1. **Comunidad (Promodescuentos):** escala masiva por contenido de
   usuarios, pero sin verificación de precios.
2. **Catálogo + comparación (JoDi Promos):** miles de productos, compara
   ML vs Amazon en cada ficha, pero contenido fino y sin historial real.
3. **Cupones + promos bancarias (UltraOfertas, Picodi):** códigos por
   banco con topes y MSI, calculadora de ahorro, sección de errores de
   precio — el contenido que más tráfico trae en México en temporada.

**La oportunidad de Gangaka es ser el cuarto modelo: el verificador.**
Nadie en México combina precio verificado + historial real + comparador
multi-tienda + alertas. Eso exige, en orden: (1) que el sondeo diario
exista de verdad, (2) alertas de bajada, (3) búsqueda/ordenación, y (4)
una sección de cupones y promos bancarias. Todo lo demás es secundario.

---

## 1. Estado actual de Gangaka (verificado 2 dic 2026)

| Dimensión | Estado |
|---|---|
| Catálogo | **132 productos** (104 tech, 28 fitness), 131 con precio verificado, 1 pendiente (Miyoo Mini Plus) |
| Publicados con link | **128** (4 sin link efectivo no se publican, por regla) |
| Páginas | **256** (home, 2 nichos, 128 fichas, 124 posts de blog, índices) |
| Blog | **124 posts publicados**, 1 borrador (Skullcandy) |
| Historial de precios | **135 observaciones**: 127 productos con **1 observación**, 4 con 2, 1 con 0 |
| Tiendas | ML MX: 72 productos · AliExpress: 58 · Amazon MX: 7 · **solo 4 productos en más de 1 tienda** |
| SEO técnico | JSON-LD Product + Article, OG/Twitter, canonical, sitemap con lastmod real e imágenes (256 URLs), RSS `/feed.xml`, robots.txt. GSC verificado 2 dic 2026, sitemap enviado (256 páginas descubiertas) |
| Moneda local | Detección por zona horaria + idioma (18 monedas), sin IP ni backend |
| Velocidad | Estático en Cloudflare Pages: rápido por diseño; sin medición de Core Web Vitals |
| Monetización | Amazon MX tag `gangaka-20` (fiscal incompleto, **pagos bloqueados**), ML MX, AliExpress Portals. Amazon US pendiente. **0 clics / 0 pedidos / 0 comisiones hasta hoy** |
| Medición | Cloudflare Web Analytics; **no hay medición de clics salientes** (no se sabe qué se clickea ni qué convierte) |
| Social | IG `@gangaka.latam`, X `@gangakalatam`, FB "Gangaka" creadas 2 dic 2026 — **0 publicaciones** |
| Canales de retención | Ninguno: sin WhatsApp, sin Telegram, sin newsletter, sin alertas |
| Búsqueda / orden | **No existe**: la home lista los 128 productos en una sola página larga; filtros por categoría solo en páginas de nicho y solo con JS |
| 404 | **No existe**: cualquier URL inexistente devuelve 200 con el contenido de la home (soft-404) |
| og-image de home | **No existe** (`/og-image.jpg` pendiente de aprobación) — la home usa la foto del producto destacado como fallback |
| Sondeo de precios | `scripts/poll_prices.py` existe; **sin cron diario activo**. ML API devuelve 403 desde la VM; falta la API key de AliExpress Portals; Amazon PA-API bloqueada (0 ventas + fiscal) |

### 1.1 Lo que la ficha de producto sí hace bien (verificado en vivo)

- Precio con moneda etiquetada + equivalente USD + equivalente local por JS.
- Sparkline del historial, tabla de observaciones, badge de veredicto.
- Foto real 1200×900 del producto exacto, verificada visualmente.
- Nota de verificación con fuente, fecha, rating/reseñas y envío.
- Botón de compra con link de afiliado verificado en vivo.
- Enlace al análisis del blog y vuelta al nicho.

### 1.2 Lo que la ficha NO tiene (y la competencia sí)

- Sin productos relacionados / "también te puede interesar".
- Sin comparador: el 97% de las fichas muestra **una sola tienda**.
- Sin CTA de alerta ("avísame cuando baje").
- Sin rating estructurado (`aggregateRating` en JSON-LD) pese a que el
  dato existe en la nota.
- Sin fecha de "próxima revisión" ni frescura visible del precio salvo la
  fecha de verificación.

---

## 2. La competencia

### 2.1 Promodescuentos (promodescuentos.com) — el gigante comunitario

**Modelo:** comunidad al estilo Pepper/Chollometro: los usuarios publican
ofertas, la comunidad vota y comenta. Botón "Publicar" en la cabecera,
secciones Populares / Tendencias / Todas, hubs estacionales (p. ej.
"Regalos Navideños 2026").

**Qué hace mejor que Gangaka:**

- **Escala:** miles de ofertas publicadas por la comunidad cada día; el
  catálogo crece sin que el equipo lo alimente.
- **Velocidad de descubrimiento:** una oferta aparece minutos después de
  publicarse en tienda; Gangaka tarda un ciclo de verificación manual.
- **SEO por UGC:** cada oferta es una página con comentarios, votos y
  discusión — contenido fresco constante que Google indexa.
- **Señal social:** votos y comentarios funcionan como filtro de calidad
  ("¿vale la pena?") sin que el equipo tenga que verificarlo todo.
- **Cobertura total:** todas las tiendas y categorías, no solo 3 tiendas
  y 2 nichos.

**Qué le falta (la brecha de Gangaka):**

- **Cero verificación de precio:** no hay historial, no hay mínimo
  real; un "descuento" puede ser un precio inflado antes de la rebaja.
- **Calidad irregular:** ofertas duplicadas, expiradas o de vendedores
  dudosos; depende de la moderación y de la comunidad.
- **Sin seguimiento:** una vez publicada, nadie actualiza el precio.

**Lección para Gangaka:** no se puede competir en volumen con una
comunidad; se compite en **confianza**. Y a medio plazo, una vía de
"publicar oferta" con moderación (modelo Promodescuentos, pero con la
puerta de verificación de Gangaka) es la única forma realista de escalar
el catálogo sin multiplicar el trabajo manual.

### 2.2 JoDi Promos (jodipromos.com) — catálogo masivo + comparación

**Modelo:** agregador editorial con catálogo enorme (más de 400 páginas de
archivo de ofertas) y fichas por producto.

**Qué hace mejor que Gangaka:**

- **Comparador multi-tienda en cada ficha:** "Compara y decide — ¡Mira
  las tiendas!" (Mercado Libre vs Amazon en el mismo producto).
- **Volumen:** cientos de páginas de archivo; cubre categorías que
  Gangaka ni toca (hogar, moda, juguetes, etc.).
- **"Verificado hace X días":** cada ficha muestra frescura del precio.
- **Productos relacionados con % de descuento** en cada ficha (sesión
  más larga, más páginas vistas).
- **Canal de WhatsApp** destacado en cada ficha ("Las mejores ofertas,
  directo en tu WhatsApp. Tu número se mantiene privado").
- **JSON-LD Product con offers** en cada ficha.
- **Alianzas multi-tienda** (ML, Amazon, Sam's Club, Coppel, Elektra)
  anunciadas en sus canales.

**Qué le falta:**

- **Contenido fino por producto:** fichas casi sin texto propio; sin
  análisis, sin "para quién sí/no", sin guías.
- **Sin historial de precios:** el "verificado hace" es frescura, no
  historial; no puede decir si el precio es bueno.
- **Sin veredicto:** no hay "mínimo histórico" ni "espera".

**Lección para Gangaka:** el comparador multi-tienda y los relacionados
son funciones de **bajo esfuerzo relativo y alto impacto en conversión y
sesión**. JoDi demuestra que el visitante mexicano compara tiendas antes
de comprar; Gangaka hoy le muestra una sola.

### 2.3 UltraOfertas (ultraofertas.mx) — cupones y promos bancarias

**Modelo:** editorial de cupones y ofertas con foco en eventos (Buen Fin,
Black Friday, Cyber Monday) y en **errores de precio**.

**Qué hace mejor que Gangaka:**

- **Promociones bancarias tabuladas:** por tienda y banco, con código,
  % de descuento, compra mínima, tope y plazos MSI (p. ej. Amazon:
  `SANTT526` 15% Santander, `BBVAPAVO` 10% BBVA; ML: `HSBCBFY`,
  `BBVABFY`…). Es contenido evergreen que se actualiza por evento.
- **Calculadora de promociones bancarias:** el visitante mete su tarjeta
  y ve cuánto ahorra — herramienta interactiva que retiene y comparte.
- **Sección "Errores de Precio":** el formato de mayor viralidad en
  México (un precio mal publicado que se agota en minutos).
- **Prueba social:** contador de vistas por oferta ("90 personas han
  visto esta oferta") y fecha de revisión ("Datos revisados el 27 de
  noviembre de 2026…").
- **Explicación de tipos de descuento** (código vs directo vs precios
  más bajos) — contenido educativo que posiciona.
- **Divulgación de afiliados clara** en el pie.

**Qué le falta:**

- **Sin historial ni verificación de precio por producto:** los cupones
  son el producto; el precio base no se audita.
- **Dependencia de eventos:** fuera de temporada, el contenido envejece
  rápido.
- **Sin alertas personalizadas por producto.**

**Lección para Gangaka:** en México, **el precio efectivo lo deciden los
cupones y las promos bancarias** (MSI, bonificaciones, topes). Gangaka ya
anota cupones en las notas de producto, pero no tiene una sección
sistemática ni una calculadora. Es el contenido con más potencial SEO de
todo el backlog: búsquedas como "cupón Amazon BBVA diciembre" tienen
intención de compra inmediata y poca competencia de calidad.

### 2.4 Picodi (picodi.com/mx) — cupones puros

**Modelo:** agregador internacional de cupones por tienda/categoría.

**Qué hace mejor:** cobertura de cupones por tienda con **fecha de
expiración visible**, categorías claras, divulgación de afiliado.

**Qué le falta:** nada de historial, nada de verificación, contenido
genérico traducido. Gangaka no debe copiarlo; solo tomar la idea de
"cupón con vigencia" como dato estructurado.

### 2.5 Keepa / CamelCamelCamel / MeliTrack / Melibel — el listón del historial

No son agregadores de ofertas, son **la referencia de "¿el descuento es
real?"** y el listón contra el que se mide "El Radar":

- **Keepa** (extensión + web, gratis): historial de Amazon MX por ASIN,
  rangos 1 mes / 3 meses / 1 año / todo, mínimo/máximo/promedio, alertas
  por email cuando el producto baja del umbral. ~5 M de usuarios en
  Chrome. Cubre amazon.com.mx.
- **CamelCamelCamel:** historial largo de Amazon + alertas por correo o
  RSS; extensión The Camelizer.
- **MeliTrack:** historial de Mercado Libre México, alertas por correo o
  **WhatsApp**, actualización cada 30 min, extensión en la ficha.
- **Melibel:** gráfico de historial de ML en el panel lateral del
  navegador + alertas por precio objetivo.

**Qué hacen mejor que Gangaka:** historial de meses/años desde el día 1
y **alertas por precio objetivo** — el usuario define el precio que
quiere pagar y le avisan. Eso es exactamente la función que Gangaka
promete ("El Radar") y todavía no entrega.

**Qué les falta:** son herramientas, no destinos: no curan, no recomiendan,
no comparan tiendas, no tienen contenido. Gangaka no necesita ser Keepa;
necesita que su historial deje de tener 1 dato y que exista una alerta.

### 2.6 Otros actores relevantes

- **Google Shopping:** comparación multi-tienda nativa; Gangaka no puede
  competir en cobertura, pero sí en curaduría y en precio verificado.
- **Canales de Telegram/WhatsApp de ofertas** (decenas, sin web propia):
  son la competencia real por la atención diaria. Publican la oferta en
  el momento con link directo. Gangaka necesita estar ahí con su propio
  canal o no existe para ese público.
- **Profeco "Quién es Quién en los Precios":** referencia oficial de
  precios; útil como fuente de autoridad para contenido ("¿el descuento
  es real?"), no como competidor.

---

## 3. Comparativa resumida

| Dimensión | Gangaka | Promodescuentos | JoDi Promos | UltraOfertas | Keepa/MeliTrack |
|---|---|---|---|---|---|
| Precio verificado en tienda | ✅ sí, con fuente+fecha | ❌ no | Parcial (frescura) | ❌ no | N/A (histórico) |
| Historial / mínimo real | ⚠️ 1 obs. en 127/132 | ❌ | ❌ | ❌ | ✅ meses/años |
| Alertas de bajada | ❌ | ❌ | ❌ | ❌ | ✅ email/WhatsApp |
| Comparador multi-tienda | ⚠️ 4/132 productos | ❌ | ✅ | ❌ | ❌ |
| Cupones / promos bancarias | ⚠️ solo en notas | ❌ | ❌ | ✅ + calculadora | ❌ |
| Errores de precio | ❌ | ✅ (comunidad) | ❌ | ✅ sección propia | ❌ |
| Comunidad / UGC | ❌ | ✅ votos+comentarios | ❌ | ❌ | ❌ |
| Blog / contenido propio | ✅ 124 posts | ⚠️ UGC | ❌ fino | ✅ editorial | ❌ |
| SEO técnico (JSON-LD, sitemap, RSS) | ✅ fuerte | ✅ | ✅ | ✅ | N/A |
| Búsqueda / orden / filtros | ❌ (solo filtros JS en nicho) | ✅ | ✅ | ✅ | ✅ |
| Canal WhatsApp/Telegram | ❌ | ✅ | ✅ WhatsApp | ❌ | ✅ (MeliTrack) |
| Newsletter | ❌ | ✅ | ❌ | ❌ | ❌ |
| Medición de clics | ❌ | ✅ | ✅ | ✅ | N/A |
| App / extensión | ❌ | ✅ app+extensión | ❌ | ❌ | ✅ extensión |
| Escala de catálogo | 132 | Miles | Miles | Cientos | Millones (Amazon) |

**Lectura:** Gangaka gana en **confianza y SEO técnico**, empata en
contenido, y pierde en **todo lo que es retención y descubrimiento**
(alertas, búsqueda, cupones, comunidad, escala).

---

## 4. Backlog priorizado

Impacto: A = alto, M = medio, B = bajo. Esfuerzo en días de trabajo
estimados (orquestación + verificación + tests + deploy; 1 día ≈ 4–6 h
efectivas). Ordenado por prioridad (P0 = hacer ya, P1 = siguiente,
P2 = cuando haya tracción).

### P0 — El Radar tiene que ser verdad (diciembre 2026)

| # | Mejora | Impacto | Esfuerzo | Nota |
|---|---|---|---|---|
| 1 | **Sondeo diario automático real** (`poll_prices.py` + cron 08:00): 1 observación por producto/tienda/día | A | 3–5 d | Existe el script, falta el cron y resolver el 403 de ML desde la VM (ruta alterna: correr desde la Mac o cambiar egress) + la API key de AliExpress Portals (Cassiel) |
| 2 | **Confianza del mínimo visible**: mostrar "mínimo de N días (M observaciones)" y no llamar "mínimo histórico" a 1 dato | A | 0,5 d | Sin esto, el badge actual es engañoso aunque el cálculo sea correcto; es la corrección de credibilidad más barata |
| 3 | **Medición de clics salientes** (evento JS en cada botón de compra + registro) | A | 1 d | Hoy 0 datos de conversión; sin esto ninguna optimización de monetización es medible. Gratis (beacon + log, o eventos de Cloudflare Web Analytics) |
| 4 | **Página 404 real** (`404.html` en Cloudflare Pages) y fin del soft-404 | A (SEO) | 0,5 d | Las URL inexistentes hoy devuelven 200 con la home; GSC lo penaliza y desperdicia crawl budget |
| 5 | **og-image.jpg de la home** (generada, pendiente de aprobación) | M | 0,5 d | Sin ella, home sin imagen social: CTR bajo en redes y nula presencia en Discover |

### P0 — Retención: que vuelvan (diciembre 2026 – enero 2027)

| # | Mejora | Impacto | Esfuerzo | Nota |
|---|---|---|---|---|
| 6 | **Alertas de bajada de precio**: canal de WhatsApp + canal de Telegram (gratis) + CTA "avísame cuando baje" en cada ficha | A | 2–3 d | Es la función que define a Keepa/MeliTrack y a JoDi; el canal es el tráfico recurrente que hoy no existe |
| 7 | **Búsqueda + ordenación + paginación** en home y nichos (índice JSON estático en cliente, 24 por página) | A | 2–3 d | La home lista 128 tarjetas en una sola página; sin búsqueda el catálogo es innavegable a partir de 200 productos |
| 8 | **Sección de cupones y promociones bancarias** (códigos por tienda/banco con tope, mínimo y MSI + calculadora de precio efectivo) | A | 3–4 d | El contenido de UltraOfertas con más tráfico; encaja con la regla "precio efectivo manda" que Gangaka ya tiene |
| 9 | **Comparador multi-tienda por producto** (mismo producto verificado en 2+ tiendas) | A | 4–6 d | Solo 4/132 productos lo tienen hoy; JoDi lo hace en cada ficha. Requiere verificar el mismo producto en otra tienda (proceso, no solo código) |
| 10 | **Newsletter semanal** (Buttondown gratis, lista separada) con las mejores ofertas | M | 1–2 d | Retención por email; el plan ya lo contempla para febrero — adelantarlo es barato |

### P1 — Conversión y monetización (enero – febrero 2027)

| # | Mejora | Impacto | Esfuerzo | Nota |
|---|---|---|---|---|
| 11 | **Desbloquear Amazon MX** (información fiscal de Cassiel) + conseguir las 3 ventas en 180 días | A | Trámite (Cassiel) | Sin esto, los 7 links de Amazon no cobran nunca; es el mayor riesgo de ingresos |
| 12 | **API key AliExpress Portals** (Cassiel) para sondear los 58 productos AE | A | Trámite (Cassiel) | Sin ella, más del 40% del catálogo depende de verificación manual |
| 13 | **Amazon US Associates + W-8BEN** (Cassiel) | M | Trámite (Cassiel) | Único camino para monetizar visitantes fuera de México |
| 14 | **Productos relacionados** en cada ficha ("también te puede interesar", misma categoría/rango) | M | 1 d | JoDi lo hace; sube páginas por sesión y descubrimiento interno |
| 15 | **Páginas por categoría con URL propia** (`/tech/audio/`, `/fitness/suplementos/`…) | M | 2 d | Long-tail SEO: "mejores audífonos baratos México" no tiene hoy una página que lo capture |
| 16 | **Rating estructurado** (`aggregateRating` en JSON-LD Product) con los datos que ya están en las notas | M | 0,5 d | Rich results en Google; el dato ya existe, solo falta exponerlo |
| 17 | **"Errores de precio" / ofertas relámpago** (formato con verificación rápida + alerta inmediata) | A (tráfico) | 2 d + proceso | El formato más viral de UltraOfertas; exige proceso de verificación en minutos, no horas |
| 18 | **Guías evergreen** ("cómo saber si un descuento es real", "cómo leer el mínimo histórico", "cupones bancarios explicados") | M | 1 d c/u | Autoridad + SEO; el blog hoy es 124 posts de producto y casi ninguna guía |

### P1 — Descubrimiento y SEO (enero – marzo 2027)

| # | Mejora | Impacto | Esfuerzo | Nota |
|---|---|---|---|---|
| 19 | **Páginas por país** (MX primero, luego CO/AR/CL/PE) + hreflang | M | 3 d | El sitio promete LATAM pero hoy solo hay una versión; la moneda local ya existe, falta el contenido por país |
| 20 | **Precio por gramo / por unidad en fitness** (mejor proteína por gramo, no por kilo) | M | 1–2 d | El dato que nadie más calcula; autoridad de nicho fitness |
| 21 | **Comparativas directas** ("X vs Y: precio e historial") | M | 1 d c/u | Alta intención de compra; el plan ya las contempla |
| 22 | **Medición de Core Web Vitals** (PageSpeed) + optimización (lazy-load de imágenes, preconnect) | M | 1 d | El sitio es rápido por diseño, pero no está medido; Discover premia CWV |
| 23 | **Recomendador** ("¿qué handheld / qué proteína te conviene?", quiz estático) | M | 3 d | Contenido interactivo que convierte y se comparte; en el plan para abril |

### P2 — Escala (cuando haya tracción: >2.000 visitas/mes o primer ingreso)

| # | Mejora | Impacto | Esfuerzo | Nota |
|---|---|---|---|---|
| 24 | **"Publicar oferta" con moderación** (modelo Promodescuentos + puerta de verificación Gangaka) | A (escala) | 5–8 d + moderación continua | La única vía realista de pasar de 132 a miles de productos sin multiplicar el trabajo manual |
| 25 | **Tercer nicho** (cocina/hogar, comisión 8–10%) | M | Proceso de entrada | Solo si tech y fitness ya venden (plan mes 5) |
| 26 | **Keepa API** (€49/mes) para historial de Amazon MX desde el día 1 | M | 2 d + €49/mes | Decidido NO por ahora (filosofía gratis); reevaluar con tráfico o ingresos |
| 27 | **App / extensión de navegador** (alerta de precio en la ficha de la tienda) | M | Alto | Es el territorio de Keepa; solo con tracción demostrada |
| 28 | **Precios por país con detección Cloudflare** (cabecera) como refuerzo del JS | B | 1 d | Mejora marginal sobre la detección actual |

---

## 5. Las 3 mejoras para empezar

### 1. Que el sondeo diario exista de verdad + honestidad del mínimo (P0 #1 + #2)

**Qué:** activar el cron diario 08:00 CST (`update_rates.py` →
`poll_prices.py` → `build.py` → `pytest` → deploy solo si verde), y en
la misma pasada mostrar la confianza del mínimo en cada ficha y tarjeta:
"mínimo de N días (M observaciones)"; el badge "Mínimo histórico" solo
con ≥7 observaciones; con menos, "Precio verificado — historial en
construcción".

**Por qué:** es la promesa del producto. Hoy 127 de 132 productos tienen
1 observación: el veredicto no distingue una ganga de un precio
cualquiera, y un visitante que lo note pierde la confianza en todo el
sitio. Ninguna otra mejora importa si el dato central es débil.

**Criterio de aceptación:** a los 7 días, ≥80% del catálogo con ≥7
observaciones; ninguna ficha muestra "Mínimo histórico" con menos de 7;
el log diario del cron es visible (fecha, consultados, filas, errores).

**Bloqueadores (de Cassiel):** API key de AliExpress Portals; resolver el
403 de ML desde la VM (o correr el sondeo desde su Mac).

### 2. Alertas de bajada de precio: canal de WhatsApp + Telegram y "avísame cuando baje" (P0 #6)

**Qué:** crear el canal de WhatsApp y el canal de Telegram de Gangaka
(gratis), publicar en ellos cada nuevo mínimo histórico (máx. 2–3 por
semana) + resumen semanal, y añadir en cada ficha un CTA "Avísame cuando
baje" que registre el interés (formulario sin backend → lista de correo
o mensaje; la entrega inicial puede ser el propio canal).

**Por qué:** es la única función que convierte una visita en una visita
recurrente. Keepa, MeliTrack y JoDi la tienen; Gangaka no. El tráfico
orgánico tarda 2–3 meses; el canal es el tráfico propio desde el día 1.
Además alimenta el resto: cada alerta es contenido para IG/X/FB.

**Criterio de aceptación:** ambos canales creados y enlazados en el pie
del sitio; primera alerta publicada ante el primer mínimo nuevo real;
CTA presente en las 128 fichas; ≥50 suscriptores en 30 días.

### 3. Búsqueda + ordenación + paginación (P0 #7)

**Qué:** índice JSON estático generado por `build.py` (id, nombre, nicho,
categoría, precio, mínimo, fecha) + JS en cliente: cuadro de búsqueda por
nombre, orden por precio / mayor caída vs. mínimo / más reciente, y
paginación de 24 tarjetas por página en home y nichos. Sin backend, sin
dependencias.

**Por qué:** la home actual es una lista de 128 tarjetas sin forma de
encontrar nada. Con 200+ productos será inutilizable, y el visitante
que no encuentra lo que busca no compra ni vuelve. Es también un
prerrequisito de cualquier crecimiento de catálogo.

**Criterio de aceptación:** buscar "soundcore" devuelve solo Soundcore;
ordenar por caída reordena la lista; la home carga 24 tarjetas por
página con navegación; funciona sin JS (paginación por URL) o, como
mínimo, degrada a la lista completa actual.

**Precondición en paralelo (P0 #3, 1 día):** medir clics salientes antes
de lanzar las tres, para poder decir qué mejora convierte y cuál no.

---

## 6. Qué NO hacer (aunque la competencia lo haga)

- **No publicar precios sin verificar** para igualar el volumen de JoDi
  o Promodescuentos: la confianza es el único activo diferencial; un
  precio falso la destruye.
- **No copiar el modelo UGC sin moderación**: una comunidad sin filtro
  convierte Gangaka en otro Promodescuentos peor.
- **No pagar Keepa ni ninguna herramienta** hasta que haya ingresos o
  tráfico que lo justifique (filosofía gratis del proyecto).
- **No prometer "te consigo el precio"**: la promesa es "aquí está el
  precio verificado y su mínimo", y las alertas avisan cuando baja.
- **No añadir tiendas fuera de Amazon / AliExpress / Mercado Libre**
  sin programa de afiliados activo y verificado.

---

## 7. Fuentes

- Gangaka en vivo: https://gangaka.com/ (home, 2 dic 2026),
  https://gangaka.com/producto/samsung-galaxy-s26-fe/ (ficha),
  comprobación de soft-404 con slug inexistente (devuelve 200 con la
  home).
- Repo: `docs/ARCHITECTURE.md`, `docs/PLAN_TRAFICO_ORGANICO.md`,
  `docs/PLAN_PROYECCION.md`, `docs/REFERIDOS.md`, `docs/AUDITORIA.md`,
  `data/products.json` (132 productos), `data/price_history.json` (135
  observaciones), `scripts/build.py`, `src/templates/`.
- Promodescuentos: https://www.promodescuentos.com/ (home, 2 dic 2026).
- UltraOfertas: https://ultraofertas.mx/ y
  https://ultraofertas.mx/promociones-bancarias-black-friday-2026/
  (tablas de códigos bancarios, calculadora, contador de vistas).
- JoDi Promos: https://jodipromos.com/ (archivo de 400+ páginas,
  ficha con "Verificado hace 8 días", comparador ML vs Amazon, canal
  de WhatsApp).
- Picodi: https://www.picodi.com/mx/categoria/plataformas-e-commerce
  (cupones con expiración).
- Keepa / CamelCamelCamel / MeliTrack / Melibel: guías verificadas en
  https://es.digitaltrends.com/guias/extensiones-navegador-descuentos-falsos-amazon-mercado-libre/,
  https://rappicard.mx/2026/05/23/cuales-son-las-mejores-apps-para-monitorear-ofertas-en-el-hot-sale-2026/,
  https://webadictos.com/como-saber-si-un-descuento-es-real/.

*Nota: las cifras de la competencia citadas (páginas de archivo de JoDi,
códigos bancarios de UltraOfertas, usuarios de Keepa) son las observadas
en las fuentes arriba; no se inventaron cifras de tráfico o ingresos de
terceros.*
