"""Lista de seguimiento compartible sin cuenta (loop 20 dic 2026).

El enlace lleva solo slugs en #lista= con UTM antes del #, sin precios
ni afiliado directo; la vista previa no toca los seguimientos del
receptor hasta que pulsa agregar (une, nunca sobrescribe).
"""
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def test_plantilla_y_logica():
    tpl = (REPO / "src/templates/seguimientos.html").read_text(encoding="utf-8")
    assert "data-lista-compartir hidden" in tpl
    assert "data-lista-compartida hidden" in tpl
    assert "Compartir lista" in tpl
    js = (REPO / "src/templates/main.js").read_text(encoding="utf-8")
    assert "#lista=" in js
    assert "utm_campaign=lista#lista=" in js  # UTM antes del #
    assert "enlace sin precios fijos" in js
    assert "Lista compartida" in js
    assert "Agregar a mis seguimientos" in js
    assert ".slice(0, 20)" in js  # tope de slugs
    assert "ya no están activos hoy" in js
