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

## Dónde se ve

El colector es una Cloudflare Pages Function: `functions/api/clicks.js`.
Hoy responde 204 y escribe el evento en los **logs de la Function**
(Cloudflare dashboard → Workers & Pages → `gangaka` → Logs), en formato
JSON con `event: "outgoing_click"`.

## Pendiente (agregación)

Para ver conteos por producto/tienda/día en un panel hay que agregar un
binding **KV** al proyecto `gangaka` desde el dashboard de Cloudflare
(Workers & Pages → Settings → Functions → KV namespace bindings) y
hacer que la Function incremente un contador por clave
`clics:<fecha>:<product_id>:<store>`. Sin ese paso, la medición existe
pero solo se consulta en los logs. No se inventó ningún contador: hasta
que el KV exista, no hay cifras de clics que reportar.
