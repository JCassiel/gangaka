# Medición de clics salientes (P0-3)

## Qué se mide

Cada clic en un botón de compra ("Comprar en Mercado Libre / AliExpress /
Amazon") envía un beacon `POST /api/clicks` con:

```json
{"product_id": "nintendo-switch-2", "store": "mercadolibre-mx", "page": "/producto/nintendo-switch-2/"}
```

- Sin cookies, sin IP guardada, sin datos personales.
- El beacon no bloquea la navegación: el clic abre la tienda aunque la
  medición falle.
- El botón lleva `data-click-product` y `data-click-store` (ver `buy_html`
  en `scripts/build.py`); `src/templates/main.js` (`initClickTracking`)
  hace el envío con `navigator.sendBeacon` (o `fetch` con `keepalive`).

## Cómo funciona el servidor

El colector es un Worker de Cloudflare Pages en modo avanzado:
`src/worker/_worker.js` (autocontenido, sin imports), copiado por el
build a la raíz de la salida como `_worker.js`. Atiende `POST /api/clicks`
(responde 204) y pasa todo lo demás a los activos estáticos con
`env.ASSETS.fetch()`.

**Por qué no `functions/`:** en Direct Upload, un directorio `functions/`
NO se compila — se sirve como archivo estático (verificado el 2 dic 2026:
`GET /functions/api/clicks.js` devolvía el código fuente y
`POST /api/clicks` daba 405). Solo Wrangler compila `functions/`.

**Estado del servidor (2 dic 2026, RESUELTO 13:38):** `deploy_site.py`
ya envía `_worker.bundle` en la creación del deployment, así que el
`_worker.js` sí activa el Worker. Verificado en vivo tras el redeploy
(deployment 9a1b5a2a): `POST https://gangaka.com/api/clicks` con payload
válido da **204** (inválido: 400) y la home/fichas siguen en 200.
El Worker responde 204 y escribe el evento en los **logs del Worker**
(Cloudflare dashboard → Workers & Pages → `gangaka` → Logs), en formato
JSON con `event: "outgoing_click"`.

## Pendiente (agregación)

Para ver conteos por producto/tienda/día en un panel hay que agregar un
binding **KV** al proyecto `gangaka` desde el dashboard de Cloudflare
(Workers & Pages → Settings → Functions → KV namespace bindings) y
hacer que el Worker incremente un contador por clave
`clics:<fecha>:<product_id>:<store>`. Sin ese paso, la medición existe
pero solo se consulta en los logs. No se inventó ningún contador: hasta
que el KV exista, no hay cifras de clics que reportar.

**Intento vía API (2 dic 2026, BLOQUEADO):** con las mismas credenciales
que usa `deploy_site.py`, `GET /accounts/{aid}/storage/kv/namespaces`
devuelve **401 code 10000** ("Authentication error"), mientras el mismo
token lee el proyecto `gangaka` (`GET .../pages/projects/gangaka` →
`success: true`) sin problema. Conclusión: el token no tiene alcance
Workers KV (o la ruta no está aprobada para el conector). La creación
del namespace y el binding deben hacerse desde el dashboard.

**Pasos en el dashboard (cuando se haga):**

1. Cloudflare → Workers & Pages → `gangaka` → Settings → Functions →
   KV namespace bindings → Add binding.
2. Variable: `CLICS_KV`. Namespace: crear uno nuevo llamado
   `gangaka-clics` (o seleccionar el existente si ya se creó).
3. Guardar y redesplegar Gangaka (el binding entra en vigor con el
   siguiente deployment).
4. Entonces actualizar `src/worker/_worker.js`: en cada `POST /api/clicks`
   incrementar en `env.CLICS_KV` las claves `clics:total:<product_id>`,
   `clics:total:<product_id>:<store>` y
   `clics:<yyyy-mm-dd>:<product_id>:<store>` (con `ctx.waitUntil` para no
   retrasar el 204), y añadir `GET /api/clicks?product=<id>` devolviendo
   JSON con los conteos (total, por tienda, últimos 7 días). Verificar en
   vivo: POST → 204 y GET → JSON con total ≥ 1.
