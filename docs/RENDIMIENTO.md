# Rendimiento — Core Web Vitals (P1-22)

## Medición (datos reales de usuarios)

`src/templates/main.js` (`initWebVitals`) mide con `PerformanceObserver`
nativo, sin librerías externas ni cookies:

- **LCP** (`largest-contentful-paint`): último `renderTime` observado.
- **CLS** (`layout-shift`): suma de cambios de diseño sin interacción
  reciente del usuario.
- **INP aproximado** (`event` con `durationThreshold: 16`): duración máxima
  de eventos con interacción. Es una aproximación, no el INP exacto de
  Chrome (que usa otra agregación); se reporta como tal.

Un solo beacon `POST /api/vitals` al salir de la página (`pagehide`),
con `{path, lcp_ms, cls, inp_ms}`. El Worker (`src/worker/_worker.js`)
valida el payload (400 si falta `path` o `lcp_ms`) y lo escribe en los
**logs del Worker** (dashboard → Workers & Pages → `gangaka` → Logs) como
`{"event": "web_vitals", ...}`. Sin KV no hay agregación ni panel: para
consultar, filtrar los logs por `web_vitals`.

Umbrales "buenos" de Google: **LCP < 2,5 s · CLS < 0,1 · INP < 200 ms**.
Con suficientes muestras, la revisión semanal (lunes) debe mirar la
mediana de LCP/CLS/INP por tipo de página (home, ficha, post).

## Optimizaciones aplicadas (2 dic 2026)

- **Imagen principal eager**: la foto de ficha y de post (el elemento LCP)
  lleva `loading="eager" fetchpriority="high" decoding="async"` (antes
  `loading="lazy"`, que retrasaba la mayor pintura). Las tarjetas del
  catálogo no llevan imagen por diseño (solo nombre, precio, sparkline e
  historial).
- **Dimensiones reservadas**: todas las imágenes llevan `width`/`height`
  (1200×900) y los sparklines SVG tamaño fijo → sin saltos de diseño (CLS).
- **Fuentes**: preconnect a `fonts.googleapis.com` y `fonts.gstatic.com`,
  `display=swap` (sin bloqueo de texto).
- **JS diferido**: `main.js` con `defer` (14 KB); CSS en un solo archivo
  (31 KB), sin minificar — tamaño aceptable para el contenido.
- **Imágenes**: JPEG 1200×900 q85 sin EXIF (media 84 KB, máx. 256 KB).

## Pendiente

- Agregación de vitals por página (p. ej. en KV, cuando exista el binding
  de P0-3b) o un panel que lea los logs.
- Revisar las medianas reales tras una semana de datos y actuar si alguna
  página supera los umbrales (p. ej. imágenes más ligeras o `srcset`).
- PageSpeed Insights (lab) como contraste puntual, no como fuente principal.
