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
