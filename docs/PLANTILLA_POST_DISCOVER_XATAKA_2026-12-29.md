# Plantillas Discover Gangaka (fórmula Xataka / La Vanguardia / AVPasión)

**Fecha:** 2026-12-29  
**Estrategia vigente:** 75% TrabajaIA / 25% Gangaka · **Máximo 5 URLs editoriales nuevas por semana entre ambos sitios** (Gangaka: 1–2/semana). Cero Discover diario de relleno.

> Se adopta la **fórmula editorial** (estructura, claridad, velocidad de lectura y transparencia), nunca texto ni imágenes de terceros.

## 1. Las 3 plantillas soportadas en `scripts/build.py`

1. **`xataka_oferta` (Oferta corta, 250–350 palabras):**
   - Título gancho honesto (producto + dato real + por qué importa, sin clickbait ni descuentos inventados).
   - Portada **1600×900** limpia sin texto (`src/assets/blog/` o `src/assets/productos/`).
   - Primer párrafo que resuelve **precio verificado y tienda**.
   - **Bajada-veredicto en 3 golpes** (`verdict_bullets`).
   - **Tarjeta/botón de compra arriba** (`purchase_top_html`) con **aviso de afiliación junto al enlace**.
   - **Pros/contras breves** (`pros`, `contras`).
   - **Specs en negritas** (`specs`).
   - **FAQ** (`faq`, HTML + JSON-LD `FAQPage`).
   - Fecha de actualización y verificación real (`updated`, `price_checked`).

2. **`vanguardia_listicle` (Listicle mejorado):**
   - Misma cabecera Discover + portada 1600×900.
   - Precio verificado y enlace afiliado por ficha enlazada (`product_id` / catálogo), con aviso de afiliación junto al enlace.
   - Pros/contras por decisión de compra y FAQ.

3. **`avpasion_guia` (Guía larga):**
   - Estructura evergreen para búsquedas de intención alta, veredicto en 3 golpes, pros/contras, specs en negritas, FAQ JSON-LD y enlaces internos a fichas verificadas.

## 2. Flujo automatizado y linter bloqueante

Script: `scripts/discover_posts.py`

```bash
# 1. Auditar todos los posts actuales
python3 scripts/discover_posts.py audit

# 2. Generar borrador desde productos verificados con historial
python3 scripts/discover_posts.py generate --template xataka_oferta

# 3. Validar un borrador antes de publicar (bloquea si falta algún requisito)
python3 scripts/discover_posts.py lint data/drafts/<slug>.md --today YYYY-MM-DD --check-weekly

# 4. Publicar solo si pasa el linter y el tope semanal
python3 scripts/discover_posts.py generate --template xataka_oferta --publish --max-weekly 2
```

El linter **bloquea** publicar si falta:
- `price_checked` igual a la fecha de hoy.
- Imagen grande (`>=1200px` de ancho).
- Enlace afiliado o ficha de producto verificada.
- Aviso de afiliación junto al enlace.
- `verdict_bullets` (mínimo 3), `pros`/`contras` o `faq`.
- Longitud fuera de rango (~220–420 palabras) para `xataka_oferta`.
- Tope semanal superado.

## 3. Modelo 4 — `expansion_comparativo` (Expansión: comparativo barato vs caro)

Integrado en `scripts/build.py` (`discover_comparison_html`) y `scripts/discover_posts.py`:

- **Gangaka:** comparativo barato vs caro — título en primera persona con tensión de precio, apertura de dolor concreto, H2 contexto de mercado con fuente citada (`market_context`), comparación por uso real, una gran diferencia que justifica el precio (`big_difference`), veredicto por perfil sin ganador único (`verdict_profiles`), tabla breve (`comparison_table`), FAQ (`faq`), precios de checkout verificados el mismo día (`cheap_item.price_checked`, `expensive_item.price_checked`) y enlace afiliado de ambos.
- **TrabajaIA:** equivalente «comparé postular en A vs B, cuál paga mejor por tu tiempo» con `platform_a`, `platform_b`, paga verificada hoy y referido de ambas plataformas.
- **Regla de honestidad («probé» vs «comparé»):** el linter bloquea afirmar «probé» / «probamos» / «he probado» si no existe `tested_real: true` y `test_record`. Si no hay prueba real registrada, usar «comparé».
- **Tope semanal:** máximo **5 posts editoriales/semana entre ambos sitios**, sin relleno.

