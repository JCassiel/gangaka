"""Tests de scripts/poll_prices.py: sondeo por APIs oficiales, sin red real.

Todas las llamadas HTTP se sustituyen por funciones falsas; ningún test toca
la red ni los archivos de datos reales.
"""

import urllib.error

import pytest

import poll_prices as P

TODAY = "2026-12-02"
RATES = {"base": "USD", "date": "2026-12-01",
         "rates": {"MXN": 20.0}, "source": "test"}

ML_OK = {"id": "MLM48921521", "status": "active", "price": 10999,
         "currency_id": "MXN", "available_quantity": 5,
         "permalink": "https://articulo.mercadolibre.com.mx/MLM-48921521"}

ALI_OK = {"aliexpress_affiliate_product_query_response": {
    "resp_result": {"resp_code": 200, "result": {"products": {"product": [
        {"product_id": "1005010724920508", "sale_price": "479.00",
         "sale_price_currency": "USD"}]}}}}}

CREDS = ("clave-falsa", "secreto-falso")


def ml_product(pid="nintendo-switch-2", external_id="MLM48921521"):
    return {"id": pid, "links": {"mercadolibre-mx": "https://meli.la/2XVAr65"},
            "price": {"currency": "MXN", "status": "verified"},
            "stores": ["mercadolibre-mx"],
            "external_ids": {"mercadolibre-mx": external_id}}


def ali_product(pid="ayn-thor-base", external_id="1005010724920508"):
    return {"id": pid, "links": {"aliexpress": "https://s.click.aliexpress.com/e/x"},
            "price": {"currency": "MXN", "status": "verified"},
            "stores": ["aliexpress"],
            "external_ids": {"aliexpress": external_id}}


def get_json_ok(payload):
    def fake(url):
        return payload
    return fake


def get_json_raising(exc):
    def fake(url):
        raise exc
    return fake


def post_form_ok(payload):
    def fake(url, params):
        return payload
    return fake


# --- fetch_ml_price ---


def test_fetch_ml_price_ok():
    assert P.fetch_ml_price("MLM48921521", get_json_ok(ML_OK)) == (10999, "MXN")


def test_fetch_ml_price_pausado_sin_fila():
    payload = dict(ML_OK, status="paused")
    assert P.fetch_ml_price("MLM48921521", get_json_ok(payload)) is None


def test_fetch_ml_price_sin_stock_sin_fila():
    payload = dict(ML_OK, available_quantity=0)
    assert P.fetch_ml_price("MLM48921521", get_json_ok(payload)) is None


def test_fetch_ml_price_invalido_es_error():
    with pytest.raises(P.PollError):
        P.fetch_ml_price("MLM1", get_json_ok(dict(ML_OK, price=0)))
    with pytest.raises(P.PollError):
        P.fetch_ml_price("MLM1", get_json_ok({k: v for k, v in ML_OK.items()
                                              if k != "price"}))
    with pytest.raises(P.PollError):
        P.fetch_ml_price("MLM1", get_json_ok(dict(ML_OK, currency_id="mxn")))


def test_fetch_ml_price_http_403_es_error_sin_fila():
    exc = urllib.error.HTTPError("https://api.mercadolibre.com/items/MLM1",
                                 403, "Forbidden", {}, None)
    with pytest.raises(P.PollError, match="HTTP 403"):
        P.fetch_ml_price("MLM1", get_json_raising(exc))


# --- AliExpress: firma y precio ---


def test_aliexpress_sign_forma_y_determinista():
    params = {"app_key": "k", "method": P.ALIEXPRESS_METHOD, "v": "2.0"}
    sign = P.aliexpress_sign(params, "secreto")
    assert len(sign) == 32 and sign == sign.upper()
    assert sign == P.aliexpress_sign(params, "secreto")
    assert sign != P.aliexpress_sign(params, "otro-secreto")
    assert sign != P.aliexpress_sign(dict(params, v="3.0"), "secreto")


def test_fetch_aliexpress_price_ok():
    assert P.fetch_aliexpress_price("1005010724920508", *CREDS,
                                    post_form_ok(ALI_OK)) == (479.0, "USD")


def test_fetch_aliexpress_respuesta_inesperada_es_error():
    with pytest.raises(P.PollError):
        P.fetch_aliexpress_price("1005", *CREDS, post_form_ok({"nada": True}))


def test_fetch_aliexpress_sin_productos_sin_fila():
    empty = {"aliexpress_affiliate_product_query_response": {
        "resp_result": {"resp_code": 200,
                        "result": {"products": {"product": []}}}}}
    assert P.fetch_aliexpress_price("1005", *CREDS, post_form_ok(empty)) is None


# --- to_product_currency ---


def test_to_product_currency():
    assert P.to_product_currency(100, "MXN", "MXN", RATES) == 100
    assert P.to_product_currency(479.0, "USD", "MXN", RATES) == 9580.0
    assert P.to_product_currency(2000, "MXN", "USD", RATES) == 100.0
    with pytest.raises(P.PollError):
        P.to_product_currency(10, "EUR", "MXN", RATES)
    with pytest.raises(P.PollError):
        P.to_product_currency(10, "USD", "MXN", {"rates": {}})


# --- run_poll ---


def test_run_poll_agrega_una_fila_ml():
    new, report = P.run_poll([ml_product()], [], TODAY, RATES,
                             get_json=get_json_ok(ML_OK))
    assert report["added"] == 1 and report["consulted"] == 1
    assert report["errors"] == []
    assert new == [{"amount": 10999, "currency": "MXN", "date": TODAY,
                    "product_id": "nintendo-switch-2",
                    "source": "polling-ml-api", "store": "mercadolibre-mx"}]


def test_run_poll_no_duplica_fila_de_hoy():
    history = [{"amount": 10999, "currency": "MXN", "date": TODAY,
                "product_id": "nintendo-switch-2", "source": "verificacion-manual",
                "store": "mercadolibre-mx"}]
    calls = []
    new, report = P.run_poll([ml_product()], history, TODAY, RATES,
                             get_json=lambda url: calls.append(url) or ML_OK)
    assert report["added"] == 0 and calls == []
    assert new == history


def test_run_poll_sin_external_ids_se_omite():
    product = ml_product()
    del product["external_ids"]
    new, report = P.run_poll([product], [], TODAY, RATES,
                             get_json=get_json_ok(ML_OK))
    assert report["added"] == 0
    assert any("sin external_ids" in s for s in report["skipped"])


def test_run_poll_sin_link_no_se_sondea():
    product = ml_product()
    product["links"] = {"mercadolibre-mx": None}
    calls = []
    new, report = P.run_poll([product], [], TODAY, RATES,
                             get_json=lambda url: calls.append(url) or ML_OK)
    assert report["added"] == 0 and calls == []


def test_run_poll_producto_no_publicado_no_se_sondea():
    product = ml_product()
    product["links"] = {"mercadolibre-mx": None}
    new, report = P.run_poll([product], [], TODAY, RATES,
                             get_json=get_json_ok(ML_OK))
    assert report["added"] == 0


def test_run_poll_aliexpress_sin_credenciales_se_omite_y_ml_sigue():
    products = [ali_product(), ml_product()]
    new, report = P.run_poll(products, [], TODAY, RATES,
                             get_json=get_json_ok(ML_OK),
                             post_form=post_form_ok(ALI_OK),
                             aliexpress_creds=(None, None))
    assert report["added"] == 1
    assert new[0]["product_id"] == "nintendo-switch-2"
    assert any("sin credenciales" in line for line in report["log"])


def test_run_poll_aliexpress_con_credenciales_convierte_usd_a_mxn():
    new, report = P.run_poll([ali_product()], [], TODAY, RATES,
                             get_json=get_json_ok(ML_OK),
                             post_form=post_form_ok(ALI_OK),
                             aliexpress_creds=CREDS)
    assert report["added"] == 1
    assert new == [{"amount": 9580.0, "currency": "MXN", "date": TODAY,
                    "product_id": "ayn-thor-base",
                    "source": "polling-aliexpress-api", "store": "aliexpress"}]


def test_run_poll_amazon_bloqueado_no_llama_api():
    product = {"id": "msi-claw-8-ai-plus-nueva",
               "links": {"amazon-mx": "https://www.amazon.com.mx/dp/B0XXXX"},
               "price": {"currency": "MXN", "status": "verified"},
               "stores": ["amazon-mx"],
               "external_ids": {"amazon-mx": "B0XXXX"}}
    calls = []
    new, report = P.run_poll([product], [], TODAY, RATES,
                             get_json=lambda url: calls.append(url) or ML_OK,
                             post_form=lambda u, p: calls.append(u) or ALI_OK,
                             aliexpress_creds=CREDS)
    assert report["added"] == 0 and calls == []
    assert any("PA-API bloqueada" in line for line in report["log"])


def test_run_poll_error_ml_no_rompe_el_resto():
    products = [ml_product("producto-roto", "MLM000"),
                ml_product("nintendo-switch-2", "MLM48921521")]

    def flaky(url):
        if "MLM000" in url:
            raise urllib.error.HTTPError(url, 403, "Forbidden", {}, None)
        return ML_OK

    new, report = P.run_poll(products, [], TODAY, RATES, get_json=flaky)
    assert report["added"] == 1 and len(report["errors"]) == 1
    assert "HTTP 403" in report["errors"][0]
    assert new[0]["product_id"] == "nintendo-switch-2"


def test_run_poll_append_only_no_toca_filas_viejas():
    history = [{"amount": 10999, "currency": "MXN", "date": "2026-12-01",
                "product_id": "nintendo-switch-2", "source": "verificacion-manual",
                "store": "mercadolibre-mx"}]
    new, report = P.run_poll([ml_product()], history, TODAY, RATES,
                             get_json=get_json_ok(ML_OK))
    assert new[:1] == history and len(new) == 2
    assert new[1]["date"] == TODAY and new[1]["source"] == "polling-ml-api"


def test_is_publishable():
    assert P.is_publishable({"links": {"mercadolibre-mx": "https://x"}}) is True
    assert P.is_publishable({"links": {"mercadolibre-mx": None}}) is False
    assert P.is_publishable({"links": {}}) is False


def test_today_cst_es_fecha_valida():
    import re
    assert re.match(r"^\d{4}-\d{2}-\d{2}$", P.today_cst())
