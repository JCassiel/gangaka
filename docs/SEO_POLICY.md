# Política SEO Semana 1 — Gangaka (parte de TrabajaIA + Gangaka 75/25)

## Tope editorial semanal
- **Máximo 5 URLs editoriales nuevas por semana** entre **TrabajaIA** y **Gangaka** combinados (enfoque 75% TrabajaIA / 25% Gangaka).
- El contenido existente no se borra: las páginas podadas permanecen navegables con `noindex, follow` y fuera de `sitemap.xml`.

## Higiene de indexación (Gangaka)
- **Meta de sitemap:** `<250–300` URLs fuertes (home, categorías con `>=5` productos vigentes, guías evergreen y productos estrella con historial activo `>=2` observaciones y precio reciente, más páginas core MX).
- **Noindex, follow y fuera de sitemap:** `/noticias/` y posts `type: news`, paginación `/blog/pagina/2/`+, categorías con `<5` productos vigentes, productos sin historial suficiente o sin oferta vigente, y posts de relleno fuera de guías evergreen.
- **Sin cloaking `/go/` para Amazon:** todos los enlaces salientes son oficiales/afiliado visibles, con medición de clics vía `sendBeacon("/api/clicks")` hacia `CLICS_KV`.

## Lenguaje prohibido
Ningún texto nuevo o plantilla editorial puede prometer:
- «garantizado» (salvo negación explícita)
- «dinero fácil»
- «contratación segura»

Verificado automáticamente por `tests/test_seo_hygiene.py`.

## Política de expiración SEO (Semana 1 — v3.6.0, 2026-12-30)

- **Producto popular / evergreen** (historial activo ≥ 2 registros o categoría clave): mantiene su **URL canónica permanente** con historial de precios visible (precio hoy, promedio 90d real, mínimo observado y veredicto).
- **Flash deal irrelevante al expirar**: devuelve **HTTP `410 Gone`** desde el borde (`src/worker/_worker.js` leyendo `/gone-urls.json`, generado desde `data/gone_urls.json` y productos con `expiration_policy: "flash_410"` + `expired: true`).
- **Sitemap temporal de purga**: `/sitemap-purga.xml` agrupa URLs `noindex` fuera de `/sitemap.xml` para forzar recrawl en Google Search Console (no se enlaza en `robots.txt` ni en `sitemap.xml`).
