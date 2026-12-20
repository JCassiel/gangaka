"""Barra fija móvil de compra (loop 19 dic 2026): precio verificado +
botón a la primera tienda, mismo enlace/data-click que buy_html."""

import build as B

STORES = {"ml": {"name": "Mercado Libre"}}


def _product(amount=1092.41, status="verified"):
    return {
        "id": "prueba-1",
        "stores": ["ml"],
        "links": {"ml": "https://example.com/ref?x=1"},
        "price": {"status": status, "amount": amount, "currency": "MXN"},
    }


def test_sticky_buy_precio_y_mismo_enlace():
    html = B.sticky_buy_html(_product(), STORES)
    assert 'class="sticky-buy"' in html
    assert "$1,092.41 MXN" in html
    assert 'href="https://example.com/ref?x=1"' in html
    assert 'rel="sponsored nofollow noopener noreferrer"' in html
    assert 'data-click-product="prueba-1"' in html
    assert 'data-click-store="ml"' in html
    assert "Comprar en Mercado Libre" in html


def test_sticky_buy_sin_precio_verificado_o_sin_enlace():
    assert B.sticky_buy_html(_product(status="pending"), STORES) == ""
    assert B.sticky_buy_html(_product(amount=None), STORES) == ""
    p = _product(); p["links"] = {}
    assert B.sticky_buy_html(p, STORES) == ""


def test_sticky_buy_en_fichas_y_solo_movil(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    fichas = list((out / "producto").glob("*/index.html"))
    con_barra = [f for f in fichas if 'class="sticky-buy"' in f.read_text(encoding="utf-8")]
    assert con_barra, "ninguna ficha muestra la barra fija de compra"
    css = (out / "styles" / "main.css").read_text(encoding="utf-8") \
        if (out / "styles" / "main.css").exists() else ""
    if not css:
        css = next(out.rglob("main.css")).read_text(encoding="utf-8")
    assert ".sticky-buy { display: none; }" in css
