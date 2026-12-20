"""Áreas táctiles >=44px (loop 20 dic 2026, auditoría AntiGravity
390px): tema/menú/nav/votos/seguir/compartir no bajan de 44px en
móvil y el slider de costo por uso no queda bajo la barra sticky."""

import re
from pathlib import Path

import build as B

CSS = (Path(__file__).resolve().parent.parent
       / "src" / "styles" / "main.css").read_text(encoding="utf-8")


def _rule(selector):
    m = re.search(re.escape(selector) + r"\s*\{([^}]*)\}", CSS)
    assert m, selector
    return m.group(1)


def test_tema_y_menu_44():
    assert "min-height: 44px" in _rule(".button.theme-toggle")
    assert "min-width: 44px" in _rule(".button.theme-toggle")
    assert "min-height: 44px" in _rule(".button.menu-toggle")


def test_boton_base_44():
    # «Enviar por correo» y demás .button: antes ~41px de alto.
    assert "min-height: 44px" in _rule(".button")


def test_movil_no_baja_a_36():
    assert "min-height: 36px" not in CSS
    bloque = CSS.split("@media (max-width: 767px)", 1)[1]
    assert ".vote-btn" in bloque and "min-height: 44px" in bloque


def test_compartir_y_slider_44():
    assert "min-height: 44px" in _rule(".share-links a, .share-links button")
    assert "min-height: 44px" in _rule('.cost-per-use input[type="range"]')
    assert "scroll-padding-bottom: 92px" in CSS


def test_share_html_usa_share_links():
    html = B.share_html("Oferta", "/producto/x/")
    assert 'class="share-links"' in html
