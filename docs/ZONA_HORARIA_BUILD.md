# Zona horaria del build: America/Mexico_City

## El problema

El build corría en UTC y fechaba un día después entre las 18:00 y las
23:59 CST. El 3 dic 2026 a las 23:00 CST (4 dic 05:00 UTC) las páginas
nuevas decían "4 dic" aunque en hora de México aún era 3 dic: pasó en
`/datos/` (fecha de generación), en el índice de saturación de
TrabajaIA, en la calculadora de poder adquisitivo y en el dataset.

## La regla

**Todas las fechas que produce el build salen de un solo helper,
`hoy_mexico()` en `scripts/build.py`** (zona `America/Mexico_City`
vía `zoneinfo`; si el sistema no tiene la zona horaria, usa la fecha
local en vez de romper el build). Nada más en el repo usa
`date.today()` para fechar algo visible o generado.

Puntos que usan `hoy_mexico()`:

| Uso | Dónde | Qué fecha produce |
|---|---|---|
| Cupones vigentes | `active_coupons()` | "hoy" para `valid_until` |
| Dataset público | `dataset_stats()` | `generated` de `/datos/` |
| Eventos | `event_status()`, `events_list_html()` | estado por fecha |
| RSS | `feed_xml()` | `last_build` (solo si no hay posts) |
| Frescura | `freshness_state()`, `verified_freshness()` | "Verificado hoy / hace N días" |
| Cola de mantenimiento | `maintenance_queue()` | edades y promos por vencer |
| Errores de precio | `ref_date` en el build | fecha de referencia |
| Sitemap | `build_site()` | `lastmod` de home e índices sin fecha propia |

`scripts/update_rates.py` importa el mismo helper (`from build import
hoy_mexico`) para la fecha de `data/rates.json`.

## Lo que NO cambia

- **Fechas de los datos verificados**: `source_date` de
  `products.json`, fechas de `price_history.json` y fechas de los
  posts son fechas reales de verificación o publicación; el build
  nunca las reescribe.
- **`poll_prices.py`**: ya tenía su propio `today_cst()` en
  `America/Mexico_City` (se queda; es el equivalente previo en un
  script standalone). Su `datetime.now(timezone.utc)` es el timestamp
  del protocolo de la API de AliExpress Portals, no una fecha del
  sitio: no se toca.

## Consecuencia que hubo que resolver: los cupones vencidos

Los 5 códigos AE del Cyber Monday (MXBF18/MXBF7/MXBF2/MXBF15/
PJ1B7FVZ044J) vencieron el 3 dic 2026 a las 19:59 CT (PJ1B7FVZ044J a
las 17:59 CT) pero seguían en `data/coupons.json` con
`valid_until: "2026-12-03"`. Desaparecían del sitio solo porque la
fecha UTC ya era 4 dic: la fecha UTC hacía el trabajo de caducidad
por accidente. Con la fecha correcta de México (3 dic) volvían a
aparecer como vigentes aunque ya habían vencido, y 5 tests fallaron.

Solución: **se quitaron los 5 códigos de `data/coupons.json`** (el
archivo solo guarda cupones vigentes o sin vigencia publicada; el
historial queda en git y en la documentación). Precedente: AEGLMH11
se quitó del mismo archivo el 2 dic 2026. Los tests
`test_cupones_datos_y_vigencia` y `test_dq05_cupon_vencido_no_aplicable`
se actualizaron para contar 4 promos y afirmar que los códigos
vencidos ya no están en el archivo.

Lección: una comparación solo por fecha (`valid_until >= hoy`) no
puede expresar un vencimiento a mitad de día. Si un cupón futuro
vence a una hora concreta, hay que quitarlo del archivo al vencer
(no basta con su `valid_until`).
