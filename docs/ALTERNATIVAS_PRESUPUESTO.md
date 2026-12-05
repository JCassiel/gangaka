# Alternativas por presupuesto y uso + guía «¿Vale la pena o espera?»
(auditoría Gemini Top 4, 3 dic 2026)

## Qué es

El Top 4 de la auditoría Gemini (`docs/AUDITORIA_GEMINI_MAX_2026-12-03.md`,
prioridad Alto/S) pedía dos cosas: guías «¿Vale la pena o espera?» por
ciclos de compra y páginas programáticas «Alternativas por presupuesto y
uso». Ambas viven de los datos que ya existen: el historial de precios,
el medidor de Valor y el índice de Descuento real. Nada se inventa.

## Parte A — Guía «¿Vale la pena o espera?»

Post: `data/posts/guia-vale-la-pena-o-espera.md`, vive en
`/blog/guia-vale-la-pena-o-espera/`, tipo `listicle` (estándar
`docs/BLOG_ESTANDAR.md`).

**La regla (idéntica a la lógica del sitio, no la contradice):**

- En su mínimo observado (0% sobre) → compra. La ficha dice
  "En su mínimo observado".
- Hasta 5% sobre su mínimo → buen precio. La ficha dice
  "Está sobre su mínimo: buen precio".
- Más de 5% sobre su mínimo → espera. La ficha dice
  "Está sobre su mínimo: espera" y el medidor se topa en 59
  (regla de coherencia del `value_score`).
- Sin historial suficiente (1 observación) → no hay mínimo contra el
  que comparar; la ficha dice "Sin historial suficiente".

**El medidor de Valor** se explica con sus tres componentes reales
(precio vs mínimo 50, descuento vs lista 25, calidad 25), sus
etiquetas (80–100 Excelente valor, 60–79 Buen valor, 40–59 Valor
regular, 0–39 Mejor esperar) y el tope de 59, con el caso del
FreeClip 2 (7% sobre su mínimo: 34+20+25=79 → 59).

**El descuento real** se explica contra el mínimo observado
(≥2 observaciones en ≥2 días), con el caso del Ultimate 2: hoy
MX$806.04 en su mínimo, pero lista MX$9,940.13 = 12.3 veces el
mínimo → inflada; el −92% es falso y la ficha no publica % OFF.

**Ciclos de diciembre** (solo `data/events.json`): Navidad de
AliExpress 7–13 dic (12/12 el sábado 12 dic), Adviento de Mercado
Libre desde el 1 dic, ofertas de temporada 15–18 dic, Brand Day
20–23 dic, Payday 25–28 dic por confirmar para México. Cyber Monday
terminó el 3 dic a las 19:59.

**Ejemplos reales** (verificados 2 y 3 dic 2026): GameSir G7 SE
MX$768.52 = mínimo, Valor 71; Mario Kart World MX$1,364.75 = mínimo,
Valor 83; Space Q45 MX$1,599.01, mínimo MX$1,557.69 (+3%), Valor 84;
FreeClip 2 MX$2,451.34, mínimo MX$2,299.00 (+7%), Valor 59;
Tapo C200 MX$558.16, mínimo MX$499.00 (+12%), Valor 51.
"32 de los 172 productos con precio verificado tienen mínimo
corroborado" (32 con índice Descuento real "ok" de 172).

**Sin promesas:** la guía dice dos veces que Gangaka no garantiza
que un precio vaya a bajar en el 12/12 ni en ninguna campaña.

**Portada:** `src/assets/blog/guia-vale-la-pena-o-espera.jpg` es una
copia byte a byte de la foto real ya verificada del GameSir G7 SE
(`src/assets/productos/gamesir-g7-se.jpg`, 1200×900). La build solo
acepta foto de producto en `src/assets/productos/` para noticias, así
que la guía (listicle) lleva la copia en `src/assets/blog/`; es la
misma foto verificada, no una imagen nueva ni generada.

## Parte B — Páginas «Alternativas por presupuesto y uso»

Generadas en `scripts/build.py` (`BUDGET_BANDS`, `budget_band()`,
`budget_pages()`, `budget_links_html()`), plantilla
`src/templates/alternativas.html`. URL: `/alternativas/<categoría>/<banda>/`.

**Bandas (fijas, MXN — todo el catálogo está en MXN):**

| Banda | Slug | Etiqueta |
| --- | --- | --- |
| < MX$500 | menos-de-500 | menos de MX$500 |
| MX$500–1,000 | 500-a-1000 | de MX$500 a MX$1,000 |
| MX$1,000–2,500 | 1000-a-2500 | de MX$1,000 a MX$2,500 |
| MX$2,500–5,000 | 2500-a-5000 | de MX$2,500 a MX$5,000 |
| > MX$5,000 | mas-de-5000 | más de MX$5,000 |

**Reglas:**

- Solo se crea la página si la banda tiene al menos
  `BUDGET_MIN_PRODUCTS = 2` productos publicables con precio
  verificado en esa categoría. Con 1 producto no hay alternativas
  que comparar. Las vacías tampoco se crean.
- Orden dentro de la página: Valor desc, precio asc, id.
- Cada tarjeta muestra lo mismo que en el catálogo: precio actual,
  mínimo observado y chip de Valor, con enlace a la ficha.
- En sitemap (lastmod = fecha de verificación más reciente de la
  banda) y enlazadas desde la página de categoría correspondiente
  (sección «Alternativas por presupuesto»); cada página de
  presupuesto enlaza a las demás bandas de su categoría (menos a sí
  misma) y a la guía.

**Estado al lanzar (3 dic 2026): 29 páginas** (de 40 bandas
categoría×banda no vacías). Las 11 bandas con 1 solo producto que
NO se crean: celulares 1000–2500 y 2500–5000, cocina menos de 500,
consolas más de 5000, handhelds 1000–2500, localizadores menos de
500, robot-aspirador más de 5000, suplementos 1000–2500, tablets
1000–2500 y más de 5000, wearables 2500–5000. Consolas y
localizadores (1 producto cada una) no tienen ninguna página de
alternativas y su página de categoría no muestra la sección.

**Conteos:** 403 páginas (373 + 29 + 1 guía), 168 posts, sitemap
403 URLs.

## Qué NO hace

No cambia el medidor de Valor ni su fórmula (la etapa 2 sigue
pendiente de decisión de Cassiel). No toca `list_discount`,
`price_history_stats`, `featured_verdict` ni `real_discount`: los
reutiliza. No promete ahorros ni alertas: es un índice informativo
y una guía de criterio, no un sistema de avisos (las alertas por
umbral son el Top 10 de la misma auditoría, bloqueado en parte).
