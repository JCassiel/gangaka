"""Descubre /descubre/: mazo swipe verificado + botón hero."""
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def test_descubre_template_y_hero():
    tpl = (REPO / "src/templates/descubre.html").read_text(encoding="utf-8")
    for needle in ("ME GUSTA", "PASO", "btn-undo", "gangaka:favoritas",
                   "prefers-reduced-motion", "pointerdown", "Tus favoritas",
                   "Verificado"):
        assert needle in tpl
    home = (REPO / "src/templates/index.html").read_text(encoding="utf-8")
    assert "Descubre gangas deslizando" in home and "/descubre/" in home
    build = (REPO / "scripts/build.py").read_text(encoding="utf-8")
    assert 'pages["/descubre/"]' in build
    assert 'price["status"] != "verified"' in build.split("Descubre (/descubre/)")[1][:900]


def test_descubre_enlaza_cupones_y_rebajas():
    tpl = (REPO / "src/templates/descubre.html").read_text(encoding="utf-8")
    assert "/cupones/?utm_source=descubre&utm_medium=cupones" in tpl
    assert "rebajas-enero-mexico-porcentaje-inflado-guia-2027" in tpl
