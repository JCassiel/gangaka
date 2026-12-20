"""Bajaron desde tu última visita (loop 20 dic 2026): local-first.

La línea vive oculta en la home y main.js solo anuncia bajadas reales
>=1% en la misma tienda con verificación más reciente que la guardada;
primera visita o cero bajadas no muestra nada.
"""
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def test_linea_oculta_en_home():
    home = (REPO / "src/templates/index.html").read_text(encoding="utf-8")
    assert "data-bajadas-visita hidden" in home
    assert "Ver bajadas" in home


def test_logica_honesta_en_main_js():
    js = (REPO / "src/templates/main.js").read_text(encoding="utf-8")
    assert "gangaka:precios-vistos-v1" in js
    assert "gangaka:bajadas-sesion" in js  # recargar no borra la comparativa
    assert 'data-verified") !== "1"' in js  # solo precios verificados
    assert ">= 0.01" in js  # umbral anti-ruido 1%
    assert "cur.date <= prev.date" in js  # verificación debe ser más reciente
    assert "precios bajaron desde tu visita" in js
    assert "Antes " in js and "Ahora " in js
