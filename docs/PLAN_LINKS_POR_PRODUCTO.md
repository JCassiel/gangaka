# Gangaka — Plan de recolección de links por producto (1 dic 2026)

Qué link de compra falta por cada uno de los 18 productos tech de
`data/products.json`, dónde se consigue y qué necesita Cassiel para
cada uno. **Ningún link está inventado aquí:** los campos `links` de
`data/products.json` están todos en `null` (salvo los dos productos
usados de Marketplace, que no llevan link) y solo se cargan cuando se
copian de la cuenta del dueño y se verifican en vivo.

## Estado general (links ya cargados, `data/stores.json`)

| Programa | Link general | Estado |
|---|---|---|
| Amazon MX | https://www.amazon.com.mx/?tag=gangaka-20 | ✅ CARGADO |
| AliExpress Portals | https://s.click.aliexpress.com/e/_c3Z6j9mH | ✅ CARGADO |
| Mercado Libre MX | https://www.mercadolibre.com.mx/social/cassiel?matt_word=cassielrom&matt_tool=20380413&forceInApp=tr | ✅ CARGADO |
| Amazon US | `null` | ⏳ PENDIENTE (sin cuenta aún) |

**El link general NO es el link por producto.** Cada ficha necesita su
propio link de afiliado al anuncio concreto del producto. El link
general sirve como respaldo (home de la tienda) y como prueba de que
el tag / la etiqueta del afiliado existen y funcionan.

**Total pendiente: 25 links por producto** (13 Amazon MX, 8 Mercado
Libre MX, 4 AliExpress) sobre 16 productos con tienda. Los 2
productos usados de Facebook Marketplace no llevan link: no existe
programa de afiliados para ese canal.

## Cómo se genera cada tipo de link

### Amazon MX — SiteStripe / generador de Associates

- **Dónde:** en la cuenta de Cassiel en afiliados.amazon.com.mx,
  con la sesión iniciada. Dos vías: (a) **SiteStripe**, la barra que
  aparece arriba cuando navega por amazon.com.mx con la sesión de
  Associates activa — botón "Obtener enlace" en la página del
  producto; (b) generador de enlaces en el panel de Associates,
  pegando la URL del producto.
- **Formato que debe salir:** URL del producto con `?tag=gangaka-20`
  (mismo tag del link general ya cargado; verificar que el tag sea
  `gangaka-20`, no el viejo `recomendalia-20`).
- **Qué necesita Cassiel:** abrir cada página de producto en su
  navegador (sesión Associates MX activa) y copiar el enlace de
  SiteStripe, o pegarla en el generador del panel. Son 13 productos.
- **Bloqueo vigente:** la cuenta muestra información fiscal
  incompleta y los pagos están bloqueados hasta completarla
  (ver `docs/REFERIDOS.md`). Los links se pueden generar igual, pero
  **no se cobra** hasta resolver lo fiscal.

### Mercado Libre MX — generador de Afiliados (por producto, obligatorio)

- **Dónde:** en el panel de Mercado Libre Afiliados
  (mercadolibre.com.mx/afiliados), generador de links. ML **no tiene
  link general de home**: el generador rechaza URLs que no son de
  producto. Cada link se genera pegando la URL del anuncio concreto
  y apunta al perfil del afiliado (`cassielrom`).
- **Formato que debe salir:** URL del anuncio con parámetros de
  afiliado (`matt_word=cassielrom`, `matt_tool=...`), como el link
  general ya cargado.
- **Qué necesita Cassiel:** buscar cada producto en Mercado Libre,
  elegir el anuncio (vendedor con buena reputación, preferible
  tienda oficial o MercadoLíder), pegar su URL en el generador de
  Afiliados y copiar el link resultante. Son 8 productos.
- **Bloqueo vigente:** el Facturador de ML pide documentos fiscales
  para cobrar las comisiones (ver `docs/REFERIDOS.md`). Los links se
  pueden generar igual, pero **no se cobra** hasta resolverlo.
- **Decisión por producto:** si un producto tiene varios anuncios,
  Cassiel elige uno (el de mejor precio + reputación). Esa elección
  queda registrada en el commit que carga el link.

### AliExpress — Portals Link Generator

- **Dónde:** en el panel de AliExpress Portals
  (portals.aliexpress.com), Link Generator, con el Tracking ID por
  defecto. Se pega la URL del producto y se genera el link corto
  `s.click.aliexpress.com/e/...`.
- **Qué necesita Cassiel:** abrir cada producto en AliExpress, pegar
  su URL en el Link Generator y copiar el link corto. Son 4
  productos.
- **Sin bloqueos conocidos:** el link general ya está cargado y el
  programa cubre toda LATAM desde el día 1.

### Amazon US — sin links hasta tener cuenta

- **Qué falta:** la cuenta Associates US no existe aún. Sin cuenta
  no hay tag US ni links por producto.
- **Qué necesita Cassiel:** crear la cuenta en
  affiliate-program.amazon.com y completar el formulario W-8BEN
  (afiliado internacional). Solo después se generan links por
  producto con el mismo método que Amazon MX (SiteStripe US).
- **Prioridad baja:** los links MX + ML + AliExpress cubren México
  (mercado del piloto) y LATAM vía AliExpress. Amazon US solo añade
  el resto de LATAM que compra en amazon.com, con comisiones en tech
  más bajas que MX (1–2.5%). Se hace cuando el piloto tech ya tenga
  sus 25 links.

## Tabla por producto

`AMZ-MX` = Amazon MX (`?tag=gangaka-20`), `ML` = Mercado Libre MX,
`AE` = AliExpress. `—` = no aplica (el producto no se vende por esa
tienda según `data/products.json`). `N/A` = producto usado de
Marketplace, sin programa de afiliados.

| # | Producto | AMZ-MX | ML | AE | Qué hace Cassiel |
|---|---|---|---|---|---|
| 1 | MSI Claw 8 AI+ (nueva) | falta | — | — | SiteStripe en la ficha de Amazon MX |
| 2 | MSI Claw 8 AI+ (usada) | N/A | N/A | N/A | Nada: usada de Marketplace, sin link |
| 3 | ROG Xbox Ally X20 (2026) | falta | — | — | SiteStripe en la ficha de Amazon MX |
| 4 | ROG Xbox Ally X (2025, usada) | N/A | N/A | N/A | Nada: usada de Marketplace, sin link |
| 5 | Steam Deck OLED 1 TB | falta | — | — | SiteStripe en la ficha de Amazon MX |
| 6 | Nintendo Switch 2 | falta | falta | — | SiteStripe (AMZ) + generador ML |
| 7 | AYN Thor Max | — | — | falta | Link Generator de Portals |
| 8 | Miyoo Mini Plus | — | — | falta | Link Generator de Portals |
| 9 | Zelda: Ocarina of Time (Switch 2) | falta | falta | — | SiteStripe (AMZ) + generador ML |
| 10 | Pokémon Pokopia | falta | falta | — | SiteStripe (AMZ) + generador ML |
| 11 | Super Mario Odyssey | falta | falta | — | SiteStripe (AMZ) + generador ML |
| 12 | Mario Party Superstars | falta | falta | — | SiteStripe (AMZ) + generador ML |
| 13 | Mario Kart World (Switch 2) | falta | falta | — | SiteStripe (AMZ) + generador ML |
| 14 | Huawei FreeBuds Pro 1 | falta | falta | — | SiteStripe (AMZ) + generador ML |
| 15 | Huawei FreeClip (open-ear) | falta | — | falta | SiteStripe (AMZ) + Link Generator AE |
| 16 | Sony WH-1000XM5 | falta | falta | — | SiteStripe (AMZ) + generador ML |
| 17 | Phase-change thermal pads | — | — | falta | Link Generator de Portals |
| 18 | XREAL (gafas AR) | falta | — | — | SiteStripe en la ficha de Amazon MX |

**Recuento:** Amazon MX 13 · Mercado Libre MX 8 · AliExpress 4 ·
**total 25 links**. Productos con 2 links: Switch 2, Zelda, Pokopia,
Mario Odyssey, Mario Party, Mario Kart World, FreeBuds Pro 1,
FreeClip, Sony XM5 (9 productos).

## Orden recomendado de recolección

1. **Amazon MX (13 links, una sesión):** Cassiel abre amazon.com.mx
   con SiteStripe activo y recorre las 13 fichas en una sola sentada.
   Es el lote más grande y el de mayor comisión en tech (5% con tope
   de $800 MXN).
2. **Mercado Libre MX (8 links, una sesión):** en el panel de
   Afiliados, producto por producto. Los 8 son los mismos juegos y
   consola que ya se buscaron en Amazon, así que la búsqueda es la
   misma.
3. **AliExpress (4 links, una sesión):** los 4 son productos de
   nicho (AYN, Miyoo, thermal pads, FreeClip) que solo existen ahí.
4. **Amazon US (cuando toque):** crear cuenta + W-8BEN primero;
   los links por producto se generan después, con el mismo método
   que Amazon MX.

## Regla de carga (el contrato)

- Un link entra en `data/products.json` **solo** copiado de la
  cuenta de Cassiel y **verificado en vivo**: el orquestador abre la
  URL cargada y comprueba que resuelve al producto correcto y que
  lleva el tag / la etiqueta del afiliado (`gangaka-20` en Amazon,
  `cassielrom` en ML, dominio `s.click.aliexpress.com` en AE).
- Si la verificación en vivo falla, el link queda en `null` y se
  anota el motivo en el commit. Nunca se publica un botón de compra
  con un link sin verificar.
- **Puerta de calidad (1 dic 2026, Cassiel):** al recoger el link
  se comprueba también la regla de calidad de
  `docs/PLAN_TRAFICO_ORGANICO.md` §1.2b — vendedor oficial (no
  revendedor), envío gratis, buenas reviews y buen precio. Un
  producto que la falle no recibe link y queda como rechazado
  con motivo.
- Cada lote de links cargados es **un commit** (`datos: carga links
  <tienda> (<n> productos)`), con push inmediato.
- Mientras un producto no tenga ningún link activo, su ficha muestra
  "Enlaces de compra próximamente" — el precio verificado no se
  esconde por falta de link (ver `docs/ARCHITECTURE.md` §6).
- **Lo que necesita Cassiel, en una frase por tienda:** Amazon MX:
  13 fichas por SiteStripe + completar su información fiscal;
  Mercado Libre MX: 8 anuncios por el generador + documentos del
  Facturador; AliExpress: 4 URLs por el Link Generator; Amazon US:
  crear la cuenta + W-8BEN (después, links por producto).
