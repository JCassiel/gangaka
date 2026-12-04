# Feed RSS dedicado a Noticias (`/noticias/feed.xml`)

**Fecha:** 2026-12-04

## Qué se añadió

- `news_feed_xml(posts, site)` en `scripts/build.py`, refactorizada sobre un helper común `_build_rss_xml(...)` compartido con `rss_feed_xml(posts, site)`.
- Generación del archivo `/noticias/feed.xml` en `build_site()` con los posts publicados de tipo `type == "news"`, ordenados del más reciente al más antiguo, incluyendo `media:content` cuando el post tiene imagen.
- Parámetro opcional `head_extra=""` en `render_page()` y placeholder `{{{ head_extra }}}` en `src/templates/base.html`.
- Suite de pruebas en `tests/test_noticias_feed.py`.

## Dónde vive y cómo se descubre

- **URL del feed:** `https://gangaka.com/noticias/feed.xml`
- **Autodiscovery:** `<link rel="alternate" type="application/rss+xml" title="Gangaka — Noticias" href="https://gangaka.com/noticias/feed.xml">` insertado en el `<head>` únicamente en `/noticias/`.
- **Enlace visible:** párrafo con enlace `Suscribirse al feed de noticias (RSS)` al final del listado en `/noticias/` (oculto si el índice está en estado vacío `"Próximamente"`).

## Qué NO hace

- **No es una página:** no se registra en `pages`, no entra en `sitemap.xml` y no altera `summary["pages"]`.
- **No modifica `/feed.xml`:** el feed general del blog conserva su URL, estructura y contenido completo (guías, comparativas y noticias).
- **No agrega precios ni datos inventados:** solo expone título, enlace, fecha, descripción y foto de los posts existentes.
