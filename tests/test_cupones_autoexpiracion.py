import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "build", Path(__file__).resolve().parents[1] / "scripts" / "build.py")
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)

BASE = {"id": "x", "valid_until": None, "source_date": "2026-12-02"}


def test_sin_vigencia_sale_sola_a_los_30_dias():
    assert B.active_coupons([BASE], "2026-12-27") == [BASE]
    assert B.active_coupons([BASE], "2027-01-01") == [BASE]
    assert B.active_coupons([BASE], "2027-01-02") == []


def test_con_vigencia_manda_la_fecha():
    c = dict(BASE, valid_until="2027-02-01")
    assert B.active_coupons([c], "2027-01-15") == [c]
    assert B.active_coupons([c], "2027-02-02") == []


def test_tarjeta_sin_vigencia_dice_cuando_la_retiramos():
    c = {"id": "x", "store": "ml", "title": "Promo", "code": None,
         "valid_until": None, "source_date": "2026-12-02",
         "verified_in": "listing", "source_products": [],
         "discount_amount": None, "discount_percent": None,
         "min_purchase": None, "note": ""}
    real = B.hoy_mexico
    B.hoy_mexico = lambda: "2027-01-01"
    try:
        html = B.coupons_list_html([c], {"ml": {"name": "Mercado Libre"}}, {})
    finally:
        B.hoy_mexico = real
    # 2 dic + 31 dias = 2 ene: ese dia active_coupons ya no la muestra.
    assert 'datetime="2027-01-02"' in html
    assert "si no se reverifica" in html
    assert B.active_coupons([c], "2027-01-02") == []


def test_tarjeta_lleva_fecha_de_retiro_para_el_navegador():
    # Sin rebuild el dia del retiro, el JS oculta la tarjeta desde
    # data-coupon-retires; debe coincidir con active_coupons.
    c = {"id": "x", "store": "ml", "title": "Promo", "code": None,
         "valid_until": None, "source_date": "2026-12-02",
         "verified_in": "listing", "source_products": [],
         "discount_amount": None, "discount_percent": None,
         "min_purchase": None, "note": ""}
    real = B.hoy_mexico
    B.hoy_mexico = lambda: "2027-01-01"
    try:
        html = B.coupons_list_html([c], {"ml": {"name": "Mercado Libre"}}, {})
    finally:
        B.hoy_mexico = real
    assert 'data-coupon-retires="2027-01-02"' in html
    js = (Path(__file__).resolve().parents[1]
          / "src/templates/main.js").read_text()
    assert "couponRetires" in js and "America/Mexico_City" in js


def test_nav_tienda_solo_con_cupones_activos():
    stores = {"mercadolibre-mx": {"name": "Mercado Libre"}}
    c = dict(BASE, store="mercadolibre-mx")
    # 2 ene 2027 el cupon ya retiro: sin hub, sin enlace roto.
    import datetime as _dt
    real = B.hoy_mexico
    try:
        B.hoy_mexico = lambda: "2027-01-02"
        assert B.coupon_store_nav_html([c], stores) == ""
        B.hoy_mexico = lambda: "2027-01-01"
        assert "/cupones/mercadolibre/" in B.coupon_store_nav_html([c], stores)
    finally:
        B.hoy_mexico = real
