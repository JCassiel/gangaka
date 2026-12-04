# Dataset público «Deriva de Precios Tech y Fitness en LATAM» (auditoría Gemini, idea 9, 3 dic 2026)

Página `/datos/`: los precios que Gangaka ya verifica, publicados como
datos abiertos descargables, para que la página sea referencia también
por sus datos.

## Qué se publica

| Archivo | Contenido |
|---|---|
| `/datos/` | Metodología, estadísticas agregadas honestas y enlaces de descarga. |
| `/datos/precios.json` | Metadatos (fecha de generación, conteos, licencia), resumen por producto y las 296 observaciones. |
| `/datos/precios.csv` | Una fila por observación, mismas columnas y mismo orden que el JSON. |

Los tres se generan en cada build desde `data/price_history.json` y
`data/products.json` (`dataset_json()` y `dataset_csv()` en
`scripts/build.py`). No van al sitemap (son datos, no páginas); la
página `/datos/` sí, con `lastmod` = fecha del build.

## Reglas (duras)

- **Solo datos reales ya verificados.** Cada observación es un precio
  de ficha (`series = listing`, `source = verificacion-manual`) o un
  total verificado en checkout (`series = checkout`, `source =
  checkout`). Nada estimado.
- **Solo productos publicados.** Entran solo los 170 productos con
  link de referido verificado. Las 3 observaciones de productos no
  publicados (MSI Claw 8 AI+, ROG Xbox Ally X20, XREAL — las tres de
  Amazon MX, sin link de referido) quedan fuera y se cuentan aparte
  como excluidas (`observations_excluded`, 3). Por eso el dataset
  tiene 296 observaciones y `price_history.json` 299.
- **Sin PII.** Solo precios públicos de tiendas públicas: fecha,
  producto, tienda, serie, fuente, moneda y precio. Ningún dato
  personal.
- **Los mínimos de listing y de checkout nunca se mezclan.**
  `dataset_product_rows()` usa `price_history_stats()` con su serie
  para cada mínimo y cada conteo, y `checkout_range()` solo para el
  conteo de productos con rango de checkout verificado en ficha.
- **Ningún promedio ni tendencia se presenta como predicción.** La
  página y el JSON solo dan conteos y rangos de fechas; la página dice
  literalmente «Esto no es una predicción» y explica que el historial
  cubre solo 3 días.
- **Cada cifra se puede comprobar contra los archivos.** El JSON trae
  los mismos conteos en su bloque `counts`; la página explica, cifra
  por cifra, cómo comprobarla (filas del JSON, filas del CSV menos la
  cabecera, filtro por `series`, etc.).

## Conteos (3 dic 2026, catálogo real)

- 170 productos publicados (131 tech, 39 fitness), todos en MXN.
- 296 observaciones: 215 de ficha, 81 de checkout. Del 1 al 3 dic
  2026 (3 días con observaciones).
- 170 productos con historial; 98 con 2 o más observaciones.
- 75 productos con observaciones de checkout; 76 con rango de
  checkout verificado en ficha (uno tiene el rango en la ficha sin
  observación de checkout separada en el historial).
- 1 bajada corroborada en checkout y 1 no corroborada (las del
  detector de `/caidas-sospechosas/`, reutilizado vía
  `caidas_analisis()` — sin duplicar lógica).
- Licencia: CC BY 4.0, con atribución a Gangaka
  (`https://gangaka.com/datos/`). El código del sitio sigue bajo MIT
  (`LICENSE`); la licencia CC BY 4.0 cubre solo el dataset.

## Columnas del CSV / campos de cada observación del JSON

| Columna | Qué es |
|---|---|
| `date` | Fecha de la verificación (AAAA-MM-DD). |
| `product_id` / `product_name` | El producto, igual que en su ficha. |
| `niche` / `category` | Tech o fitness, y la categoría del catálogo. |
| `store` | `aliexpress` o `mercadolibre-mx` (las de Amazon MX son las excluidas). |
| `series` | `listing` (precio de ficha) o `checkout` (total verificado en checkout). |
| `source` | `verificacion-manual` o `checkout`. |
| `currency` / `amount` | Moneda (MXN) y precio observado. |

El JSON añade por producto: precio actual de ficha
(`price_current`, vía `current_amount()`), su fecha de verificación,
mínimos por serie y conteos, y primera/última fecha de observación.

## Límites honestos (en la página)

- Historial corto: Gangaka nació el 1 dic 2026; solo 3 días. Casi
  ningún producto tiene aún una serie larga.
- Los precios de checkout varían con cupones, Perks y bonificaciones
  de cada cuenta; los cupones del Cyber Monday vencieron el 3 dic 2026.
- Cuando el historial crezca, aquí se publicará el primer reporte de
  deriva de precios con series más largas (roadmap 61–90 días de la
  auditoría).

## Tests

`tests/test_datos.py`: stats exactos contra los datos vivos, solo
productos publicables y orden determinista, estructura del JSON (sin
PII, con licencia), mínimos por serie sin mezclar, CSV idéntico al
JSON fila a fila, y build completo (407 páginas, archivos
descargables con los conteos, página en sitemap y en el menú).
Los conteos de páginas 406 → 407 se actualizaron en todos los tests
que los fijan.
