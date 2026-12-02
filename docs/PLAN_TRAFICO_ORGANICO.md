# Gangaka — Plan de tráfico orgánico (BORRADOR, 1 dic 2026)

Plan de trabajo de meses para maximizar el tráfico orgánico de
gangaka.com: entrar productos verificados a diario, sondear precios
a diario, publicar un blog por producto y listados, y difundir en
canales propios. **Borrador para revisión de Cassiel: nada de este
plan se ejecuta hasta su aprobación.** Reglas que no cambian:
nunca inventar precios, links ni fechas; todo precio verificado
lleva fuente y fecha; la moneda siempre va etiquetada (nunca un
"$" solo); nada se publica sin su aprobación.

Documentos base: `docs/PLAN_PROYECCION.md` (fases y metas),
`docs/PLAN_POLLING_PRECIOS.md` (sondeo por API),
`docs/PLAN_LINKS_POR_PRODUCTO.md` (25 links por recoger),
`docs/PLAN_FITNESS_SEMILLA.md` (16 productos fitness),
`docs/ARCHITECTURE.md`, `docs/DATA_SCHEMA.md`.

## 0. Estado de partida (1 dic 2026, verificado en los datos)

- **63 productos** (47 tech + 16 fitness): 62 con precio verificado, 1 pendiente.
- **59 productos publicados con link de referido verificado** (4 en datos
  sin publicar: Miyoo pendiente + 3 de Amazon sin link, aparcados).
- **62 observaciones de precio** en `data/price_history.json`,
  todas `verificacion-manual`, fechas 27 nov–2 dic 2026:
  40 de Mercado Libre, 19 de AliExpress, 3 de Amazon MX.
  62 productos tienen historial; **los 62 tienen exactamente 1
  observación**. No hay historial real todavía.
- **Fitness:** 13 productos cargados 1 dic 2026, verificados en vivo
  en Mercado Libre (suplementos, equipo, wearables); el nicho tiene
  tema naranja propio (#FF6B1A sobre #14100B) en su página y fichas.
  Excluidos: Birdman orgánica 1.17 kg (sin link válido) y bandas de
  resistencia AliExpress (material no confirmado).
- **Blog: andamiaje construido 1 dic 2026 (noche)** — sección /blog/
  con índice, posts de producto y listicles, JSON-LD Article, sitemap
  con posts, test de enlaces internos y soporte `draft: true`
  (un borrador no se genera). **4 borradores listos para revisión de
  Cassiel:** AYN Thor Base, AYN Thor Max, Nintendo Switch 2 y top 5
  descuentos de diciembre 2026. Sin cron diario todavía (ver §5).
- **Sin `scripts/poll_prices.py` ni cron diario** (todo por construir,
  ver §5).
- **Veredicto actual (`scripts/build.py`):** badge "Mínimo
  histórico" si el precio actual ≤ mínimo; "Buen precio" si está
  ≤ 5% sobre el mínimo; si no, sin badge. Veredicto del destacado:
  tonos min | good | wait. Orden de destacados por ratio
  precio/mínimo ascendente; sin historial van al final.
- **Ingresos hoy: $0.** Modelo entregado: ≈ $400 MXN por cada
  1.000 visitas mensuales (ticket ~$2.000, ~5% comisión media,
  ~10% clic, ~4% compra). El tráfico es el cuello de botella,
  no el catálogo.

## 1. Pipeline de entrada de productos

### 1.1 Fuentes (en orden de fiabilidad)

| Fuente | Qué aporta | Coste | Estado |
|---|---|---|---|
| API pública de Mercado Libre | Precio actual + disponibilidad por anuncio (sin clave) | $0 | Lista; falta elegir el `MLA...` por producto al recoger links |
| API de AliExpress Portals | Precio + comisión + link en una llamada | $0 (falta la API key de Cassiel) | Bloqueada por la clave |
| Agregadores de ofertas (Promodescuentos, LadyOferta, UltraOfertas, RadarDeProductos, JoDi Promos) | Candidatos con precio y fecha de observación | $0 | En uso como fuente de candidatos (así se verificaron los 9 de fitness) |
| Keepa (extensión gratuita) | Gráfica de historial de Amazon MX en la ficha del producto | $0 | Libre; uso manual de verificación |
| API de Keepa | Historial de Amazon MX desde 2011 + stats (mínimo, media) | ~€49/mes (ver §1.4) | Por evaluar |
| Verificación manual de Cassiel | Precio de usados de Marketplace, productos sin API | Su tiempo | En uso (9 de 12 observaciones) |
| Amazon PA-API | Precio actual por ASIN | $0 (falta cuenta en regla) | Bloqueada: 0 ventas + fiscal incompleto |

**Regla de oro:** los agregadores y Keepa dan **candidatos**,
nunca el precio publicado. El precio solo entra si se verifica
en la tienda (ficha viva o API oficial) con fuente y fecha.
Un precio de agregador sin verificar en tienda es una pista,
no un dato.

### 1.2 Puerta de verificación (nada entra sin esto)

1. **Candidato:** nombre exacto, tienda, URL del anuncio o ASIN/
   `MLA...`/ID de AliExpress, precio visto, fecha, fuente.
2. **Verificación:** el precio se comprueba en la tienda viva o
   por API el mismo día. Si la ficha cambió o el anuncio ya no
   existe, el candidato se descarta (se anota el motivo, no se
   guarda como pendiente eterno).
3. **Carga:** entra en `data/products.json` con `price.status:
   verified` + `source` + `source_date`, `stores`, `links` (o
   `null` si el link aún no se recogió) y `external_ids` cuando
   exista (MLA, ASIN, ID de AliExpress). Un commit por lote
   (`datos: alta <n> productos (<nicho>)`), con tests en verde.
4. **Rechazo:** candidato que no pasa verificación o que no tiene
   tienda con programa de afiliados activo queda registrado como
   rechazado con motivo (no se vuelve a evaluar sin un cambio).

### 1.2b Regla de calidad para productos de referidos (1 dic 2026, Cassiel)

Un producto solo entra (y solo se queda) si cumple todo esto:

- **El link de referido funciona:** se verifica en vivo antes de
  cargarse (ver plan de links).
- **Buenas reviews:** el producto tiene buenas valoraciones en la
  tienda (rating y número de reseñas razonables para su categoría).
- **Buen precio:** competitivo frente a su propio historial — el
  veredicto ("Mínimo histórico" / "Buen precio") lo refleja; un
  precio alto sin descuento no es una oferta.
- **Precio efectivo (cupones y promos bancarias):** el precio que
  cuenta es el efectivo tras cupones y promociones bancarias
  (Buen Fin, Black Friday, Cyber Monday, MSI, bonificaciones).
  Si hay cupón o promo vigente, se anota y el veredicto se
  calcula sobre el precio efectivo.
- **AliExpress (1 dic 2026, Cassiel):** los cupones muchas veces
  hay que canjearlos primero al inicio de la página y después se
  aplican solos al producto. La leyenda del propio producto que
  dice a cuánto bajaría es una pista, pero el total final se
  confirma en el checkout (sin comprar): en la Thor Base 1 dic
  la leyenda decía MX$6,222 y el checkout dio MX$6,612.56
  (la promo de MX$1,410 no apareció como código canjeable).
  Solo se aplica el mejor código AliExpress por pedido; los
  Perks (−MX$20) sí se acumulan. Ojo: en algunas publicaciones
  los impuestos se calculan hasta el final, en el carrito al
  momento de pagar — el total final se revisa en el checkout
  (sin comprar).
- **Regla de rango en AliExpress (1 dic 2026, Cassiel):** en las
  publicaciones de AliExpress dar solo un RANGO o un precio
  PROMEDIO, porque el total varía según la cuenta de cada quien
  (ventajas, bonificaciones, cupón especial). Texto a usar en
  cada publicación: "En AliExpress el precio final varía según
  tu cuenta (cupones, Perks y bonificaciones): el rango
  verificado es de MX$X a MX$Y con envío incluido".
- **Precio final manda (1 dic 2026, Cassiel):** se compara el
  precio TOTAL (producto + envío); si el final sigue siendo el
  más bajo, se recomienda el producto, aunque el envío se pague.
  La búsqueda empieza por la página del vendedor oficial, que
  normalmente ofrece los precios más bajos.
- **Necesidad real o nicho específico:** algo que alguien realmente
  necesita o busca dentro de tech o fitness, no relleno de catálogo.
- **Vendedor oficial, no revendedor:** la tienda es la oficial de
  la marca o el vendedor oficial en ML/AliExpress; se descartan
  anuncios de revendedores.
- **Envío gratis:** el anuncio ofrece envío gratis. **Excepción
  (1 dic 2026, Cassiel):** el envío pagado se acepta si la oferta
  es realmente buena y el envío no es excesivo — nada de precios
  de envío que parezcan estafa. El precio efectivo total
  (producto + envío) debe seguir siendo bueno.

Principio general: si una persona ve la página, el producto le
tiene que interesar de verdad. Un producto que falle cualquiera
de estos puntos se registra como rechazado con motivo.
Manolo puede buscar un precio y recomendarlo en la página
cuando sea bueno (con cupón/promo incluido).

- **Privacidad (1 dic 2026, Cassiel):** cero nombre personal en
  el sitio visible. Nada de "Cassiel" en notas, fuentes ni
  placeholders. Contacto genérico del dominio:
  contacto@gangaka.com (con redirección al correo personal).
- **Solo Amazon, AliExpress y Mercado Libre (1 dic 2026,
  Cassiel):** nada de Facebook Marketplace ni venta entre
  particulares. Un producto que solo exista como anuncio de
  Marketplace se omite COMPLETAMENTE del catálogo (datos y
  historial), aunque su precio esté verificado.
- **Solo se publica con link de referido efectivo (1 dic 2026,
  Cassiel):** el build solo publica productos con al menos un
  link no-null en `links{}`. Si un producto es incompatible,
  no se puede generar su link, o el link no funciona
  específicamente para ese producto, se omite y se busca otro
  similar de otra publicación; si no se encuentra, se omite el
  producto por completo. Los productos sin link quedan en datos
  como pendientes de recoger su link, pero no se publican.

Para no perder candidatos se propone un archivo ligero
`data/intake.json` (a crear cuando arranque el pipeline): una
fila por candidato con `name`, `niche`, `store`, `url`,
`price_seen`, `date_seen`, `source`, `status`
(`candidate` | `verified` | `rejected`) y `reason`. Se revisa
a diario; lo que lleva 7 días en `candidate` sin verificar se
descarta (el precio ya cambió).

### 1.2c Variantes y empatía con el visitante (1 dic 2026, Cassiel)

- **Dos versiones por producto:** la versión más barata y la
  versión calidad-precio (p. ej., AYN Thor base y Thor Pro/Max).
  Ambas se verifican y se muestran; el visitante elige según
  su bolsillo.
- **Pensar como el visitante:** es gente que tarda mucho tiempo
  en juntar ese dinero. El trabajo es ayudarles a encontrar un
  buen precio correctamente — no empujarles el producto más caro.
- **Rechazado 1 dic 2026:** thermal pads (phase-change) —
  demasiado específico y de nicho; una persona curiosa no lo
  va a comprar.

### 1.3 Meta diaria: 3 productos verificados/día (15/semana)

No "infinitos": el coste real por producto es de **25–35 minutos**:

- 5 min: encontrar el candidato (agregador, bestseller, API).
- 10 min: verificar el precio en tienda o API + fuente + fecha.
- 5 min: cargar `external_ids` / links si ya existen.
- 10 min: build + tests + revisión + commit.

3/día ≈ 1,5 h/día de trabajo de orquestación y verificación.
**Techo: 5/día** (2,5 h/día), solo en semanas con APIs activas
(ML + AliExpress), porque la verificación manual de Amazon no
escala. El cuello de botella no es encontrar productos, es
verificarlos y enlazarlos: los 25 links por producto pendientes
y la revisión de Cassiel mandan más que la entrada bruta.

Con 3/día: 18 productos (hoy) → ~35 a fin de dic → ~55 a fin
de ene (con fitness) → ~75 a fin de feb → **100+ en abril**,
un mes antes que la meta de `PLAN_PROYECCION.md`. La meta de
100+ productos en mayo se mantiene como mínimo, no como techo.

### 1.4 Keepa: evaluación (cobertura verificada, precio por reconfirmar)

- **Cobertura: verificada 1 dic 2026 en la documentación oficial
  de Keepa.** Keepa cubre 11 marketplaces de Amazon, incluido
  **amazon.com.mx (domainId 11)**; la API `/product` devuelve
  historial por ASIN (1 token por ASIN) y estadísticas (mínimo,
  media). El historial de MX cubre desde que Keepa rastrea ese
  marketplace (amazon.com.mx existe desde 2015), no desde 2011
  (esa fecha es de Keepa en general).
- **Precios (verificado 1 dic 2026 en keepa.com/api/pricing):**
  API Starter **€49/mes** (20 tokens/minuto, 892.800 tokens/mes);
  Pro (solo datos de vendedor, no API) €29/mes; extensión,
  gráficas y alertas gratis. Keepa cobra solo en euros y sin
  prueba gratis.
- **Coste de uso:** una petición de producto cuesta 1 token por
  ASIN (hasta 100 por petición); historial y stats no cuestan
  extra. Con 28 productos Amazon MX (13 tech + 15 fitness),
  una pasada diaria son 28 tokens: cabe en el plan Starter.
- **Qué resolvería:** historial real de Amazon MX desde el día 1
  (el mínimo dejaría de ser "el precio de ayer"), en vez de
  esperar semanas de sondeo diario. El historial importado se
  guardaría con `source: keepa-api` y quedaría marcado como
  importado, no como observación propia.
- **Qué NO resolvería:** nada de ML ni AliExpress (Keepa es solo
  Amazon), y no da links de afiliado.
- **Matemática honesta:** ~€49/mes ≈ $950 MXN/mes. Con el modelo
  de ingresos del sitio (~$400 MXN por 1.000 visitas), Keepa se
  paga solo a partir de ~2.400 visitas/mes que conviertan como
  el modelo supone. Hoy, con tráfico ~0, es un coste, no una
  inversión que se pague sola. **Decisión de Cassiel (§9.1).**
- **Uso gratuito ya:** la extensión de Keepa (gratis, sin cuenta)
  sirve para verificar a mano la gráfica de un producto de Amazon
  MX antes de darlo por verificado. Eso se usa desde ya, sin pagar.

## 2. Historial de precios y veredicto de oferta

### 2.1 El problema de hoy: el mínimo es el precio de ayer

Con 21 de 22 productos con 1 sola observación, el mínimo
histórico es igual al precio actual: hoy los 21 verificados
muestran "Mínimo histórico" porque no hay con qué compararlos.
El badge es honesto (el cálculo es correcto) pero **débil**:
no dice si la oferta es buena, solo que no hay datos mejores.

### 2.2 Cómo se endurece el veredicto

- **Sondeo diario (§5):** cada día añade 1 fila por producto y
  tienda. A los 7 días, el mínimo ya es un mínimo de una semana;
  a los 30 días, de un mes. El veredicto gana dientes solo.
- **Confianza del mínimo (nuevo, a añadir a la ficha):** junto
  al badge, mostrar "mínimo de N días (M observaciones)".
  Un "Mínimo histórico" con 1 observación y uno con 40 no valen
  lo mismo y el visitante lo debe ver.
- **Reglas del badge (no cambian):** actual ≤ mínimo →
  "Mínimo histórico"; actual ≤ mínimo × 1,05 → "Buen precio";
  si no, sin badge y veredicto "espera". El umbral del 5% se
  mantiene porque es el que ya valida el build y los tests.
- **Nuevo mínimo (alerta):** cuando una observación nueva queda
  por debajo del mínimo anterior, es un evento: entra en el
  canal de alertas el mismo día (§4) y la ficha lo marca.
- **Sin precio = sin fila:** si una API no devuelve precio
  (anuncio pausado, sin stock), no se escribe nada y el producto
  se marca para revisión. Nunca se rellena con el precio de ayer.
- **Productos sin API (usados de Marketplace):** no se sondean;
  su precio es una referencia verificada manualmente con fecha
  y fuente, y se marca como tal. Nunca se presentan como oferta
  de tienda ni entran en alertas de bajada.

### 2.3 Qué significa "una oferta es buena" en Gangaka

Tres condiciones, todas visibles en la ficha:

1. Precio actual ≤ mínimo histórico × 1,05 (badge).
2. El mínimo tiene al menos 7 días / 7 observaciones (confianza).
3. La observación es de hoy o ayer (precio fresco, no de hace
   una semana).

Si falta la 2 o la 3, la ficha lo dice ("mínimo con pocos datos",
"precio verificado el <fecha>"). La promesa de "El Radar" es
esa: no vender humo con un mínimo de un solo dato.

## 3. Motor de contenido: blog por producto + listados

### 3.1 Sección y URLs

Nueva sección **/blog/** (el build no tiene blog todavía;
`ARCHITECTURE.md` §7 lo dejaba para cuando el piloto tech
tuviera tracción: ese momento es este plan). Dos tipos de página:

- **Post de producto:** `/blog/<slug-del-producto>/` — un post
  por producto verificado. No duplica la ficha
  (`/producto/<slug>/`): el post explica y recomienda; la ficha
  es el dato (precio, historial, tiendas).
- **Listado:** `/blog/top-10-<categoria>/`,
  `/blog/mejor-<producto>-para-<caso>/`, etc.

El sitemap lo regenera `build.py` en cada build (ya lo hace
con las fichas); los posts entran en el mismo sitemap.
**Estado 1 dic 2026: implementado** — `/blog/` existe (índice +
posts), los borradores (`draft: true`) no se generan, y el build
falla si un enlace interno apunta a una página que no existe (§3.5).

### 3.2 Plantilla del post de producto (fija, sin improvisar)

1. **Título SEO:** `<Producto> hoy: $<precio> <moneda>
   (<veredicto>) | Gangaka`. Ej.: "MSI Claw 8 AI+ hoy: $18,904
   MXN (mínimo histórico) | Gangaka". Título con precio y
   veredicto, no con clickbait.
2. **Meta description:** precio actual, mínimo histórico,
   diferencia y fecha de verificación, en 150 caracteres.
3. **Veredicto arriba:** badge + diferencia vs. mínimo +
   confianza del mínimo (§2.2) + fecha de la última
   observación. Lo primero que se lee es si conviene comprar hoy.
4. **Precio e historial:** sparkline del historial + tabla de
   observaciones (fecha, tienda, precio, fuente). Los números
   los genera un script desde `data/price_history.json`, nunca
   se escriben a mano.
5. **Dónde comprarlo:** botones con los links reales; si no hay
   link, "Enlaces de compra próximamente" (misma regla que la
   ficha).
6. **Para quién sí / para quién no:** 3–4 líneas honestas
   (quién lo aprovecha, quién debería esperar o elegir otro).
7. **Qué mirar antes de comprar:** vendedor, garantía,
   condición (nuevo/usado), envío. Sin inventar: solo lo que
   dice la ficha o la tienda.
8. **Preguntas frecuentes (2–3):** las que de verdad preguntan
   los compradores de ese producto.
9. **Fecha de actualización:** "Precios verificados el
   <fecha>". Cuando el precio cambia, el post se actualiza y la
   fecha cambia; no se republica como nuevo.
10. **Voz: review de YouTuber, no ficha técnica** (regla del
    dueño, 1 dic 2026): el post vende el producto atacando los
    puntos de dolor del lector (no tener tiempo para jugar,
    audífonos que lastiman, la consola que no has comprado),
    explica por qué te ayuda en tu día a día y qué beneficios
    reales te da (llevarlo a todos lados, jugar en cualquier
    rato, reencontrarte con los juegos, jugar con familia y
    amigos). Tono directo, en segunda persona, entusiasta pero
    honesto. Sin inventar: cada cifra, especificación y promesa
    sale de la ficha verificada o de `products.json`; lo que no
    está verificado no se afirma (ni chip, ni batería, ni
    rendimiento que no diga la ficha).

JSON-LD: `Product` (precio, moneda, disponibilidad) en la ficha
y `Article` (título, fecha de publicación y de modificación)
en el post. `og-image` pendiente en el repo: sin imagen social
no hay buen CTR en redes; es un pendiente, no un detalle.

**Implementación 1 dic 2026:** la plantilla vive en
`src/templates/blog_post.html` y el build la compone en
`scripts/build.py` (`verdict_box_html`, `observations_table_html`,
`blog_post_jsonld`): título SEO con precio + veredicto generado
desde los datos (en AliExpress, el rango de checkout
`checkout_min`/`checkout_max` de `products.json`), sparkline y
tabla de observaciones generadas desde `price_history.json`,
botones con los links reales y JSON-LD `Article`. El cuerpo
Markdown del post (`data/posts/*.md`) lleva solo las secciones
editoriales (para quién sí/no, qué mirar, FAQ). Al publicar un
borrador, la fecha debe ser la del día de publicación (regla del
dueño: la fecha del post es la fecha real de publicación).

### 3.3 Formatos de listado (el grueso del tráfico)

| Formato | Ejemplo | Para qué rinde |
|---|---|---|
| Top 10 por categoría | "Top 10 handhelds por precio (dic 2026)" | Captura búsquedas amplias; se actualiza cada mes |
| Top 5 por presupuesto | "Top 5 por menos de $5,000 MXN" | Intención de compra alta |
| Mejor para X caso | "Mejor handheld para jugar en el camión", "Mejor proteína para empezar" | Búsqueda larga y específica, poca competencia |
| Mejor para X persona | "Mejor consola para un principiante", "Mejor creatina si ya tomas proteína" | El visitante se reconoce; convierte mejor |
| Comparativa directa | "MSI Claw 8 AI+ vs ROG Xbox Ally X20: precio e historial" | Decide entre dos productos del catálogo |
| Mejor por gramo / por peso | "Mejor proteína por gramo de proteína (no por kilo)" | Autoridad: el dato que nadie más calcula |

Reglas de los listados: solo entran productos verificados con
link activo (la regla de `PLAN_PROYECCION.md` mes 3 se adelanta
a este plan: sin link no hay lista, el producto queda fuera
hasta tenerlo); cada puesto enlaza a su ficha y a su post;
el listado lleva fecha y se re-publica actualizado (no se crea
uno nuevo cada mes con el mismo título).

### 3.4 Cadencia realista

- **1 post de producto/día, lunes a viernes (5/semana).**
- **1–2 listados/semana.**
- Total: ~7 páginas nuevas/semana, ~30/mes.

Coste: un post ~20–30 min (los números los genera el script,
Manolo escribe el texto); un listado ~45–60 min. Son ~4–5 h
de redacción/semana + ~30 min de revisión por lote de Cassiel.
El post va detrás del producto: primero se verifica y se carga
(§1), el post sale cuando el producto ya tiene al menos 2
observaciones (si no, el post no puede hablar de historial).

El freno no es escribir, es **aprobar**: con 5 posts/semana,
Cassiel no puede revisar uno por uno sin que se le coma el día.
Propuesta: **revisión semanal por lote** (el lunes se le entrega
el lote de la semana con precio y veredicto de cada post; él
aprueba o corrige en bloque). Decisión de Cassiel (§9.2).

**Primera tanda (1 dic 2026, borradores en `data/posts/`):**
AYN Thor Base, AYN Thor Max, Nintendo Switch 2 y top 5 descuentos
de diciembre 2026. Pendientes de la revisión de Cassiel; al
aprobar cada uno se le quita `draft: true` y se pone la fecha al
día de publicación.

### 3.5 Enlaces internos (la red que sube el tráfico)

- Cada post enlaza a su ficha, a su página de nicho y a 2–3
  productos relacionados (misma categoría o mismo rango).
- Cada listado enlaza a todas las fichas y posts de sus puestos.
- Cada ficha enlaza a su post y al listado donde aparece.
- Home y páginas de nicho enlazan a los posts y listados nuevos
  (sección "Recién publicado").
- Nada de enlaces rotos: el build falla si un enlace interno
  apunta a una página que no existe (test a añadir).

## 4. Canales de difusión

Cuentas de Gangaka hoy: **ninguna existe**. Todo lo de abajo es
creación + contenido. Orden: primero el sitio con algo que
difundir (posts y alertas reales), luego los canales; un canal
vacío no trae tráfico, trae rebote.

| Canal | Contenido | Cadencia | Estado / qué falta |
|---|---|---|---|
| **Instagram** (@gangaka) | "Radar del día": el destacado con precio, mínimo y badge (carrusel o Reel corto); historias con bajadas nuevas | 1/día | No existe. Crear cuenta + verificar (SMS de Cassiel) |
| **X** (@gangaka) | Alerta de nuevo mínimo + post del día + enlace; hilo semanal "los 5 mejores precios de la semana" | 1–2/día | No existe. Crear cuenta + verificar |
| **WhatsApp** (canal) | Resumen semanal (viernes) + alerta inmediata de nuevo mínimo histórico (máx. 2–3/semana) | 1/semana + alertas | No existe. Plantillas ya probadas en TrabajaIA como referencia; crear canal |
| **Telegram** (canal) | Espejo de WhatsApp + comunidad: el canal donde se responde | 1/día (espejo) | No existe. Crear canal (gratis, sin verificación de pago) |
| **Facebook** (página) | Mismo contenido que Instagram (republicación) + listados | 3/semana | No existe. Crear bajo el perfil personal de Cassiel, nunca bajo Tiendas Platino |
| **TikTok** (@gangaka) | Video 30–45 s: "¿vale la pena hoy?" por producto destacado | 2–3/semana | No existe. Crear cuenta (el Gmail trabajaia.lat@gmail.com es de TrabajaIA, no de Gangaka; decidir correo) |

**Qué NO se hace:** publicar el mismo texto en todos lados
(cada canal tiene su formato), comprar seguidores, prometer
"te consigo el precio" (la promesa es "aquí está el precio
verificado y su mínimo"), ni publicar un precio sin su fecha.

**Contenido que no es el post:** el canal no es un RSS. Cada
publicación lleva el veredicto ("mínimo histórico", "espera")
y el precio con moneda; sin eso es ruido y la gente se va.
Cuando aplique, la publicación incluye el cupón o la promoción
bancaria vigente y el precio efectivo tras aplicarla — eso es
lo que hace que la oferta valga.

## 5. Automatización y operación (el trabajo de ingeniero de datos)

### 5.1 Cron diario (08:00 CST)

Orden fijo, cada día:

1. `scripts/update_rates.py` (tasas, ya existe).
2. `scripts/poll_prices.py` (a construir, ver
   `PLAN_POLLING_PRECIOS.md` §5): ML primero, AliExpress
   cuando esté la clave, Amazon cuando esté la PA-API.
   Reglas: 1 observación por producto/tienda/día, append-only,
   sin precio = sin fila, credenciales solo por entorno,
   log por corrida (fecha, consultados, filas, errores).
3. `scripts/build.py` (regenera el sitio con el mínimo
   actualizado).
4. `pytest tests/` — si falla, no hay deploy.
5. Deploy a Cloudflare Pages solo si todo está en verde.

**Cadencia real:** el sondeo es diario, no por horas. Ver §8
por qué "cada hora" no es viable ni útil en este diseño.

### 5.2 Qué se revisa y cuándo

**Cada día (Manolo, ~30 min):**

- Log del cron: ¿cuántas filas entraron? ¿qué tienda falló?
- Intake (§1.2): candidatos nuevos, verificaciones pendientes,
  descartes.
- Nuevos mínimos históricos: ¿hay alerta que publicar hoy?
- Precios con más de 7 días sin observación: marcar para
  re-verificación manual.

**Cada semana (Manolo, lunes ~09:30, como la auditoría de
TrabajaIA):**

- Auditoría del sitio: home, nichos, fichas, blog, sitemap
  (200), enlaces rotos, páginas sin actualizar.
- Lote de contenido de la semana para aprobación de Cassiel.
- Métricas de la semana (visitas, páginas vistas por ficha,
  clics si se miden, errores de polling por tienda).

**Cada mes (Manolo, reporte corto):**

- Visitas y páginas vistas (Cloudflare Web Analytics, ya
  activo en el dominio hermano; activar en gangaka.com).
- Páginas indexadas (Search Console) y posición media de las
  10 páginas con más impresiones.
- Comisiones por programa (paneles de Amazon Associates, ML
  Afiliados, AliExpress Portals — revisión manual, los
  programas no devuelven si alguien aplicó o compró por qué
  enlace en tiempo real).
- Calidad de datos: % de productos con ≥7 observaciones,
  % con link verificado en vivo, % con precio de ≤7 días.
- Ingresos: se reportan como son ($0 si son $0), nunca
  proyectados como conseguidos.

### 5.3 Calidad de datos (lo que hace esto ingeniería, no un blog)

- **Append-only:** `price_history.json` nunca se reescribe;
  un dato malo se corrige añadiendo la observación correcta,
  no borrando la fila (el error queda visible en el historial
  del repo).
- **Validación en el build:** `verified` exige precio + fuente
  + fecha; `pending` prohíbe precio; todo link debe ser
  `https://` o `null` (ya implementado en `build.py`).
- **Nuevos tests por cada regla nueva:** confianza del mínimo,
  enlaces internos, `external_ids` (ver
  `PLAN_POLLING_PRECIOS.md` §5).
- **Logs fuera del repo:** cada corrida de polling deja su log
  junto al cron, no en git.
- **Escala:** si el catálogo pasa de ~200 productos, evaluar
  DuckDB + Prefect (mismo camino Fase B de TrabajaIA, ver
  `PLAN_PROYECCION.md` mes 4). Antes de 200, JSON + scripts
  stdlib bastan.

## 6. Fases por mes (dic 2026 – may 2027)

Este plan revisa al alza las metas de catálogo de
`PLAN_PROYECCION.md` (que pedía 100+ productos en mayo; este
plan llega en abril). Las metas de ingresos y suscriptores se
mantienen.

### Mes 1 — Diciembre 2026: cimientos

- `scripts/poll_prices.py` solo ML + cron diario 08:00 CST.
- `data/intake.json` en uso; entrada 3/día verificados.
- Andamiaje del blog (/blog/, plantilla de post, JSON-LD,
  sitemap con posts, test de enlaces internos) — **HECHO 1 dic 2026**
  (4 borradores: 3 posts + 1 listado).
- Search Console + Web Analytics en gangaka.com.
- Cuentas de Instagram y X creadas (si Cassiel lo aprueba).
- Primeras guías evergreen del plan original (cómo elegir
  handheld, cómo leer el mínimo histórico).

**Hitos medibles:** 35 productos (18 + 17) · ~200 observaciones
de precio · 8 posts de producto + 2 listados · 31 páginas
indexables · polling ML sin errores 5 días seguidos.

### Mes 2 — Enero 2027: fitness + listados + canales

- Nicho fitness dentro de `products.json`: 16 productos semilla
  (9 verificados + 7 verificados en enero), categorías
  `suplementos` / `equipo` / `wearables` en el esquema.
- Blog a ritmo completo: 5 posts/semana + 1–2 listados/semana.
- Canales en vivo: IG 1/día, X 1–2/día, WhatsApp y Telegram
  con resumen semanal + alertas de nuevo mínimo.
- AliExpress API activa si Cassiel pasó la clave (§7).

**Hitos medibles:** 55 productos · ~600 observaciones ·
30 posts de blog + 8 listados · 100+ páginas indexables ·
primeras visitas orgánicas en Search Console.

### Mes 3 — Febrero 2027: comunidad y alertas

- Newsletter semanal con las mejores ofertas (mismo backend
  Buttondown del plan de TrabajaIA, lista separada — decisión
  de Cassiel, ver §9.3).
- Alertas de "mínimo histórico" en fichas y canales.
- Regla de catálogo: solo se publican en listados productos
  con link de referido activo.

**Hitos medibles:** 75 productos · 50 posts + 14 listados ·
100 suscriptores de alertas · primer ingreso por referidos > $0.

### Mes 4 — Marzo 2027: escala del catálogo

- Feed de novedades (ofertas nuevas de la semana) + RSS.
- Comparativas por categoría (mejor handheld por precio, mejor
  proteína por gramo).
- Evaluación de DuckDB + Prefect si el catálogo se acerca a 200.

**Hitos medibles:** 90 productos · 70 posts + 20 listados ·
comunidad de 500 (suma de canales).

### Mes 5 — Abril 2027: segundo nicho maduro

- Fitness al mismo nivel que tech (historial, comparativas,
  guías).
- Tercer nicho solo si tech y fitness ya venden: cocina/hogar
  es el candidato (8–10% de comisión, ofertas frecuentes).

**Hitos medibles:** 100+ productos · 90 posts + 25 listados ·
25 guías evergreen.

### Mes 6 — Mayo 2027: revisión de 6 meses

- Revisión completa: ingresos, tráfico, qué nicho rinde,
  qué se corta. Plan v2 para el segundo semestre.
- El proyecto como portafolio de Data Engineer (pipeline,
  calidad de datos, orquestación, observabilidad).

**Hitos medibles:** 110+ productos · 100+ posts de blog ·
200+ páginas indexadas · 500 suscriptores de alertas ·
ingresos por referidos > $0 y con tendencia.

## 7. Qué hace Cassiel él mismo / qué hace Manolo

| Tarea | Quién |
|---|---|
| Información fiscal en Amazon MX (pagos bloqueados) | **Cassiel** — sin esto no se cobra nada de Amazon, por mucho tráfico que haya |
| Documentos del Facturador de Mercado Libre | **Cassiel** |
| API key de AliExpress Portals (como variable de entorno, nunca por chat) | **Cassiel** la saca de su panel; Manolo la carga |
| Crear cuenta Amazon US Associates + W-8BEN | **Cassiel** (después, baja prioridad) |
| Crear cuentas de Instagram, X, WhatsApp, Telegram, Facebook, TikTok (SMS/verificación) | **Cassiel** crea y verifica; Manolo opera el contenido |
| Elegir el anuncio de ML por producto (mejor precio + reputación) al recoger links | **Cassiel** |
| Aprobar el lote semanal de contenido | **Cassiel** (~30 min/semana) |
| Sondeo diario, build, tests, deploy | **Manolo** (cron) |
| Entrada de productos (3/día), verificación, commits | **Manolo** |
| Redacción de posts y listados (números generados desde los datos) | **Manolo** |
| Auditoría semanal, reporte mensual, revisión de métricas | **Manolo** |
| Publicación en canales | **Manolo** (con el texto aprobado en el lote semanal o con el formato fijo de alertas) |

## 8. Riesgos y límites honestos

- **No se puede mejorar "cada hora".** El sitio es estático
  y las APIs dan el precio actual una vez al día: un sondeo
  por horas quemaría cuotas (Keepa: tokens por minuto;
  PA-API: cuotas ligadas a ventas) y no cambiaría nada, porque
  los precios de estas tiendas no se mueven cada hora de forma
  que importe. La promesa honesta es: **nuevo mínimo detectado
  en menos de 24 h y publicado el mismo día**. Lo que sí se
  revisa a diario es la entrada, los logs y las alertas.
- **La PA-API de Amazon está bloqueada** hasta tener 3 ventas
  calificadas en 180 días y la información fiscal completa.
  Mientras tanto, los 13 productos de Amazon MX se verifican
  a mano (o con Keepa, si se aprueba). Sin ventas, no hay
  sondeo automático de Amazon, por mucho que crezca el catálogo.
- **El volumen sin verificación rompe la promesa.** "El Radar"
  vale porque cada precio está verificado. Meter 20 productos
  al día sin verificar convertiría el sitio en otro agregador
  más, y Google y los visitantes lo notan. La meta de 3/día es
  el equilibrio entre crecer y no mentir.
- **La cuenta de Amazon MX se puede cerrar** si no genera 3
  ventas en sus primeros 180 días. Las primeras ventas importan
  más que el producto número 100: sin cuenta, se caen los 13
  links de Amazon MX y el tag `gangaka-20`.
- **El tráfico orgánico tarda.** Un dominio nuevo no posiciona
  en una semana: los primeros 2–3 meses el tráfico vendrá de
  los canales y de búsquedas largas, no de la home. El plan
  mide impresiones y posiciones, no solo visitas, para no
  engañarse.
- **Aprobación de contenido:** si el lote semanal no se revisa,
  el blog se atasca. El plan asume ~30 min/semana de Cassiel;
  sin eso, la cadencia cae a lo que él pueda revisar.
- **Keepa cuesta ~€49/mes** y solo cubre Amazon. No es magia:
  sin tráfico que convierta, es un gasto (ver §1.4).
- **Sin `og-image`, el CTR en redes sufre.** Es un pendiente
  pequeño con impacto grande en difusión.

## 9. Decisiones que necesita Cassiel

1. **¿Keepa API? DECIDIDO 1 dic: NO por ahora.** Filosofía de
   Cassiel: no gastar hasta que el proyecto genere dinero — nada
   de plugins ni apps que cuesten. Cobertura de Amazon MX
   verificada (domainId 11); el precio (Starter €49/mes,
   20 tokens/min) verificado 1 dic 2026 en
   keepa.com/api/pricing. Ruta gratis: sondeo diario + extensión
   de Keepa para verificar a mano; los veredictos tardan 2–4
   semanas en tener dientes. Se reevalúa cuando haya tráfico o
   ingresos.
2. **¿Cadencia de contenido y aprobación? DECIDIDO 1 dic:
   trabajo continuo, revisión diaria.** No hay lote semanal de
   lunes: Manolo trabaja a diario en el sitio (entrada de
   productos, precios, blog, difusión) usando Gemini y ChatGPT,
   y el contenido se manda a revisión de Cassiel a diario,
   cuando esté listo. Nada se publica sin su visto bueno al
   texto exacto. Cadencia objetivo: 1 post de producto/día
   (lun–vie) + 1–2 listados/semana.
3. **¿Cuentas y canales ahora?** Crear Instagram y X de
   Gangaka (@gangaka, verificar disponibilidad), canal de
   WhatsApp + Telegram para alertas, y página de Facebook
   (bajo su perfil personal). TikTok: correo decidido 1 dic
   (gangaka.lat@gmail.com, se crea desde su celular) y si entra
   ahora o en el mes 2. Y si el newsletter
   semanal de Gangaka usa Buttondown con lista separada
   (mismo backend que el plan de TrabajaIA) o espera a
   febrero 2027.
