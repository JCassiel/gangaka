"""Digest Telegram: solo caídas reales, enlace a ficha, sin afiliado directo."""
import json
from pathlib import Path

import digest_telegram as D

REPO = Path(__file__).resolve().parent.parent


def test_digest_solo_ficha_con_utm_y_fecha():
    products = json.loads((REPO / "data/products.json").read_text(encoding="utf-8"))
    history = json.loads((REPO / "data/price_history.json").read_text(encoding="utf-8"))
    out = D.build_digest(products, history)
    assert "gangaka.com/descuentos-reales/" in out
    assert "utm_source=telegram" in out
    for bad in ("amazon.", "meli.la", "mercadolibre", "aliexpress"):
        assert bad not in out.lower()


def test_sin_historial_no_inventa_descuento():
    p = [{"id": "x", "name": "X", "price": {"status": "verified", "amount": 100,
          "currency": "MXN", "source_date": "2026-12-19"}}]
    assert D.real_drops(p, []) == []
    out = D.build_digest(p, [])
    assert "No inventamos descuentos" in out
