# Setup Remoto (auditoría Gemini Top 6, 3 dic 2026)

Página conjunta Gangaka + TrabajaIA: qué poner en tu escritorio para
trabajar entrenando IA desde casa.

## Gangaka — página /setup-remoto/

- URL: `https://gangaka.com/setup-remoto/`
- Plantilla: `src/templates/setup-remoto.html`
- Generación: `setup_groups()` + `setup_sections_html()` en
  `scripts/build.py`; enlazada en menú (tras «Descuentos reales») y pie.

## Categorías incluidas (solo tecnología de escritorio)

Audio (59), PC y hardware (24), Tablets (2), Celulares (7), Hogar
inteligente (6) = **98 productos**. Cada grupo ordenado por Valor desc,
precio asc, id. Cada tarjeta muestra precio actual, mínimo observado y
chip de Valor, con enlace a su ficha.

Fuera por diseño: wearables, equipo de entrenamiento, juegos, cocina,
suplementos, handhelds, consolas, TV, robots aspiradores y
localizadores — no son escritorio.

## Regla de contenido (dura)

Solo productos publicables con precio verificado del catálogo. Cero
cifras inventadas. La página enlaza a la guía de TrabajaIA
(https://trabajaia.com/guias/setup-remoto-para-entrenar-ia/), que a su
vez enlaza aquí. La guía explica qué exigen las plataformas (laptop con
cámara, sin VPN) y qué solo ayuda.

## Conteos

404 páginas, sitemap 404 URLs (403 + 1 página /setup-remoto/).
