# Voto comunitario por oferta (G-VOTO)

## Qué es

Cada ficha de producto y cada tarjeta de listado llevan dos botones:
**"Vale la pena"** y **"No tanto"**, con su contador visible. El voto es
anónimo, un voto por producto por navegador (se guarda en
`localStorage`, clave `gangaka:voto:<id>`), y el usuario puede cambiar
su voto o retirarlo tocando de nuevo el mismo botón.

El voto **COMPLEMENTA** el medidor de Valor editorial (0–100, fórmula
afinada por Cassiel): no lo sustituye ni cambia su fórmula. El medidor
es la opinión editorial del sitio; el voto es la señal de la comunidad,
como en Promodescuentos, Chollometro y Slickdeals (ver
`~/workspace/PLAN_MEJORAS_COMPETENCIA_2026-12-03.md`).

Sin JS, los botones no aparecen (`hidden` en el HTML del build;
`main.js` `initVotes` los muestra).

## Flujo

1. El build renderiza el widget con contadores en 0 (`build.py`
   `vote_html()`, variante `detail` en la ficha y `card` en la tarjeta)
   y `data-votes="0"` en cada tarjeta.
2. Al cargar la página, `initVotes` muestra los botones, restaura el
   voto propio desde `localStorage` y pide los conteos en vivo:
   `GET /api/votes?product=<id>` (ficha) o
   `GET /api/votes?products=<id1>,<id2>,...` (listados, lotes de 50).
3. Al votar, la UI se actualiza en optimista y se envía
   `POST /api/votes` con `{product_id, vote, previous}`. Si el POST
   falla, la UI vuelve a como estaba.
4. Ordenación **"Más votadas"** en home, nicho y categoría: por neto
   (positivos − negativos), con desempate por Valor, % de descuento,
   cercanía al mínimo y precio (misma cadena que el orden por Valor).

## Servidor (`src/worker/_worker.js`)

Mismo namespace KV `gangaka-clics` y binding `CLICS_KV` que los clics.
Claves:

- `votos:total:<product_id>:up`
- `votos:total:<product_id>:down`

Endpoints:

- `POST /api/votes` — body `{product_id, vote, previous}` con
  `vote`/`previous` en `up`/`down`/`none`. Aplica el delta (resta el
  anterior, suma el nuevo) y responde `200` con
  `{product_id, up, down, score}` (sin caché). Sin `product_id` válido
  o sin cambio: 400. Con abuso: 429 (ver abajo). Sin KV, el voto se
  acepta (200) con los conteos calculados en memoria, pero no persiste.
- `GET /api/votes?product=<id>` — `{product_id, up, down, score}`.
- `GET /api/votes?products=<id1>,<id2>,...` — `{votes: {id:
  {up, down, score}}}`. Máx. 100 ids; ids inválidos: 400.

## Anti-abuso y privacidad

- **Un voto por navegador por producto:** `localStorage` del cliente.
  Es una señal blanda (se puede borrar), no una identidad.
- **Límite por IP en el servidor:** máx. 10 votos/min por IP y 1 cambio
  por producto cada 60 s (429 si se supera). Solo se guarda el hash
  SHA-256 de la IP, con TTL de 60 s, en las claves
  `votos:rl:<sha256(ip)>` y `votos:rl:<sha256(ip)>:<product>`. Nunca la
  IP en claro, ni cookies, ni datos personales.
- **Conteos aproximados:** KV no tiene incremento atómico; si dos votos
  llegan a la vez, uno puede pisar al otro (misma limitación que los
  clics, ver `docs/CLICS.md`).

## Verificación en vivo

Tras cada deploy que toque el worker o el widget:

```bash
# Votar (nada comprado, solo un voto de prueba)
curl -s -X POST https://gangaka.com/api/votes \
  -H 'Content-Type: application/json' \
  -d '{"product_id": "qcy-melobuds-pro", "vote": "up", "previous": "none"}'
# Leer el conteo
curl -s "https://gangaka.com/api/votes?product=qcy-melobuds-pro"
# Retirar el voto de prueba
curl -s -X POST https://gangaka.com/api/votes \
  -H 'Content-Type: application/json' \
  -d '{"product_id": "qcy-melobuds-pro", "vote": "none", "previous": "up"}'
```

Ojo: el límite por IP (1 cambio por producto cada 60 s) también aplica
a las pruebas — espera un minuto entre voto y retirada, o usa otro
producto para la segunda prueba.
