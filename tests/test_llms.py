"""Índice /llms.txt para modelos de lenguaje (loop 17 dic 2026)."""

import json
from pathlib import Path

import build as B

REPO = Path(__file__).resolve().parent.parent


def _site():
    return json.loads((REPO / "data" / "site.json").read_text(encoding="utf-8"))


def test_llms_solo_verificados_con_precio_y_fecha():
    products = [
        {"id": "a", "name": "Producto A", "links": {"x": "https://e/a"},
         "price": {"status": "verified", "amount": 199.9, "currency": "MXN",
                   "source_date": "2026-12-17"}},
        {"id": "b", "name": "Producto B", "links": {"x": "https://e/b"},
         "price": {"status": "pending", "amount": None, "currency": "MXN",
                   "source_date": None}},
    ]
    text = B.render_llms_txt(_site(), products, "2026-12-17")
    assert "# Gangaka" in text
    assert "https://gangaka.com/producto/a/" in text
    assert "199.9 MXN (verificado 2026-12-17)" in text
    assert "Producto B" not in text
    assert "Cassiel" not in text
