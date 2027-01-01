"""Digest de canal: solo mínimos verificados HOY, ficha con UTM, silencio si no."""
from datetime import date

import digest_telegram as D

TODAY = date(2026, 12, 31)


def producto(source_date):
    return [{"id": "x", "name": "X", "price": {"status": "verified", "amount": 100,
             "currency": "MXN", "source_date": source_date}}]


HISTORY = [{"product_id": "x", "amount": 150, "currency": "MXN"},
           {"product_id": "x", "amount": 100, "currency": "MXN"}]


def test_digest_minimo_de_hoy_solo_ficha_con_utm():
    out = D.build_digest(producto("2026-12-31"), HISTORY, today=TODAY)
    assert "gangaka.com/producto/x/?utm_source=telegram" in out
    assert "verificado 2026-12-31" in out
    for bad in ("amazon.", "meli.la", "mercadolibre", "aliexpress"):
        assert bad not in out.lower()


def test_silencio_si_minimo_no_es_de_hoy():
    assert D.build_digest(producto("2026-12-25"), HISTORY, today=TODAY) is None


def test_sin_historial_no_inventa_descuento():
    assert D.real_drops(producto("2026-12-31"), [], today=TODAY) == []
    assert D.build_digest(producto("2026-12-31"), [], today=TODAY) is None


def test_digest_suma_minimos_revisados_7d_solo_si_2_o_mas():
    otro = {"id": "y", "name": "Y", "price": {"status": "verified", "amount": 50,
            "currency": "MXN", "source_date": "2026-12-27"}}
    hist = HISTORY + [{"product_id": "y", "amount": 80, "currency": "MXN"},
                      {"product_id": "y", "amount": 50, "currency": "MXN"}]
    out = D.build_digest(producto("2026-12-31") + [otro], hist, today=TODAY)
    assert "2 productos en su mínimo observado con precio revisado en 7 días" in out
    # El de hace 4 días no se lista como de hoy.
    assert "/producto/y/" not in out
    # Con uno solo en 7 días, se omite.
    out1 = D.build_digest(producto("2026-12-31"), HISTORY, today=TODAY)
    assert "revisado en 7 días" not in out1


def test_digest_desde_la_mas_barata_solo_si_2_o_mas_hoy():
    otro = {"id": "y", "name": "Y", "price": {"status": "verified", "amount": 50,
            "currency": "MXN", "source_date": "2026-12-31"}}
    hist = HISTORY + [{"product_id": "y", "amount": 80, "currency": "MXN"},
                      {"product_id": "y", "amount": 50, "currency": "MXN"}]
    out = D.build_digest(producto("2026-12-31") + [otro], hist, today=TODAY)
    assert out.splitlines()[1] == "Desde $50 MXN: Y"
    out1 = D.build_digest(producto("2026-12-31"), HISTORY, today=TODAY)
    assert "Desde" not in out1


def test_hoy_por_defecto_es_fecha_mexico_no_utc():
    from datetime import datetime
    from zoneinfo import ZoneInfo
    assert D.hoy_mexico() == datetime.now(
        ZoneInfo("America/Mexico_City")).date()


def test_digest_ahorro_conjunto_solo_2_o_mas_listados():
    otro = {"id": "y", "name": "Y", "price": {"status": "verified", "amount": 50,
            "currency": "MXN", "source_date": "2026-12-31"}}
    hist = HISTORY + [{"product_id": "y", "amount": 80, "currency": "MXN"},
                      {"product_id": "y", "amount": 50, "currency": "MXN"}]
    out = D.build_digest(producto("2026-12-31") + [otro], hist, today=TODAY)
    # (150-100) + (80-50) = 80, solo minimos de hoy listados.
    assert "Entre los 2 de arriba suman $80 MXN bajo el máximo observado" in out
    out1 = D.build_digest(producto("2026-12-31"), HISTORY, today=TODAY)
    assert "suman" not in out1


def test_digest_mayor_caida_hoy_solo_si_2_o_mas():
    otro = {"id": "y", "name": "Y", "price": {"status": "verified", "amount": 50,
            "currency": "MXN", "source_date": "2026-12-31"}}
    hist = HISTORY + [{"product_id": "y", "amount": 80, "currency": "MXN"},
                      {"product_id": "y", "amount": 50, "currency": "MXN"}]
    out = D.build_digest(producto("2026-12-31") + [otro], hist, today=TODAY)
    # X: 150->100 = -33%; Y: 80->50 = -38% (la mayor).
    assert out.splitlines()[2] == "Mayor caída de hoy: -38% en Y"
    out1 = D.build_digest(producto("2026-12-31"), HISTORY, today=TODAY)
    assert "Mayor caída" not in out1


def test_digest_categoria_mas_barata_hoy_solo_si_registrada():
    otro = {"id": "y", "name": "Y", "category": "hogar-inteligente",
            "price": {"status": "verified", "amount": 50,
                      "currency": "MXN", "source_date": "2026-12-31"}}
    hist = HISTORY + [{"product_id": "y", "amount": 80, "currency": "MXN"},
                      {"product_id": "y", "amount": 50, "currency": "MXN"}]
    out = D.build_digest(producto("2026-12-31") + [otro], hist, today=TODAY)
    assert "La más barata de hoy es de hogar inteligente." in out
    sin_cat = dict(otro); sin_cat.pop("category")
    out2 = D.build_digest(producto("2026-12-31") + [sin_cat], hist, today=TODAY)
    assert "La más barata de hoy es de" not in out2


def test_digest_tienda_mas_barata_hoy_solo_una_conocida():
    otro = {"id": "y", "name": "Y", "stores": ["mercadolibre-mx"],
            "price": {"status": "verified", "amount": 50,
                      "currency": "MXN", "source_date": "2026-12-31"}}
    hist = HISTORY + [{"product_id": "y", "amount": 80, "currency": "MXN"},
                      {"product_id": "y", "amount": 50, "currency": "MXN"}]
    out = D.build_digest(producto("2026-12-31") + [otro], hist, today=TODAY)
    assert "La más barata de hoy está en Mercado Libre." in out
    varias = dict(otro, stores=["mercadolibre-mx", "amazon-mx"])
    out2 = D.build_digest(producto("2026-12-31") + [varias], hist, today=TODAY)
    assert "La más barata de hoy está en" not in out2


def test_digest_categoria_y_tienda_mas_barata_en_una_linea():
    otro = {"id": "y", "name": "Y", "category": "audio", "stores": ["mercadolibre-mx"],
            "price": {"status": "verified", "amount": 50,
                      "currency": "MXN", "source_date": "2026-12-31"}}
    hist = HISTORY + [{"product_id": "y", "amount": 80, "currency": "MXN"},
                      {"product_id": "y", "amount": 50, "currency": "MXN"}]
    out = D.build_digest(producto("2026-12-31") + [otro], hist, today=TODAY)
    assert "La más barata de hoy es de audio y está en Mercado Libre." in out
    assert out.count("La más barata de hoy") == 1


def test_guardian_date_today_solo_fallback_sin_tzdata():
    from pathlib import Path
    scripts = Path(__file__).resolve().parent.parent / "scripts"
    permitidos = {"build.py", "poll_prices.py"}  # fallback sin tzdata
    culpables = [f.name for f in scripts.rglob("*.py")
                 if f.name not in permitidos
                 and "date.today()" in f.read_text(encoding="utf-8")]
    assert culpables == []


def test_digest_tienda_mayor_caida_hoy_solo_una_conocida():
    otro = {"id": "y", "name": "Y", "stores": ["amazon-mx"],
            "price": {"status": "verified", "amount": 50,
                      "currency": "MXN", "source_date": "2026-12-31"}}
    hist = HISTORY + [{"product_id": "y", "amount": 80, "currency": "MXN"},
                      {"product_id": "y", "amount": 50, "currency": "MXN"}]
    out = D.build_digest(producto("2026-12-31") + [otro], hist, today=TODAY)
    assert "Mayor caída de hoy: -38% en Y en Amazon México" in out
    varias = dict(otro, stores=["amazon-mx", "aliexpress"])
    out2 = D.build_digest(producto("2026-12-31") + [varias], hist, today=TODAY)
    assert "Mayor caída de hoy: -38% en Y\n" in out2 + "\n"
