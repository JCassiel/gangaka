"""Tests de scripts/build.py: funciones puras, reglas de datos y build completo."""

import json
from pathlib import Path

import pytest

import build as B

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "data"


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


# --- Funciones puras ---


def test_slugify():
    assert B.slugify("MSI Claw 8 AI+") == "msi-claw-8-ai"
    assert B.slugify("Deporte y fitness") == "deporte-y-fitness"
    assert B.slugify("") == "otros"


def test_is_valid_date():
    assert B.is_valid_date("2026-12-01") is True
    assert B.is_valid_date("2026-13-01") is False
    assert B.is_valid_date("01/12/2026") is False
    assert B.is_valid_date(None) is False


def test_format_money():
    assert B.format_money(18904, "MXN") == "$18,904 MXN"
    assert B.format_money(4870.39, "MXN") == "$4,870.39 MXN"
    assert B.format_money(961, "USD") == "$961 USD"


def test_to_usd():
    rates = load("rates.json")
    assert B.to_usd(1966, "MXN", rates) == pytest.approx(100.0, rel=1e-3)
    assert B.to_usd(50, "USD", rates) == 50.0
    assert B.to_usd(10, "XXX", rates) is None


def test_render_template_crudo_y_escape():
    assert B.render_template("Hola {{ name }}", {"name": "<b>Gangaka</b>"}) == (
        "Hola &lt;b&gt;Gangaka&lt;/b&gt;"
    )
    assert B.render_template("Hola {{{ name }}}", {"name": "<b>Gangaka</b>"}) == (
        "Hola <b>Gangaka</b>"
    )


def test_render_template_token_sin_resolver_falla():
    with pytest.raises(ValueError, match="token sin resolver"):
        B.render_template("Hola {{ falta }}", {})


def test_price_history_stats_minimo():
    history = load("price_history.json")
    stats = B.price_history_stats("rog-xbox-ally-x-2025", history, "MXN")
    assert stats["min"] == 14500
    assert stats["count"] == 2
    assert stats["first_date"] == "2026-11-30"
    stats = B.price_history_stats("nintendo-switch-2", history, "MXN")
    assert stats["min"] == 10999
    assert stats["count"] == 1


def test_sparkline_sin_observaciones_vacio():
    assert B.sparkline_svg([], 220, 48, "card") == ""


def test_sparkline_una_observacion_solo_punto():
    obs = [{"date": "2026-12-01", "amount": 100}]
    svg = B.sparkline_svg(obs, 220, 48, "card")
    assert "sparkline sparkline--card" in svg
    assert "<path" not in svg
    assert "sparkline-min" in svg
    assert "sparkline-last--min" in svg


def test_sparkline_dos_observaciones_linea_y_minimo():
    obs = [
        {"date": "2026-11-30", "amount": 200},
        {"date": "2026-12-01", "amount": 150},
    ]
    svg = B.sparkline_svg(obs, 220, 48, "card")
    assert '<path class="sparkline-line" pathLength="100"' in svg
    assert svg.count("<circle") == 2


def test_price_badge_minimo_y_buen_precio():
    history = load("price_history.json")
    by_id = {p["id"]: p for p in load("products.json")}
    assert "Mínimo histórico" in B.price_badge(by_id["msi-claw-8-ai-plus-nueva"], history)
    prod = {"id": "x", "price": {"status": "verified", "currency": "MXN", "amount": 1030}}
    hist = [{"product_id": "x", "date": "2026-12-01", "amount": 1000, "currency": "MXN"}]
    assert "Buen precio" in B.price_badge(prod, hist)
    prod["price"]["amount"] = 1100
    assert B.price_badge(prod, hist) == ""
    pending = {"id": "x", "price": {"status": "pending", "currency": "MXN"}}
    assert B.price_badge(pending, hist) == ""


def test_featured_order_y_veredicto():
    history = load("price_history.json")
    products = load("products.json")
    verified = [p for p in products if p["price"]["status"] == "verified"]
    ordered = B.featured_order(verified, history)
    # Todos en ratio 1.0 con la misma fecha de verificación: desempata el nombre.
    assert ordered[0]["id"] == "ayn-thor-base"
    verdict, tone = B.featured_verdict(ordered[0], history)
    assert verdict == "Está en su mínimo histórico"
    assert tone == "min"
    prod = {"id": "x", "price": {"status": "verified", "currency": "MXN",
                                 "amount": 1100, "source_date": "2026-12-01"}}
    hist = [{"product_id": "x", "date": "2026-12-01", "amount": 1000, "currency": "MXN"}]
    verdict, tone = B.featured_verdict(prod, hist)
    assert tone == "wait"
    assert "$100 MXN" in verdict


# --- Reglas de datos (nunca inventar precios, links ni comisiones) ---


def test_products_validan_esquema():
    import jsonschema

    schema = load("schemas/products.schema.json")
    validator = jsonschema.Draft202012Validator(schema)
    assert list(validator.iter_errors(load("products.json"))) == []


def test_stores_validan_esquema():
    import jsonschema

    schema = load("schemas/stores.schema.json")
    validator = jsonschema.Draft202012Validator(schema)
    assert list(validator.iter_errors(load("stores.json"))) == []


def test_seed_solo_precios_verificados():
    products = load("products.json")
    verified = [p for p in products if p["price"]["status"] == "verified"]
    pending = [p for p in products if p["price"]["status"] == "pending"]
    assert len(products) == 19
    assert len(verified) == 18
    assert len(pending) == 1
    for p in pending:
        assert p["price"]["amount"] is None
        assert p["price"]["min"] is None
        assert p["price"]["max"] is None
    for p in verified:
        assert p["price"]["amount"] is not None or p["price"]["min"] is not None


def test_precios_verificados_coinciden_con_la_semilla():
    by_id = {p["id"]: p for p in load("products.json")}
    assert by_id["msi-claw-8-ai-plus-nueva"]["price"]["amount"] == 18904
    assert by_id["rog-xbox-ally-x20-2026"]["price"]["amount"] == 26999
    assert by_id["steam-deck-oled-1tb"]["price"]["amount"] == 13500
    assert by_id["xreal-gafas-ar"]["price"]["amount"] == 4870.39
    assert by_id["zelda-ocarina-of-time-switch-2"]["price"]["amount"] == 1299
    assert by_id["rog-xbox-ally-x-2025"]["price"]["min"] == 14500
    assert by_id["rog-xbox-ally-x-2025"]["price"]["max"] == 16000


def test_links_de_referido_verificados():
    stores = {s["id"]: s for s in load("stores.json")}
    assert len(stores) == 4
    # Links copiados del navegador de Cassiel el 1 dic 2026 y verificados en vivo.
    assert stores["amazon-mx"]["referral_url"] == "https://www.amazon.com.mx/?tag=gangaka-20"
    assert stores["amazon-mx"]["status"] == "active"
    assert stores["aliexpress"]["referral_url"] == "https://s.click.aliexpress.com/e/_c3Z6j9mH"
    assert stores["aliexpress"]["status"] == "active"
    assert stores["mercadolibre-mx"]["referral_url"] == "https://www.mercadolibre.com.mx/social/cassiel?matt_word=cassielrom&matt_tool=20380413&forceInApp=tr"
    assert stores["mercadolibre-mx"]["status"] == "active"
    # Amazon US sigue sin verificar: sin link y sin inventar.
    assert stores["amazon-us"]["referral_url"] is None
    assert stores["amazon-us"]["status"] == "pending-link"
    for p in load("products.json"):
        assert all(url is None for url in p["links"].values())


def test_slugs_unicos_y_nichos_validos():
    products = load("products.json")
    ids = [p["id"] for p in products]
    assert len(ids) == len(set(ids))
    assert {p["niche"] for p in products} == {"tech"}
    assert all(p["category"] in B.VALID_CATEGORIES for p in products)


def test_historial_referencia_productos_existentes():
    ids = {p["id"] for p in load("products.json")}
    history = load("price_history.json")
    assert all(o["product_id"] in ids for o in history)
    assert len(history) == 19


# --- Build completo ---


def test_check_no_escribe_y_pasa():
    assert B.main(["--check"]) == 0


def test_build_genera_22_paginas_y_sitemap(tmp_path):
    out = tmp_path / "site"
    summary = B.build_site(out)
    assert summary["pages"] == 22
    assert summary["products"] == 19
    assert summary["verified"] == 18
    assert summary["pending"] == 1

    for rel in ("index.html", "tech/index.html", "fitness/index.html",
                "sitemap.xml", "robots.txt", "main.css", "main.js", "favicon.svg"):
        assert (out / rel).is_file(), f"falta {rel}"
    product_pages = list((out / "producto").glob("*/index.html"))
    assert len(product_pages) == 19

    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    assert sitemap.count("<url>") == 22
    assert "https://gangaka.com/" in sitemap
    assert "https://gangaka.com/fitness/" in sitemap

    home = (out / "index.html").read_text(encoding="utf-8")
    assert "MSI Claw 8 AI+" in home
    assert "18 con precio verificado" in home
    assert "TBD" not in home

    fitness = (out / "fitness/index.html").read_text(encoding="utf-8")
    assert "Próximamente" in fitness

    product = (out / "producto" / "xreal-gafas-ar" / "index.html").read_text(encoding="utf-8")
    assert "$4,870.39 MXN" in product
    assert "Mínimo histórico" in product
    assert "Enlaces de compra próximamente" in product
    assert "application/ld+json" in product
    assert "TBD" not in product


def test_build_home_radar_del_dia(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    home = (out / "index.html").read_text(encoding="utf-8")
    assert "RADAR DEL DÍA" in home
    assert "TECH · HANDHELDS" in home
    assert "Está en su mínimo histórico" in home
    assert "/producto/msi-claw-8-ai-plus-nueva/" in home
    assert home.count("sparkline sparkline--card") == 18
    assert "radar-badge--min" in home
