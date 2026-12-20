import pytest

import build as B


def observations():
    return [dict(product_id="p", currency="MXN", date=f"2026-12-{day:02}",
                 amount=80 if day == 1 else 100) for day in range(1, 8)]


def product(amount):
    return dict(id="p", price=dict(status="verified", amount=amount, currency="MXN"))


@pytest.mark.parametrize("amount,label", [
    (79, "Mínimo observado"), (80, "Mínimo observado"),
    (100, "Normal o bajo"), (110, "Normal o bajo"), (110.01, "Alto vs. historial"),
])
def test_signal(amount, label):
    rows = observations()
    for change in (dict(series="checkout"), dict(currency="USD"), dict(product_id="q")):
        rows.extend(dict(row, **change, amount=1) for row in observations())
    html = B.product_price_signal(product(amount), rows)
    assert label in html
    assert "Mediana $100" in html


def test_signal_fallback():
    rows = observations()
    short = rows[:-1] + rows[:1]
    p = product(80)
    assert "Recopilando historial · 6 de 7 días" in B.product_price_signal(p, short)
    assert B.product_price_signal(p, []) == ""
    p["price"].update(amount=None, min=80)
    assert B.product_price_signal(p, rows) == B.price_badge(p, rows)
    p["price"].update(status="pending", amount=80)
    assert B.product_price_signal(p, rows) == ""


def test_estuvo_mas_barato_dias_registrados():
    rows = observations()  # 80 el día 1, 100 días 2-7
    assert "Estuvo más barato 1 de 7 días registrados" in B.product_price_signal(product(100), rows)
    assert "No estuvo más barato en 7 días registrados" in B.product_price_signal(product(80), rows)
    # Con <7 días no se convierte en patrón (historial real aún corto).
    assert "días registrados" not in B.product_price_signal(product(100), rows[:6])
    # Serie checkout / otra moneda nunca cuentan.
    extra = [dict(r, series="checkout", amount=1) for r in rows]
    assert "Estuvo más barato 1 de 7 días registrados" in B.product_price_signal(product(100), rows + extra)


def test_ultima_vez_mas_barato_solo_con_7_dias():
    rows = observations()  # más barato el 2026-12-01
    html = B.product_price_signal(product(100), rows)
    assert "Última vez más barato:" in html and "1" in html
    assert "Última vez más barato" not in B.product_price_signal(product(100), rows[:6])
    assert "Última vez más barato" not in B.product_price_signal(product(80), rows)
