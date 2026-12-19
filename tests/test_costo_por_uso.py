"""Calculadora de costo por uso (loop 19 dic 2026, idea Codex adaptada
a MXN): solo con precio verificado de monto único, valor por defecto
renderizado en servidor, sin tocar el enlace de afiliado."""

import build as B


def _product(amount=1560.0, status="verified", currency="MXN"):
    return {"price": {"status": status, "amount": amount, "currency": currency}}


def test_costo_por_uso_default_3_usos():
    html = B.cost_per_use_html(_product())
    # 1560 / (52*3) = 10 MXN por uso
    assert "$10 MXN" in html
    assert 'data-amount="1560.0"' in html
    assert "data-cpu-slider" in html
    assert "COSTO POR USO" in html


def test_costo_por_uso_solo_verificado():
    assert B.cost_per_use_html(_product(status="pending")) == ""
    assert B.cost_per_use_html(_product(amount=None)) == ""


def test_costo_por_uso_en_ficha(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    fichas = list((out / "producto").glob("*/index.html"))
    assert fichas
    con_calc = [
        f for f in fichas
        if "COSTO POR USO" in f.read_text(encoding="utf-8")
    ]
    assert con_calc, "ninguna ficha muestra la calculadora"
