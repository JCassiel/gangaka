# Plan maestro 180 días: Gangaka + TrabajaIA (referencia)

- **Fecha:** 2026-12-24
- **Documento maestro (fuente única de verdad):** [plan-posicionamiento-monetizacion-discover-180-dias-2026-12-24.md en `JCassiel/empleos-ia-latam`](https://github.com/JCassiel/empleos-ia-latam/blob/master/docs/plan-posicionamiento-monetizacion-discover-180-dias-2026-12-24.md)

Para evitar duplicación divergente entre repositorios, el plan completo (diagnóstico verificado, cadencia editorial estilo Xataka, checklist SEO/Discover, monetización 30/90/180, automatización Pareto, KPIs, riesgos y próximos 10 pasos) vive únicamente en `JCassiel/empleos-ia-latam/docs/`.

## Resumen ejecutivo para Gangaka (`gangaka.com`)

- **Estado verificado en `master` (`a76c8f5b3e4dced8c77a887a7da081fb1c7db3b5`):** 196 productos (16 categorías), 520 registros en `price_history.json`, 278 posts (`product: 163`, `listicle: 98`, `news: 17`), 120 imágenes de blog, 194 imágenes de producto. SEO base (`max-image-preview:large`, `canonical`, `og:image`, `sitemap.xml` con imágenes, JSON-LD) y endpoints `/api/clicks` + `/api/vitals` ya implementados. Sin `.github/workflows/` aún.
- **Baselines pendientes:** no se inventan métricas; Search Console, Discover, GA4/Cloudflare Analytics y paneles de afiliados figuran como `[Por capturar]` en el documento maestro.
- **Prioridades inmediatas (0–30 días):**
  1. Lograr las **3 ventas calificadas en 180 días** en Amazon Associates MX (`tag=gangaka-20`) para mantener la cuenta activa.
  2. Cambiar `author` en JSON-LD (`scripts/build.py`) de `@type: Organization` a `@type: Person` para reforzar E-E-A-T y elegibilidad Discover.
  3. Auditar imágenes `>=1200px` y titulares estilo Xataka (sin clickbait) en las 10 comparativas/noticias con mayor potencial.
  4. Medir clics salientes reales (`/api/clicks`) hacia Amazon MX, Mercado Libre MX y AliExpress Portals, y activar el puente desde las guías de equipo remoto de TrabajaIA.
- **Cadencia objetivo:** 2 noticias/bajadas verificadas + 1 comparativa/lista útil + 3 actualizaciones de fichas evergreen por semana en fase 0–30 días (ver escalado 31–90 y 91–180 en el documento maestro).

## Estado de ejecución — Fase 0–30 días (2026-12-24)

- **Completado en Gangaka (`master`, sin deploy):**
  - `53d0366`: `author` JSON-LD cambiado a `@type: Person` (`Cassiel`, `/como-verificamos/`) + bio editorial visible `.author-bio` y divulgación de afiliados en blog/noticias.
  - `2b48922`: guía Discover `data/posts/guia-audifonos-anc-trabajo-remoto-mexico-2026.md` (`/blog/guia-audifonos-anc-trabajo-remoto-mexico-2026/`) con precios verificados de `data/products.json`.
- **Auditoría de imágenes (`src/assets/blog/`):** 119/119 imágenes `>=1200px` de ancho.
- **Bitácora completa, pendientes bloqueados y fases 31–180:** ver sección 8 del documento maestro en `JCassiel/empleos-ia-latam`.

