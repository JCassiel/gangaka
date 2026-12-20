"""Colecciones por impulso: solo precio verificado MXN con foto y afiliado."""
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def test_colecciones_en_build_y_home():
    build = (REPO / "scripts/build.py").read_text(encoding="utf-8")
    for slug in ("caprichos-menos-de-300", "que-comprar-con-500",
                 "que-comprar-con-1000", "para-tu-setup", "para-regalar"):
        assert slug in build
    assert 'pages["/colecciones/"]' in build
    bloque = build.split("Colecciones por impulso")[1][:2500]
    assert 'price["status"] != "verified"' in bloque
    assert '"MXN"' in bloque
    tpl = (REPO / "src/templates/colecciones.html").read_text(encoding="utf-8")
    for needle in ("mínimo observado", "Sin descuentos inventados",
                   "prefers-reduced-motion", "/descubre/"):
        assert needle in tpl
    assert "Verificado {" in build  # chip con fecha generado por tarjeta
    home = (REPO / "src/templates/index.html").read_text(encoding="utf-8")
    assert "/colecciones/caprichos-menos-de-300/" in home
    # Swipe sigue siendo la acción principal del hero.
    assert home.index("Descubre gangas deslizando") < home.index("/colecciones/")


def test_sorpresas_intercaladas_en_feed_sin_filtros():
    build = (REPO / "scripts/build.py").read_text(encoding="utf-8")
    assert 'class="feed-surprise"' in build
    assert "utm_medium=feed-sorpresa" in build
    assert "/colecciones/que-comprar-con-500/" in build
    js = (REPO / "src/templates/main.js").read_text(encoding="utf-8")
    assert 'querySelectorAll(".feed-surprise")' in js
    assert "countActiveFilters() === 0" in js
    css = (REPO / "src/styles/main.css").read_text(encoding="utf-8")
    assert ".feed-surprise[hidden]" in css
