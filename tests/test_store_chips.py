"""Chips por tienda en home (loop 20 dic 2026): un toque sin abrir
Filtros, conteo real del feed, filtro compartible ?tienda=."""
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent

def test_chip_container_antes_del_grid():
    s = (ROOT / "src/templates/index.html").read_text(encoding="utf-8")
    assert 'data-store-chips' in s
    assert s.index("data-store-chips") < s.index("data-product-grid")
    assert 'aria-label="Filtrar por tienda en un toque"' in s

def test_js_chips_desde_tarjetas_y_url():
    js = (ROOT / "src/templates/main.js").read_text(encoding="utf-8")
    assert 'querySelector("[data-store-chips]")' in js
    assert 'getAttribute("data-store")' in js
    assert 'params.get("tienda")' in js
    assert 'searchParams.set("tienda", activeStore)' in js
    assert "syncStoreChips()" in js
    assert ".slice(0, 8)" in js  # solo tiendas con más productos

def test_css_chip_tactil_44px_y_oculto():
    css = (ROOT / "src/styles/main.css").read_text(encoding="utf-8")
    assert ".store-chip{" in css and "min-height:44px" in css
    assert ".store-chips[hidden]{display:none}" in css

def test_js_recuerda_tienda_pagina_scroll_al_volver():
    js = (ROOT / "src/templates/main.js").read_text(encoding="utf-8")
    assert 'gangaka:feed-state' in js
    assert 'sessionStorage.setItem(FEED_STATE_KEY' in js
    assert 'includes("/producto/")' in js
    # URL compartida manda sobre lo guardado.
    assert '!params.has("tienda")' in js
    assert 'window.scrollTo(0, restoreScrollY)' in js
