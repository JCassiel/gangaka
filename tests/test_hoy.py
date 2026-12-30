"""Selección del día /hoy/: verificadas, compartir WhatsApp con UTM."""
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def test_hoy_en_build_y_home():
    build = (REPO / "scripts/build.py").read_text(encoding="utf-8")
    assert 'pages["/hoy/"]' in build
    bloque = build.split("Selección del día (/hoy/)")[1][:6000]
    assert "col_items" in bloque  # solo verified MXN + foto + afiliado
    assert "wa.me/?text=" in bloque
    assert "utm_source=whatsapp" in build  # vive en hoy_share_text
    tpl = (REPO / "src/templates/hoy.html").read_text(encoding="utf-8")
    for needle in ("Compartir por WhatsApp", "Sin descuentos inventados",
                   "prefers-reduced-motion", "/descubre/", "/colecciones/"):
        assert needle in tpl
    home = (REPO / "src/templates/index.html").read_text(encoding="utf-8")
    assert "/hoy/?utm_source=home" in build  # sorpresa del feed, no hero
    assert "Descubre gangas deslizando" in home
