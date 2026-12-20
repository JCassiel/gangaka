"""Renglón condición de acceso y cambio en ficha (loop 20 dic 2026).

Envío solo si la nota verificada lo dice, con fecha; diferencia solo
contra observación previa de otro día, misma tienda/moneda/serie.
"""

import build as B

STORES = {"mercadolibre-mx": {"name": "Mercado Libre"},
          "aliexpress": {"name": "AliExpress"}}


def _product(note="Envío gratis. Verificado.", amount=900.0):
    return {
        "id": "demo", "stores": ["mercadolibre-mx"],
        "links": {"mercadolibre-mx": "https://example.com/x"},
        "price": {"status": "verified", "amount": amount, "currency": "MXN",
                  "note": note, "source_date": "2026-12-20"},
    }


def _obs(amount, day, store="mercadolibre-mx", series="listing"):
    return {"product_id": "demo", "amount": amount, "currency": "MXN",
            "date": day, "store": store, "series": series}


def test_bajo_con_envio_fechado():
    h = [_obs(1000.0, "2026-12-10"), _obs(900.0, "2026-12-20")]
    out = B.access_change_html(_product(), h, STORES)
    assert "Mercado Libre" in out
    assert "envío gratis en la nota del 20 dic 2026" in out
    assert "bajó" in out and "10 dic 2026" in out


def test_envio_no_consta_no_se_inventa():
    out = B.access_change_html(_product(note="Sin datos de entrega."), [], STORES)
    assert "envío no confirmado" in out
    assert "primera revisión registrada" in out


def test_otra_tienda_o_checkout_no_compara():
    h = [_obs(1000.0, "2026-12-10", store="aliexpress"),
         _obs(900.0, "2026-12-20")]
    out = B.access_change_html(_product(), h, STORES)
    assert "primera revisión registrada" in out
    h2 = [_obs(1000.0, "2026-12-10", series="checkout"),
          _obs(900.0, "2026-12-20")]
    assert "primera revisión registrada" in B.access_change_html(
        _product(), h2, STORES)


def test_sin_cambio_y_subio():
    h = [_obs(900.0, "2026-12-10"), _obs(900.0, "2026-12-20")]
    assert "sin cambio frente al 10 dic 2026" in B.access_change_html(
        _product(), h, STORES)
    h = [_obs(800.0, "2026-12-10"), _obs(900.0, "2026-12-20")]
    assert "subió" in B.access_change_html(_product(), h, STORES)
