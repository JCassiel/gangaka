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

**Estado del servidor (2 dic 2026, BLOQUEADO — verificado en vivo):**
el `_worker.js` en la raíz de la salida TAMPOCO activa el Worker con
nuestro despliegue actual: `POST /api/clicks` sigue dando 405 incluso
en la URL del deployment. Causa: Wrangler, además del manifiesto,
envía en la creación del deployment un campo multipart `_worker.bundle`
con el Worker empaquetado (ver `wrangler/src/api/pages/deploy.ts`);
nuestro `deploy_site.py` solo envía `manifest` + `branch` y no ese
campo, así que la API ignora el `_worker.js`. El lado cliente
(data-click-* + sendBeacon) ya está desplegado y falla en silencio
(405) sin afectar la compra; el Worker se activará solo con un
redeploy cuando el pipeline envíe `_worker.bundle` (extender el
`deploy_site.py` compartido o desplegar con Wrangler).

Hoy el Worker responde 204 y escribe el evento en los **logs del Worker**
(Cloudflare dashboard → Workers & Pages → `gangaka` → Logs), en formato
JSON con `event: "outgoing_click"` — esto aplica cuando el Worker esté
activo (ver bloqueo arriba).

## Pendiente (agregación)

Para ver conteos por producto/tienda/día en un panel hay que agregar un
binding **KV** al proyecto `gangaka` desde el dashboard de Cloudflare
(Workers & Pages → Settings → Functions → KV namespace bindings) y
hacer que el Worker incremente un contador por clave
`clics:<fecha>:<product_id>:<store>`. Sin ese paso, la medición existe
pero solo se consulta en los logs. No se inventó ningún contador: hasta
que el KV exista, no hay cifras de clics que reportar.
