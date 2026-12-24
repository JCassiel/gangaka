"""Regresiones de portada, tarjetas y portadas editoriales."""

import json
from pathlib import Path

import build as B


def test_home_prioriza_catalogo_y_conserva_accesos():
    home = (B.TEMPLATES_DIR / "index.html").read_text(encoding="utf-8")
    assert home.index('class="home-intro') < home.index("data-product-grid")
    assert home.index("data-product-grid") < home.index('class="container home-more"')
    for route in ("/descubre/", "/tech/", "/fitness/"):
        assert f'href="{route}' in home
    assert "data-filter-bar" in home
    assert "data-pagination" in home
    css = (B.TEMPLATES_DIR.parent / "styles" / "main.css").read_text(encoding="utf-8")
    assert "#filtros-home.filters--collapsed {\n  display: none;" in css


def test_tarjeta_conserva_destino_y_acciones_secundarias():
    products = json.loads((B.DATA_DIR / "products.json").read_text(encoding="utf-8"))
    history = json.loads((B.DATA_DIR / "price_history.json").read_text(encoding="utf-8"))
    product = next(p for p in products if p["id"] == "nintendo-switch-2")
    card = B.product_card(product, {}, history)
    cta = '<a class="product-card-action" href="/producto/nintendo-switch-2/"'
    assert card.index('class="product-card-image"') < card.index('class="card-price"')
    assert card.index('class="card-minimum"') < card.index('class="value-chip')
    assert card.index('class="value-chip') < card.index(cta)
    assert card.index(cta) < card.index('<details class="product-card-extras">')
    assert 'class="card-provenance"' in card
    assert "data-votes" in card


def test_portadas_editoriales_publican_foto_grande_y_texto_alternativo():
    site = json.loads((B.DATA_DIR / "site.json").read_text(encoding="utf-8"))
    posts = B.DATA_DIR / "posts"
    paths = (
        sorted(posts.glob("regalos-tech-*.md"))
        + sorted(posts.glob("cuando-no-comprar-*.md"))
        + [posts / "top-5-fitness-diciembre-2026.md",
           posts / "tapo-c200-vs-c210-camara-casa-mexico-2026.md"]
    )
    covers = 0
    for path in paths:
        post, _ = B.parse_post_file(path)
        assert post.get("image_credit") != "Ilustración de Gangaka"
        if post.get("image_credit") == "Montaje de Gangaka con fotos del catálogo":
            url, width, height = B.post_image(post, site)
            assert Path(url).name == post["image"]
            assert (width, height) == (1200, 800)
            assert post["image_alt"]
            covers += 1
    assert covers >= 16
