"""Tests de la auditoría de referidos (P0-3c).

Solo cubre las rutas puras (formato y atajos sin HTTP): la verificación
HTTP real corre en scripts/auditoria_referidos.py y depende de la red.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import auditoria_referidos as AR  # noqa: E402


def test_formato_meli_la_ok():
    p = {"id": "x", "name": "X",
         "links": {"mercadolibre-mx": "https://meli.la/2wyn6J7"},
         "external_ids": {"mercadolibre-mx": "MLM3464354684"}}
    # Sin HTTP no se puede verificar: debe quedar "necesita navegador",
    # nunca OK sin comprobar. (La red puede dar 200 o muro; el estado
    # depende de la respuesta, así que solo se exige que no sea OK.)
    row = AR.check_product(p)
    assert row["status"] in ("necesita navegador", "roto")


def test_formato_ml_malo_es_roto_sin_http():
    p = {"id": "x", "name": "X",
         "links": {"mercadolibre-mx": "https://mercadolibre.com.mx/MLA123"},
         "external_ids": {}}
    row = AR.check_product(p)
    assert row["status"] == "roto"


def test_formato_ae_malo_es_roto_sin_http():
    p = {"id": "x", "name": "X",
         "links": {"aliexpress": "https://www.aliexpress.com/item/123.html"},
         "external_ids": {}}
    row = AR.check_product(p)
    assert row["status"] == "roto"


def test_sin_link_es_falta():
    p = {"id": "x", "name": "X", "links": {"aliexpress": None},
         "external_ids": {}}
    row = AR.check_product(p)
    assert row["status"] == "falta"


def test_s26_fe_verificado_en_navegador_es_ok_sin_http():
    p = {"id": "samsung-galaxy-s26-fe", "name": "S26 FE",
         "links": {"mercadolibre-mx": "https://meli.la/2DpETcP"},
         "external_ids": {"mercadolibre-mx": "MLMU4900795135"}}
    row = AR.check_product(p)
    assert row["status"] == "OK"
