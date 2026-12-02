# Gangaka — Plan de polling diario de precios (1 dic 2026)

Diseño del sondeo diario de precios por **APIs oficiales**. Nada de
scraping: si una API no da el dato, el producto queda pendiente
(ver §6).

Estado de partida: `data/price_history.json` tiene 12 observaciones
manuales (`source: verificacion-manual`). El build ya calcula el
mínimo histórico por producto desde esas filas; el polling solo añade
filas nuevas, nunca reescribe el pasado.

## 1. Mercado Libre — API pública (primera)

**Qué datos da:** la API pública de Mercado Libre expone los datos de
un anuncio sin clave: precio actual, moneda, condición (nuevo/usado),
vendedor, permalink y disponibilidad. Endpoints: búsqueda por sitio
(`GET https://api.mercadolibre.com/sites/MLM/search?q=...` para
localizar el anuncio) y ficha por id
(`GET https://api.mercadolibre.com/items/{MLA...}` para el precio).

**Qué falta para activarla:** casi nada. Hay que guardar, por
producto, el id del anuncio elegido (`MLA...`) — campo nuevo
propuesto en `data/products.json`: `external_ids`
(p. ej. `{"mercadolibre-mx": "MLA123456789"}`). El anuncio lo elige
Cassiel al generar su link de afiliado (ver
`docs/PLAN_LINKS_POR_PRODUCTO.md`): el mismo anuncio sirve para el
link y para el sondeo. Sin clave, sin registro, sin coste.

**Frecuencia:** 1 pasada diaria (p. ej. 08:00 CST). Una pasada son
~8 peticiones (un producto con tienda ML por petición). Muy por
debajo de los límites de la API pública; si un día la API devuelve
error o límite, el script guarda lo que tenga y sigue al día
siguiente — nunca inventa el precio de ayer como si fuera el de hoy.

**Dónde se guarda:** una fila por producto y día en
`data/price_history.json` (`store: mercadolibre-mx`,
`source: polling-ml-api`, `currency: MXN`). Append-only, como hoy.

**Qué cambia en `scripts/build.py`:** nada obligatorio. El mínimo
histórico ya se calcula desde `price_history.json`. Cambio opcional
recomendado: validar que `source` pertenezca a la lista conocida
(`verificacion-manual`, `polling-ml-api`, `polling-aliexpress-api`,
`polling-amazon-paapi`).

## 2. AliExpress — Portals Affiliate API (segunda)

**Qué datos da:** la API de afiliados de AliExpress Portals
(`aliexpress.affiliate.product.query` y similares) devuelve, por
producto: precio actual, moneda, tarifa de comisión aplicable a ese
producto, y el enlace de afiliado ya generado. Es la única vía
oficial para precio + comisión + link en una sola llamada.

**Qué falta para activarla:** la **API key de Cassiel**. Se obtiene en
su cuenta de AliExpress Portals (app key / app secret del programa de
afiliados). Sin esa clave no hay acceso: la API es autenticada y la
clave es personal e intransferible. Además hay que guardar, por
producto, el id de producto de AliExpress (campo `external_ids`:
`{"aliexpress": "<product_id>"}`).

**Frecuencia:** 1 pasada diaria, junto a la de Mercado Libre. Los 4
productos con tienda AliExpress son 4 peticiones al día.

**Dónde se guarda:** una fila por producto y día en
`data/price_history.json` (`store: aliexpress`,
`source: polling-aliexpress-api`, `currency: USD` — AliExpress
cotiza en USD; el build ya convierte a MXN con `data/rates.json`).

**Qué cambia en `scripts/build.py`:** nada. Mismo apéndice que ML.

**Nota de seguridad:** la clave API vive en variable de entorno del
entorno donde corre el cron, **nunca** en el repo, nunca en un JSON
de `data/`, nunca en un commit. El script la lee de `os.environ`.

## 3. Amazon — Product Advertising API / PA-API (tercera, bloqueada hoy)

**Qué datos da:** PA-API (`GetItems`) devuelve el precio actual de
un ASIN, con moneda y disponibilidad. Solo precio actual: **no da
historial**. El historial se construye sondeando a diario y
acumulando filas, igual que con ML y AliExpress.

**Qué falta para activarla — y por qué hoy no se puede:**

1. Cuenta Associates MX en regla **con ventas**: la cuenta de
   Cassiel tiene 0 ventas en los últimos 30 días y debe generar 3
   ventas calificadas en sus primeros 180 días o se cierra
   (ver `docs/REFERIDOS.md`). El acceso a PA-API exige cuenta en
   buen estado; con 0 ventas el acceso es mínimo o inexistente y
   las cuotas de peticiones van ligadas a las ventas generadas.
2. **Información fiscal completa**: la cuenta muestra el aviso y los
   pagos están bloqueados. Hay que completarla antes de que el
   programa rinda.
3. Credenciales PA-API (access key + secret key + partner tag
   `gangaka-20`) generadas en la cuenta de Associates.

**Frecuencia (cuando se active):** 1 pasada diaria. Los 13 productos
con tienda Amazon MX son 13 peticiones `GetItems` al día (se pueden
agrupar varios ASIN por llamada). Hay que guardar, por producto, el
ASIN (`external_ids: {"amazon-mx": "<ASIN>"}`).

**Dónde se guarda:** una fila por producto y día en
`data/price_history.json` (`store: amazon-mx`,
`source: polling-amazon-paapi`, `currency: MXN`).

**Qué cambia en `scripts/build.py`:** nada. Mismo apéndice.

## 4. Tabla de decisión

| API | ¿Clave? | ¿Bloqueo hoy? | Productos cubiertos | Prioridad |
|---|---|---|---|---|
| Mercado Libre pública | No | Ninguno (solo falta elegir el anuncio `MLA...` por producto) | 8 tech (+13 fitness cuando arranque) | **1ª — activar ya** |
| AliExpress Portals | Sí (API key de Cassiel) | Falta la clave | 4 tech (+1 fitness) | **2ª — en cuanto Cassiel pase la clave** |
| Amazon PA-API | Sí (credenciales Associates) | 0 ventas + fiscal incompleto → sin acceso real hoy | 13 tech (+15 fitness) | **3ª — cuando haya ventas** |

**Regla:** se activa una API solo cuando su desbloqueo está
resuelto. Mientras tanto, el precio de esos productos se mantiene con
verificación manual (como las 12 observaciones actuales) y el
producto no se presenta como "seguido a diario" hasta que su API
esté activa.

## 5. El script: `scripts/poll_prices.py` (nuevo)

Sigue el patrón de `scripts/update_rates.py` (stdlib, sin
dependencias): lee `data/products.json`, para cada producto con
tienda activa y con `external_ids` llama a la API que toca, y agrega
las filas nuevas a `data/price_history.json`.

**Reglas del script:**

- **Una observación por producto, tienda y día.** Si la fila de hoy
  ya existe, se salta (el cron puede repetirse sin duplicar).
- **Append-only.** Nunca modifica ni borra filas viejas. Si una API
  falla, escribe el error en el log y sigue con el resto; el build
  no se rompe por un día sin datos.
- **Sin precio = sin fila.** Si la API no devuelve precio (anuncio
  pausado, sin stock), no se escribe nada: la ausencia de dato es
  dato (el producto se marca para revisión, no se le pone el precio
  de ayer).
- **Credenciales solo por entorno.** AliExpress y Amazon leen su
  clave de `os.environ`. El script falla con mensaje claro si la
  variable no está, en vez de seguir con credenciales vacías.
- **Log por corrida:** fecha, productos consultados, filas añadidas,
  errores por tienda. El log se guarda junto al cron, no en el repo.
- **Después del polling:** el cron corre `scripts/build.py` para
  regenerar el sitio con el mínimo histórico actualizado, y los
  tests (`pytest tests/`) antes de cualquier deploy.

**Cambios en `scripts/build.py` (mínimo):**

1. Ninguno obligatorio para que el polling funcione.
2. Recomendado: validar `source` contra la lista conocida
   (ver §1) y validar el campo nuevo `external_ids` si existe
   (formato: objeto `{store_id: string}`).
3. Nada más: el cálculo de mínimo histórico, la conversión USD /
   moneda local y las fichas ya existen.

**Cambios en `docs/DATA_SCHEMA.md` (documentación, no datos):**

- Documentar el campo opcional `external_ids` en `products.json`
  y los valores nuevos de `source` en `price_history.json`.
- Sin tocar ningún `data/*.json`: los `external_ids` se cargan por
  el orquestador cuando cada link/API se active, producto a producto.

## 6. Por qué no hay scraping

- **Amazon lo prohíbe.** El acuerdo de Associates prohíbe la
  recolección automatizada de datos de amazon.com; la vía sancionada
  es PA-API. Raspar pone en riesgo la cuenta de afiliado — la misma
  cuenta que ya está en riesgo por falta de ventas — y con ella
  todos los links `gangaka-20`.
- **Es frágil.** Los selectores de las páginas cambian sin aviso,
  los bloqueos anti-bot y los CAPTCHA rompen el sondeo en silencio,
  y un precio leído de un HTML roto es un precio falso publicado.
  Una API devuelve un error explícito; una página raspada devuelve
  basura que parece un precio.
- **Las tres tiendas tienen API oficial.** ML no exige clave,
  AliExpress da precio + comisión + link en una llamada, Amazon da
  precio por ASIN. No hay ningún dato que solo exista raspando.
- **Coste de mantenimiento.** Un scraper es un sistema que hay que
  vigilar cada día; tres llamadas a APIs oficiales son un script de
  stdlib que se revisa una vez al mes.

## 7. Pasos en orden

1. **Elegir los anuncios ML (Cassiel, al recoger los links):** por
   cada producto con tienda ML, el anuncio elegido fija a la vez el
   link de afiliado y el `MLA...` del sondeo
   (ver `docs/PLAN_LINKS_POR_PRODUCTO.md`).
2. **Cargar `external_ids` para ML** en `data/products.json`
   (orquestador, un commit por lote) y documentar el campo en
   `docs/DATA_SCHEMA.md`.
3. **Escribir `scripts/poll_prices.py` — solo ML al principio**,
   con el cron diario (08:00 CST, después de `update_rates.py`).
   Primera corrida manual, revisión del log, commit.
4. **Pedir la API key de AliExpress a Cassiel** (de su panel de
   Portals) y guardarla como variable de entorno. Añadir el módulo
   AliExpress al script + `external_ids` de los 4 productos.
5. **Amazon PA-API, cuando la cuenta tenga ventas y lo fiscal
   resuelto:** generar credenciales, añadir el módulo + ASIN de los
   13 productos. Hasta entonces, precio de Amazon por verificación
   manual.
6. **Medir una semana:** filas por día, errores por tienda, mínimo
   histórico con más de una observación por producto (meta de la
   semana 3 de `docs/PLAN_PROYECCION.md`).

**Qué necesita Cassiel para este plan:** (1) elegir los anuncios de
Mercado Libre al recoger los links — sin eso no hay `MLA...` que
sondear; (2) pasar la API key de AliExpress Portals (de su panel,
nunca por chat en claro: se carga directo como variable de entorno);
(3) completar su información fiscal en Amazon MX y generar 3 ventas
calificadas, sin lo cual PA-API no se activa; (4) nada más: el resto
(ML sin clave, script, cron, build) no depende de él.
