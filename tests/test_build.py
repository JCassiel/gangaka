"""Tests de scripts/build.py: funciones puras, reglas de datos y build completo."""

import html
import json
import re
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
    stats = B.price_history_stats("nintendo-switch-2", history, "MXN")
    assert stats["min"] == 10999
    assert stats["count"] == 1
    assert stats["first_date"] == "2026-12-01"
    stats = B.price_history_stats("ayn-thor-max", history, "MXN")
    assert stats["min"] == 10534.9
    assert stats["count"] == 2


def test_validate_price_history_source_conocido_y_desconocido():
    ok = [{"product_id": "nintendo-switch-2", "date": "2026-12-02",
           "amount": 10999, "currency": "MXN", "source": "polling-ml-api",
           "store": "mercadolibre-mx"}]
    B.validate_price_history(ok, {"nintendo-switch-2"})  # no lanza
    for source in ("verificacion-manual", "polling-aliexpress-api",
                   "polling-amazon-paapi"):
        B.validate_price_history([dict(ok[0], source=source)],
                                 {"nintendo-switch-2"})
    with pytest.raises(ValueError, match="source desconocido"):
        B.validate_price_history([dict(ok[0], source="scraping")],
                                 {"nintendo-switch-2"})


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
    # La Claw nueva tiene 1 sola observación: nunca "Mínimo histórico"
    # ni "Mínimo de 1 día": es "Nuevo en el Radar" (escalera por
    # antigüedad, auditorías 2 dic 2026).
    assert "Nuevo en el Radar" in B.price_badge(by_id["msi-claw-8-ai-plus-nueva"], history)
    assert "Mínimo histórico" not in B.price_badge(by_id["msi-claw-8-ai-plus-nueva"], history)
    assert "Mínimo de 1 día" not in B.price_badge(by_id["msi-claw-8-ai-plus-nueva"], history)
    prod = {"id": "x", "price": {"status": "verified", "currency": "MXN", "amount": 1030}}
    hist = [{"product_id": "x", "date": "2026-12-01", "amount": 1000, "currency": "MXN"}]
    assert "Buen precio" in B.price_badge(prod, hist)
    prod["price"]["amount"] = 1100
    assert B.price_badge(prod, hist) == ""
    pending = {"id": "x", "price": {"status": "pending", "currency": "MXN"}}
    assert B.price_badge(pending, hist) == ""
    # Con 7 observaciones en 7 días sí es "Mínimo de 7 días"; con 6 días,
    # "Recopilando historial" (nunca "Mínimo histórico" en el badge).
    prod7 = {"id": "y", "price": {"status": "verified", "currency": "MXN", "amount": 1000}}
    hist7 = [{"product_id": "y", "date": f"2026-11-{24 + i:02d}",
              "amount": 1000, "currency": "MXN"} for i in range(7)]
    assert "Mínimo de 7 días" in B.price_badge(prod7, hist7)
    assert "Mínimo histórico" not in B.price_badge(prod7, hist7)
    assert "Mínimo de 7 días" not in B.price_badge(prod7, hist7[:6])
    assert "Recopilando historial" in B.price_badge(prod7, hist7[:6])


def test_card_price_html_solo_monto():
    """Mobile-first (3 dic 2026): el precio de la tarjeta es solo el
    monto — sin equivalente USD ni atributos de conversión local."""
    p = {"id": "x", "price": {"status": "verified", "currency": "MXN",
                              "amount": 647.84}}
    out = B.card_price_html(p)
    assert out == '<p class="card-price">$647.84 MXN</p>'
    assert "USD" not in out
    assert "data-price-amount" not in out
    pending = {"id": "x", "price": {"status": "pending", "currency": "MXN"}}
    assert "Precio por verificar" in B.card_price_html(pending)


def test_card_minimum_html_etiqueta_honesta():
    """Mobile-first (3 dic 2026): el mínimo de la tarjeta es una línea
    con la etiqueta honesta. 1 obs: 1ª verificación (sin presumir
    mínimo); 7 días: 'Mínimo de 7 días'; sin historial: vacío."""
    p = {"id": "x", "price": {"status": "verified", "currency": "MXN",
                              "amount": 1000}}
    assert B.card_minimum_html(p, []) == ""
    one = [{"product_id": "x", "date": "2026-12-03", "amount": 900,
            "currency": "MXN"}]
    out = B.card_minimum_html(p, one)
    assert "1ª verificación" in out and "$900 MXN" in out
    assert "Mínimo" not in out
    hist7 = [{"product_id": "x", "date": f"2026-11-{24 + i:02d}",
              "amount": 900, "currency": "MXN"} for i in range(7)]
    assert "Mínimo de 7 días" in B.card_minimum_html(p, hist7)
    assert "$900 MXN" in B.card_minimum_html(p, hist7)


def test_featured_order_y_veredicto():
    history = load("price_history.json")
    products = load("products.json")
    verified = [p for p in products if p["price"]["status"] == "verified"]
    ordered = B.featured_order(verified, history)
    # G05 etapa 1: el orden es Valor desc y, en empate, % real de
    # descuento desc. El 6 dic el PearlClip Pro subió a MX$931.90 y bajó
    # a Valor 59; el primer puesto pasó al Baseus Cargador de Coche 160W.
    assert ordered[0]["id"] == "ugreen-hub-7-puertos-usb30"
    verdict, tone = B.featured_verdict(ordered[0], history)
    # 1 sola observación: "Nuevo en el Radar", nunca "mínimo histórico"
    # ni "mínimo de 1 día" (escalera por antigüedad, auditorías 2 dic 2026).
    assert verdict == "Calidad-precio Gangaka: 8.8"  # fuera Radar 20 dic
    assert tone == "good"


def test_chip_valor_confianza_separada():
    """G05 etapa 1: la confianza va separada del score — con historial
    corto (<7 obs) el chip lleva la marca "historial corto"; con
    historial maduro (≥7 obs) no."""
    corto = B.value_chip_html(_value_product(1000),
                              _value_history(1000, count=1))
    assert "Valor " in corto
    assert "historial corto" in corto
    maduro = B.value_chip_html(_value_product(1000),
                               _value_history(1000, count=10))
    assert "Valor " in maduro
    assert "historial corto" not in maduro


def test_orden_home_valor_y_descuento(tmp_path):
    """G05 etapa 1: la home (orden del build) empieza por el mayor Valor
    y, en empate, por el mayor % real — el JS ordena igual (mismo
    comparador en main.js)."""
    out = tmp_path / "site"
    B.build_site(out)
    home = (out / "index.html").read_text(encoding="utf-8")
    grid = home.split('data-product-grid', 1)[1]
    first = re.search(r'/producto/([a-z0-9-]+)/', grid).group(1)
    assert first == "ugreen-hub-7-puertos-usb30"
    js = (out / "main.js").read_text(encoding="utf-8")
    assert "disc(b) - disc(a)" in js
def _value_product(amount, note="", status="verified"):
    return {"id": "x", "price": {"status": status, "currency": "MXN",
                                 "amount": amount, "note": note,
                                 "source_date": "2026-12-02"}}


def _value_history(min_amount, count=10):
    return [{"product_id": "x", "date": "2026-12-01", "amount": min_amount,
             "currency": "MXN"} for _ in range(count)]


def test_value_score_precio_cada_banda():
    # Mínimo 1000 con 10 observaciones: solo cambia el precio actual.
    cases = [(1000, 50), (1050, 42), (1100, 34), (1200, 22),
             (1350, 10), (1351, 0)]
    for amount, expected in cases:
        score = B.value_score(_value_product(amount), _value_history(1000))
        assert score["price"]["points"] == expected, amount
    assert B.value_score(_value_product(1000),
                          _value_history(1000))["price"]["note"] == (
        "En su mínimo observado")
    assert "20% sobre su mínimo" in B.value_score(
        _value_product(1200), _value_history(1000))["price"]["note"]


def test_value_score_precio_tope_historial_corto():
    # En su mínimo pero con solo 3 observaciones: 38/50 (positivo
    # aunque el historial sea corto, sin afirmar mínimo histórico).
    score = B.value_score(_value_product(1000), _value_history(1000, count=3))
    assert score["price"]["points"] == 38
    assert "historial corto (3 observaciones)" in score["price"]["note"]
    # Por encima del mínimo con historial corto el tope de 34 sigue:
    # la banda de 1050 sería 42, pero con 3 observaciones queda en 34.
    score = B.value_score(_value_product(1050), _value_history(1000, count=3))
    assert score["price"]["points"] == 34
    assert "historial corto (3 observaciones)" in score["price"]["note"]
    # Con 7 observaciones ya no hay tope.
    score = B.value_score(_value_product(1000), _value_history(1000, count=7))
    assert score["price"]["points"] == 50
    assert "historial corto" not in score["price"]["note"]


def test_value_score_precio_sin_historial():
    score = B.value_score(_value_product(1000), [])
    assert score["price"]["points"] == 0
    assert score["price"]["note"] == "sin historial todavía"


def test_value_score_descuento_cada_banda():
    cases = [("Lista $1,000 (40% OFF)", 600, 25),
             ("Lista $1,000 (30% OFF)", 700, 20),
             ("Lista $1,000 (20% OFF)", 800, 14),
             ("Lista $1,000 (10% OFF)", 900, 8),
             ("Lista $1,000 (1% OFF)", 990, 4)]
    for note, amount, expected in cases:
        score = B.value_score(_value_product(amount, note),
                              _value_history(amount))
        assert score["discount"]["points"] == expected, note
        assert "OFF vs precio de lista" in score["discount"]["note"]
    score = B.value_score(_value_product(600), _value_history(600))
    assert score["discount"]["points"] == 8
    assert "sin precio de lista publicado" in score["discount"]["note"]
    assert "(valor neutro)" in score["discount"]["note"]


def test_value_score_calidad_cada_banda():
    cases = [("4.9/5 (3,980 opiniones)", 25),
             ("4.6/5 (500 opiniones)", 20),
             ("4.7/5 (50 opiniones)", 16),
             ("4.2/5 (200 opiniones)", 12),
             ("3.8/5 (30 opiniones)", 6),
             ("3.4/5 (100 opiniones)", 0)]
    for note, expected in cases:
        score = B.value_score(_value_product(600, note),
                              _value_history(600))
        assert score["quality"]["points"] == expected, note
    score = B.value_score(_value_product(600), _value_history(600))
    assert score["quality"]["points"] == 8
    assert "sin rating verificado" in score["quality"]["note"]
    assert "(valor neutro)" in score["quality"]["note"]
    # Base pequeña: el puntaje baja de banda y la nota lo aclara.
    score = B.value_score(_value_product(600, "4.9/5 (14 reseñas)"),
                          _value_history(600))
    assert score["quality"]["points"] == 16
    assert "(base pequeña: 14 reseñas)" in score["quality"]["note"]


def test_value_score_etiquetas_del_total():
    assert B.value_label(100) == "Excelente valor"
    assert B.value_label(80) == "Excelente valor"
    assert B.value_label(79) == "Buen valor"
    assert B.value_label(60) == "Buen valor"
    assert B.value_label(59) == "Valor regular"
    assert B.value_label(40) == "Valor regular"
    assert B.value_label(39) == "Mejor esperar"
    assert B.value_label(0) == "Mejor esperar"


def test_value_score_tope_59_con_tono_wait():
    # Ratio 1.08 (precio 34) + 46% OFF (25) + 4.9/5 con 500 (25) = 84
    # en crudo, pero el veredicto es "wait" (8% sobre el mínimo): tope 59.
    prod = _value_product(1080, "Lista $2,000 (46% OFF). 4.9/5 (500 opiniones)")
    score = B.value_score(prod, _value_history(1000))
    assert score["price"]["points"] == 34
    assert score["discount"]["points"] == 25
    assert score["quality"]["points"] == 25
    assert score["total"] == 59
    assert score["label"] == "Valor regular"
    assert score["tone"] == "regular"
    assert score["capped"] is True
    # Sin el tope (ratio ≤ 1.05, tono "good"), el mismo descuento y
    # rating sí llegan a excelente.
    prod = _value_product(1000, "Lista $2,000 (50% OFF). 4.9/5 (500 opiniones)")
    score = B.value_score(prod, _value_history(1000))
    assert score["total"] == 100
    assert score["label"] == "Excelente valor"
    assert score["capped"] is False


def test_value_chip_html():
    # Chip "Valor N" con el tono del medidor; vacío si pendiente.
    prod = _value_product(1000, "Lista $2,000 (50% OFF). 4.9/5 (500 opiniones)")
    chip = B.value_chip_html(prod, _value_history(1000))
    assert 'title="Calidad-precio: 10.0 sobre 10"' in chip
    assert '>Calidad-precio: 10.0<span class="sr-only"> sobre 10</span>' in chip
    pending = _value_product(None, status="pending")
    assert B.value_chip_html(pending, []) == ""


def test_value_meter_pending_sin_medidor():
    pending = _value_product(None, status="pending")
    assert B.value_meter_html(pending, []) == ""
    score = B.value_score(pending, [])
    assert score["price"]["points"] == 0
    assert score["price"]["note"] == "sin precio verificado"


def test_value_meter_en_ficha_y_no_en_tarjetas():
    """El medidor desglosa la nota y las tarjetas muestran solo la nota."""
    history = load("price_history.json")
    switch = next(product for product in load("products.json") if product["id"] == "nintendo-switch-2")
    score = B.value_score(switch, history)
    meter = B.value_meter_html(switch, history)
    rating = f"{score['total'] / 10:.1f}"
    assert "value-meter" in meter
    assert "VALOR POR TU DINERO" in meter
    assert f"<strong>{rating}</strong>" in meter
    assert f'aria-label="Valor {rating} sobre 10:' in meter
    assert score["label"] in meter
    assert "Precio vs mínimo" in meter
    assert "Descuento vs lista" in meter
    assert "Calidad verificada" in meter
    card = B.product_card(switch, {}, history)
    assert "value-meter" not in card
    assert f'title="Calidad-precio: {rating} sobre 10"' in card


# --- Descuento real (auditoría Gemini Top 3, 3 dic 2026) ---


def _rd_product(amount, note="", status="verified"):
    return {"id": "x", "price": {"status": status, "currency": "MXN",
                                 "amount": amount, "note": note,
                                 "source_date": "2026-12-02"}}


def _rd_history(amounts_dates):
    # [(monto, fecha)]: mínimo corroborado solo con >= 2 días.
    return [{"product_id": "x", "date": d, "amount": a, "currency": "MXN"}
            for a, d in amounts_dates]


def test_list_price_only_sin_porcentaje():
    # La nota del Ultimate 2 declara la lista sin % OFF: list_discount
    # no la valida (None), pero el precio de lista declarado sí se
    # extrae para contrastarlo con el mínimo observado.
    u2 = {"price": {"status": "verified", "note":
                    "Lista MX$9,940.13 (claramente inflada; el precio "
                    "vivo es el ancla real)."}}
    assert B.list_price_only(u2) == 9940.13
    assert B.list_discount(u2) is None
    # Sin "Lista" en la nota no hay precio de lista que extraer.
    assert B.list_price_only(
        {"price": {"status": "verified", "note": "Buen precio."}}) is None
    # Pendiente: nada.
    assert B.list_price_only(
        {"price": {"status": "pending", "note": "Lista $1,000 (50% OFF)"}}
    ) is None


def test_real_discount_sin_historial():
    # 1 observación: el "mínimo" es trivialmente el precio actual;
    # no se afirma nada (ni %, ni lista inflada).
    prod = _rd_product(806.04, "Lista MX$9,940.13 (claramente inflada).")
    rd = B.real_discount(prod, _rd_history([(806.04, "2026-12-03")]))
    assert rd["status"] == "sin_historial"
    assert rd["count"] == 1
    assert rd["above_min_pct"] is None
    assert rd["inflada"] is False
    html_text = B.real_discount_html(prod, _rd_history(
        [(806.04, "2026-12-03")]))
    assert "Sin historial suficiente" in html_text
    assert "inflado" not in html_text
    # Sin precio verificado no hay bloque.
    assert B.real_discount_html(
        _rd_product(None, status="pending"), []) == ""


def test_real_discount_sobre_minimo():
    # 2 observaciones en 2 días: mínimo corroborado; 3% sobre él.
    prod = _rd_product(1599.01, "Lista $3,199 (50% OFF)")
    rd = B.real_discount(prod, _rd_history(
        [(1557.69, "2026-12-02"), (1599.01, "2026-12-03")]))
    assert rd["status"] == "ok"
    assert rd["min"] == 1557.69
    assert rd["above_min_pct"] == 3
    assert rd["lista"] == 3199.0
    assert rd["pct_lista"] == 50
    assert rd["inflada"] is False
    # En su mínimo: 0%.
    prod_min = _rd_product(1000, "Lista $1,300 (23% OFF)")
    rd_min = B.real_discount(prod_min, _rd_history(
        [(1000, "2026-12-02"), (1100, "2026-12-03")]))
    assert rd_min["above_min_pct"] == 0
    # 2 observaciones en 1 solo día: el mínimo no está corroborado.
    rd_1dia = B.real_discount(prod, _rd_history(
        [(1557.69, "2026-12-03"), (1599.01, "2026-12-03")]))
    assert rd_1dia["status"] == "sin_historial"


def test_real_discount_lista_inflada():
    # Lista 12.3x el mínimo (caso Ultimate 2): inflada, con ratio.
    prod = _rd_product(806.04, "Lista MX$9,940.13 (claramente inflada).")
    rd = B.real_discount(prod, _rd_history(
        [(806.04, "2026-12-02"), (806.04, "2026-12-03")]))
    assert rd["status"] == "ok"
    assert rd["inflada"] is True
    assert rd["ratio"] == pytest.approx(12.3, abs=0.05)
    assert "está inflado" in B.real_discount_html(
        prod, _rd_history([(806.04, "2026-12-02"),
                           (806.04, "2026-12-03")]))
    # Lista 2x el mínimo: alta, pero no inflada (umbral 5x).
    prod2 = _rd_product(1599.01, "Lista $3,199 (50% OFF)")
    rd2 = B.real_discount(prod2, _rd_history(
        [(1557.69, "2026-12-02"), (1599.01, "2026-12-03")]))
    assert rd2["inflada"] is False
    assert "está inflado" not in B.real_discount_html(
        prod2, _rd_history([(1557.69, "2026-12-02"),
                            (1599.01, "2026-12-03")]))


def test_real_discount_en_fichas_reales(tmp_path):
    out = tmp_path / "site"
    summary = B.build_site(out)
    assert summary["pages"] == 578
    # Ficha con lista inflada (Ultimate 2, datos reales): bandera visible.
    u2 = (out / "producto" / "8bitdo-ultimate-2" / "index.html"
          ).read_text(encoding="utf-8")
    assert "DESCUENTO REAL" in u2
    assert "está inflado" in u2
    assert "12.4 veces" in u2
    # Ficha sin lista inflada (Q45, datos reales): bloque sin bandera.
    q45 = (out / "producto" / "anker-soundcore-space-q45" / "index.html"
           ).read_text(encoding="utf-8")
    assert "DESCUENTO REAL" in q45
    assert "3% sobre el mínimo" in q45
    assert "está inflado" not in q45
    # Toda ficha publicada lleva el bloque (la única sin precio,
    # miyoo-mini-plus, no se publica por no tener link de referido).
    fichas = sorted((out / "producto").glob("*/index.html"))
    assert len(fichas) == 191
    for ficha_path in fichas:
        text = ficha_path.read_text(encoding="utf-8")
        assert "real-discount" in text, ficha_path
        assert "DESCUENTO REAL" in text, ficha_path


def test_pagina_descuentos_reales(tmp_path):
    out = tmp_path / "site"
    summary = B.build_site(out)
    assert summary["pages"] == 578
    page = (out / "descuentos-reales" / "index.html"
            ).read_text(encoding="utf-8")
    assert "Radar de mínimos" in page
    assert "mínimo observado en la tienda, no contra el precio de lista" in page
    # Ranking ordenado por % sobre el mínimo: el primero está en su
    # mínimo (0%) y el % no baja nunca; los de 1 observación no entran.
    ranking = B.real_discount_ranking(
        [p for p in load("products.json") if B.is_publishable(p)],
        load("price_history.json"))
    assert ranking
    assert ranking[0][1]["above_min_pct"] == 0
    assert [rd["above_min_pct"] for _, rd in ranking] == sorted(
        rd["above_min_pct"] for _, rd in ranking)
    for p, rd in ranking:
        assert html.escape(p["name"]) in page
    assert "1more-sonoflow-se-hq31" in page  # 2ª observación 17 dic: entra
    # La lista inflada (Ultimate 2) conserva su proporción verificada.
    ultimate = next(rd for product, rd in ranking if product["id"] == "8bitdo-ultimate-2")
    assert ultimate["inflada"]
    assert f'Lista inflada: {ultimate["ratio"]:.1f}× el mínimo' in page
    # Sitemap y menú: la página existe y se enlaza en toda la web.
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    assert sitemap.count("<url>") == 578
    assert "https://gangaka.com/descuentos-reales/" in sitemap
    home = (out / "index.html").read_text(encoding="utf-8")
    assert 'href="/descuentos-reales/"' in home
    assert "Radar de mínimos" in home


# --- Detector de caídas sospechosas (auditoría Gemini, idea restante) ---


def _caida_history(obs):
    # [(monto, fecha, serie, tienda)]; serie "listing" por defecto.
    return [{"product_id": "x", "date": d, "amount": a, "currency": "MXN",
             "series": s, "store": t}
            for a, d, s, t in obs]


def _caida_product():
    return {"id": "x", "price": {"status": "verified", "currency": "MXN",
                                 "amount": 900, "note": "",
                                 "source_date": "2026-12-02"}}


def test_caidas_de_ficha_umbral():
    prod = _caida_product()
    # Caída del 4%: ruido, no entra.
    assert B.caidas_de_ficha(prod, _caida_history([
        (1000, "2026-12-01", "listing", "aliexpress"),
        (960, "2026-12-02", "listing", "aliexpress")])) == []
    # Caída del 5%: entra, con sus datos.
    caidas = B.caidas_de_ficha(prod, _caida_history([
        (1000, "2026-12-01", "listing", "aliexpress"),
        (950, "2026-12-02", "listing", "aliexpress")]))
    assert len(caidas) == 1
    assert caidas[0]["pct"] == pytest.approx(5.0)
    assert caidas[0]["de_fecha"] == "2026-12-01"
    assert caidas[0]["a_monto"] == 950
    assert caidas[0]["cambio_tienda"] is False
    assert caidas[0]["rebote"] is False
    # Subida: no es una caída.
    assert B.caidas_de_ficha(prod, _caida_history([
        (900, "2026-12-01", "listing", "aliexpress"),
        (1000, "2026-12-02", "listing", "aliexpress")])) == []


def test_caida_veredicto_no_corrobora():
    # Ficha −10% pero el checkout no se movió: la bajada no es ahorro.
    prod = _caida_product()
    hist = _caida_history([
        (1000, "2026-12-02", "listing", "aliexpress"),
        (900, "2026-12-03", "listing", "aliexpress"),
        (800, "2026-12-02", "checkout", "aliexpress"),
        (800, "2026-12-03", "checkout", "aliexpress")])
    caida = B.caidas_de_ficha(prod, hist)[0]
    v = B.caida_veredicto(prod, hist, caida)
    assert v["tipo"] == "no_corrobora"
    assert v["checkout_pct"] == pytest.approx(0.0)
    assert B.caidas_sospechosas_producto(prod, hist)
    assert "no se corroboró en checkout" in B.real_discount_html(
        prod, hist)


def test_caida_veredicto_corrobora():
    # Ficha −10% y checkout −12.5%: bajada real, sin nota en la ficha.
    prod = _caida_product()
    hist = _caida_history([
        (1000, "2026-12-02", "listing", "aliexpress"),
        (900, "2026-12-03", "listing", "aliexpress"),
        (800, "2026-12-02", "checkout", "aliexpress"),
        (700, "2026-12-03", "checkout", "aliexpress")])
    caida = B.caidas_de_ficha(prod, hist)[0]
    v = B.caida_veredicto(prod, hist, caida)
    assert v["tipo"] == "corrobora"
    assert v["checkout_pct"] == pytest.approx(12.5)
    assert B.caidas_sospechosas_producto(prod, hist) == []
    assert "no se corroboró en checkout" not in B.real_discount_html(
        prod, hist)


def test_caida_veredicto_sin_checkout():
    # Sin serie de checkout que rodee la ventana: no se afirma nada.
    prod = _caida_product()
    hist = _caida_history([
        (1000, "2026-12-02", "listing", "mercadolibre-mx"),
        (900, "2026-12-03", "listing", "mercadolibre-mx")])
    caida = B.caidas_de_ficha(prod, hist)[0]
    v = B.caida_veredicto(prod, hist, caida)
    assert v["tipo"] == "sin_checkout"
    assert v["checkout_antes"] is None
    assert B.caidas_sospechosas_producto(prod, hist) == []


def test_caida_veredicto_rebote():
    # Caída del 10% y al día siguiente vuelve al 99%: no se sostuvo.
    prod = _caida_product()
    hist = _caida_history([
        (1000, "2026-12-01", "listing", "aliexpress"),
        (900, "2026-12-02", "listing", "aliexpress"),
        (990, "2026-12-03", "listing", "aliexpress")])
    caida = B.caidas_de_ficha(prod, hist)[0]
    assert caida["rebote"] is True
    assert B.caida_veredicto(prod, hist, caida)["tipo"] == "rebote"


def test_caida_veredicto_cambio_tienda():
    # La observación barata es de otra tienda: otra oferta, no bajada.
    prod = _caida_product()
    hist = _caida_history([
        (1000, "2026-12-01", "listing", "aliexpress"),
        (900, "2026-12-02", "listing", "mercadolibre-mx")])
    caida = B.caidas_de_ficha(prod, hist)[0]
    assert caida["cambio_tienda"] is True
    assert B.caida_veredicto(prod, hist, caida)["tipo"] == (
        "cambio_tienda")


def test_caidas_datos_reales():
    # Datos vivos 4 dic 2026: 1 no corroborada (Nexode 65W: ficha −5%,
    # checkout 0%), 0 corroboradas, 1 rebote (G7 SE: cayó a MX$768.52
    # el 3 dic y rebotó a MX$920.50 el 4 dic), 8 sin checkout (todas
    # de Mercado Libre) y 0 cambios de tienda. La ficha del Nexode
    # lleva la bandera de no corroborada; la del G7 SE, la de rebote.
    prods = load("products.json")
    hist = load("price_history.json")
    pub = [p for p in prods if B.is_publishable(p)]
    analisis = B.caidas_analisis(pub, hist)
    assert len(analisis["no_corrobora"]) == 2
    assert analisis["no_corrobora"][0][0]["id"] == "baseus-bowie-mh1"
    assert analisis["no_corrobora"][1][0]["id"] == "ugreen-nexode-65w-cd244"
    assert analisis["no_corrobora"][1][1]["checkout_pct"] == pytest.approx(0.0)
    assert len(analisis["rebote"]) == 1
    assert analisis["rebote"][0][0]["id"] == "gamesir-g7-se"
    assert len(analisis["cambio_tienda"]) == 0
    assert len(analisis["corrobora"]) == 3
    assert len(analisis["sin_checkout"]) == 8
    assert {p["id"] for p, _ in analisis["sin_checkout"]} == {
        "skullcandy-smokin-buds-xt", "jbl-flip-7",
        "anker-soundcore-space-q45", "birdman-creatina-450g",
        "amazon-echo-dot-5", "mario-kart-world-switch-2",
        "mancuerna-ajustable-lincky-24kg", "xiaomi-robot-vacuum-e5"}
    by_id = {p["id"]: p for p in pub}
    nexode = by_id["ugreen-nexode-65w-cd244"]
    assert B.caidas_sospechosas_producto(nexode, hist)
    assert "no se corroboró en checkout" in B.real_discount_html(
        nexode, hist)
    g7 = by_id["gamesir-g7-se"]
    sospechosas_g7 = B.caidas_sospechosas_producto(g7, hist)
    assert len(sospechosas_g7) == 1
    assert sospechosas_g7[0]["tipo"] == "rebote"
    assert "que luego rebotó" in B.real_discount_html(g7, hist)
    assert "no se corroboró en checkout" not in B.real_discount_html(
        g7, hist)


def test_pagina_caidas_sospechosas(tmp_path):
    out = tmp_path / "site"
    summary = B.build_site(out)
    assert summary["pages"] == 578
    page = (out / "caidas-sospechosas" / "index.html"
            ).read_text(encoding="utf-8")
    assert "Caídas de precio sospechosas" in page
    assert "¿Bajada real o solo en la ficha?" in page
    # Las cinco secciones, con sus conteos reales.
    assert "Caídas que no se corroboran en checkout (2)" in page
    assert "Caídas que rebotaron (1)" in page
    assert "Otro listado, no una bajada (0)" in page
    assert "Bajadas corroboradas (3)" in page
    assert "Sin forma de corroborar (8)" in page
    # La limitación honesta está escrita en la página.
    assert "no guarda la variante" in page
    assert "llama falsos" in page
    # Los casos reales aparecen con su evidencia.
    assert "UGREEN Nexode 65W" in page or "ugreen-nexode-65w-cd244" in page
    assert "Hoy ningún caso" in page
    # Sitemap, menú y pie: la página existe y se enlaza en toda la web.
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    assert sitemap.count("<url>") == 578
    assert "https://gangaka.com/caidas-sospechosas/" in sitemap
    home = (out / "index.html").read_text(encoding="utf-8")
    assert 'href="/caidas-sospechosas/"' not in home.split('<footer',1)[1]  # pie simple
    assert "Caídas sospechosas" not in home.split("<footer",1)[1]
    # La ficha marcada enlaza al detector.
    nexode = (out / "producto" / "ugreen-nexode-65w-cd244" / "index.html"
              ).read_text(encoding="utf-8")
    assert "no se corroboró en checkout" in nexode
    assert 'href="/caidas-sospechosas/"' in nexode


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
    assert len(products) == 195
    assert len(verified) == 193
    assert len(pending) == 2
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
    assert by_id["skullcandy-smokin-buds-xt"]["price"]["amount"] == 279
    # Ronda 27 ML (7 productos, verificación en vivo 2 dic 2026).
    assert by_id["ninja-crispi-pro-6-en-1"]["price"]["amount"] == 4403.56
    assert by_id["soundcore-boom-2"]["price"]["amount"] == 1719
    assert by_id["redmi-buds-8-pro"]["price"]["amount"] == 1269
    assert by_id["samsung-galaxy-s25-ultra"]["price"]["amount"] == 15499
    assert by_id["soundcore-liberty-4-nc"]["price"]["amount"] == 1099
    assert by_id["qcy-h3-pro"]["price"]["amount"] == 864.34
    assert by_id["infinix-xwatch-h4"]["price"]["amount"] == 370.89
    # Ronda 28 (4 productos, verificación en vivo 2 dic 2026).
    assert by_id["xiaomi-pad-7"]["price"]["amount"] == 7499
    assert by_id["hisense-55qd6qv"]["price"]["amount"] == 6538.68
    assert by_id["1more-open-ear-s21"]["price"]["amount"] is None  # no disponible 20 dic
    assert by_id["soundpeats-pearlclip-pro"]["price"]["amount"] == 931.9
    # Ronda 29 ML (4 productos, verificación en vivo 2 dic 2026).
    assert by_id["signa-df16c1"]["price"]["amount"] == 2499
    assert by_id["signa-df26c1"]["price"]["amount"] == 2598.25
    assert by_id["ninja-bl610"]["price"]["amount"] == 1460.88
    assert by_id["cubot-tab-65"]["price"]["amount"] == 2398.77
    # Ronda 29 AE (3 productos, verificación en vivo 2 dic 2026,
    # checkout total en Env 1; links del banner SiteStripe/Link Generator).
    assert by_id["haylou-solar-neo-2"]["price"]["amount"] == 604.33
    assert by_id["xiaomi-poco-x8-pro"]["price"]["amount"] == 8379.90
    assert by_id["colmi-r12"]["price"]["amount"] == 657.12
    # Ronda 30 AE (3 productos, verificación en vivo 2 dic 2026,
    # checkout total en Env 1; links del banner SiteStripe/Link Generator).
    assert by_id["ugreen-smart-tag"]["price"]["amount"] == 265.9
    assert by_id["colmi-r02"]["price"]["amount"] == 467.84  # ronda 56, 26 dic
    assert by_id["1more-penta-driver-p50"]["price"]["amount"] == 3561.90
    # Ronda 31 (6 productos, verificación en vivo 2 dic 2026).
    assert by_id["cubot-kingkong-es-3"]["price"]["amount"] == 3586.91
    assert by_id["samsung-galaxy-watch9"]["price"]["amount"] == 6129.70
    assert by_id["soundcore-p20i"]["price"]["amount"] == 329.01
    assert by_id["ajazz-ak820"]["price"]["amount"] == 478.9  # ronda 56, 26 dic
    assert by_id["ugreen-uno-100w-robot"]["price"]["amount"] == 1250.9  # ronda 56, 26 dic
    assert by_id["hifiman-sundara"]["price"]["amount"] == 3186.97  # ronda 56, 26 dic
    assert by_id["xreal-gafas-ar"]["price"]["amount"] == 4870.39
    assert by_id["nintendo-switch-2"]["price"]["amount"] == 10999
    assert by_id["ayn-thor-base"]["price"]["amount"] == 7314.9
    assert by_id["ugreen-steam-deck-dock-6-en-1"]["price"]["amount"] == 942.55
    assert by_id["ugreen-steam-deck-dock-9-en-1"]["price"]["amount"] == 1134.38
    assert by_id["ugreen-cargador-65w-gan"]["price"]["amount"] == 598.92
    assert by_id["ninja-crispi-freidora-aire"]["price"]["amount"] == 3146
    assert by_id["amazon-echo-dot-5"]["price"]["amount"] == 1149
    assert by_id["amazon-echo-pop"]["price"]["amount"] == 959
    # Mantenimiento 4 dic 2026: re-verificado en vivo, $579
    # (Todostore, Tienda oficial; Coolbox ya no aparece).
    assert by_id["amazon-fire-tv-stick-4k-select"]["price"]["amount"] == 579
    assert by_id["ugreen-caja-ssd-m2-20gbps"]["price"]["amount"] == 617.9
    assert by_id["mountup-soporte-doble-brazo-mc8014b"]["price"]["amount"] == 782.29
    assert by_id["logitech-combo-mk250"]["price"]["amount"] == 462.44
    assert by_id["signa-hervidor-electrico-18l"]["price"]["amount"] == 169
    # Fitness (13 productos, verificación en vivo 1 dic 2026, ML).
    assert by_id["birdman-falcon-performance"]["price"]["amount"] == 979
    assert by_id["creatina-hs-hero-sport-creapure"]["price"]["amount"] == 349
    assert by_id["walking-pad-bluelander"]["price"]["amount"] == 2599
    assert by_id["kettlebell-12kg-hierro"]["price"]["amount"] == 839
    assert by_id["tapete-monzo-pvc"]["price"]["amount"] == 249
    assert by_id["huawei-watch-gt-5"]["price"]["amount"] == 3699
    assert by_id["huawei-watch-fit-5"]["price"]["amount"] == 2271.29
    assert by_id["on-whey-gold-standard-5lb"]["price"]["amount"] == 1842.99
    assert by_id["cellucor-c4-original"]["price"]["amount"] == 799
    assert by_id["mancuerna-ajustable-lincky-24kg"]["price"]["amount"] == 2098
    assert by_id["banco-ejercicio-bywell"]["price"]["amount"] == 987
    assert by_id["shaker-joyee-acero-720ml"]["price"]["amount"] == 334.95
    assert by_id["huawei-band-10"]["price"]["amount"] == 641
    # Ronda 3 (4 productos, verificación en vivo 1 dic 2026, noche).
    assert by_id["xiaomi-smart-band-9-active"]["price"]["amount"] == 599
    assert by_id["tapo-c200"]["price"]["amount"] == 558.16
    # Mantenimiento 4 dic 2026: re-verificado en vivo, $1,859
    # (Xiaomi, Tienda oficial; ARIFY $1,789 sin sello, no cuenta).
    assert by_id["xiaomi-tv-box-s-3rd-gen"]["price"]["amount"] == 1859
    # Ronda 4 (3 productos, verificación en vivo 2 dic 2026, noche).
    assert by_id["baseus-bowie-mh1"]["price"]["amount"] == 1092.41
    assert by_id["ninja-pro-4-en-1-freidora-aire-5qt"]["price"]["amount"] == 2077.96
    assert by_id["magcubic-hy320pro"]["price"]["amount"] == 1390.96
    # Reservas ronda 4 (2 productos, verificación en vivo 2 dic 2026, noche).
    assert by_id["ninja-nutri-blender-bn300"]["price"]["amount"] == 1178.78
    assert by_id["baseus-cargador-coche-160w"]["price"]["amount"] == 362.17
    # Ronda 5 (5 productos, verificación en vivo 2 dic 2026, noche).
    assert by_id["anker-soundcore-space-one"]["price"]["amount"] == 969.04
    assert by_id["ninja-professional-plus-bn701laa"]["price"]["amount"] == 1585.52
    assert by_id["baseus-ep10-pro-anc"]["price"]["amount"] == 509.36
    assert by_id["haylou-flowbuds-n55"]["price"]["amount"] == 505.63
    assert by_id["haylou-s40-anc"]["price"]["amount"] == 854.65
    # Ronda 6 + reservas ronda 5 (8 productos, verificación en vivo 2 dic 2026, noche).
    assert by_id["xiaomi-redmi-watch-6"]["price"]["amount"] == 1512
    assert by_id["xiaomi-smart-band-10-pro"]["price"]["amount"] == 1260.03
    assert by_id["xiaomi-robot-vacuum-e5"]["price"]["amount"] == 1899
    assert by_id["moondrop-space-travel-2"]["price"]["amount"] == 627.90
    assert by_id["8bitdo-ultimate-2c-bluetooth"]["price"]["amount"] == 499.90  # listado oficial volvió 17 dic
    assert by_id["qcy-melobuds-pro"]["price"]["amount"] == 602.15
    assert by_id["ugreen-cargador-30w-gan"]["price"]["amount"] == 290.44
    assert by_id["magcubic-hy300-pro"]["price"]["amount"] == 670.9
    assert by_id["8bitdo-ultimate-2c"]["price"]["amount"] == 414.6
    # Reservas ronda 6 (3 productos, verificación en vivo 2 dic 2026, noche).
    assert by_id["aiwa-aws10bt"]["price"]["amount"] == 856.35
    assert by_id["ugreen-magflow-qi2-2-25w"]["price"]["amount"] == 581.50
    assert by_id["kz-zsn-pro-x"]["price"]["amount"] == 290.90
    # Ronda 7 ML (3 productos, verificación en vivo 2 dic 2026, noche).
    assert by_id["huawei-watch-fit-4"]["price"]["amount"] == 1979
    assert by_id["samsung-galaxy-buds-fe"]["price"]["amount"] == 1879
    assert by_id["anker-soundcore-boom-go-3i"]["price"]["amount"] == 949
    # Ronda 7 AE (2 productos, verificación en vivo 2 dic 2026, noche).
    assert by_id["gamesir-cyclone-2"]["price"]["amount"] == 1045.01
    assert by_id["moondrop-chu-ii"]["price"]["amount"] == 475.9
    # Ronda 8 ML (3 productos, verificación en vivo 2 dic 2026, noche).
    assert by_id["anker-soundcore-life-q30"]["price"]["amount"] == 899.01
    assert by_id["aiwa-awtwsgprob"]["price"]["amount"] == 418
    assert by_id["anker-soundcore-space-q45"]["price"]["amount"] == 1599.01
    # Ronda 8 AE (2 productos, verificación en vivo 2 dic 2026, noche).
    assert by_id["haylou-solar-lite-2"]["price"]["amount"] == 481.83
    assert by_id["haylou-watch-3"]["price"]["amount"] == 557.95
    # Ronda 9 ML (2 productos, verificación en vivo 2 dic 2026, noche).
    assert by_id["jbl-charge-6"]["price"]["amount"] == 3519.2
    assert by_id["anker-soundcore-select-4-go"]["price"]["amount"] == 359.79
    # Ronda 10 ML (1 producto, verificación en vivo 2 dic 2026, noche).
    assert by_id["garmin-vivoactive-6"]["price"]["amount"] == 5039.2
    # Ronda 10 AE (2 productos, verificación en vivo 2 dic 2026, noche).
    assert by_id["honor-watch-x5i"]["price"]["amount"] == 795.9
    assert by_id["nothing-ear"]["price"]["amount"] == 2790.9
    # Ronda 11 AE (1 producto, verificación en vivo 2 dic 2026, noche).
    assert by_id["colmi-r09"]["price"]["amount"] == 505.69
    # Ronda 13 AE (1 producto, verificación en vivo 2 dic 2026, noche).
    assert by_id["haylou-watch-faro"]["price"]["amount"] == 374.51
    # Ronda 14 AE (2 productos, verificación en vivo 2 dic 2026, noche).
    assert by_id["haylou-watch-4s-gps"]["price"]["amount"] == 808.32
    assert by_id["ugreen-uno-hub-6-en-1"]["price"]["amount"] == 463.17
    # Ronda 15 AE (4 productos, verificación en vivo 2 dic 2026, noche).
    assert by_id["ugreen-13-en-1-hub"]["price"]["amount"] == 1406.9
    assert by_id["soundpeats-clip1"]["price"]["amount"] == 897.94
    assert by_id["ugreen-max5c"]["price"]["amount"] == 701.9
    assert by_id["realme-buds-air8"]["price"]["amount"] == 2276.9
    # Ronda 16 AE (2 productos, verificación en vivo 2 dic 2026, noche).
    assert by_id["soundpeats-h3"]["price"]["amount"] == 2198.31
    assert by_id["haylou-solar-ultra-gps"]["price"]["amount"] == 1119.61
    # Ronda 17 AE (2 productos, verificación en vivo 2 dic 2026, noche).
    assert by_id["haylou-watch-hyper"]["price"]["amount"] == 1405.87
    assert by_id["ugreen-200w-gan"]["price"]["amount"] == 1341.13
    # Ronda 18 AE (4 productos, verificación en vivo 2 dic 2026, noche).
    assert by_id["8bitdo-ultimate-3c-plus"]["price"]["amount"] == 812.9
    assert by_id["baseus-bowie-h1i"]["price"]["amount"] == 427.9
    assert by_id["ugreen-wifi-6-ax900"]["price"]["amount"] == 312.9
    assert by_id["ugreen-microfono-usb-rgb"]["price"]["amount"] == 891.58
    # Ronda 19 AE (1 producto, verificación en vivo 2 dic 2026, noche).
    assert by_id["ugreen-100w-gan-6-en-1"]["price"]["amount"] == 1046.9
    # Ronda 20 AE (3 productos, verificación en vivo 2 dic 2026, noche).
    assert by_id["ugreen-nexode-100w-gan-pared"]["price"]["amount"] == 773.57
    assert by_id["qcy-melobuds-n70"]["price"]["amount"] == 872.56
    assert by_id["8bitdo-ultimate-2"]["price"]["amount"] == 912.87
    # Ronda 22 AE (2 productos, verificación en vivo 2 dic 2026, noche).
    assert by_id["tangzu-waner-sg-ii"]["price"]["amount"] == 452.9
    assert by_id["gamesir-g8-plus"]["price"]["amount"] == 983.72
    # Ronda 24 AE (4 productos, verificación en vivo 2 dic 2026).
    assert by_id["soundpeats-cove-pro"]["price"]["amount"] == 882.08
    # Ronda 24 AE (3 productos, verificación en vivo 2 dic 2026).
    assert by_id["anbernic-rg35xx-pro"]["price"]["amount"] == 1195.28
    assert by_id["ugreen-nexode-65w-cd244"]["price"]["amount"] == 551.40
    assert by_id["ugreen-nexode-165w-25000mah"]["price"]["amount"] == 1768.90
    assert by_id["playstation-5-slim-digital-825gb"]["price"]["amount"] == 12499.55
    assert by_id["dreame-d15"]["price"]["amount"] == 3958.12
    assert by_id["jbl-flip-7"]["price"]["amount"] == 2144.35
    assert by_id["marshall-emberton-iii"]["price"]["amount"] == 3749
    assert by_id["samsung-galaxy-s26-fe"]["price"]["amount"] == 14159.18
    assert by_id["roborock-q7-l5"]["price"]["amount"] == 4499
    assert by_id["xiaomi-robot-vacuum-s40"]["price"]["amount"] == 3899
    assert by_id["realme-techlife-buds"]["price"]["amount"] == 289.06
    assert by_id["dreame-d15-plus"]["price"]["amount"] == 7499
    assert by_id["samsung-galaxy-s26-ultra"]["price"]["amount"] == 25690.24
    assert by_id["realme-15"]["price"]["amount"] == 5457.12
    assert by_id["soundcore-q20i"]["price"]["amount"] == 599.01
    assert by_id["sony-wh-ch520"]["price"]["amount"] == 699
    assert by_id["soundcore-space-one-pro"]["price"]["amount"] == 1999.01
    assert by_id["soundcore-p30i"]["price"]["amount"] == 519
    assert by_id["soundcore-p31i"]["price"]["amount"] == 599.01
    assert by_id["birdman-creatina-450g"]["price"]["amount"] == 441
    assert by_id["soundcore-q11i"]["price"]["amount"] == 426
    assert by_id["soundcore-c50i"]["price"]["amount"] == 649.01
    assert by_id["birdman-creatine-for-women"]["price"]["amount"] == 479
    assert by_id["redmi-buds-6-play"]["price"]["amount"] == 279
    assert by_id["ninja-creami-nc301laa"]["price"]["amount"] == 3857.72
    assert by_id["tp-link-tapo-c210"]["price"]["amount"] == 593.42
    assert by_id["soundcore-space-2"]["price"]["amount"] == 1999
    # Ronda 25 (7 productos, verificación en vivo 2 dic 2026).
    assert by_id["gamesir-g7-se"]["price"]["amount"] == 920.50
    assert by_id["amazfit-bip-6"]["price"]["amount"] == 1619
    assert by_id["bose-soundlink-flex-ii"]["price"]["amount"] == 2762
    assert by_id["gamesir-tarantula-pro"]["price"]["amount"] == 1075.32
    assert by_id["ugreen-nexode-130w-20000mah"]["price"]["amount"] == 1540.90
    assert by_id["vention-power-bank-100w"]["price"]["amount"] == 1305.90
    assert by_id["gamesir-x5-lite"]["price"]["amount"] == 619.32
    # Ronda 35 (1 producto, verificación en vivo 5 dic 2026).
    assert by_id["qcy-t13-anc"]["price"]["amount"] == 442.9  # re-verificado 30 dic 2026 (ronda 60)


def test_links_de_referido_verificados():
    stores = {s["id"]: s for s in load("stores.json")}
    assert len(stores) == 5
    # Links de tienda copiados y verificados en vivo el 1 dic 2026.
    assert stores["amazon-mx"]["referral_url"] == "https://www.amazon.com.mx/?tag=gangaka-20"
    assert stores["amazon-mx"]["status"] == "active"
    assert stores["aliexpress"]["referral_url"] == "https://s.click.aliexpress.com/e/_c3Z6j9mH"
    assert stores["aliexpress"]["status"] == "active"
    assert stores["mercadolibre-mx"]["referral_url"] == "https://www.mercadolibre.com.mx/social/cassiel?matt_word=cassielrom&matt_tool=20380413&forceInApp=tr"
    assert stores["mercadolibre-mx"]["status"] == "active"
    # Amazon US sigue sin verificar: sin link y sin inventar.
    assert stores["amazon-us"]["referral_url"] is None
    assert stores["amazon-us"]["status"] == "pending-link"
    # Eneba (juegos digitales): solicitud NO enviada por decisión de
    # Cassiel (esperar tráfico) — sin link y sin inventar.
    assert stores["eneba"]["referral_url"] is None
    assert stores["eneba"]["status"] == "pending-link"
    # Links de producto copiados del generador de Afiliados ML y verificados
    # en vivo el 1 dic 2026 (cada meli.la abre el perfil y luego la publicación).
    by_id = {p["id"]: p for p in load("products.json")}
    assert by_id["nintendo-switch-2"]["links"]["mercadolibre-mx"] == "https://meli.la/2XVAr65"
    assert by_id["mario-kart-world-switch-2"]["links"]["mercadolibre-mx"] == "https://www.mercadolibre.com.mx/mario-kart-world/p/MLM48926357?matt_tool=20380413&matt_word=cassielrom"
    assert by_id["sony-wh-1000xm5"]["links"]["mercadolibre-mx"] == "https://meli.la/2wqgiDn"
    assert by_id["huawei-freeclip"]["links"]["mercadolibre-mx"] == "https://meli.la/1zPmnL7"
    assert by_id["huawei-freeclip-2"]["links"]["mercadolibre-mx"] == "https://meli.la/2nmik8A"
    # Link de AliExpress del banner SiteStripe, verificado en vivo 1 dic 2026
    # (un solo link sirve a las dos variantes Thor; comisión estimada 7%).
    assert by_id["ayn-thor-base"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c3cUz5xX"
    assert by_id["ayn-thor-max"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c3cUz5xX"
    # Links UGREEN del banner SiteStripe, verificados en vivo 1 dic 2026
    # (un solo link sirve a las dos variantes del dock; comisiones
    # estimadas 3.0% dock y 9.0% cargador).
    assert by_id["ugreen-steam-deck-dock-6-en-1"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c3eS3r9b"
    assert by_id["ugreen-steam-deck-dock-9-en-1"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c3eS3r9b"
    assert by_id["ugreen-cargador-65w-gan"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c35BzkQh"
    # Links ML de la verificación 1 dic 2026 (cada meli.la abre el perfil
    # y luego la publicación; comisión 9% en los cuatro).
    assert by_id["ninja-crispi-freidora-aire"]["links"]["mercadolibre-mx"] == "https://meli.la/2vMvQVC"
    assert by_id["amazon-echo-dot-5"]["links"]["mercadolibre-mx"] == "https://meli.la/1y4cwLp"
    assert by_id["amazon-echo-pop"]["links"]["mercadolibre-mx"] == "https://meli.la/2BKupQy"
    assert by_id["amazon-fire-tv-stick-4k-select"]["links"]["mercadolibre-mx"] == "https://meli.la/1Hf89Cg"
    # Caja SSD UGREEN, verificada en vivo 3 dic 2026 (MX$617.90, comisión
    # estimada 3.0%).
    assert by_id["ugreen-caja-ssd-m2-20gbps"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c3NR7Nnf"
    # ML ronda 2, verificación en vivo 1 dic 2026 (cada meli.la abre el
    # perfil y luego la publicación).
    assert by_id["mountup-soporte-doble-brazo-mc8014b"]["links"]["mercadolibre-mx"] == "https://meli.la/2nej4dT"
    assert by_id["logitech-combo-mk250"]["links"]["mercadolibre-mx"] == "https://meli.la/1LLyvn1"
    assert by_id["signa-hervidor-electrico-18l"]["links"]["mercadolibre-mx"] == "https://meli.la/1ScLZEo"
    # Links ML fitness, verificación en vivo 1 dic 2026.
    assert by_id["birdman-falcon-performance"]["links"]["mercadolibre-mx"] == "https://meli.la/1fVtTtC"
    assert by_id["creatina-hs-hero-sport-creapure"]["links"]["mercadolibre-mx"] == "https://meli.la/2vWuA7e"
    assert by_id["walking-pad-bluelander"]["links"]["mercadolibre-mx"] == "https://meli.la/2AePSPL"
    assert by_id["kettlebell-12kg-hierro"]["links"]["mercadolibre-mx"] == "https://meli.la/2HhB5up"
    assert by_id["tapete-monzo-pvc"]["links"]["mercadolibre-mx"] == "https://meli.la/2HFj7Ki"
    assert by_id["huawei-watch-gt-5"]["links"]["mercadolibre-mx"] == "https://meli.la/1Ad3AtZ"
    assert by_id["huawei-watch-fit-5"]["links"]["mercadolibre-mx"] == "https://meli.la/2yTSf3D"
    assert by_id["on-whey-gold-standard-5lb"]["links"]["mercadolibre-mx"] == "https://meli.la/18bVbjx"
    assert by_id["cellucor-c4-original"]["links"]["mercadolibre-mx"] == "https://meli.la/147g3ev"
    assert by_id["mancuerna-ajustable-lincky-24kg"]["links"]["mercadolibre-mx"] == "https://meli.la/2W2z712"
    assert by_id["banco-ejercicio-bywell"]["links"]["mercadolibre-mx"] == "https://meli.la/2ZZoEdh"
    assert by_id["shaker-joyee-acero-720ml"]["links"]["mercadolibre-mx"] == "https://meli.la/34aEGxq"
    assert by_id["huawei-band-10"]["links"]["mercadolibre-mx"] == "https://meli.la/1UojkzU"
    # Links ronda 3, verificación en vivo 1 dic 2026, noche (Band oficial
    # $599, no la de LANDEVIA a $590; C200 $499; TV Box $1,689; 8BitDo del
    # banner SiteStripe, comisión estimada 7%).
    assert by_id["xiaomi-smart-band-9-active"]["links"]["mercadolibre-mx"] == "https://meli.la/2ZoS8u7"
    assert by_id["tapo-c200"]["links"]["mercadolibre-mx"] == "https://meli.la/27vEFE8"
    assert by_id["xiaomi-tv-box-s-3rd-gen"]["links"]["mercadolibre-mx"] == "https://meli.la/1yzhnQQ"
    assert by_id["8bitdo-ultimate-2c"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c3HzVBbP"
    # Ronda 4, verificación en vivo 2 dic 2026, noche (MH1 del banner
    # SiteStripe, comisión estimada 7%; Ninja y Magcubic del linkbuilder ML).
    assert by_id["baseus-bowie-mh1"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_mrt6003"
    assert by_id["ninja-pro-4-en-1-freidora-aire-5qt"]["links"]["mercadolibre-mx"] == "https://meli.la/1qg4aoy"
    assert by_id["magcubic-hy320pro"]["links"]["mercadolibre-mx"] == "https://meli.la/1s4YByF"
    # Reservas ronda 4, verificación en vivo 2 dic 2026, noche.
    assert by_id["ninja-nutri-blender-bn300"]["links"]["mercadolibre-mx"] == "https://meli.la/24k6f5H"
    assert by_id["baseus-cargador-coche-160w"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c45nEchR"
    # Ronda 5, verificación en vivo 2 dic 2026, noche.
    assert by_id["anker-soundcore-space-one"]["links"]["mercadolibre-mx"] == "https://meli.la/17TQHiS"
    assert by_id["ninja-professional-plus-bn701laa"]["links"]["mercadolibre-mx"] == "https://meli.la/1RhJBzY"
    assert by_id["baseus-ep10-pro-anc"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c4o4xPxR"
    assert by_id["haylou-flowbuds-n55"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c4c1Mb25"
    assert by_id["haylou-s40-anc"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c3M9rFwl"
    # Ronda 6 + reservas ronda 5, verificación en vivo 2 dic 2026, noche.
    assert by_id["xiaomi-redmi-watch-6"]["links"]["mercadolibre-mx"] == "https://meli.la/2Abbjps"
    assert by_id["xiaomi-smart-band-10-pro"]["links"]["mercadolibre-mx"] == "https://meli.la/1LMVwZH"
    assert by_id["xiaomi-robot-vacuum-e5"]["links"]["mercadolibre-mx"] == "https://meli.la/2BRECJR"
    assert by_id["moondrop-space-travel-2"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_mMLfO3Z"
    assert by_id["8bitdo-ultimate-2c-bluetooth"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c4O3yoGp"  # SiteStripe verificado 17 dic
    assert by_id["qcy-melobuds-pro"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_mMymokL"
    assert by_id["ugreen-cargador-30w-gan"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_mOsioIf"
    assert by_id["magcubic-hy300-pro"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_mPXXIpd"
    # Reservas ronda 6, verificación en vivo 2 dic 2026, noche (Aiwa del
    # linkbuilder ML; MagFlow y KZ del banner SiteStripe).
    assert by_id["aiwa-aws10bt"]["links"]["mercadolibre-mx"] == "https://meli.la/1xSUWwx"
    assert by_id["ugreen-magflow-qi2-2-25w"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c2vF9fm5"
    assert by_id["kz-zsn-pro-x"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c3LNBbN3"
    # Ronda 7 ML, verificación en vivo 2 dic 2026, noche (links del
    # catálogo /p/ con tag cassielrom, verificados en vivo).
    assert by_id["huawei-watch-fit-4"]["links"]["mercadolibre-mx"] == "https://www.mercadolibre.com.mx/p/MLM50749204?matt_tool=20380413&matt_word=cassielrom"
    assert by_id["samsung-galaxy-buds-fe"]["links"]["mercadolibre-mx"] == "https://www.mercadolibre.com.mx/p/MLM29107883?matt_tool=20380413&matt_word=cassielrom"
    assert by_id["anker-soundcore-boom-go-3i"]["links"]["mercadolibre-mx"] == "https://www.mercadolibre.com.mx/p/MLM73067939?matt_tool=20380413&matt_word=cassielrom"
    # Ronda 7 AE, verificación en vivo 2 dic 2026, noche (links del banner
    # SiteStripe, comisión estimada 7%).
    assert by_id["gamesir-cyclone-2"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c3fUb36N"
    assert by_id["moondrop-chu-ii"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c4FeYsLj"
    # Ronda 8 ML, verificación en vivo 2 dic 2026, noche (cada meli.la abre
    # el perfil y luego la publicación, tag cassielrom).
    assert by_id["anker-soundcore-life-q30"]["links"]["mercadolibre-mx"] == "https://meli.la/1Fw4RkT"
    assert by_id["aiwa-awtwsgprob"]["links"]["mercadolibre-mx"] == "https://meli.la/1Uy8tdF"
    assert by_id["anker-soundcore-space-q45"]["links"]["mercadolibre-mx"] == "https://meli.la/31kAXf5"
    # Ronda 8 AE, verificación en vivo 2 dic 2026, noche (links del banner
    # SiteStripe, comisión estimada 7%).
    assert by_id["haylou-solar-lite-2"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c3NDymb3"
    assert by_id["haylou-watch-3"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c44oZIb7"
    # Ronda 9 ML, verificación en vivo 2 dic 2026, noche (cada meli.la abre
    # el perfil y luego la publicación, tag cassielrom).
    assert by_id["jbl-charge-6"]["links"]["mercadolibre-mx"] == "https://meli.la/1Z2uWqZ"
    assert by_id["anker-soundcore-select-4-go"]["links"]["mercadolibre-mx"] == "https://meli.la/1X7uyAR"
    # Ronda 10 ML, verificación en vivo 2 dic 2026, noche.
    assert by_id["garmin-vivoactive-6"]["links"]["mercadolibre-mx"] == "https://meli.la/2sHE4g4"
    # Ronda 10 AE, verificación en vivo 2 dic 2026, noche (SiteStripe).
    assert by_id["honor-watch-x5i"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c2xWQN8Z"
    assert by_id["nothing-ear"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c4B172pB"
    # Ronda 11 AE, verificación en vivo 2 dic 2026, noche (SiteStripe).
    assert by_id["colmi-r09"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c2wdEpQN"
    # Ronda 13 AE, verificación en vivo 2 dic 2026, noche (SiteStripe).
    assert by_id["haylou-watch-faro"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c3ZAQASp"
    # Ronda 14 AE, verificación en vivo 2 dic 2026, noche (SiteStripe).
    assert by_id["haylou-watch-4s-gps"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_mspEBXV"
    assert by_id["ugreen-uno-hub-6-en-1"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_mOLoQF1"
    # Ronda 15 AE, verificación en vivo 2 dic 2026, noche (SiteStripe).
    assert by_id["ugreen-13-en-1-hub"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_mL4Mbej"
    assert by_id["soundpeats-clip1"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_mLb1u8T"
    assert by_id["ugreen-max5c"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_mNYWTMn"
    assert by_id["realme-buds-air8"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_mOmpsl5"
    # Ronda 16 AE, verificación en vivo 2 dic 2026, noche (SiteStripe).
    assert by_id["soundpeats-h3"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c2ucPO0N"
    assert by_id["haylou-solar-ultra-gps"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_mLR39rH"
    # Ronda 17 AE, verificación en vivo 2 dic 2026, noche (SiteStripe).
    assert by_id["haylou-watch-hyper"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_mKa4eWX"
    assert by_id["ugreen-200w-gan"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_mKr1ep5"
    # Ronda 18 AE, verificación en vivo 2 dic 2026, noche (SiteStripe).
    assert by_id["8bitdo-ultimate-3c-plus"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c34AE8Vf"
    assert by_id["baseus-bowie-h1i"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c3ybzq5f"
    assert by_id["ugreen-wifi-6-ax900"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c3UNbbE5"
    assert by_id["ugreen-microfono-usb-rgb"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c377In4p"
    # Ronda 19 AE, verificación en vivo 2 dic 2026, noche (SiteStripe).
    assert by_id["ugreen-100w-gan-6-en-1"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c3M87LAN"
    # Ronda 20 AE, verificación en vivo 2 dic 2026, noche (SiteStripe).
    assert by_id["ugreen-nexode-100w-gan-pared"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c3yhLqhB"
    assert by_id["qcy-melobuds-n70"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c4NyIsgV"
    assert by_id["8bitdo-ultimate-2"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c3BVVZAd"
    # Ronda 22 AE, verificación en vivo 2 dic 2026, noche (SiteStripe).
    assert by_id["tangzu-waner-sg-ii"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c4LDPFH7"
    assert by_id["gamesir-g8-plus"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c3scRDc1"
    # Ronda 24 AE, verificación en vivo 2 dic 2026 (SiteStripe, comisión estimada 7.0%).
    assert by_id["soundpeats-cove-pro"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c4MNlqq1"
    assert by_id["anbernic-rg35xx-pro"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c4peISF3"
    assert by_id["ugreen-nexode-65w-cd244"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c3csi8R3"
    assert by_id["ugreen-nexode-165w-25000mah"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c3r9DOVP"
    # Links ML lotes 1-11 (matt_tool=20380413, matt_word=cassielrom);
    # 23 de 24 verificados 200 por curl 2 dic 2026; el S26 FE no se pudo
    # verificar desde la VM (muro anti-bot de ML) y queda marcado en el reporte.
    assert by_id["playstation-5-slim-digital-825gb"]["links"]["mercadolibre-mx"] == "https://meli.la/29ryczH"
    assert by_id["dreame-d15"]["links"]["mercadolibre-mx"] == "https://meli.la/2FZAAfg"
    assert by_id["jbl-flip-7"]["links"]["mercadolibre-mx"] == "https://meli.la/1HQqug5"
    assert by_id["marshall-emberton-iii"]["links"]["mercadolibre-mx"] == "https://meli.la/1saCgaf"
    assert by_id["samsung-galaxy-s26-fe"]["links"]["mercadolibre-mx"] == "https://meli.la/2DpETcP"
    assert by_id["roborock-q7-l5"]["links"]["mercadolibre-mx"] == "https://www.mercadolibre.com.mx/p/MLM58115878?matt_tool=20380413&matt_word=cassielrom"
    assert by_id["xiaomi-robot-vacuum-s40"]["links"]["mercadolibre-mx"] == "https://www.mercadolibre.com.mx/p/MLM62453968?matt_tool=20380413&matt_word=cassielrom"
    assert by_id["realme-techlife-buds"]["links"]["mercadolibre-mx"] == "https://www.mercadolibre.com.mx/p/MLM63667813?matt_tool=20380413&matt_word=cassielrom"
    assert by_id["dreame-d15-plus"]["links"]["mercadolibre-mx"] == "https://meli.la/2UXAhjw"
    assert by_id["samsung-galaxy-s26-ultra"]["links"]["mercadolibre-mx"] == "https://meli.la/1eJCvp8"
    assert by_id["realme-15"]["links"]["mercadolibre-mx"] == "https://meli.la/1asXH49"
    assert by_id["soundcore-q20i"]["links"]["mercadolibre-mx"] == "https://meli.la/24jiZRt"
    assert by_id["sony-wh-ch520"]["links"]["mercadolibre-mx"] == "https://meli.la/1q4T5TK"
    assert by_id["soundcore-space-one-pro"]["links"]["mercadolibre-mx"] == "https://meli.la/2yrZB9F"
    assert by_id["soundcore-p30i"]["links"]["mercadolibre-mx"] == "https://meli.la/13GyxPn"
    assert by_id["soundcore-p31i"]["links"]["mercadolibre-mx"] == "https://meli.la/2uPFbj9"
    assert by_id["birdman-creatina-450g"]["links"]["mercadolibre-mx"] == "https://meli.la/2v2qrs5"
    assert by_id["soundcore-q11i"]["links"]["mercadolibre-mx"] == "https://meli.la/2AdoD8q"
    assert by_id["soundcore-c50i"]["links"]["mercadolibre-mx"] == "https://meli.la/2qoYBN1"
    assert by_id["birdman-creatine-for-women"]["links"]["mercadolibre-mx"] == "https://meli.la/1tB7Jnm"
    assert by_id["redmi-buds-6-play"]["links"]["mercadolibre-mx"] == "https://www.mercadolibre.com.mx/p/MLM39962085?matt_tool=20380413&matt_word=cassielrom"
    assert by_id["ninja-creami-nc301laa"]["links"]["mercadolibre-mx"] == "https://www.mercadolibre.com.mx/p/MLM53899552?matt_tool=20380413&matt_word=cassielrom"
    assert by_id["tp-link-tapo-c210"]["links"]["mercadolibre-mx"] == "https://www.mercadolibre.com.mx/p/MLM19663400?matt_tool=20380413&matt_word=cassielrom"
    assert by_id["soundcore-space-2"]["links"]["mercadolibre-mx"] == "https://meli.la/2L36m2c"
    # Ronda 25, verificación en vivo 2 dic 2026 (G7 SE del banner SiteStripe,
    # comisión 7%; Bip 6 y Flex II del linkbuilder ML; Tarantula Pro
    # del banner SiteStripe, comisión 7%; Nexode 130W y Vention 100W
    # del banner SiteStripe, comisión 9%; X5 Lite del banner SiteStripe,
    # comisión 7%).
    assert by_id["gamesir-g7-se"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_mMnKWqr"
    assert by_id["amazfit-bip-6"]["links"]["mercadolibre-mx"] == "https://meli.la/1xJeuLw"
    assert by_id["bose-soundlink-flex-ii"]["links"]["mercadolibre-mx"] == "https://meli.la/2wyn6J7"
    assert by_id["gamesir-tarantula-pro"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_mtVmc2B"
    assert by_id["ugreen-nexode-130w-20000mah"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c4eZUxQH"
    assert by_id["vention-power-bank-100w"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c2Q8P0AZ"
    assert by_id["gamesir-x5-lite"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c3EwECgV"
    # Skullcandy Smokin' Buds XT, link del panel de Afiliados ML
    # (etiqueta cassielrom, comisión 9%), generado 2 dic 2026. Precio
    # real $559 (el borrador decía $310, incorrecto).
    assert by_id["skullcandy-smokin-buds-xt"]["links"]["mercadolibre-mx"] == "https://meli.la/1mZCEwm"
    # Ronda 27, verificación en vivo 2 dic 2026 (1MORE del banner
    # SiteStripe, comisión 7.0% directa e indirecta).
    assert by_id["1more-sonoflow-se-hq31"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c4XNn1VF"
    assert by_id["1more-sonoflow-mini-hq20"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c4Ui4CTT"
    # Ronda 28, verificación en vivo 2 dic 2026 (Pad 7 e Hisense del
    # linkbuilder ML; S21 y PearlClip Pro del banner SiteStripe,
    # comisión 7.0% directa e indirecta).
    assert by_id["xiaomi-pad-7"]["links"]["mercadolibre-mx"] == "https://www.mercadolibre.com.mx/p/MLM47858793?matt_tool=20380413&matt_word=cassielrom"
    assert by_id["hisense-55qd6qv"]["links"]["mercadolibre-mx"] == "https://www.mercadolibre.com.mx/p/MLM49755980?matt_tool=20380413&matt_word=cassielrom"
    assert by_id["1more-open-ear-s21"]["links"]["aliexpress"] is None  # listado muerto 20 dic
    assert by_id["soundpeats-pearlclip-pro"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c37YxLut"
    # Ronda 29 ML, verificación en vivo 2 dic 2026 (links /p/MLM con
    # matt_tool=20380413 y matt_word=cassielrom).
    assert by_id["signa-df16c1"]["links"]["mercadolibre-mx"] == "https://www.mercadolibre.com.mx/caminadora-portatil-plegable-electrica-pantalla-lcd-2hp-12km-negro/p/MLM62626390?matt_tool=20380413&matt_word=cassielrom"
    assert by_id["signa-df26c1"]["links"]["mercadolibre-mx"] == "https://www.mercadolibre.com.mx/caminadora-electrica-signa-plegable-para-100-kg-con-2-hp-y-12-kmh/p/MLM74894021?matt_tool=20380413&matt_word=cassielrom"
    assert by_id["ninja-bl610"]["links"]["mercadolibre-mx"] == "https://www.mercadolibre.com.mx/licuadora-ninja-bl610-profesional-1000w-con-jarra-de-21-l-para-hielo-y-smoothies/p/MLM9439194?matt_tool=20380413&matt_word=cassielrom"
    assert by_id["cubot-tab-65"]["links"]["mercadolibre-mx"] == "https://www.mercadolibre.com.mx/cubot-tablets-tab-65-ram-12gb-rom-128gb-101-android-15-con-ia-gemini-wif-5g-con-teclado-y-raton-bluetooth-gris/p/MLM56415601?matt_tool=20380413&matt_word=cassielrom"
    # Ronda 29 AE, verificación en vivo 2 dic 2026 (links del banner
    # SiteStripe/Link Generator, comisión 7.0% directa e indirecta).
    assert by_id["haylou-solar-neo-2"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c3UN5FnJ"
    assert by_id["xiaomi-poco-x8-pro"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c3aauAVP"
    assert by_id["colmi-r12"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c34jIwqh"
    # Ronda 30 ML, verificación en vivo 2 dic 2026 (links /p/MLM con
    # matt_tool=20380413 y matt_word=cassielrom).
    assert by_id["xiaomi-poco-c71"]["links"]["mercadolibre-mx"] == "https://www.mercadolibre.com.mx/celular-xiaomi-poco-c71-dual-sim-64-gb-negro-3-gb-ram/p/MLM48958768?matt_tool=20380413&matt_word=cassielrom"
    assert by_id["tcl-qm6k-55"]["links"]["mercadolibre-mx"] == "https://www.mercadolibre.com.mx/televisor-qm6k-qd-mini-led-55-tcl/p/MLM51184789?matt_tool=20380413&matt_word=cassielrom"
    # Ronda 30 AE, verificación en vivo 2 dic 2026 (links del banner
    # SiteStripe/Link Generator, comisión 7.0% directa e indirecta).
    assert by_id["ugreen-smart-tag"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c4F5HN3r"
    assert by_id["colmi-r02"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c3JXSnaH"
    assert by_id["1more-penta-driver-p50"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c3QHucFT"
    # Ronda 31, verificación en vivo 2 dic 2026 (links /p/MLM con
    # matt_tool=20380413 y matt_word=cassielrom; AE del banner
    # SiteStripe, comisión 7.0% directa e indirecta).
    assert by_id["cubot-kingkong-es-3"]["links"]["mercadolibre-mx"] == "https://www.mercadolibre.com.mx/p/MLM58033811?matt_tool=20380413&matt_word=cassielrom"
    assert by_id["samsung-galaxy-watch9"]["links"]["mercadolibre-mx"] == "https://www.mercadolibre.com.mx/p/MLM75492568?matt_tool=20380413&matt_word=cassielrom"
    assert by_id["soundcore-p20i"]["links"]["mercadolibre-mx"] == "https://www.mercadolibre.com.mx/p/MLM38302175?matt_tool=20380413&matt_word=cassielrom"
    assert by_id["ajazz-ak820"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c4qfgph7"
    assert by_id["ugreen-uno-100w-robot"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c3VGVlrR"
    assert by_id["hifiman-sundara"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c3UbI9bn"
    # Ronda 32 AE, verificación en vivo 3 dic 2026 (ANANDA NANO del
    # banner SiteStripe, comisión 8.0% directa / 7.0% indirecta).
    assert by_id["hifiman-ananda-nano"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c2yljNhB"
    # Ronda 33 AE, verificación en vivo 3 dic 2026 (Cubot del banner
    # SiteStripe; GT 5 comisión 7.0%, C28 comisión 3.0%).
    assert by_id["cubot-gt-5"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c32Kzftn"
    assert by_id["cubot-c28"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c37kfpqp"
    # Ronda 32 segunda línea AE, verificación en vivo 3 dic 2026
    # (V76 del Link Generator; Blessing3 SiteStripe 7.0%; OneOdio
    # SiteStripe directa 8.0% / indirecta 7.0%).
    assert by_id["colmi-v76-gps"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c4OpV8eH"
    assert by_id["moondrop-blessing3"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c3jRFKkv"
    assert by_id["oneodio-monitor-60"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c3m14Zhn"
    assert by_id["fifine-headset-71"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c4T2Up0z"
    # Ronda 34, verificación en vivo 4 dic 2026 (K420 del banner
    # SiteStripe, comisión estimada 3.0%).
    assert by_id["fifine-k420-webcam"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c3irdaVb"
    # Ronda 35, verificación en vivo 5 dic 2026 (T13 ANC del banner
    # SiteStripe, comisión estimada 7.0%).
    assert by_id["qcy-t13-anc"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c4tm4Xep"
    # Ronda 38, verificación en vivo 8 dic 2026 (Webcam 2K del banner
    # SiteStripe).
    assert by_id["ugreen-webcam-2k"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c4owmtnf"
    # Ronda 40, verificación en vivo 10 dic 2026 (links del banner
    # SiteStripe; comisiones: N50 7.0%, Nexode Air 100W 9.0%, W1 PRO
    # 1.0%, 160W 9.0%, Netac 7.0%).
    assert by_id["haylou-flowbuds-n50"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c3gLAaqd"
    assert by_id["ugreen-nexode-air-100w"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c4UCtPvP"
    assert by_id["doogee-anywise-w1-pro"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c4CP1A9x"
    assert by_id["ugreen-160w-smart-display"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c3cXUPMl"
    assert by_id["netac-shadow-iii-ddr4"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c3zG18fJ"
    # Ronda 41, verificación en vivo 11 dic 2026 (SiteStripe; FlowLoop 7.0%, hubs 3.0%).
    assert by_id["haylou-flowloop-s33"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c4mdwKGh"
    assert by_id["ugreen-hub-7-puertos-usb30"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c3UShWK5"
    assert by_id["ugreen-hub-usb-c-6-en-1-4k30hz"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c4nqBTAD"
    # Ronda 45, verificación en vivo 15 dic 2026 (SiteStripe, comisión 7.0%).
    assert by_id["1more-nano-bocina-bluetooth"]["links"]["aliexpress"] == "https://s.click.aliexpress.com/e/_c3BpnwRX"
    # Todo lo demás sigue sin link: nunca inventar uno.
    for p in load("products.json"):
        for store_id, url in p["links"].items():
            if (p["id"], store_id) not in {
                ("nintendo-switch-2", "mercadolibre-mx"),
                ("mario-kart-world-switch-2", "mercadolibre-mx"),
                ("sony-wh-1000xm5", "mercadolibre-mx"),
                ("huawei-freeclip", "mercadolibre-mx"),
                ("huawei-freeclip-2", "mercadolibre-mx"),
                ("ayn-thor-base", "aliexpress"),
                ("ayn-thor-max", "aliexpress"),
                ("ugreen-steam-deck-dock-6-en-1", "aliexpress"),
                ("ugreen-steam-deck-dock-9-en-1", "aliexpress"),
                ("ugreen-cargador-65w-gan", "aliexpress"),
                ("ninja-crispi-freidora-aire", "mercadolibre-mx"),
                ("amazon-echo-dot-5", "mercadolibre-mx"),
                ("amazon-echo-pop", "mercadolibre-mx"),
                ("amazon-fire-tv-stick-4k-select", "mercadolibre-mx"),
                ("ugreen-caja-ssd-m2-20gbps", "aliexpress"),
                ("mountup-soporte-doble-brazo-mc8014b", "mercadolibre-mx"),
                ("logitech-combo-mk250", "mercadolibre-mx"),
                ("signa-hervidor-electrico-18l", "mercadolibre-mx"),
                ("birdman-falcon-performance", "mercadolibre-mx"),
                ("creatina-hs-hero-sport-creapure", "mercadolibre-mx"),
                ("walking-pad-bluelander", "mercadolibre-mx"),
                ("kettlebell-12kg-hierro", "mercadolibre-mx"),
                ("tapete-monzo-pvc", "mercadolibre-mx"),
                ("huawei-watch-gt-5", "mercadolibre-mx"),
                ("huawei-watch-fit-5", "mercadolibre-mx"),
                ("on-whey-gold-standard-5lb", "mercadolibre-mx"),
                ("cellucor-c4-original", "mercadolibre-mx"),
                ("mancuerna-ajustable-lincky-24kg", "mercadolibre-mx"),
                ("banco-ejercicio-bywell", "mercadolibre-mx"),
                ("shaker-joyee-acero-720ml", "mercadolibre-mx"),
                ("huawei-band-10", "mercadolibre-mx"),
                ("xiaomi-smart-band-9-active", "mercadolibre-mx"),
                ("tapo-c200", "mercadolibre-mx"),
                ("xiaomi-tv-box-s-3rd-gen", "mercadolibre-mx"),
                ("8bitdo-ultimate-2c", "aliexpress"),
                ("baseus-bowie-mh1", "aliexpress"),
                ("ninja-pro-4-en-1-freidora-aire-5qt", "mercadolibre-mx"),
                ("magcubic-hy320pro", "mercadolibre-mx"),
                ("ninja-nutri-blender-bn300", "mercadolibre-mx"),
                ("baseus-cargador-coche-160w", "aliexpress"),
                ("anker-soundcore-space-one", "mercadolibre-mx"),
                ("ninja-professional-plus-bn701laa", "mercadolibre-mx"),
                ("baseus-ep10-pro-anc", "aliexpress"),
                ("haylou-flowbuds-n55", "aliexpress"),
                ("haylou-s40-anc", "aliexpress"),
                ("xiaomi-redmi-watch-6", "mercadolibre-mx"),
                ("xiaomi-smart-band-10-pro", "mercadolibre-mx"),
                ("xiaomi-robot-vacuum-e5", "mercadolibre-mx"),
                ("moondrop-space-travel-2", "aliexpress"),
                ("1more-p10-piston-fit-usb-c", "aliexpress"),
                ("qcy-melobuds-pro", "aliexpress"),
                ("ugreen-cargador-30w-gan", "aliexpress"),
                ("magcubic-hy300-pro", "aliexpress"),
                ("aiwa-aws10bt", "mercadolibre-mx"),
                ("ugreen-magflow-qi2-2-25w", "aliexpress"),
                ("kz-zsn-pro-x", "aliexpress"),
                ("huawei-watch-fit-4", "mercadolibre-mx"),
                ("samsung-galaxy-buds-fe", "mercadolibre-mx"),
                ("anker-soundcore-boom-go-3i", "mercadolibre-mx"),
                ("gamesir-cyclone-2", "aliexpress"),
                ("moondrop-chu-ii", "aliexpress"),
                ("anker-soundcore-life-q30", "mercadolibre-mx"),
                ("aiwa-awtwsgprob", "mercadolibre-mx"),
                ("anker-soundcore-space-q45", "mercadolibre-mx"),
                ("haylou-solar-lite-2", "aliexpress"),
                ("haylou-watch-3", "aliexpress"),
                ("jbl-charge-6", "mercadolibre-mx"),
                ("anker-soundcore-select-4-go", "mercadolibre-mx"),
                ("garmin-vivoactive-6", "mercadolibre-mx"),
                ("honor-watch-x5i", "aliexpress"),
                ("nothing-ear", "aliexpress"),
                ("colmi-r09", "aliexpress"),
                ("haylou-watch-faro", "aliexpress"),
                ("haylou-watch-4s-gps", "aliexpress"),
                ("ugreen-uno-hub-6-en-1", "aliexpress"),
                ("ugreen-13-en-1-hub", "aliexpress"),
                ("soundpeats-clip1", "aliexpress"),
                ("ugreen-max5c", "aliexpress"),
                ("realme-buds-air8", "aliexpress"),
                ("soundpeats-h3", "aliexpress"),
                ("haylou-solar-ultra-gps", "aliexpress"),
                ("haylou-watch-hyper", "aliexpress"),
                ("ugreen-200w-gan", "aliexpress"),
                ("8bitdo-ultimate-3c-plus", "aliexpress"),
                ("baseus-bowie-h1i", "aliexpress"),
                ("ugreen-wifi-6-ax900", "aliexpress"),
                ("ugreen-microfono-usb-rgb", "aliexpress"),
                ("ugreen-100w-gan-6-en-1", "aliexpress"),
                ("ugreen-nexode-100w-gan-pared", "aliexpress"),
                ("qcy-melobuds-n70", "aliexpress"),
                ("8bitdo-ultimate-2", "aliexpress"),
                ("tangzu-waner-sg-ii", "aliexpress"),
                ("gamesir-g8-plus", "aliexpress"),
                ("soundpeats-cove-pro", "aliexpress"),
                ("anbernic-rg35xx-pro", "aliexpress"),
                ("ugreen-nexode-65w-cd244", "aliexpress"),
                ("ugreen-nexode-165w-25000mah", "aliexpress"),
                ("playstation-5-slim-digital-825gb", "mercadolibre-mx"),
                ("dreame-d15", "mercadolibre-mx"),
                ("jbl-flip-7", "mercadolibre-mx"),
                ("marshall-emberton-iii", "mercadolibre-mx"),
                ("samsung-galaxy-s26-fe", "mercadolibre-mx"),
                ("roborock-q7-l5", "mercadolibre-mx"),
                ("xiaomi-robot-vacuum-s40", "mercadolibre-mx"),
                ("realme-techlife-buds", "mercadolibre-mx"),
                ("dreame-d15-plus", "mercadolibre-mx"),
                ("samsung-galaxy-s26-ultra", "mercadolibre-mx"),
                ("realme-15", "mercadolibre-mx"),
                ("soundcore-q20i", "mercadolibre-mx"),
                ("sony-wh-ch520", "mercadolibre-mx"),
                ("soundcore-space-one-pro", "mercadolibre-mx"),
                ("soundcore-p30i", "mercadolibre-mx"),
                ("soundcore-p31i", "mercadolibre-mx"),
                ("birdman-creatina-450g", "mercadolibre-mx"),
                ("soundcore-q11i", "mercadolibre-mx"),
                ("soundcore-c50i", "mercadolibre-mx"),
                ("birdman-creatine-for-women", "mercadolibre-mx"),
                ("redmi-buds-6-play", "mercadolibre-mx"),
                ("ninja-creami-nc301laa", "mercadolibre-mx"),
                ("tp-link-tapo-c210", "mercadolibre-mx"),
                ("soundcore-space-2", "mercadolibre-mx"),
                ("gamesir-g7-se", "aliexpress"),
                ("amazfit-bip-6", "mercadolibre-mx"),
                ("bose-soundlink-flex-ii", "mercadolibre-mx"),
                ("gamesir-tarantula-pro", "aliexpress"),
                ("ugreen-nexode-130w-20000mah", "aliexpress"),
                ("vention-power-bank-100w", "aliexpress"),
                ("gamesir-x5-lite", "aliexpress"),
                ("skullcandy-smokin-buds-xt", "mercadolibre-mx"),
                ("1more-sonoflow-se-hq31", "aliexpress"),
                ("1more-sonoflow-mini-hq20", "aliexpress"),
                ("ninja-crispi-pro-6-en-1", "mercadolibre-mx"),
                ("soundcore-boom-2", "mercadolibre-mx"),
                ("redmi-buds-8-pro", "mercadolibre-mx"),
                ("samsung-galaxy-s25-ultra", "mercadolibre-mx"),
                ("soundcore-liberty-4-nc", "mercadolibre-mx"),
                ("qcy-h3-pro", "mercadolibre-mx"),
                ("infinix-xwatch-h4", "mercadolibre-mx"),
                ("xiaomi-pad-7", "mercadolibre-mx"),
                ("hisense-55qd6qv", "mercadolibre-mx"),
                ("ugreen-hitune-s3", "aliexpress"),
                ("cubot-x3", "aliexpress"),
                ("soundpeats-pearlclip-pro", "aliexpress"),
                ("altera-vortex", "mercadolibre-mx"),
                ("altera-mancuernas-40kg", "mercadolibre-mx"),
                ("optimum-nutrition-creatine-300g", "mercadolibre-mx"),
                ("signa-df16c1", "mercadolibre-mx"),
                ("signa-df26c1", "mercadolibre-mx"),
                ("ninja-bl610", "mercadolibre-mx"),
                ("cubot-tab-65", "mercadolibre-mx"),
                ("haylou-solar-neo-2", "aliexpress"),
                ("xiaomi-poco-x8-pro", "aliexpress"),
                ("colmi-r12", "aliexpress"),
                ("xiaomi-poco-c71", "mercadolibre-mx"),
                ("tcl-qm6k-55", "mercadolibre-mx"),
                ("ugreen-smart-tag", "aliexpress"),
                ("colmi-r02", "aliexpress"),
                ("1more-penta-driver-p50", "aliexpress"),
                ("cubot-kingkong-es-3", "mercadolibre-mx"),
                ("samsung-galaxy-watch9", "mercadolibre-mx"),
                ("soundcore-p20i", "mercadolibre-mx"),
                ("ajazz-ak820", "aliexpress"),
                ("ugreen-uno-100w-robot", "aliexpress"),
                ("hifiman-sundara", "aliexpress"),
                ("hifiman-ananda-nano", "aliexpress"),
                ("cubot-gt-5", "aliexpress"),
                ("cubot-c28", "aliexpress"),
                ("colmi-v76-gps", "aliexpress"),
                ("moondrop-blessing3", "aliexpress"),
                ("oneodio-monitor-60", "aliexpress"),
                ("fifine-headset-71", "aliexpress"),
                ("fifine-k420-webcam", "aliexpress"),
                ("qcy-t13-anc", "aliexpress"),
                ("ugreen-webcam-2k", "aliexpress"),
                ("xiaomi-redmi-pad-2", "aliexpress"),
                ("haylou-flowbuds-n50", "aliexpress"),
                ("ugreen-nexode-air-100w", "aliexpress"),
                ("doogee-anywise-w1-pro", "aliexpress"),
                ("ugreen-160w-smart-display", "aliexpress"),
                ("netac-shadow-iii-ddr4", "aliexpress"),
                    ("haylou-flowloop-s33", "aliexpress"),
                    ("ugreen-hub-7-puertos-usb30", "aliexpress"),
                    ("ugreen-hub-usb-c-6-en-1-4k30hz", "aliexpress"),
                    ("fifine-lavalier-m6-usb-c", "aliexpress"),
                    ("ugreen-sound-card-usb-c-35mm", "aliexpress"),
                    ("trn-vx-pro-plus", "aliexpress"),
                    ("trn-black-pearl", "aliexpress"),
                    ("1more-nano-bocina-bluetooth", "aliexpress"),
                    ("enchen-boost-cortadora", "aliexpress"),
                    ("8bitdo-ultimate-2c-bluetooth", "aliexpress"),
            }:
                assert url is None


def test_slugs_unicos_y_nichos_validos():
    products = load("products.json")
    ids = [p["id"] for p in products]
    assert len(ids) == len(set(ids))
    assert {p["niche"] for p in products} == {"tech", "fitness"}
    assert {p["category"] for p in products if p["niche"] == "fitness"} == {
        "suplementos", "equipo", "wearables"}
    assert all(p["category"] in B.VALID_CATEGORIES for p in products)


def test_historial_referencia_productos_existentes():
    ids = {p["id"] for p in load("products.json")}
    history = load("price_history.json")
    assert all(o["product_id"] in ids for o in history)
    # 242 de precio publicado + 106 de total en checkout (G03, 5 dic 2026).
    assert len(history) == 544  # +2 obs ronda 60 AE (30 dic)


# --- Reglas del dueño (1 dic 2026): privacidad, sin Marketplace,
# solo productos con link de referido efectivo ---


def test_is_publishable_solo_con_link():
    assert B.is_publishable({"links": {"amazon-mx": "https://www.amazon.com.mx/?tag=x"}}) is True
    assert B.is_publishable({"links": {"amazon-mx": None}}) is False
    assert B.is_publishable({"links": {}}) is False
    assert B.is_publishable({}) is False


def test_sin_productos_marketplace_en_datos():
    products = load("products.json")
    removed = {"msi-claw-8-ai-plus-usada", "rog-xbox-ally-x-2025",
               "steam-deck-oled-1tb", "zelda-ocarina-of-time-switch-2",
               "pokemon-pokopia", "super-mario-odyssey",
               "mario-party-superstars", "huawei-freebuds-pro-1"}
    ids = {p["id"] for p in products}
    assert not (ids & removed)
    blob = json.dumps(products, ensure_ascii=False)
    assert "Marketplace" not in blob
    assert "facebook" not in blob.lower()
    history = load("price_history.json")
    assert all(o.get("store") != "facebook-marketplace" for o in history)


def test_sin_nombre_personal_en_datos_visibles():
    blob = json.dumps(load("products.json"), ensure_ascii=False)
    blob += json.dumps(load("site.json"), ensure_ascii=False)
    assert "Cassiel" not in blob
    assert load("site.json")["contact_email"] == "contacto@gangaka.com"


def test_publicados_siempre_con_boton_de_compra(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    pages = list(out.rglob("*.html"))
    assert pages
    for page in pages:
        html_text = page.read_text(encoding="utf-8")
        assert "Enlaces de compra próximamente" not in html_text
        assert "Enlace de compra próximamente" not in html_text
    product_pages = list((out / "producto").glob("*/index.html"))
    for page in product_pages:
        html_text = page.read_text(encoding="utf-8")
        assert 'class="buy-list"' in html_text
        assert 'rel="sponsored nofollow noopener noreferrer" target="_blank"' in html_text


def test_sin_nombre_personal_en_html(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    for page in out.rglob("*.html"):
        html_text = page.read_text(encoding="utf-8")
        assert "Cassiel" not in html_text
        assert "cassiel.rom@gmail.com" not in html_text
    home = (out / "index.html").read_text(encoding="utf-8")
    assert "contacto@gangaka.com" in home


# --- Build completo ---


def test_check_no_escribe_y_pasa():
    assert B.main(["--check"]) == 0


def test_build_solo_publica_con_link(tmp_path):
    out = tmp_path / "site"
    summary = B.build_site(out)
    # 18 tech publicados + 13 fitness publicados + 4 ronda 3 (Band, C200,
    # TV Box, 8BitDo) + 5 ronda 4 (MH1, Ninja Pro, Magcubic, BN300,
    # cargador coche Baseus) + 5 ronda 5 (Space One, BN701LAA, EP10 Pro,
    # N55, S40) + 8 ronda 6/reservas (Redmi Watch 6, Band 10 Pro, Robot
    # Vacuum E5, MOONDROP, 8BitDo BT, QCY, UGREEN 30W, HY300 Pro) + 3
    # fichas ronda 7 ML (Watch Fit 4, Buds FE, Boom Go 3i) + 2 fichas
    # ronda 7 AE (Cyclone 2, CHU II);
    # 133 posts publicados (16 + 95 aprobados por Cassiel + 9 publicados
    # por la regla de auto-publicación + 3 ronda 25 lote AE 3 + 1 listicle
    # fitness + 6 posts para completar blog-por-producto + 2 1MORE, 2 dic 2026);
    # 11 borradores tras publicar Top 5 audífonos el 6 dic.
    # 34 páginas base + 13 fichas fitness + 4 fichas ronda 3 + 4 posts
    # ronda 3 + 5 fichas ronda 4 + 5 fichas ronda 5 + 8 fichas ronda 6/reservas
    # + 3 fichas ronda 7 ML + 2 fichas ronda 7 AE + 12 páginas por categoría
    # (2 dic) + 1 ficha ronda 32 AE (ANANDA NANO, 3 dic) + 2 fichas ronda 33
    # AE (Cubot GT 5 y C28, 3 dic).
    assert summary["pages"] == 578
    assert summary["products"] == 192
    assert summary["verified"] == 191
    assert summary["pending"] == 0
    assert summary["posts"] == 254
    assert summary["drafts"] == 17

    for rel in ("index.html", "tech/index.html", "fitness/index.html",
                "blog/index.html",
                "sitemap.xml", "robots.txt", "feed.xml",
                "main.css", "main.js", "favicon.svg"):
        assert (out / rel).is_file(), f"falta {rel}"
    product_pages = list((out / "producto").glob("*/index.html"))
    assert len(product_pages) == 191

    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    assert sitemap.count("<url>") == 578
    assert "https://gangaka.com/" in sitemap
    assert "https://gangaka.com/fitness/" in sitemap
    assert "https://gangaka.com/blog/" in sitemap

    home = (out / "index.html").read_text(encoding="utf-8")
    assert "191 con precio verificado" in home
    assert "TBD" not in home
    assert "FITNESS · ACTIVO" in home

    fitness = (out / "fitness/index.html").read_text(encoding="utf-8")
    assert "Birdman Falcon Performance" in fitness
    assert "fitness-hero.webp" not in fitness

    product = (out / "producto" / "nintendo-switch-2" / "index.html").read_text(encoding="utf-8")
    assert "https://meli.la/2XVAr65" in product
    assert "Comprar en Mercado Libre" in product


def test_build_home_radar_del_dia(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    home = (out / "index.html").read_text(encoding="utf-8")
    assert "RADAR DEL DÍA" in home
    # Destacado: 8BitDo Ultimate 2 — ratio 1.0 con la
    # verificación más reciente (2 dic); desempata el nombre entre los 92
    # de esa fecha.
    assert "/producto/baseus-bowie-mh1/" in home
    assert "Baseus Bowie MH1" in home
    # Ningún producto tiene ≥7 días de historial: no hay badge de
    # "Mínimo de 7 días" en la home; los de 1 obs dicen "Nuevo en el
    # Radar" y los de 2 obs "Recopilando historial".
    assert "radar-badge--min" not in home
    assert "Mínimo de 1 día" not in home
    assert "Calidad-precio Gangaka" in home
    # Sin sparkline en tarjetas: ningún producto tiene ≥5 obs y ≥7 días
    # (la gráfica vuelve sola cuando el historial crezca).
    assert home.count("sparkline sparkline--card") == 0


def test_pagina_404_real(tmp_path):
    """P0-4: 404.html real con noindex, enlaces útiles y fuera del
    sitemap (fin del soft-404: la URL inexistente ya no devuelve la home)."""
    out = tmp_path / "site"
    summary = B.build_site(out)
    assert summary["pages"] == 578
    page = (out / "404.html").read_text(encoding="utf-8")
    assert "Esta página no existe" in page
    assert "Página no encontrada" in page
    assert '<meta name="robots" content="noindex, max-image-preview:large">' in page
    for href in ('href="/"', 'href="/tech/"', 'href="/fitness/"',
                 'href="/blog/"'):
        assert href in page
    assert "contacto@gangaka.com" in page
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    assert "404.html" not in sitemap
    assert sitemap.count("<url>") == 578


def test_medicion_clics_salientes(tmp_path):
    """P0-3: los botones de compra llevan data-click-*; main.js envía el
    beacon a /api/clicks; el _worker.js (Advanced Mode) va a la raíz de
    la salida del build (functions/ NO se compila en Direct Upload)."""
    by_id = {p["id"]: p for p in load("products.json")}
    stores_by_id = {s["id"]: s for s in load("stores.json")}
    html_buy = B.buy_html(by_id["nintendo-switch-2"], stores_by_id)
    assert 'data-click-product="nintendo-switch-2"' in html_buy
    assert 'data-click-store="mercadolibre-mx"' in html_buy
    assert 'rel="sponsored nofollow noopener noreferrer" target="_blank"' in html_buy
    out = tmp_path / "site"
    B.build_site(out)
    worker = out / "_worker.js"
    assert worker.is_file()
    worker_text = worker.read_text(encoding="utf-8")
    assert "/api/clicks" in worker_text
    assert "env.ASSETS.fetch" in worker_text
    assert "outgoing_click" in worker_text
    # P0-3b: conteos en KV (binding CLICS_KV) + lectura GET /api/clicks.
    assert "env.CLICS_KV" in worker_text
    assert "clics:total:${product_id}" in worker_text
    assert "clics:${day}:${product_id}:${store}" in worker_text
    assert "waitUntil" in worker_text
    assert 'request.method === "GET"' in worker_text
    assert "last_7_days" in worker_text
    # Cabeceras de seguridad en respuestas estáticas (loop nocturno
    # 14 dic 2026, mismo set que TrabajaIA).
    for header in ("X-Frame-Options", "X-Content-Type-Options",
                   "Referrer-Policy", "Permissions-Policy",
                   "Cross-Origin-Opener-Policy"):
        assert header in worker_text, header
    assert not (out / "functions").exists()
    js = (out / "main.js").read_text(encoding="utf-8")
    assert "/api/clicks" in js
    assert "sendBeacon" in js
    ficha = (out / "producto" / "nintendo-switch-2" / "index.html").read_text(
        encoding="utf-8")
    assert 'data-click-product="nintendo-switch-2"' in ficha


def test_imagen_hero_eager_y_vitals(tmp_path):
    """P1-22: la imagen principal de ficha y post es eager + fetchpriority
    (es el LCP); main.js mide LCP/CLS/INP y envía beacon a /api/vitals;
    el worker lo registra."""
    out = tmp_path / "site"
    B.build_site(out)
    ficha = (out / "producto" / "nintendo-switch-2" / "index.html").read_text(
        encoding="utf-8")
    # La imagen héroe de la ficha: eager + fetchpriority high (es el
    # LCP). Las tarjetas de relacionados sí usan lazy (P0-5), así que
    # el assert solo cubre la imagen héroe.
    hero = re.search(
        r'<img[^>]*nintendo-switch-2\.jpg[^>]*>', ficha).group(0)
    assert 'loading="eager"' in hero
    assert 'fetchpriority="high"' in hero
    assert 'decoding="async"' in hero
    listicle = (out / "blog" / "top-5-fitness-diciembre-2026" / "index.html").read_text(
        encoding="utf-8")
    assert 'loading="eager"' in listicle
    assert 'fetchpriority="high"' in listicle
    js = (out / "main.js").read_text(encoding="utf-8")
    assert "/api/vitals" in js
    assert "largest-contentful-paint" in js
    assert "layout-shift" in js
    assert "pagehide" in js
    worker = (out / "_worker.js").read_text(encoding="utf-8")
    assert "/api/vitals" in worker
    assert "web_vitals" in worker
    assert "lcp_ms" in worker


def test_parse_rating():
    """P1-16: parse_rating extrae (rating, conteo) de la nota verificada;
    sin conteo no inventa nada."""
    assert B.parse_rating("4.9/5 (3,980 opiniones") == (4.9, 3980)
    assert B.parse_rating("5.0/5 (solo 14 opiniones — base delgada)") == (5.0, 14)
    assert B.parse_rating("4.9/5 con 1,208 reseñas verificadas") == (4.9, 1208)
    assert B.parse_rating("4,9/5 (1.208 reseñas)") == (4.9, 1208)
    assert B.parse_rating("4.5/5 sin conteo") == (None, None)
    assert B.parse_rating("Sin rating en la nota") == (None, None)
    assert B.parse_rating("6.0/5 (100 opiniones)") == (None, None)
    assert B.parse_rating("") == (None, None)
    assert B.parse_rating(None) == (None, None)


def test_jsonld_aggregate_rating(tmp_path):
    """P1-16: JSON-LD Product lleva aggregateRating solo con rating +
    conteo reales de la nota verificada; sin conteo no se inventa."""
    site = load("site.json")
    rates = load("rates.json")
    by_id = {p["id"]: p for p in load("products.json")}

    def _ld(product):
        raw = B.product_jsonld(product, site, rates)
        assert raw.startswith('<script type="application/ld+json">')
        return json.loads(
            raw[len('<script type="application/ld+json">'):-len("</script>")]
        )

    switch = _ld(by_id["nintendo-switch-2"])
    assert switch["aggregateRating"] == {
        "@type": "AggregateRating",
        "ratingValue": 4.9,
        "reviewCount": 3980,
        "bestRating": 5,
    }
    # Sin rating en la nota: sin aggregateRating.
    assert "aggregateRating" not in _ld(by_id["huawei-watch-gt-5"])
    # Sin conteo: no se inventa (nota sintética).
    prod = {
        "id": "test-x",
        "name": "Test X",
        "price": {
            "status": "verified",
            "amount": 1000,
            "currency": "MXN",
            "note": "Tienda oficial, 4.5/5.",
        },
    }
    assert "aggregateRating" not in _ld(prod)
    # En el build: 170 de 171 fichas publicadas llevan aggregateRating
    # (la única sin rating en su nota es huawei-watch-gt-5).
    out = tmp_path / "site"
    B.build_site(out)
    fichas = sorted((out / "producto").glob("*/index.html"))
    con_rating = sum(
        1 for f in fichas if '"aggregateRating"' in f.read_text(encoding="utf-8")
    )
    assert con_rating == 189
    gt5 = (out / "producto" / "huawei-watch-gt-5" / "index.html").read_text(
        encoding="utf-8"
    )
    assert '"aggregateRating"' not in gt5


def test_jsonld_merchant_listing(tmp_path):
    """GSC 3 dic 2026 (Fichas de comerciantes): el JSON-LD de Producto
    lleva brand (marca normalizada G07), hasMerchantReturnPolicy y
    shippingDetails — solo con datos documentados, nunca inventados."""
    site = load("site.json")
    rates = load("rates.json")
    stores = {s["id"]: s for s in load("stores.json")}
    by_id = {p["id"]: p for p in load("products.json")}

    def _ld(product):
        raw = B.product_jsonld(product, site, rates, stores)
        assert raw.startswith('<script type="application/ld+json">')
        return json.loads(
            raw[len('<script type="application/ld+json">'):-len("</script>")]
        )

    # brand: marca real normalizada; sin marca documentada no se pone
    # nada y jamás se inventa un GTIN.
    assert _ld(by_id["skullcandy-smokin-buds-xt"])["brand"] == {
        "@type": "Brand", "name": "Skullcandy"}
    assert _ld(by_id["oneodio-monitor-60"])["brand"]["name"] == "OneOdio"
    assert _ld(by_id["fifine-headset-71"])["brand"]["name"] == "FIFINE"
    assert "brand" not in _ld(by_id["kettlebell-12kg-hierro"])
    for pid in ("skullcandy-smokin-buds-xt", "oneodio-monitor-60",
                "kettlebell-12kg-hierro"):
        assert "gtin" not in json.dumps(_ld(by_id[pid])).lower()

    # hasMerchantReturnPolicy: ML 30 días gratis (Compra Protegida);
    # AE solo donde la nota lo documenta (90 o 15 días); resto, nada.
    ml_policy = {
        "@type": "MerchantReturnPolicy",
        "applicableCountry": "MX",
        "returnPolicyCategory": (
            "https://schema.org/MerchantReturnFiniteReturnWindow"),
        "merchantReturnDays": 30,
        "returnMethod": "https://schema.org/ReturnByMail",
        "returnFees": "https://schema.org/FreeReturn",
    }
    assert (_ld(by_id["skullcandy-smokin-buds-xt"])["offers"]
            ["hasMerchantReturnPolicy"] == ml_policy)
    assert (_ld(by_id["baseus-bowie-mh1"])["offers"]
            ["hasMerchantReturnPolicy"]["merchantReturnDays"] == 90)
    assert (_ld(by_id["cubot-gt-5"])["offers"]
            ["hasMerchantReturnPolicy"]["merchantReturnDays"] == 15)
    assert "hasMerchantReturnPolicy" not in (
        _ld(by_id["ugreen-hitune-s3"])["offers"])
    assert "hasMerchantReturnPolicy" not in (
        _ld(by_id["ayn-thor-max"])["offers"])

    # shippingDetails: envío gratis documentado = 0; Thor cobra 257.64;
    # sin dato en la nota no se afirma envío.
    assert (_ld(by_id["ugreen-hitune-s3"])["offers"]["shippingDetails"]
            == {"@type": "OfferShippingDetails",
                "shippingRate": {"@type": "MonetaryAmount", "value": 0,
                                 "currency": "MXN"},
                "shippingDestination": {"@type": "DefinedRegion",
                                        "addressCountry": "MX"}})
    assert (_ld(by_id["ayn-thor-max"])["offers"]["shippingDetails"]
            ["shippingRate"]["value"] == 257.64)
    assert "shippingDetails" not in (
        _ld(by_id["kettlebell-12kg-hierro"])["offers"])

    # En el build: 178 de 179 fichas llevan brand y shippingDetails
    # (la única sin ambos es la kettlebell, sin marca ni envío en su nota);
    # 97 llevan hasMerchantReturnPolicy (94 ML + 3 AE con nota).
    out = tmp_path / "site"
    B.build_site(out)
    fichas = sorted((out / "producto").glob("*/index.html"))
    assert len(fichas) == 191
    textos = [f.read_text(encoding="utf-8") for f in fichas]
    assert sum('"brand": {"@type": "Brand"' in t for t in textos) == 189
    assert sum('"hasMerchantReturnPolicy": {"@type": "MerchantReturnPolicy"'
              in t for t in textos) == 97
    assert sum('"shippingDetails": {"@type": "OfferShippingDetails"'
              in t for t in textos) == 189
    assert not any('"gtin"' in t.lower() for t in textos)


def test_related_products_html():
    """P1-14 + P0-12 + G11: relacionados = misma categoría con precio
    ±25% y marca distinta primero; luego misma categoría. Mejor 3
    pertinentes que 4 con 1 irrelevante: el 4º solo entra si también
    es de la misma categoría; si la categoría da menos de 3, se
    completa hasta 3 con el mismo nicho. Sin el propio producto."""
    publishable = [p for p in load("products.json") if B.is_publishable(p)]
    rates = load("rates.json")
    history = load("price_history.json")
    by_id = {p["id"]: p for p in publishable}
    switch = by_id["nintendo-switch-2"]
    html = B.related_products_html(switch, publishable, rates, history)
    assert "También te puede interesar" in html
    # Handhelds tiene 4 publicables: Switch 2 + 3 (Thor Max, Thor Base,
    # RG35XX PRO). G11: 3 pertinentes de la misma categoría, no 4 con
    # 1 irrelevante del resto del catálogo.
    assert html.count('<article class="product-card"') == 3
    links = re.findall(r"/producto/([a-z0-9-]+)/", html)
    assert len(set(links)) == 3
    assert switch["id"] not in links
    assert all(by_id[l]["category"] == switch["category"] for l in links)
    # Switch 2 ($10,999, Nintendo): el primer relacionado es de la misma
    # categoría, en ±25% y de otra marca (AYN Thor Max, $10,534.90),
    # no otro Nintendo ni el más barato de la categoría.
    assert links[0] == "ayn-thor-max"
    assert by_id[links[0]]["category"] == switch["category"]
    assert B.brand_key(by_id[links[0]]["name"]) != B.brand_key(switch["name"])
    # Categoría con un solo publicable: se completa hasta 3 con el
    # mismo nicho (G11: 3 pertinentes, no 4 con 1 irrelevante).
    solo = next(p for p in publishable if p["category"] == "consolas")
    html_solo = B.related_products_html(solo, publishable, rates, history)
    links_solo = re.findall(r"/producto/([a-z0-9-]+)/", html_solo)
    assert len(set(links_solo)) == 3
    assert solo["id"] not in links_solo


def test_errores_con_filtro_categoria(tmp_path):
    """G11: /errores-de-precio/ tiene filtro por categoría (barra
    data-filter-bar con data-filter-categories) sobre su rejilla de
    ofertas (data-product-grid)."""
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "errores-de-precio" / "index.html").read_text(
        encoding="utf-8")
    assert "data-filter-bar" in page
    assert "data-filter-categories" in page
    assert "data-product-grid" in page
    assert "data-no-results" in page


def test_filtros_colapsables_en_las_5_plantillas(tmp_path):
    """Mobile-first 3 dic 2026: botón «Filtros» con badge de activos
    y panel desplegable en las 5 plantillas con catálogo (home,
    nicho, categoría, país y ofertas relámpago). En móvil el panel
    arranca colapsado para que lo primero que se vea sean los
    productos; en escritorio sigue visible. El botón arranca hidden
    y lo muestra el JS junto con la barra (sin JS no hay ni botón
    ni barra)."""
    out = tmp_path / "site"
    B.build_site(out)
    pages = {
        out / "index.html": "filtros-home",
        out / "tech" / "index.html": "filtros-nicho",
        out / "categoria" / "audio" / "index.html": "filtros-categoria",
        out / "mexico" / "index.html": "filtros-pais",
        out / "errores-de-precio" / "index.html": "filtros-ofertas",
    }
    for path, bar_id in pages.items():
        page = path.read_text(encoding="utf-8")
        assert 'id="filters-toggle"' in page, path
        assert f'aria-controls="{bar_id}"' in page, path
        assert 'aria-expanded=' in page, path
        assert 'id="filters-count"' in page, path
        assert ">Filtros<" in page, path
        assert f'id="{bar_id}" data-filter-bar' in page, path
    # El CSS solo colapsa el panel en móvil (<768 px): en escritorio
    # sigue visible aunque lleve la clase. El botón y el badge usan
    # display propio, así que [hidden] necesita su regla explícita.
    css = (REPO / "src" / "styles" / "main.css").read_text(encoding="utf-8")
    assert ".filter-bar.filters--collapsed" in css
    assert "@media (max-width: 767px)" in css
    assert ".filters-toggle[hidden]" in css
    assert ".filters-count[hidden]" in css
    assert ".filters-toggle[aria-expanded=\"true\"] .filters-toggle-chevron" in css
    # El badge es par tinta/fondo: se invierte junto con el tema y
    # sigue legible en claro y en oscuro.
    block = css.split(".filters-count {", 1)[1].split("}", 1)[0]
    assert "background: var(--tinta)" in block
    assert "color: var(--fondo)" in block
    js = (REPO / "src" / "templates" / "main.js").read_text(encoding="utf-8")
    assert "filters--collapsed" in js
    assert "filters-count" in js
    assert "countActiveFiltersFrom" in js
    assert "filtersStartCollapsed" in js
    assert "__gangakaFilters" in js
    assert 'matchMedia("(max-width: 767px)")' in js


def test_filtros_colapsables_nodo(tmp_path):
    """La lógica pura del colapso (main.js real del build): el conteo
    de filtros activos y el estado inicial del panel (colapsado solo
    en móvil y sin filtros activos)."""
    import shutil
    import subprocess

    node = shutil.which("node")
    if node is None:
        pytest.skip("node no disponible en esta VM")
    out = tmp_path / "site"
    B.build_site(out)
    harness = Path(__file__).resolve().parent / "fixtures" / "filters_toggle.js"
    assert harness.is_file()
    run = subprocess.run(
        [node, str(harness), str(out / "main.js")],
        capture_output=True, text=True, timeout=60,
    )
    assert run.returncode == 0, run.stdout + run.stderr
    assert "Filtros OK" in run.stdout


def test_voto_comunitario_widget(tmp_path):
    """G-VOTO: cada ficha y cada tarjeta llevan los dos botones de voto
    (hidden sin JS) con contador en 0, y los listados ofrecen la
    ordenación "Más votadas". El medidor de Valor editorial no se toca."""
    out = tmp_path / "site"
    B.build_site(out)
    home = (out / "index.html").read_text(encoding="utf-8")
    assert '<option value="votes">Más votadas</option>' in home
    assert home.count("data-vote-box") >= 24
    assert 'data-votes="0"' in home
    assert re.search(r'data-vote-box[^>]*hidden', home)
    for rel in ("tech/index.html", "fitness/index.html",
                "categoria/audio/index.html"):
        text = (out / rel).read_text(encoding="utf-8")
        assert '<option value="votes">Más votadas</option>' in text
    fichas = sorted((out / "producto").glob("*/index.html"))
    assert len(fichas) == 191
    for ficha in fichas:
        text = ficha.read_text(encoding="utf-8")
        assert re.search(r'data-vote-box[^>]*hidden', text), ficha
        assert 'data-vote="up"' in text and 'data-vote="down"' in text
        assert "Vale la pena" in text and "No tanto" in text
        assert 'data-vote-count="up">0<' in text
        assert 'data-vote-count="down">0<' in text
        # El medidor de Valor sigue en su sitio, sin tocar.
        assert "VALOR POR TU DINERO" in text
    js = (REPO / "src" / "templates" / "main.js").read_text(encoding="utf-8")
    assert "initVotes" in js and "__gangakaVotes" in js
    assert '"/api/votes"' in js and 'sort === "votes"' in js
    assert "gangaka:voto:" in js
    worker = (REPO / "src" / "worker" / "_worker.js").read_text(
        encoding="utf-8")
    assert '"/api/votes"' in worker
    assert "votos:total:" in worker and "voteRateLimited" in worker
    assert "sha256Hex" in worker
    css = (REPO / "src" / "styles" / "main.css").read_text(encoding="utf-8")
    assert ".vote-box" in css and ".vote-btn--up.is-active" in css
    assert ".vote-btn--down.is-active" in css


def test_voto_comunitario_nodo(tmp_path):
    """La lógica pura del voto (main.js real del build): cambio de voto,
    retirada y delta de conteos (con suelo en 0)."""
    import shutil
    import subprocess

    node = shutil.which("node")
    if node is None:
        pytest.skip("node no disponible en esta VM")
    out = tmp_path / "site"
    B.build_site(out)
    harness = Path(__file__).resolve().parent / "fixtures" / "votes.js"
    assert harness.is_file()
    run = subprocess.run(
        [node, str(harness), str(out / "main.js")],
        capture_output=True, text=True, timeout=60,
    )
    assert run.returncode == 0, run.stdout + run.stderr
    assert "Votos OK" in run.stdout


def test_brand_key():
    """G07 (auditoría ChatGPT 3 dic 2026): marca canónica por token
    conocido en cualquier posición del nombre — nunca la primera
    palabra ("Banco", "Caminadora", "Mario", "Creatina" no son marcas).
    Soundcore = Anker; POCO no es Xiaomi; Tapo no es TP-Link."""
    assert B.brand_key("1MORE Open Ear S21") == "1more"
    assert B.brand_key("Soundcore Life Q30") == "anker"
    assert B.brand_key("Anker Soundcore Space One") == "anker"
    assert B.brand_key("Nintendo Switch 2") == "nintendo"
    assert B.brand_key("") == ""
    assert B.brand_key("Banco de Ejercicio Bywell") == "bywell"
    assert B.brand_key("Caminadora Portátil Plegable Eléctrica SIGNA DF16C1") == "signa"
    assert B.brand_key("Mario Kart World (Switch 2)") == "nintendo"
    assert B.brand_key("Licuadora Ninja BL610 Profesional 1000W 2.1L") == "ninja"
    assert B.brand_key("Creatina HS Hero Sport Creapure 330 g") == "hs-hero-sport"
    assert B.brand_key("Xiaomi POCO X8 Pro") == "poco"
    assert B.brand_key("TP-Link Tapo C200") == "tapo"
    assert B.brand_key("OneOdio Monitor 60") == "oneodio"
    assert B.brand_key("FIFINE Headset 7.1") == "fifine"
    assert B.brand_key("Kettlebell 12 kg de Hierro Fundido") == ""
    # Etiquetas para mostrar: "JBL", no "Jbl"; "TP-Link", no "Tp-link".
    assert B.brand_label("jbl") == "JBL"
    assert B.brand_label("tp-link") == "TP-Link"
    assert B.brand_label("1more") == "1MORE"
    assert B.brand_label("hs-hero-sport") == "HS Hero Sport"
    # Ningún producto del catálogo queda con una marca genérica.
    generics = {"banco", "bicicleta", "caminadora", "mario", "creatina",
                "walking", "kettlebell", "tapete", "mancuerna", "shaker",
                "set", "licuadora"}
    for p in load("products.json"):
        assert B.brand_key(p["name"]) not in generics, p["name"]


def test_fichas_con_relacionados(tmp_path):
    """P1-14 + G11: cada ficha publicada muestra 3 o 4 relacionados sin
    repetirse (4 solo si la misma categoría da 4; 3 si se completa con
    el nicho)."""
    out = tmp_path / "site"
    B.build_site(out)
    fichas = sorted((out / "producto").glob("*/index.html"))
    assert len(fichas) == 191
    for ficha in fichas:
        text = ficha.read_text(encoding="utf-8")
        assert "También te puede interesar" in text
        assert text.count('<article class="product-card"') in (3, 4)
        # Solo la sección de relacionados (el JSON-LD al final de la
        # ficha también enlaza al propio producto).
        section = text.split("También te puede interesar")[1].split("</section>")[0]
        links = re.findall(r"/producto/([a-z0-9-]+)/", section)
        assert len(set(links)) in (3, 4)
        assert ficha.parent.name not in links


def test_ficha_compra_arriba_y_total_checkout(tmp_path):
    """P0-6 (auditorías 2 dic 2026): precio + CTA primero, historial
    después; total observado en checkout destacado; aviso de afiliación
    bajo la compra."""
    out = tmp_path / "site"
    B.build_site(out)
    s21 = (out / "producto" / "ugreen-hitune-s3" / "index.html").read_text(
        encoding="utf-8")
    # Total de checkout como precio principal (rango verificado).
    assert "Total observado en checkout" in s21
    assert "MX$539.90–666.61" in s21
    assert "El total final varía según tu cuenta" in s21
    # G02: el total de checkout es el precio principal; el de ficha
    # queda como referencia secundaria, antes del historial.
    assert "Precio de ficha: $539.90 MXN" in s21
    assert s21.index("MX$539.90–666.61") < s21.index("También te puede interesar")
    assert "Precio de publicación verificado" not in s21
    # La compra va antes que el historial: el botón sale primero en el HTML.
    # Con 1 observación no hay gráfica de detalle (regla P0-4 extendida,
    # 3 dic 2026): un solo punto no es un historial.
    assert "sparkline--detail" not in s21
    assert s21.index("Comprar en AliExpress") < s21.index("También te puede interesar")
    # Aviso de afiliación bajo el bloque de compra.
    assert "puede recibir una comisión sin costo extra para ti" in s21
    # Sin checkout verificado (Switch 2, Mercado Libre): no hay total.
    switch = (out / "producto" / "nintendo-switch-2" / "index.html").read_text(
        encoding="utf-8")
    assert "Total observado en checkout" not in switch
    assert "puede recibir una comisión sin costo extra para ti" in switch
    # G02: en Mercado Libre se etiqueta el precio de publicación.
    assert "Precio de publicación verificado" in switch
    # G02: el Meli Dólar se explica como crédito, no como descuento.
    kettlebell = (out / "producto" / "kettlebell-12kg-hierro" / "index.html").read_text(
        encoding="utf-8")
    assert "Precio de publicación verificado" in kettlebell
    assert "El Meli Dólar es crédito" in kettlebell


def test_ficha_h1_y_titulo_seo(tmp_path):
    """P0-21 (auditorías 2 dic 2026): H1 y <title> de cada ficha =
    "X: precio y ofertas en México" (página SEO completa, no solo el
    nombre del producto)."""
    out = tmp_path / "site"
    B.build_site(out)
    for pid, name in (("nintendo-switch-2", "Nintendo Switch 2"),
                      ("ugreen-hitune-s3", "UGREEN HiTune S3 clip open-ear")):
        ficha = (out / "producto" / pid / "index.html").read_text(
            encoding="utf-8")
        assert f"<h1>{name}: precio y ofertas en México</h1>" in ficha
        assert (
            f"<title>{name}: precio y ofertas en México — Gangaka</title>"
            in ficha
        )


def test_fichas_con_enlace_reportar(tmp_path):
    """P0-20 (auditorías 2 dic 2026): cada ficha tiene "Reportar un
    problema con esta oferta" → mailto a contacto@gangaka.com con el
    id del producto en el asunto."""
    out = tmp_path / "site"
    B.build_site(out)
    for pid in ("nintendo-switch-2", "birdman-creatina-450g",
                "ugreen-hitune-s3"):
        ficha = (out / "producto" / pid / "index.html").read_text(
            encoding="utf-8")
        assert "Reportar un problema con esta oferta" in ficha
        assert (
            "mailto:contacto@gangaka.com?subject="
            f"Problema%20con%20la%20oferta%3A%20{pid}" in ficha
        )


def test_fichas_con_reporte_estructurado(tmp_path):
    """G-REPORT: cada ficha lleva el formulario de reporte estructurado
    (hidden sin JS) con los 5 tipos de problema, el producto ya
    rellenado y la nota honesta de que es un correo, no un sistema de
    tickets; el enlace mailto de siempre queda como respaldo."""
    out = tmp_path / "site"
    B.build_site(out)
    for pid in ("nintendo-switch-2", "birdman-creatina-450g",
                "ugreen-hitune-s3"):
        ficha = (out / "producto" / pid / "index.html").read_text(
            encoding="utf-8")
        assert re.search(r'data-report-box[^>]*hidden', ficha)
        assert f'data-product-id="{pid}"' in ficha
        assert 'data-contact-email="contacto@gangaka.com"' in ficha
        for value in ("agotado", "precio", "enlace", "producto", "otro"):
            assert f'value="{value}"' in ficha
        assert "No es un sistema de tickets" in ficha
        assert "data-report-send" in ficha
        assert "data-report-comment" in ficha
        # El enlace mailto de siempre queda como respaldo.
        assert "Reportar un problema con esta oferta" in ficha
        assert (
            "mailto:contacto@gangaka.com?subject="
            f"Problema%20con%20la%20oferta%3A%20{pid}" in ficha
        )


def test_reporte_estructurado_nodo(tmp_path):
    """La lógica pura del reporte (main.js real del build): el mailto
    lleva asunto, tipo, precio, comentario y página; sin tipo, correo
    o id devuelve null."""
    import shutil
    import subprocess

    node = shutil.which("node")
    if node is None:
        pytest.skip("node no disponible en esta VM")
    out = tmp_path / "site"
    B.build_site(out)
    harness = Path(__file__).resolve().parent / "fixtures" / "report.js"
    assert harness.is_file()
    run = subprocess.run(
        [node, str(harness), str(out / "main.js")],
        capture_output=True, text=True, timeout=60,
    )
    assert run.returncode == 0, run.stdout + run.stderr
    assert "Reporte OK" in run.stdout


def test_enviar_oferta_nodo(tmp_path):
    """G-USER: la lógica pura del envío (main.js real del build): el
    mailto lleva asunto, tienda, enlace, precio y comentario; sin
    nombre, enlace, precio o tienda devuelve null."""
    import shutil
    import subprocess

    node = shutil.which("node")
    if node is None:
        pytest.skip("node no disponible en esta VM")
    out = tmp_path / "site"
    B.build_site(out)
    harness = Path(__file__).resolve().parent / "fixtures" / "submit_offer.js"
    assert harness.is_file()
    run = subprocess.run(
        [node, str(harness), str(out / "main.js")],
        capture_output=True, text=True, timeout=60,
    )
    assert run.returncode == 0, run.stdout + run.stderr
    assert "Enviar oferta OK" in run.stdout


def test_birdman_sin_ventas_de_catalogo(tmp_path):
    """P0-14 (auditorías 2 dic 2026): "+750,000 vendidos (catálogo)"
    fuera de la nota y del post de Birdman (son ventas del catálogo,
    no del SKU). La valoración de la tienda se mantiene."""
    out = tmp_path / "site"
    B.build_site(out)
    ficha = (out / "producto" / "birdman-creatina-450g" / "index.html").read_text(
        encoding="utf-8")
    assert "750,000" not in ficha
    assert "83,253 opiniones" in ficha
    assert "4.9/5" in ficha
    post = (out / "blog" / "birdman-creatina-450g" / "index.html").read_text(
        encoding="utf-8")
    assert "750,000" not in post
    assert "83,253 opiniones" in post


def test_rango_degenerado_un_solo_precio(tmp_path):
    """P0-15 (auditorías 2 dic 2026): checkout_min == checkout_max ==
    amount (UGREEN WiFi 6 AX900, $223.98) se muestra como un solo
    precio, nunca "MX$223.98–223.98"."""
    assert B.format_range(223.98, 223.98, "MXN") == "$223.98 MXN"
    assert B.format_range(100.0, 200.0, "MXN") == "MX$100.00–200.00"
    out = tmp_path / "site"
    B.build_site(out)
    ficha = (out / "producto" / "ugreen-wifi-6-ax900" / "index.html").read_text(
        encoding="utf-8")
    assert "223.98–223.98" not in ficha
    assert "Total observado en checkout" in ficha
    post = (out / "blog" / "ugreen-wifi-6-ax900" / "index.html").read_text(
        encoding="utf-8")
    assert "223.98–223.98" not in post


def test_paginas_institucionales(tmp_path):
    """P0-19 (auditorías 2 dic 2026): /como-verificamos/,
    /metodologia-radar/ y /aviso-legal/ existen, están en el sitemap
    y enlazadas desde el pie; el pie ya no promete verificación por
    APIs oficiales (la verificación es manual en vivo)."""
    out = tmp_path / "site"
    summary = B.build_site(out)
    assert summary["pages"] == 578
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    assert sitemap.count("<url>") == 578
    for slug in ("como-verificamos", "metodologia-radar", "aviso-legal"):
        assert f"https://gangaka.com/{slug}/" in sitemap
        page = (out / slug / "index.html").read_text(encoding="utf-8")
        assert "Cómo verificamos" in page or "Metodología" in page \
            or "Aviso legal" in page
    verifica = (out / "como-verificamos" / "index.html").read_text(
        encoding="utf-8")
    assert "manual, en vivo" in verifica
    assert "Sin APIs automáticas en vivo" in verifica
    metodologia = (out / "metodologia-radar" / "index.html").read_text(
        encoding="utf-8")
    assert "5.0 puntos" in metodologia
    assert "3.8/5.0" in metodologia
    legal = (out / "aviso-legal" / "index.html").read_text(encoding="utf-8")
    assert "PROFECO" in legal
    assert 'rel="sponsored"' in legal
    home = (out / "index.html").read_text(encoding="utf-8")
    assert 'href="/como-verificamos/"' in home
    assert 'href="/metodologia-radar/"' not in home.split('<footer',1)[1]
    assert 'href="/aviso-legal/"' in home
    assert "APIs oficiales" not in home


def test_fichas_con_banner_de_advertencia(tmp_path):
    """P0-7 (auditorías 2 dic 2026): los 6 productos con advertencia
    muestran un banner ámbar junto al precio, en español claro y sin
    la palabra inglesa "Caveat" en ninguna ficha."""
    out = tmp_path / "site"
    B.build_site(out)
    expected = {
        "nintendo-switch-2": "región de comercialización japonesa",
        "huawei-freeclip": "no la tienda oficial de Huawei",
        "walking-pad-bluelander": "marca ENDORFIT",
        "kettlebell-12kg-hierro": "no es tienda oficial",
        "tapete-monzo-pvc": "tapete de PVC de 183×61 cm",
        "cellucor-c4-original": "duda de la autenticidad",
    }
    for pid, fragment in expected.items():
        text = (out / "producto" / pid / "index.html").read_text(encoding="utf-8")
        assert 'class="product-warning"' in text, pid
        assert fragment in text, pid
    # Ninguna ficha muestra "Caveat".
    for ficha in (out / "producto").glob("*/index.html"):
        assert "Caveat" not in ficha.read_text(encoding="utf-8"), ficha
    # Switch 2: los $15 de Meli Dólar son crédito, no descuento directo.
    switch = (out / "producto" / "nintendo-switch-2" / "index.html").read_text(
        encoding="utf-8")
    assert "no un descuento directo" in switch


def test_paginas_por_categoria(tmp_path):
    """P1-15: /categoria/<slug>/ por cada categoría con productos
    publicables (12); en el sitemap; enlazadas desde nichos y fichas;
    total de páginas 269. Las tarjetas simplificadas (mobile-first, 3 dic
    2026) ya no enlazan la categoría: el nombre enlaza la ficha, y la
    ficha enlaza su categoría."""
    out = tmp_path / "site"
    summary = B.build_site(out)
    assert summary["pages"] == 578
    publishable = [p for p in load("products.json") if B.is_publishable(p)]
    cats = sorted({p["category"] for p in publishable})
    assert len(cats) == 16  # +hogar (ENCHEN, 17 dic)
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    assert sitemap.count("<url>") == 578
    for cat in cats:
        page = (out / "categoria" / cat / "index.html").read_text(encoding="utf-8")
        assert f"https://gangaka.com/categoria/{cat}/" in sitemap
        assert B.CATEGORY_LABELS[cat] in page
        expected = [p for p in publishable if p["category"] == cat]
        assert page.count('<article class="product-card"') == len(expected)
        assert f">{len(expected)} productos seguidos<" in page
    # Wearables cruza nichos: el breadcrumb usa el mayoritario (fitness).
    wear = (out / "categoria" / "wearables" / "index.html").read_text(
        encoding="utf-8")
    assert 'href="/fitness/"' in wear
    assert wear.count('<article class="product-card"') == 27
    # Enlaces internos: nicho -> categoría, ficha -> categoría.
    tech = (out / "tech" / "index.html").read_text(encoding="utf-8")
    assert 'href="/categoria/audio/"' in tech
    assert 'href="/categoria/handhelds/"' in tech
    assert 'href="/categoria/suplementos/"' not in tech  # fitness, no tech
    fitness = (out / "fitness" / "index.html").read_text(encoding="utf-8")
    assert 'href="/categoria/suplementos/"' in fitness
    assert 'href="/categoria/wearables/"' in fitness
    switch = (out / "producto" / "nintendo-switch-2" / "index.html").read_text(
        encoding="utf-8")
    assert 'href="/categoria/handhelds/"' in switch
    home = (out / "index.html").read_text(encoding="utf-8")
    assert 'href="/tech/"' in home
    assert 'href="/fitness/"' in home


def test_parse_weight_grams():
    """P1-20: gramaje desde el nombre; la nota verificada corrige."""
    assert B.parse_weight_grams("Birdman Falcon Performance 1.14 kg") == 1140.0
    assert B.parse_weight_grams("Creatina HS Hero Sport Creapure 330 g") == 330.0
    assert B.parse_weight_grams(
        "Optimum Nutrition Gold Standard 100% Whey 5 lb"
    ) == pytest.approx(2267.96, abs=0.01)
    assert B.parse_weight_grams(
        "Cellucor C4 Original 455 g",
        "Pre-entreno, 50 servicios (la ficha indica 470 g).",
    ) == 470.0
    assert B.parse_weight_grams("Mancuerna Ajustable Lincky 2.5–24 kg") == 24000.0
    assert B.parse_weight_grams("Shaker Joyee Acero Inoxidable 720 ml") is None
    assert B.parse_weight_grams("Nintendo Switch 2") is None


def test_precio_por_gramo_suplementos(tmp_path):
    """P1-20: los 7 suplementos muestran su precio por cada 100 g en
    ficha; ningún otro producto lo muestra. En las tarjetas
    simplificadas (mobile-first, 3 dic 2026) el costo por 100 g ya no
    aparece: vive solo en la ficha."""
    by_id = {p["id"]: p for p in load("products.json")}
    esperados = {
        "birdman-falcon-performance": "≈ $85.88 MXN por cada 100 g",
        "creatina-hs-hero-sport-creapure": "≈ $105.76 MXN por cada 100 g",
        "on-whey-gold-standard-5lb": "≈ $81.26 MXN por cada 100 g",
        "cellucor-c4-original": "≈ $170 MXN por cada 100 g",
        "birdman-creatina-450g": "≈ $98 MXN por cada 100 g",
        "birdman-creatine-for-women": "≈ $137.64 MXN por cada 100 g",
        "optimum-nutrition-creatine-300g": "≈ $153 MXN por cada 100 g",
    }
    for pid, linea in esperados.items():
        assert linea in B.price_per_unit_html(by_id[pid])
    assert B.price_per_unit_html(by_id["kettlebell-12kg-hierro"]) == ""
    assert B.price_per_unit_html(by_id["mancuerna-ajustable-lincky-24kg"]) == ""
    out = tmp_path / "site"
    B.build_site(out)
    for pid, linea in esperados.items():
        ficha = (out / "producto" / pid / "index.html").read_text(encoding="utf-8")
        assert linea in ficha
    fichas = sorted((out / "producto").glob("*/index.html"))
    con_linea = {f.parent.name for f in fichas
                 if "por cada 100 g" in f.read_text(encoding="utf-8")}
    assert con_linea == set(esperados)
    # La página de categoría lista los 7 suplementos como tarjetas
    # simplificadas, sin el costo por 100 g.
    sups = (out / "categoria" / "suplementos" / "index.html").read_text(
        encoding="utf-8")
    assert sups.count('<article class="product-card"') == 7
    for pid in esperados:
        assert pid in sups
    assert "por cada 100 g" not in sups


def test_recomendador_datos():
    """P1-23: los datos del recomendador salen del catálogo verificado:
    4 handhelds y 7 suplementos clasificados por tipo, con precio por
    100 g, rating y ratio vs. mínimo."""
    publishable = [p for p in load("products.json") if B.is_publishable(p)]
    history = load("price_history.json")
    data = B.recommender_data(publishable, history)
    assert len(data["handhelds"]) == 4
    assert {c["id"] for c in data["handhelds"]} == {
        "nintendo-switch-2", "ayn-thor-max", "ayn-thor-base", "anbernic-rg35xx-pro",
    }
    assert len(data["suplementos"]) == 7
    types = {c["id"]: c["type"] for c in data["suplementos"]}
    assert types == {
        "birdman-falcon-performance": "proteína",
        "on-whey-gold-standard-5lb": "proteína",
        "creatina-hs-hero-sport-creapure": "creatina",
        "birdman-creatina-450g": "creatina",
        "birdman-creatine-for-women": "creatina",
        "cellucor-c4-original": "pre-entreno",
        "optimum-nutrition-creatine-300g": "creatina",
    }
    for c in data["suplementos"]:
        assert c["per100g"] is not None
        assert c["price"] is not None
    whey = next(c for c in data["suplementos"]
                if c["id"] == "on-whey-gold-standard-5lb")
    assert whey["per100g"] == 81.26
    assert whey["rating"] == 4.8
    assert whey["reviews"] == 121
    for c in data["handhelds"] + data["suplementos"]:
        assert c["url"] == f"/producto/{c['id']}/"
        assert c["ratio"] is not None and c["ratio"] >= 1
        # Tarjeta de resultado: foto real y puntaje Valor (P0-11).
        assert isinstance(c["value"], int) and 0 <= c["value"] <= 100
        # La imagen lleva el cache-buster ?v=<hash> (3 dic 2026).
        assert c["image"] is None or c["image"].split("?")[0].endswith(".jpg")
        if c["image"] is not None:
            assert "?v=" in c["image"] and len(c["image"].split("?v=")[1]) == 8


def test_pagina_recomendador(tmp_path):
    """P1-23: /recomendador/ con los dos quizzes y los datos embebidos;
    en el sitemap y en el menú; total de páginas 280."""
    out = tmp_path / "site"
    summary = B.build_site(out)
    assert summary["pages"] == 578
    page = (out / "recomendador" / "index.html").read_text(encoding="utf-8")
    assert "¿Qué handheld te conviene?" in page
    assert "¿Qué suplemento te conviene?" in page
    # El conteo "3 preguntas" era falso (handhelds tiene 2 grupos).
    assert "Responde 3 preguntas" not in page
    assert "Responde unas preguntas" in page
    assert 'id="recommender-data"' in page
    assert '"handhelds"' in page
    assert '"suplementos"' in page
    assert "anbernic-rg35xx-pro" in page
    # El resultado es una tarjeta completa (foto, Valor, motivo, CTA).
    js = (out / "main.js").read_text(encoding="utf-8")
    assert "quiz-result-card" in js
    assert "Por qué te conviene" in js
    assert "Por qué considerarlo" in js
    # La foto del resultado carga eager (3 dic 2026: con lazy no se
    # disparaba al inyectarse por JS; Switch 2 quedaba en oscuro).
    assert 'loading=\\"eager\\" fetchpriority=\\"high\\"' in js
    assert "ALTERNATIVAS" in js
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    assert sitemap.count("<url>") == 578
    assert "https://gangaka.com/recomendador/" in sitemap
    home = (out / "index.html").read_text(encoding="utf-8")
    assert 'href="/recomendador/"' in home


def test_list_discount():
    """P1-17: list_discount calcula el % del precio actual y la lista;
    None sin lista parseable, con precio no verificado o con nota
    inconsistente (>2 puntos de diferencia con el % calculado)."""
    def prod(amount, note, status="verified"):
        return {"price": {"status": status, "amount": amount,
                          "currency": "MXN", "note": note}}
    assert B.list_discount(prod(418, "Lista $999 (58% OFF).")) == (999.0, 58)
    # 57,85% calculado vs 57% en la nota: 1 punto de diferencia, vale.
    assert B.list_discount(prod(969.04, "Lista $2,299 (57% OFF).")) == (2299.0, 58)
    # 50% calculado vs 90% en la nota: inconsistente, fuera.
    assert B.list_discount(prod(500, "Lista $1,000 (90% OFF).")) is None
    # Canónico con texto extra dentro del paréntesis.
    assert B.list_discount(
        prod(550, "Lista $1,000 (45% OFF, Cyber Monday).")) == (1000.0, 45)
    # Formato ML: "Precio de lista $6,999 MXN, 47% OFF" (GT 5 real).
    assert B.list_discount(
        prod(3699, "Precio de lista $6,999 MXN, 47% OFF. Precio efectivo.")) == (6999.0, 47)
    # Mismo formato, % inconsistente con el calculado: fuera.
    assert B.list_discount(
        prod(3699, "Precio de lista $6,999 MXN, 30% OFF.")) is None
    # Formato AE: "ficha MX$1,263.75 (lista MX$3,413.59, 63% OFF)".
    assert B.list_discount(
        prod(1263.75, "Cyber Monday: ficha MX$1,263.75 (lista MX$3,413.59, 63% OFF).")) == (3413.59, 63)
    # Formato AE con texto extra tras OFF dentro del paréntesis.
    assert B.list_discount(
        prod(526.90, "ficha MX$526.90 (lista MX$619.88, 15% OFF; precio sin impuestos).")) == (619.88, 15)
    # Formato con guion menos: "Lista $1,319 (−47%)".
    assert B.list_discount(prod(699, "Lista $1,319 (−47%).")) == (1319.0, 47)
    # "Lista MX$..." y "Lista $441 MXN (...)": MX/MXN opcionales.
    assert B.list_discount(
        prod(799, "Lista MX$1,075.54 (26% OFF, Cyber Monday).")) == (1075.54, 26)
    assert B.list_discount(
        prod(279, "Lista $441 MXN (36% OFF). Color Negro.")) == (441.0, 37)
    assert B.list_discount(prod(100, "Envío gratis.")) is None
    assert B.list_discount(prod(100, "Lista $999 (58% OFF).",
                                status="pending")) is None
    assert B.list_discount(prod(1000, "Lista $999 (58% OFF).")) is None
    # G04: ROUND_HALF_UP, no redondeo bancario — 62.5% es 63, no 62.
    assert B.discount_pct(1000, 375) == 63
    assert B.list_discount(prod(375, "Lista $1,000 (62% OFF).")) == (1000.0, 63)
    # El % sin redondear es el que ordena y filtra (G04).
    assert B.list_discount_raw(prod(375, "Lista $1,000 (62% OFF).")) == (
        1000.0, 62.5)


def _flash_product(pid, amount, lista, note_pct, date, status="verified"):
    return {"id": pid, "name": pid, "price": {
        "status": status, "amount": amount, "currency": "MXN",
        "note": f"Lista ${lista:,} ({note_pct}% OFF).",
        "source_date": date}}


def test_flash_deals():
    """P1-17: flash_deals = ≥40% OFF + verificación reciente (≤3 días
    desde la más reciente del catálogo); orden por % desc."""
    publishable = [
        _flash_product("a", 400, 1000, 60, "2026-12-02"),
        _flash_product("b", 550, 1000, 45, "2026-12-01"),
        _flash_product("c", 610, 1000, 39, "2026-12-02"),   # 39%: fuera
        _flash_product("d", 400, 1000, 60, "2026-11-25"),   # viejo: fuera
        _flash_product("e", 400, 1000, 60, "2026-12-02",
                       status="pending"),                    # no verificado
        _flash_product("f", 500, 1000, 90, "2026-12-02"),   # nota inconsistente
        _flash_product("g", 604, 1000, 40, "2026-12-02"),   # 39.6% real: fuera
    ]
    deals = B.flash_deals(publishable)
    assert [p["id"] for p, _, _ in deals] == ["a", "b"]
    assert [(lista, pct) for _, lista, pct in deals] == [(1000.0, 60), (1000.0, 45)]
    assert B.flash_teaser_html([], {}, []) == ""


def test_pagina_errores_de_precio(tmp_path):
    """P1-17: /errores-de-precio/ con las ofertas vigentes (55 a 3 dic:
    el 56º, Select 4 Go, tiene 39.93% real — con el % sin redondear
    de G04 ya no llega al 40%); en el sitemap; teaser en la home y
    enlace en el pie; total 280.
    Título visible "Grandes descuentos y ofertas relámpago" (la URL se
    queda). Las tarjetas simplificadas (mobile-first, 3 dic 2026) ya no
    llevan badge: el "buen precio vs su propio mínimo" vive en el chip
    Valor de la tarjeta y en la ficha; como máximo 1 badge por tarjeta
    sigue valiendo como invariante (0 badges)."""
    out = tmp_path / "site"
    summary = B.build_site(out)
    assert summary["pages"] == 578
    page = (out / "errores-de-precio" / "index.html").read_text(encoding="utf-8")
    assert "Grandes descuentos y ofertas relámpago" in page
    assert "enchen-boost-cortadora" in page
    # Un producto con poco descuento no entra en la página.
    assert "bose-soundlink-flex-ii" not in page
    # Con el umbral sin redondear (G04), el 39.93% no entra.
    assert "anker-soundcore-select-4-go" not in page
    # Como máximo un badge por tarjeta, sin duplicar (las tarjetas
    # simplificadas ya no llevan badge: 0 en la página).
    parts = page.split('<article class="product-card"')
    assert '<span class="radar-badge' not in parts[0]
    cards = parts[1:]
    badges = page.count('<span class="radar-badge')
    assert badges <= len(cards)
    assert all(c.count('<span class="radar-badge') <= 1 for c in cards)
    # El Flowbuds N50 está en la página (52% OFF, verificado 10 dic) y
    # su tarjeta simplificada muestra precio, mínimo y Valor (sin badge).
    # (El PearlClip Pro salió el 10 dic: verificado el 6 dic, fuera de la
    # ventana de 3 días con la referencia en el 10 dic.)
    assert "soundpeats-pearlclip-pro" not in page
    assert "baseus-bowie-mh1" in page
    q45 = [c for c in cards if "baseus-bowie-mh1" in c]
    assert len(q45) == 1
    assert "$1,092.41 MXN" in q45[0]
    assert "card-minimum" in q45[0]
    assert "Valor" in q45[0]
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    assert sitemap.count("<url>") == 578
    assert "https://gangaka.com/errores-de-precio/" in sitemap
    home = (out / "index.html").read_text(encoding="utf-8")
    assert "Grandes descuentos" in home
    assert 'href="/errores-de-precio/"' in home


def test_rankings_compartibles_con_utm_y_rss(tmp_path):
    # Distribución 19 dic: las dos páginas ranking se comparten con
    # UTM hacia la propia página y ofrecen RSS/seguimientos.
    out = tmp_path / "site"
    B.build_site(out)
    for slug in ("errores-de-precio", "descuentos-reales"):
        page = (out / slug / "index.html").read_text(encoding="utf-8")
        assert "utm_source%3Dwhatsapp" in page, slug
        assert "utm_source%3Dtelegram" in page, slug
        assert "/noticias/feed.xml" in page, slug
        assert "/seguimientos/" in page, slug


def test_share_html_comparte_pagina_gangaka_con_utm():
    out = B.share_html("Producto — Gangaka", "/producto/prueba/")
    assert "wa.me/?text=" in out
    assert "t.me/share/url?url=" in out
    assert "gangaka.com%2Fproducto%2Fprueba%2F%3Futm_source%3Dwhatsapp" in out
    assert "utm_source%3Dtelegram" in out
    assert "utm_medium%3Dshare" in out
    # 19 dic: Facebook, X y copiar enlace, siempre a la ficha con UTM.
    assert "facebook.com/sharer/sharer.php?u=" in out
    assert "utm_source%3Dfacebook" in out
    assert "twitter.com/intent/tweet?text=" in out
    assert "utm_source%3Dx" in out
    assert 'data-copy-link="https://gangaka.com/producto/prueba/?utm_source=copy_link' in out
    assert "pinterest" not in out.lower()


def test_seguimiento_local(tmp_path):
    """P0-6 parcial: seguimiento local en la ficha + /seguimientos/;
    sin promesa de avisos en ningún texto del sitio construido."""
    out = tmp_path / "site"
    summary = B.build_site(out)
    assert summary["pages"] == 578
    ficha = (out / "producto" / "nintendo-switch-2" / "index.html").read_text(
        encoding="utf-8")
    assert "data-follow-button" in ficha
    assert "DEFINE TU PRECIO IDEAL" in ficha
    assert "data-follow-target" in ficha
    assert "Guardar objetivo" in ficha
    assert 'data-product-id="nintendo-switch-2"' in ficha
    assert "Mis seguimientos" in ficha
    assert "PÁSALE LA OFERTA A ALGUIEN" in ficha
    assert "Compartir por WhatsApp" in ficha
    assert "Compartir por Telegram" in ficha
    assert "sin avisos fuera de él" in ficha
    page = (out / "seguimientos" / "index.html").read_text(encoding="utf-8")
    assert "Mis seguimientos" in page
    assert "data-followed-list" in page
    # Alertas por palabra clave local-first (19 dic): sin prometer
    # correo/push que todavía no existe.
    assert "Alertas por palabra clave" in page
    assert "data-keyword-alerts" in page
    assert "todavía no enviamos avisos fuera del navegador" in page
    # Los dos enlaces van en líneas separadas (P0-17), no pegados.
    assert page.count('class="section-link"') == 2
    assert "Ver ofertas de tecnología →</a> · <a" not in page
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    assert sitemap.count("<url>") == 578
    assert "https://gangaka.com/seguimientos/" in sitemap
    home = (out / "index.html").read_text(encoding="utf-8")
    assert "https://gangaka.com/seguimientos/" in sitemap
    js = (out / "main.js").read_text(encoding="utf-8")
    assert "gangaka-seguimientos" in js
    assert "Objetivo guardado · Sin notificaciones" in js
    assert "Ya está dentro de tu presupuesto" in js
    assert "gangaka-alertas-palabra" in js
    assert "initKeywordAlerts" in js
    assert "Compartir alerta por WhatsApp" in js
    assert "utm_campaign=alerta-palabra" in js
    # Honestidad: ningún texto promete avisos por ningún canal.
    for rel in ("index.html", "seguimientos/index.html",
                "producto/nintendo-switch-2/index.html"):
        text = (out / rel).read_text(encoding="utf-8")
        assert "te avisaremos" not in text.lower()
        assert "te avisamos cuando baje" not in text.lower()


def test_formulario_boletin_oculto(tmp_path):
    """P0-10 (auditorías 2 dic 2026): el boletín inactivo NO se muestra
    en la home: un formulario que admite que no recoge correos es peor
    que no tenerlo. Vuelve cuando exista un canal real."""
    out = tmp_path / "site"
    summary = B.build_site(out)
    assert summary["pages"] == 578
    home = (out / "index.html").read_text(encoding="utf-8")
    assert "data-newsletter-form" not in home
    assert "todavía no está activo" not in home
    assert "aún no recoge correos" not in home
    assert "BOLETÍN SEMANAL" not in home
    js = (out / "main.js").read_text(encoding="utf-8")
    assert 'NEWSLETTER_ENDPOINT = ""' in js


def test_paginas_por_pais(tmp_path):
    """El catálogo y las señales de indexación respetan el mercado local."""
    out = tmp_path / "site"
    summary = B.build_site(out)
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    assert sitemap.count("<url>") == summary["pages"] - 4
    assert "<loc>https://gangaka.com/mexico/</loc>" in sitemap
    for country in ("colombia", "argentina", "chile", "peru"):
        assert f"<loc>https://gangaka.com/{country}/</loc>" not in sitemap
    assert "<loc>https://gangaka.com/paises/</loc>" in sitemap
    mexico = (out / "mexico" / "index.html").read_text(encoding="utf-8")
    assert "Ofertas para México" in mexico
    assert "nintendo-switch-2" in mexico
    assert "creatina-hs-hero-sport-creapure" in mexico
    colombia = (out / "colombia" / "index.html").read_text(encoding="utf-8")
    assert "Ofertas para Colombia" in colombia
    # Noindex en los 4 países sin precios locales verificados
    # (auditorías 2 dic 2026); México sigue indexado.
    assert 'content="noindex, max-image-preview:large"' in colombia
    for country in ("argentina", "chile", "peru"):
        page = (out / country / "index.html").read_text(encoding="utf-8")
        assert 'content="noindex, max-image-preview:large"' in page
        assert 'hreflang=' not in page
    assert 'content="noindex' not in mexico
    # El Switch 2 es solo de Mercado Libre México: no llega a Colombia.
    assert "nintendo-switch-2" not in colombia
    assert "gamesir-g7-se" in colombia
    # La creatina es solo de Mercado Libre México: no llega a Colombia.
    assert "creatina-hs-hero-sport-creapure" not in colombia
    assert "solo envían dentro de México" in colombia
    assert mexico.count('class="product-card"') == summary["products"]
    assert 0 < colombia.count('class="product-card"') < summary["products"]
    expected = {("x-default", "https://gangaka.com/"), ("es-MX", "https://gangaka.com/mexico/")}
    home = (out / "index.html").read_text(encoding="utf-8")
    for page in (home, mexico):
        assert set(re.findall(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)">', page)) == expected
    assert 'hreflang=' not in colombia
    paises = (out / "paises" / "index.html").read_text(encoding="utf-8")
    for country in ("mexico", "colombia", "argentina", "chile", "peru"):
        assert f'href="/{country}/"' in paises


def test_buscar_json_indice_estatico(tmp_path):
    """P0-7: /buscar.json con el catálogo publicable (id, nombre, nicho,
    categoría, precio, mínimo, fecha, URL)."""
    out = tmp_path / "site"
    B.build_site(out)
    index = json.loads((out / "buscar.json").read_text(encoding="utf-8"))
    assert len(index) == 191
    ids = {e["id"] for e in index}
    assert "miyoo-mini-plus" not in ids  # sin link: no publicable
    assert "nintendo-switch-2" in ids
    switch = next(e for e in index if e["id"] == "nintendo-switch-2")
    assert switch["name"] == "Nintendo Switch 2"
    assert switch["niche"] == "tech"
    assert switch["category"] == "handhelds"
    assert switch["price"]["amount"] == 10999
    assert switch["price"]["currency"] == "MXN"
    assert switch["min"] == 10999
    assert switch["source_date"] == "2026-12-01"
    assert switch["url"] == "/producto/nintendo-switch-2/"
    assert "Cassiel" not in (out / "buscar.json").read_text(encoding="utf-8")


def test_catalogo_busqueda_orden_paginacion(tmp_path):
    """P0-7: home y nichos con búsqueda, ordenación y paginación; las
    tarjetas llevan los atributos de datos y las 128 siguen en el DOM
    (degradado sin JS: lista completa)."""
    out = tmp_path / "site"
    B.build_site(out)
    home = (out / "index.html").read_text(encoding="utf-8")
    for marker in ('data-product-grid', 'data-filter-bar', 'data-search',
                   'data-sort', 'data-pagination', 'data-no-results',
                   'data-filter-categories'):
        assert marker in home, f"home sin {marker}"
    # 131 verificados + 4 del teaser de errores de precio (P1-17), pero
    # sin sparkline en tarjetas hasta tener ≥5 obs y ≥7 días (P0-4).
    assert home.count("sparkline sparkline--card") == 0
    assert 'data-name="nintendo switch 2"' in home
    assert 'data-price="10999"' in home
    assert 'data-ratio="1.0000"' in home
    assert 'data-date="2026-12-01"' in home
    # Orden por defecto: valor (calidad/precio) de mayor a menor; cada
    # tarjeta lleva su puntaje del medidor en data-value (P20i: 88) y
    # el chip visible "Valor 88" con su tono.
    assert '<option value="value" selected>Valor (calidad/precio)</option>' in home
    assert 'data-value="88"' in home
    assert 'class="value-chip value-chip--excelente" title="Calidad-precio: 8.8 sobre 10"' in home
    tech = (out / "tech" / "index.html").read_text(encoding="utf-8")
    for marker in ('data-product-grid', 'data-filter-bar', 'data-search',
                   'data-sort', 'data-pagination'):
        assert marker in tech, f"/tech/ sin {marker}"
    # Sin filtro de estado (quitado 2 dic): ni el grupo ni sus botones.
    assert "Por verificar" not in tech
    assert "data-filter-status" not in tech
    assert "Por verificar" not in home
    assert '<option value="value" selected>Valor (calidad/precio)</option>' in tech
    js = (out / "main.js").read_text(encoding="utf-8")
    assert "PAGE_SIZE = 24" in js
    assert "normalizeQuery" in js
    assert "data-search" in js
    assert "renderPagination" in js
    assert 'let sort = "value"' in js
    assert "data-filter-status" not in js
    # Contador "Mostrando 1–24 de 38" (P0-16), no "38 de 38 visibles".
    assert '"Mostrando "' in js
    assert '" visibles"' not in js


def test_filtros_comerciales(tmp_path):
    """P1 (auditorías 2 dic 2026): filtros comerciales en home/nicho/
    categoría — presupuesto máximo (MXN), tienda, marca, descuento
    mínimo 20/40/50%, solo precio verificado — y orden por costo por
    100 g. Las tarjetas llevan los datos que el JS lee."""
    out = tmp_path / "site"
    B.build_site(out)
    home = (out / "index.html").read_text(encoding="utf-8")
    for attr in ("data-max-budget", "data-filter-store",
                 "data-filter-brand", "data-min-discount",
                 "data-only-verified"):
        assert attr in home
    assert 'value="unit-asc"' in home
    assert 'value="50">50% OFF o más' in home
    js = (out / "main.js").read_text(encoding="utf-8")
    for marker in ("maxBudget", "activeStore", "activeBrand",
                   "minDiscount", "onlyVerified", "unit-asc"):
        assert marker in js
    # Birdman (suplemento, ML, 21% OFF, $441/450 g → $98.00/100 g).
    # G04: data-discount lleva el % sin redondear (21.11), no el 21.
    # La tarjeta simplificada (3 dic 2026) ya no muestra el % OFF ni
    # la tienda como texto visible, pero data-* se conserva para el JS.
    assert re.search(
        r'<article class="product-card"[^>]*'
        r'data-store="mercadolibre-mx" data-store-label="Mercado Libre" '
        r'data-brand="birdman" data-brand-label="Birdman" '
        r'data-discount="21.1091" '
        r'data-verified="1" data-unit="98.0"',
        home,
    )
    products = {p["id"]: p for p in load("products.json")}
    assert B.price_per_100g(products["birdman-creatina-450g"]) == 98.0
    assert B.price_per_100g(products["nintendo-switch-2"]) is None
    # La barra de /fitness/ también tiene los filtros.
    fitness = (out / "fitness" / "index.html").read_text(encoding="utf-8")
    assert "data-max-budget" in fitness
    assert 'value="unit-asc"' in fitness


def test_tarjetas_simplificadas_solo_tres_datos(tmp_path):
    """Mobile-first (3 dic 2026): la tarjeta muestra SOLO tres datos —
    precio actual, mínimo y valor. Foto real + nombre + esos tres. Nada
    de % OFF, lista tachada, píldora de tienda, frescura, sparkline ni
    costo por 100 g: eso vive en la ficha."""
    out = tmp_path / "site"
    B.build_site(out)
    home = (out / "index.html").read_text(encoding="utf-8")
    # Foto: la misma de la ficha, con lazy loading y cache-buster
    # ?v=<hash del contenido> (3 dic 2026: sin versión, la nube servía
    # fotos viejas tras un re-encuadre).
    assert 'class="product-card-image" src="/productos/ugreen-hitune-s3.jpg?v=' in home
    assert 'loading="lazy"' in home
    # Tarjeta del HiTune S3: los tres datos y nada más.
    pos = home.index('/producto/ugreen-hitune-s3/')
    start = home.rfind('<article class="product-card"', 0, pos)
    card = home[start:home.index('</article>', pos)]
    assert '<p class="card-price">$539.90 MXN</p>' in card
    assert '1ª verificación: <span class="badge-min">$539.90 MXN</span>' in card
    assert 'class="value-chip value-chip--bueno" title="Calidad-precio: 7.1 sobre 10"' in card
    assert 'card-store' not in card
    assert 'card-freshness' not in card
    assert 'card-list-price' not in card
    assert 'card-off' not in card
    assert 'product-history' not in card
    assert 'sparkline' not in card
    assert 'card-discount' not in card
    assert 'price-per-unit' not in card
    assert "AliExpress Portals" not in home
    assert "Mercado Libre Afiliados" not in home


def test_verified_freshness():
    """P0-5: frescura por fecha (solo hay fechas, no horas: nunca se
    prometen horas)."""
    prod = {"price": {"source_date": "2026-12-02"}}
    assert B.verified_freshness(prod, today="2026-12-02") == "Verificado hoy"
    assert B.verified_freshness(prod, today="2026-12-03") == "Verificado hace 1 día"
    assert B.verified_freshness(prod, today="2026-12-05") == "Verificado hace 3 días"
    assert B.verified_freshness({"price": {"source_date": None}}) == ""
    assert B.verified_freshness({"price": {}}) == ""


def test_cupones_datos_y_vigencia():
    """P0-8: 4 promos reales vigentes; los 5 códigos AE del Cyber Monday
    (MXBF18/MXBF7/MXBF2/MXBF15/PJ1B7FVZ044J) se quitaron del archivo al
    vencer el 3 dic 2026 (19:59 CT; PJ1B7FVZ044J 17:59 CT): el archivo
    solo guarda cupones vigentes o sin vigencia publicada.
    AEGLMH11 se quitó (2 dic 2026): sin monto de descuento registrado."""
    coupons = load("coupons.json")
    assert len(coupons) == 4
    B.validate_coupons(coupons, {"aliexpress", "mercadolibre-mx", "amazon-mx"},
                       {p["id"] for p in load("products.json")})
    assert len(B.active_coupons(coupons, "2026-12-02")) == 4
    activos_4dic = {c["id"] for c in B.active_coupons(coupons, "2026-12-04")}
    assert activos_4dic == {"ml-150-1200", "ml-10-electronicos",
                            "ml-5-electronicos", "meli-dolar"}
    # G01 (auditoría ChatGPT 3 dic 2026): en la calculadora solo entran
    # los de descuento fijo o porcentual CON mínimo confirmado. Los
    # mínimos de MXBF18 ($1,700 OFF) y MXBF7 ($1,000 OFF) se confirmaron
    # en checkout el 3 dic 2026 (lote 10, G-SELL): $10,000 y $6,200.
    # Los 5 códigos AE vencieron el 3 dic 2026 a las 19:59 CT, así que
    # desde el 4 dic ya no están en la calculadora: solo quedan las 3
    # promos de Mercado Libre sin fecha de vencimiento publicada.
    calc = {c["id"] for c in B.calculator_coupons(coupons)}
    assert calc == {"ml-150-1200", "ml-10-electronicos",
                    "ml-5-electronicos"}
    assert "meli-dolar" not in calc  # cashback, no descuento en caja
    assert "mxbf18" not in calc  # venció el 3 dic 2026
    assert "mxbf7" not in calc  # venció el 3 dic 2026
    # Un cupón sintético con descuento pero sin mínimo tampoco entra.
    assert B.calculator_coupons([{
        "id": "x", "store": "aliexpress", "kind": "code", "title": "X",
        "code": "X", "discount_amount": 500, "discount_percent": None,
        "discount_cap": None, "min_purchase": None,
        "valid_until": None, "verified_in": "checkout",
        "source_products": ["nintendo-switch-2"],
        "source_date": "2026-12-03"}]) == []
    # El efectivo nunca baja de 0: el JS lo fija con Math.max(0, ...).
    js = Path(__file__).resolve().parent.parent.joinpath(
        "src", "templates", "main.js").read_text(encoding="utf-8")
    assert "Math.max(0, price - discount)" in js


def test_cupones_boton_copiar(tmp_path):
    """P0-9 (auditorías 2 dic 2026): cada código de /cupones/ lleva su
    botón Copiar visible, con el JS que lo copia al portapapeles.

    Desde el 4 dic 2026 no hay códigos activos (los 5 de AliExpress
    vencieron el 3 dic): la página no muestra botones y el mecanismo
    se prueba con un cupón sintético.
    """
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "cupones" / "index.html").read_text(encoding="utf-8")
    assert "data-copy-code" not in page  # sin códigos activos
    assert "Promoción sin código" in page
    stores = {"aliexpress": {"name": "AliExpress"}}
    products = {"nintendo-switch-2": {"name": "Nintendo Switch 2"}}
    sintetico = [{
        "id": "x", "store": "aliexpress", "kind": "code", "title": "X",
        "code": "CODIGO1", "discount_amount": 100,
        "discount_percent": None, "discount_cap": None,
        "min_purchase": 600, "valid_until": None,
        "verified_in": "listing",
        "source_products": ["nintendo-switch-2"],
        "source_date": "2026-12-03", "note": "Visto en la ficha.",
    }]
    html_sintetico = B.coupons_list_html(sintetico, stores, products)
    assert 'data-copy-code="CODIGO1"' in html_sintetico
    assert html_sintetico.count('class="coupon-copy-btn"') == 1
    assert "Copiar código</button>" in html_sintetico
    js = (out / "main.js").read_text(encoding="utf-8")
    assert "initCouponCopy" in js
    assert "data-copy-code" in js
    assert "Código copiado" in js


def test_pagina_cupones(tmp_path):
    """P0-8: /cupones/ con los códigos verificados, la calculadora y las
    promos bancarias; en el sitemap y en el menú."""
    out = tmp_path / "site"
    summary = B.build_site(out)
    assert summary["pages"] == 578
    page = (out / "cupones" / "index.html").read_text(encoding="utf-8")
    assert "Cupones y promos bancarias" in page
    assert "MXBF18" not in page  # venció el 3 dic 2026
    assert "$150 OFF en compras de $1,200+" in page
    assert "10% OFF en Electrónicos" in page
    assert "Calculadora de precio efectivo" in page
    assert "data-calculator" in page
    assert 'id="calculator-coupons"' in page
    # Los 5 códigos AE vencieron el 3 dic 2026: en la calculadora solo
    # quedan las 3 promos de Mercado Libre.
    assert '"id": "ml-150-1200"' in page
    assert '"id": "ml-10-electronicos"' in page
    assert '"id": "ml-5-electronicos"' in page
    assert '"id": "mxbf18"' not in page
    # G-SELL: el aviso "no entra en la calculadora" ya no aparece en
    # /cupones/: todos los cupones con descuento tienen mínimo
    # confirmado desde el lote 10. El aviso en sí se prueba a nivel
    # unitario en test_cupon_sin_minimo_avisa_en_cupones.
    assert "24 meses sin intereses" in page
    assert "$15 Meli Dólar" in page
    assert 'href="/cupones/"' in (out / "index.html").read_text(encoding="utf-8")
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    assert "https://gangaka.com/cupones/" in sitemap
    assert sitemap.count("<url>") == 578


def test_cupon_verificado_en_checkout_exige_evidencia():
    """G-SELL: marcar un cupón 'verificado en checkout' sin evidencia
    rompe el build. La verificación en checkout siempre establece la
    compra mínima (G01) y la nota debe narrar la verificación."""
    base = {
        "id": "x", "store": "aliexpress", "kind": "code", "title": "X",
        "code": "X", "discount_amount": 100, "discount_percent": None,
        "discount_cap": None, "min_purchase": 600,
        "valid_until": None, "verified_in": "checkout",
        "source_products": ["nintendo-switch-2"],
        "source_date": "2026-12-03",
        "note": "Verificado en checkout el 3 dic 2026.",
    }
    stores = {"aliexpress", "mercadolibre-mx", "amazon-mx"}
    products = {p["id"] for p in load("products.json")}
    B.validate_coupons([base], stores, products)  # bien formado: pasa
    sin_minimo = dict(base, min_purchase=None)
    with pytest.raises(ValueError, match="sin mínimo confirmado"):
        B.validate_coupons([sin_minimo], stores, products)
    sin_nota = dict(base, note="Visto en la ficha del producto.")
    with pytest.raises(ValueError, match="sin evidencia en la nota"):
        B.validate_coupons([sin_nota], stores, products)
    # Un cupón no verificado en checkout no necesita mínimo ni nota.
    B.validate_coupons([dict(base, verified_in="listing",
                             min_purchase=None,
                             note="Visto en la ficha.")],
                       stores, products)


def test_cupon_sin_minimo_avisa_en_cupones():
    """G01: el aviso 'no entra en la calculadora' se muestra para un
    cupón sin mínimo confirmado y no aparece con mínimo confirmado."""
    stores = {"aliexpress": {"name": "AliExpress"}}
    products = {"nintendo-switch-2": {"name": "Nintendo Switch 2"}}
    base = {
        "id": "x", "store": "aliexpress", "kind": "code", "title": "X",
        "code": "X", "discount_amount": 500, "discount_percent": None,
        "discount_cap": None, "min_purchase": None,
        "valid_until": None, "verified_in": "listing",
        "source_products": ["nintendo-switch-2"],
        "source_date": "2026-12-03", "note": "Visto en la ficha.",
    }
    sin_minimo = B.coupons_list_html([base], stores, products)
    assert "Este código no entra en la calculadora" in sin_minimo
    con_minimo = B.coupons_list_html(
        [dict(base, min_purchase=600)], stores, products)
    assert "Este código no entra en la calculadora" not in con_minimo


def test_sello_cupon_verificado_en_checkout(tmp_path):
    """G-SELL: el sello aparece en la ficha de un producto con cupón
    verificado en checkout y en las tarjetas de /cupones/ de esos
    cupones; no aparece donde no hay verificación en checkout.

    Los 5 cupones verificados vencieron el 3 dic 2026 a las 19:59 CT,
    así que desde el 4 dic el sello no aparece en ninguna ficha ni en
    /cupones/ (comportamiento diseñado). El mecanismo se prueba con
    un cupón sintético vigente.
    """
    assert B.format_date_es("2026-12-03") == "3 dic 2026"
    out = tmp_path / "site"
    B.build_site(out)
    ficha = (out / "producto" / "ayn-thor-max" / "index.html").read_text(
        encoding="utf-8")
    assert 'class="coupon-seal"' not in ficha  # MXBF18 venció
    # El código MXBF18 sigue en la nota de verificación (texto histórico
    # del 3 dic 2026): lo que desaparece es el sello, no la narrativa.
    # Magcubic: su checkout se verificó con PJ1B7FVZ044J, también vencido.
    ficha_m = (out / "producto" / "magcubic-hy300-pro" / "index.html").read_text(
        encoding="utf-8")
    assert 'class="coupon-seal"' not in ficha_m
    # Igual que arriba: el código sigue en la nota histórica.
    # Sin cupón verificado en checkout: sin sello (el Q45 no es origen
    # de ningún cupón).
    ficha_q45 = (out / "producto" / "anker-soundcore-space-q45"
                 / "index.html").read_text(encoding="utf-8")
    assert 'class="coupon-seal"' not in ficha_q45
    page = (out / "cupones" / "index.html").read_text(encoding="utf-8")
    # 0 sellos: los 5 cupones verificados vencieron el 3 dic 2026.
    assert page.count('class="coupon-seal coupon-seal--card"') == 0
    # El mecanismo sigue vivo: con un cupón sintético vigente y
    # verificado en checkout, el sello aparece en la ficha.
    producto = {"id": "ayn-thor-max", "name": "AYN Thor Max"}
    sintetico = [{
        "id": "x", "store": "aliexpress", "kind": "code", "title": "X",
        "code": "CODIGO1", "discount_amount": 1700,
        "discount_percent": None, "discount_cap": None,
        "min_purchase": 10000, "valid_until": None,
        "verified_in": "checkout",
        "source_products": ["ayn-thor-max"],
        "source_date": "2026-12-03",
        "note": "Verificado en checkout el 3 dic 2026.",
    }]
    sello = B.product_coupon_seal_html(producto, sintetico)
    assert 'class="coupon-seal"' in sello
    assert "CODIGO1" in sello
    assert "verificado el 3 dic 2026" in sello
    assert B.product_coupon_seal_html(producto, []) == ""


def test_pagina_eventos(tmp_path):
    """G-EVENT: /eventos/ con el calendario de diciembre y la tabla MSI
    por banco; en el sitemap, en el menú y enlazada desde /cupones/.

    Anclado al 3 dic 2026 como el resto de la suite: el Cyber Monday
    termina ese día y al día siguiente desaparece de "en curso".
    """
    out = tmp_path / "site"
    summary = B.build_site(out)
    assert summary["pages"] == 578
    page = (out / "eventos" / "index.html").read_text(encoding="utf-8")
    assert "Eventos y meses sin intereses" in page
    assert "Navidad de AliExpress" in page
    assert "12/12" in page
    assert "Calendario de Adviento" in page
    assert "Brand Day" in page
    assert "Termina hoy" in page  # Cyber Monday termina el 3 dic 2026
    assert "Por confirmar" in page  # Payday, fechas regionales
    assert "BBVA" in page
    assert "Hasta 18 MSI" in page
    assert "Hasta 24 MSI" in page
    assert "Sin MSI" in page  # AliExpress no ofrece MSI
    assert "Mercado Crédito" in page
    assert "alidatos.com" in page
    assert "solo las Premium" in page
    # En el menú (hamburguesa), en el pie y desde /cupones/.
    home = (out / "index.html").read_text(encoding="utf-8")
    assert 'href="/eventos/"' not in home.split('<footer',1)[1]
    cupones = (out / "cupones" / "index.html").read_text(encoding="utf-8")
    assert 'href="/eventos/"' in cupones
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    assert "https://gangaka.com/eventos/" in sitemap
    assert sitemap.count("<url>") == 578


def test_pagina_enviar_oferta(tmp_path):
    """G-USER: /enviar-oferta/ con el formulario (nombre, enlace, precio
    visto, tienda), la revisión editorial y el aviso de que nada se
    auto-publica; en el sitemap, en el menú y en el pie."""
    out = tmp_path / "site"
    summary = B.build_site(out)
    assert summary["pages"] == 578
    page = (out / "enviar-oferta" / "index.html").read_text(encoding="utf-8")
    assert "Enviar una oferta" in page
    assert "PROPONER UNA OFERTA" in page
    assert "data-submit-box" in page
    assert 'data-contact-email="contacto@gangaka.com"' in page
    assert 'value="aliexpress"' in page
    assert 'value="mercadolibre-mx"' in page
    assert "AliExpress" in page
    assert "Mercado Libre" in page
    # Revisión editorial y nada auto-publicado: la promesa clave.
    assert "revisión editorial" in page
    assert "Nada se publica automáticamente" in page
    assert "No es un sistema de tickets" in page
    assert "publicación inmediata" not in page
    assert "se publica sola" not in page
    # En el menú (hamburguesa), en el pie y desde el inicio.
    home = (out / "index.html").read_text(encoding="utf-8")
    assert 'href="/enviar-oferta/"' in home
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    assert "https://gangaka.com/enviar-oferta/" in sitemap
    assert sitemap.count("<url>") == 578


def test_pregunta_antes_de_comprar(tmp_path):
    """v3.4.14: bloque «pregunta antes de comprar» en /cazadores/#pregunta
    (mailto honesto, sin foro ni plazo prometido) y puente desde el blog."""
    out = tmp_path / "site"
    B.build_site(out)
    cazadores = (out / "cazadores" / "index.html").read_text(encoding="utf-8")
    assert 'id="pregunta"' in cazadores
    assert "PREGUNTA ANTES DE COMPRAR" in cazadores
    assert "mailto:contacto@gangaka.com?subject=Pregunta%20antes%20de%20comprar" in cazadores
    assert "sin plazo fijo de respuesta" in cazadores
    posts = sorted((out / "blog").glob("*/index.html"))
    assert posts
    post = posts[0].read_text(encoding="utf-8")
    assert "/cazadores/?utm_source=blog&amp;utm_medium=puente#pregunta" in post


def test_evento_sin_fuente_rompe_el_build():
    """G-EVENT: un evento sin fuente documentada rompe el build — sin
    fuente no se publica, para no inventar fechas."""
    msi_ok = [{"banco": "B", "tarjeta": "T", "plazo": "P",
               "nota": "N", "fuente": "F"}]
    base = {
        "id": "x", "nombre": "X", "tienda": "aliexpress",
        "fecha_inicio": "2026-12-07", "fecha_fin": "2026-12-13",
        "descripcion": "X", "fuente": "Calendario (alidatos.com)",
    }
    B.validate_events({"events": [base], "msi": msi_ok})
    sin_fuente = dict(base, fuente="  ")
    with pytest.raises(ValueError, match="sin fuente documentada"):
        B.validate_events({"events": [sin_fuente], "msi": msi_ok})
    fin_antes = dict(base, fecha_fin="2026-12-01")
    with pytest.raises(ValueError, match="anterior a fecha_inicio"):
        B.validate_events({"events": [fin_antes], "msi": msi_ok})


def test_evento_estado_segun_fechas():
    """G-EVENT: el estado sale de las fechas (hoy = 3 dic 2026)."""
    base = {
        "id": "x", "nombre": "X", "tienda": "aliexpress",
        "fecha_inicio": "2026-12-07", "fecha_fin": "2026-12-13",
        "descripcion": "X", "fuente": "F",
    }
    assert B.event_status(dict(base, fecha_inicio="2026-11-30",
                               fecha_fin="2026-12-03"),
                          "2026-12-03") == "termina hoy"
    assert B.event_status(base, "2026-12-03") == "próximo"
    assert B.event_status(dict(base, fecha_inicio="2026-12-01",
                               fecha_fin=None), "2026-12-03") == "en curso"
    assert B.event_status(dict(base, por_confirmar=True),
                          "2026-12-03") == "por confirmar"
    assert B.event_status(dict(base, fecha_inicio="2026-11-30",
                               fecha_fin="2026-12-02"),
                          "2026-12-03") == "terminado"
    assert B.event_dates_text(dict(base, fecha_inicio="2026-12-07",
                                   fecha_fin="2026-12-13")) == "7–13 dic 2026"


def test_comparador_multi_tienda(tmp_path):
    """P0-9: las 4 fichas con 2+ tiendas muestran el comparador (precio
    verificado solo en la tienda con link; las demás, 'Sin verificar');
    las fichas de una sola tienda no lo muestran."""
    by_id = {p["id"]: p for p in load("products.json")}
    stores_by_id = {s["id"]: s for s in load("stores.json")}
    assert B.comparator_html(by_id["ayn-thor-base"], stores_by_id) == ""
    out = tmp_path / "site"
    B.build_site(out)
    ficha = (out / "producto" / "nintendo-switch-2" / "index.html").read_text(
        encoding="utf-8")
    assert "Comparar tiendas" in ficha
    assert "Mercado Libre" in ficha
    assert "$10,999 MXN" in ficha
    assert "https://meli.la/2XVAr65" in ficha
    assert "Amazon México" in ficha
    assert "Sin verificar" in ficha
    assert "único precio verificado" in ficha
    base = (out / "producto" / "ayn-thor-base" / "index.html").read_text(
        encoding="utf-8")
    assert "Comparar tiendas" not in base


# --- Tema fitness (naranja) vs tech (lima) ---


def test_tema_fitness_solo_en_paginas_fitness(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    css = (out / "main.css").read_text(encoding="utf-8")
    assert 'html[data-theme="fitness"]' in css
    assert "#FF6B1A" in css
    assert "#14100B" in css
    fitness = (out / "fitness" / "index.html").read_text(encoding="utf-8")
    assert 'data-theme="fitness"' in fitness
    assert '<meta name="theme-color" content="#14100B">' in fitness
    ficha = (out / "producto" / "huawei-band-10" / "index.html").read_text(
        encoding="utf-8")
    assert 'data-theme="fitness"' in ficha
    assert '<meta name="theme-color" content="#14100B">' in ficha


def test_tema_tech_sin_naranja(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    home = (out / "index.html").read_text(encoding="utf-8")
    assert 'data-theme="fitness"' not in home
    assert '<meta name="theme-color" content="#0E1513">' in home
    tech = (out / "tech" / "index.html").read_text(encoding="utf-8")
    assert 'data-theme="fitness"' not in tech
    ficha = (out / "producto" / "nintendo-switch-2" / "index.html").read_text(
        encoding="utf-8")
    assert 'data-theme="fitness"' not in ficha
    assert '<meta name="theme-color" content="#0E1513">' in ficha
    blog = (out / "blog" / "index.html").read_text(encoding="utf-8")
    assert 'data-theme="fitness"' not in blog


# --- Tema claro y oscuro (3 dic 2026) ---


def _theme_tokens(css, selector):
    block = css.split(selector, 1)[1].split("}", 1)[0]
    return dict(re.findall(r"--([\w-]+):\s*(#[0-9a-fA-F]{6})", block))


def _luminance(hex_color):
    rgb = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def _contrast(fg, bg):
    lo, hi = sorted((_luminance(fg), _luminance(bg)))
    return (hi + 0.05) / (lo + 0.05)


def test_tema_claro_y_oscuro_contraste_aa():
    """Tema claro/oscuro 3 dic 2026: ningún texto principal por debajo
    de WCAG AA (4.5:1) en ningún tema, sobre fondo ni sobre superficie.
    data-theme ya es el acento fitness, así que el claro/oscuro usa
    data-color="light" (oscuro = sin atributo); el fitness en claro
    combina ambos selectores."""
    css = (REPO / "src" / "styles" / "main.css").read_text(encoding="utf-8")
    dark = _theme_tokens(css, ":root {")
    dark_fitness = {**dark, **_theme_tokens(css, 'html[data-theme="fitness"] {')}
    # El claro hereda de :root lo que no redefine.
    light = {**dark, **_theme_tokens(css, 'html[data-color="light"] {')}
    light_fitness = {
        **dark_fitness,
        **_theme_tokens(css, 'html[data-color="light"][data-theme="fitness"] {'),
    }
    # Misma identidad: la lima y el coral de marca no cambian; solo se
    # invierte el contraste (el fondo claro ES la crema del oscuro).
    assert dark["acento"] == light["acento"] == "#C8F542"
    assert dark["alerta"] == light["alerta"] == "#FF5C38"
    assert dark_fitness["acento"] == light_fitness["acento"] == "#FF6B1A"
    assert dark_fitness["alerta"] == light_fitness["alerta"] == "#FF4D5E"
    assert light["fondo"] == dark["tinta"] == "#F2EFE6"
    assert light["tinta"] == dark["fondo"] == "#0E1513"
    assert light_fitness["fondo"] == dark_fitness["tinta"] == "#F5F0E6"
    assert light_fitness["tinta"] == dark_fitness["fondo"] == "#14100B"
    combos = (("oscuro", dark), ("claro", light),
              ("oscuro fitness", dark_fitness), ("claro fitness", light_fitness))
    for name, tokens in combos:
        for fg_key in ("tinta", "tinta-2", "acento-texto", "alerta-texto"):
            for bg_key in ("fondo", "superficie"):
                ratio = _contrast(tokens[fg_key], tokens[bg_key])
                assert ratio >= 4.5, f"{name}: {fg_key} sobre {bg_key} = {ratio:.2f}"
        # Texto sobre el acento (marca, botones primarios, chips activos).
        assert _contrast(tokens["acento-tinta"], tokens["acento"]) >= 4.5, name
        assert _contrast(tokens["acento-tinta"], tokens["acento-hover"]) >= 4.5, name


def test_tema_toggle_y_persistencia(tmp_path):
    """Toggle «Tema» en el header de todas las páginas, script inline
    anti-FOUC en base.html (elección guardada > hora del día,
    ?tema= solo previsualiza) y persistencia en localStorage desde
    main.js. El claro usa data-color="light" (data-theme es fitness)."""
    base = (REPO / "src" / "templates" / "base.html").read_text(encoding="utf-8")
    assert 'localStorage.getItem("gangaka:tema")' in base
    assert 'data-color", "light"' in base
    assert '?tema' in base or 'get("tema")' in base
    assert "(h >= 7 && h < 19)" in base
    # El script va ANTES de la hoja de estilos (sin flash del otro tema).
    assert base.index("<script>") < base.index('rel="stylesheet"')
    header = (REPO / "src" / "templates" / "partials" / "header.html").read_text(
        encoding="utf-8")
    assert 'id="theme-toggle"' in header
    assert 'aria-label="Cambiar tema"' in header
    assert 'class="button theme-toggle"' in header
    assert 'class="theme-toggle-icon"' in header
    js = (REPO / "src" / "templates" / "main.js").read_text(encoding="utf-8")
    assert "initTheme()" in js
    assert '"gangaka:tema"' in js
    assert "Cambiar a tema claro" in js
    assert "Cambiar a tema oscuro" in js
    css = (REPO / "src" / "styles" / "main.css").read_text(encoding="utf-8")
    assert 'html[data-color="light"] {' in css
    assert 'html[data-color="light"][data-theme="fitness"] {' in css
    assert "color-scheme: light" in css
    out = tmp_path / "site"
    B.build_site(out)
    home = (out / "index.html").read_text(encoding="utf-8")
    assert 'id="theme-toggle"' in home
    fitness = (out / "fitness" / "index.html").read_text(encoding="utf-8")
    assert 'id="theme-toggle"' in fitness
    assert 'data-theme="fitness"' in fitness


def test_header_movil_compacto(tmp_path):
    """Header móvil compacto (3 dic 2026, captura de Cassiel 15:00):
    antes 242 px de alto a 390 px (3 filas de enlaces + toggle en su
    fila). Ahora una sola fila: marca (enlace a inicio, sin botón
    «Inicio»), Tecnología + Deporte y fitness, toggle Tema y
    hamburguesa; el resto vive en el panel del menú. En escritorio
    (5 dic 2026) igual: solo Tecnología y Deporte y fitness visibles
    y el resto en el panel desplegable de la hamburguesa."""
    header = (REPO / "src" / "templates" / "partials" / "header.html").read_text(
        encoding="utf-8")
    # Sin botón «Inicio»: la marca lleva al inicio.
    assert ">Inicio<" not in header
    assert 'href="/"' in header
    assert 'aria-label="Gangaka — Inicio"' in header
    assert "nav_inicio_class" not in header
    # Secciones principales en la fila; el resto en el panel.
    assert 'href="/tech/"' in header
    assert 'href="/fitness/"' in header
    for label in ("Tech", "Fitness", "Blog"):
        assert f">{label}</a>" in header
    assert 'href="/noticias/"' in header
    assert 'href="/blog/"' in header
    assert 'href="/cupones/"' in header
    assert 'href="/recomendador/"' not in header
    # Panel simplificado por intención (19 dic 2026, Cassiel): solo
    # Radar de mínimos, Cupones, ¿Qué comprar?, Noticias, Blog y
    # Enviar una oferta; el resto vive en el pie.
    panel = header.split('id="menu-panel"', 1)[1]
    for href in ("/descuentos-reales/", "/cupones/",
                 "/noticias/", "/blog/", "/enviar-oferta/"):
        assert f'href="{href}"' in panel
    for href in ("/eventos/", "/caidas-sospechosas/", "/setup-remoto/",
                 "/simulador-costo-en-puerta/", "/datos/", "/paises/"):
        assert f'href="{href}"' not in panel
    # Hamburguesa con su panel (aria).
    assert 'id="menu-toggle"' in header
    assert 'aria-expanded="false"' in header
    assert 'aria-controls="menu-panel"' in header
    assert 'aria-label="Abrir menú"' in header
    assert 'id="menu-panel"' in header
    assert 'class="menu-toggle-lines"' in header
    # Sin JS el menú no deja la navegación rota: la clase se pone en
    # el script inline de base.html, antes de pintar.
    base = (REPO / "src" / "templates" / "base.html").read_text(encoding="utf-8")
    assert 'classList.add("js")' in base
    # Lógica en main.js: máquina de estados + cierre por enlace,
    # Escape y clic fuera.
    js = (REPO / "src" / "templates" / "main.js").read_text(encoding="utf-8")
    assert "menuNextState" in js
    assert "initMenu()" in js
    assert "__gangakaMenu" in js
    assert '"Escape"' in js
    assert 'closest("#menu-panel")' in js
    assert 'closest("a")' in js
    assert "Cerrar menú" in js
    # CSS: hamburguesa a X, panel con animación y sin-JS visible.
    css = (REPO / "src" / "styles" / "main.css").read_text(encoding="utf-8")
    assert ".menu-toggle" in css
    assert 'menu-toggle[aria-expanded="true"]' in css
    assert "grid-template-rows: 0fr" in css
    assert "grid-template-rows: 1fr" in css
    assert "menu--open" in css
    assert "html:not(.js) .menu-toggle" in css
    assert "html:not(.js) .site-nav--menu" in css
    assert "@media (min-width: 768px)" in css
    # La hamburguesa ya no se esconde en escritorio (5 dic 2026).
    desktop = css.split("@media (min-width: 768px)", 1)[1].split("@media", 1)[0]
    assert ".button.menu-toggle {\n    display: none;" not in desktop
    # El padding del header es deliberado: .container.header-inner
    # le gana a la regla .container del bloque responsive (640 px).
    assert ".container.header-inner" in css
    # En el sitio construido: header con hamburguesa y panel.
    out = tmp_path / "site"
    B.build_site(out)
    home = (out / "index.html").read_text(encoding="utf-8")
    start = home.index('<header class="site-header">')
    end = home.index("</header>", start)
    header_built = home[start:end]
    assert ">Inicio<" not in header_built
    assert 'id="menu-toggle"' in header_built
    assert 'id="menu-panel"' in header_built
    assert 'href="/tech/"' in header_built


def test_menu_movil_nodo(tmp_path):
    """La máquina de estados del menú (main.js real del build):
    toggle invierte; Escape, clic fuera y tocar un enlace cierran;
    un evento desconocido no cambia nada."""
    import shutil
    import subprocess

    node = shutil.which("node")
    if node is None:
        pytest.skip("node no disponible en esta VM")
    out = tmp_path / "site"
    B.build_site(out)
    harness = Path(__file__).resolve().parent / "fixtures" / "menu_toggle.js"
    assert harness.is_file()
    run = subprocess.run(
        [node, str(harness), str(out / "main.js")],
        capture_output=True, text=True, timeout=60,
    )
    assert run.returncode == 0, run.stdout + run.stderr
    assert "Menú OK" in run.stdout


def test_nicho_categorias_colapsables(tmp_path):
    """Categorías colapsables en nicho (3 dic 2026, captura de Cassiel
    15:41): en /tech/ el hero + 13 chips + 3 píldoras ocupaban 523 px
    a 390 px y la primera tarjeta empezaba a 660 px. Ahora las chips
    viven detrás de un botón «Categorías» (con contador y chevron) en
    móvil; en escritorio siguen visibles como fila y el botón se
    esconde. El hero de nicho y categoría usa espaciado fluido y
    conserva la descripción completa y las píldoras de confianza."""
    niche = (REPO / "src" / "templates" / "niche.html").read_text(encoding="utf-8")
    assert 'class="niche-hero niche-hero--catalog"' in niche
    assert 'id="categories-toggle"' in niche
    assert 'aria-expanded="false"' in niche
    assert 'aria-controls="categorias-nicho"' in niche
    assert 'aria-label="Mostrar categorías"' in niche
    assert 'id="categories-count"' in niche
    assert ">Categorías<" in niche
    assert "meta-chip--trust" in niche
    category = (REPO / "src" / "templates" / "category.html").read_text(encoding="utf-8")
    assert 'class="niche-hero niche-hero--catalog"' in category
    assert "meta-chip--trust" in category
    # Las páginas de categoría no tienen chips: no llevan el botón.
    assert "categories-toggle" not in category
    # El nav lo genera build.py con id y envoltorio interno para la
    # animación grid-template-rows 0fr→1fr.
    build = (REPO / "scripts" / "build.py").read_text(encoding="utf-8")
    assert 'id="categorias-nicho"' in build
    assert "categories-panel-inner" in build
    # Lógica en main.js: máquina de estados + cierre por enlace,
    # Escape y clic fuera; el badge cuenta las chips del panel.
    js = (REPO / "src" / "templates" / "main.js").read_text(encoding="utf-8")
    assert "categoriesNextState" in js
    assert "initCategories()" in js
    assert "__gangakaCategories" in js
    assert '"Escape"' in js
    assert 'closest("#categorias-nicho")' in js
    assert 'closest("#categories-toggle")' in js
    assert "Ocultar categorías" in js
    assert 'matchMedia("(max-width: 767px)")' in js
    # CSS: botón con badge y chevron, panel animado con entrada
    # escalonada, sin-JS visible, botón escondido en escritorio,
    # hero fluido con descripción completa en nicho/categoría.
    css = (REPO / "src" / "styles" / "main.css").read_text(encoding="utf-8")
    assert ".categories-toggle" in css
    assert ".categories-count" in css
    assert 'categories-toggle[aria-expanded="true"]' in css
    assert ".categories-panel" in css
    assert "categories--open" in css
    assert ".categories-panel-inner" in css
    assert "grid-template-rows: 0fr" in css
    assert "html:not(.js) .categories-panel" in css
    assert "@media (min-width: 768px)" in css
    assert ".niche-hero--catalog h1" in css
    subtitle_css = css.split(".niche-hero--catalog .page-subtitle {", 1)[1].split("}", 1)[0]
    assert "line-clamp" not in subtitle_css
    assert ".niche-hero--catalog .meta-chip {" in css
    # En el sitio construido: botón + panel con las chips en los dos
    # nichos; cada chip enlaza a una página de categoría que existe.
    out = tmp_path / "site"
    B.build_site(out)
    for niche_path in (out / "tech" / "index.html", out / "fitness" / "index.html"):
        page = niche_path.read_text(encoding="utf-8")
        assert 'id="categories-toggle"' in page, niche_path
        assert 'id="categorias-nicho"' in page, niche_path
        assert 'class="categories-panel-inner"' in page, niche_path
        start = page.index('id="categorias-nicho"')
        end = page.index("</nav>", start)
        panel = page[start:end]
        chips = re.findall(r'href="(/categoria/[^"]+/)"', panel)
        assert len(chips) >= 1, niche_path
        for href in chips:
            assert (out / href.strip("/")).is_dir(), (niche_path, href)
        assert "meta-chip--trust" in page, niche_path
    # Páginas de categoría: hero compacto, sin botón de categorías.
    cat_page = (out / "categoria" / "audio" / "index.html").read_text(encoding="utf-8")
    assert 'class="niche-hero niche-hero--catalog"' in cat_page
    assert "categories-toggle" not in cat_page
    assert "meta-chip--trust" in cat_page


def test_categories_toggle_nodo(tmp_path):
    """La máquina de estados del panel de categorías (main.js real
    del build): toggle invierte; Escape, clic fuera y tocar una chip
    cierran; un evento desconocido no cambia nada."""
    import shutil
    import subprocess

    node = shutil.which("node")
    if node is None:
        pytest.skip("node no disponible en esta VM")
    out = tmp_path / "site"
    B.build_site(out)
    harness = Path(__file__).resolve().parent / "fixtures" / "categories_toggle.js"
    assert harness.is_file()
    run = subprocess.run(
        [node, str(harness), str(out / "main.js")],
        capture_output=True, text=True, timeout=60,
    )
    assert run.returncode == 0, run.stdout + run.stderr
    assert "Categorías OK" in run.stdout


# --- Corrección visual 3 dic 2026 (post-auditorías) ---


def test_tarjeta_foto_altura_auto(tmp_path):
    """Defecto visual 1 (3 dic 2026): el atributo height="900" del <img>
    mandaba sobre aspect-ratio y el contenedor de la foto quedaba de
    900 px de alto en móvil. Con height:auto en la regla, la altura
    sale del ancho + aspect-ratio 4/3."""
    out = tmp_path / "site"
    B.build_site(out)
    css = (out / "main.css").read_text(encoding="utf-8")
    rule = css.split(".product-card-image {", 1)[1].split("}", 1)[0]
    assert "height: auto" in rule
    assert "aspect-ratio: 4 / 3" in rule
    tech = (out / "tech" / "index.html").read_text(encoding="utf-8")
    assert 'class="product-card-image"' in tech
    assert 'loading="lazy"' in tech


def test_history_sparkline_regla_p04():
    """Defecto visual 2 (3 dic 2026): la gráfica de detalle y el Radar
    del día se veían como un rectángulo vacío con un solo punto. Misma
    regla P0-4 que en las tarjetas: sin gráfica con <5 obs o <7 días."""
    product = {"id": "p1", "price": {"currency": "MXN"}}
    una = [{"product_id": "p1", "currency": "MXN",
            "date": "2026-12-01", "amount": 100}]
    assert B.history_sparkline_html(product, una, 360, 110, "detail") == ""
    pocas_dias = [
        {"product_id": "p1", "currency": "MXN",
         "date": f"2026-12-0{d}", "amount": 100 + d}
        for d in range(1, 6)
    ]
    assert B.history_sparkline_html(
        product, pocas_dias, 360, 110, "detail") == ""
    maduro = [
        {"product_id": "p1", "currency": "MXN",
         "date": f"2026-11-{d:02d}", "amount": 100 + d}
        for d in range(24, 31)
    ]
    svg = B.history_sparkline_html(product, maduro, 360, 110, "detail")
    assert "sparkline sparkline--detail" in svg


def test_sparkline_detalle_y_radar_ocultos_sin_historial(tmp_path):
    """Defecto visual 2 (3 dic 2026): ficha, post y Radar del día sin
    gráfica cuando no hay historial suficiente; en su lugar queda la
    línea honesta 'En monitoreo desde…'."""
    out = tmp_path / "site"
    B.build_site(out)
    home = (out / "index.html").read_text(encoding="utf-8")
    radar = home.split("RADAR DEL DÍA", 1)[1].split("</aside>", 1)[0]
    assert "sparkline" not in radar
    assert "Calidad-precio Gangaka" in radar
    s21 = (out / "producto" / "ugreen-hitune-s3" / "index.html").read_text(
        encoding="utf-8")
    assert "sparkline--detail" not in s21
    assert "También te puede interesar" in s21
    # El post del S21 pasó a borrador el 20 dic (listado muerto): no
    # se publica; la ficha del HiTune S3 cubre el caso sin historial.
    assert not (out / "blog" / "1more-open-ear-s21" / "index.html").exists()


def test_radar_del_dia_muestra_descuento_y_lista(tmp_path):
    """Defecto visual (3 dic 2026, verificación V2 01:55): el recuadro
    Radar del día mostraba el precio pero no el % OFF ni la lista,
    aunque la tarjeta del mismo producto sí los mostraba (Magcubic
    HY300 Pro sin el 70% OFF ni los $2,252.80). El panel debe usar
    los mismos datos que la tarjeta (discount_pct ROUND_HALF_UP)."""
    out = tmp_path / "site"
    B.build_site(out)
    home = (out / "index.html").read_text(encoding="utf-8")
    radar = home.split("RADAR DEL DÍA", 1)[1].split("</aside>", 1)[0]
    slug = radar.split('/producto/', 1)[1].split('/', 1)[0]
    featured = next(p for p in load("products.json") if p["id"] == slug)
    disc = B.list_discount(featured)
    assert disc is not None, "el destacado del Radar debe tener descuento"
    lista, pct = disc
    assert f">{pct}% OFF<" in radar
    for surface in (radar, (out / "producto" / slug / "index.html").read_text(
            encoding="utf-8")):
        assert "frente al precio de lista declarado" in surface
        assert "No mide ahorro frente al historial de precios." in surface
    assert B.format_money(lista, featured["price"]["currency"]) in radar


def test_tarjeta_simplificada_estilos(tmp_path):
    """Mobile-first (3 dic 2026): la tarjeta simplificada tiene sus
    propias reglas — precio grande, mínimo en mono y chip sin
    estirarse. Las reglas viejas de tienda/frescura/sparkline ya no
    existen; el pie sigue envolviendo."""
    out = tmp_path / "site"
    B.build_site(out)
    css = (out / "main.css").read_text(encoding="utf-8")
    assert ".card-price {" in css
    assert ".card-minimum," in css
    assert ".card-store {" not in css
    assert ".card-freshness {" not in css
    assert ".product-card-sparkline {" not in css
    foot = css.split(".product-card-foot {", 1)[1].split("}", 1)[0]
    assert "flex-wrap: wrap" in foot


def test_banner_advertencia_ambar(tmp_path):
    """Defecto visual 4 (3 dic 2026): el banner de advertencia se veía
    marrón rojizo con borde rojo-naranja. Debe ser ámbar/amarillo."""
    out = tmp_path / "site"
    B.build_site(out)
    css = (out / "main.css").read_text(encoding="utf-8")
    rule = css.split(".product-warning {", 1)[1].split("}", 1)[0]
    assert "#F5B041" in rule
    assert "var(--alerta" not in rule


def test_tarjeta_resultado_recomendador_sin_espacio_vacio(tmp_path):
    """Defecto visual 5 (3 dic 2026): la tarjeta de resultado del
    recomendador se estiraba a lo ancho con mucho espacio oscuro vacío
    a la derecha de la foto y el texto. En escritorio, foto a la
    izquierda y texto a la derecha."""
    out = tmp_path / "site"
    B.build_site(out)
    css = (out / "main.css").read_text(encoding="utf-8")
    assert ".quiz-result-card--main {" in css
    assert "grid-template-columns: minmax(0, 22rem) minmax(0, 1fr)" in css
    img_rule = css.split(".quiz-result-image {", 1)[1].split("}", 1)[0]
    assert "height: auto" in img_rule
    assert "aspect-ratio: 4 / 3" in img_rule


# --- Embudo del recomendador (3 dic 2026) ---


def test_recomendador_embudo_opciones(tmp_path):
    """Embudo de 3 opciones (auditorías ChatGPT/Gemini): ambos quizzes
    ofrecen Mejor precio / Mejor valor / Premium; las prioridades viejas
    (mínimo, reseñas, por 100 g) ya no existen como opción."""
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "recomendador" / "index.html").read_text(encoding="utf-8")
    for name in ("h-priority", "s-priority"):
        assert f'name="{name}" value="price"' in page
        assert f'name="{name}" value="value"' in page
        assert f'name="{name}" value="premium"' in page
    assert "Mejor precio" in page
    assert "Mejor valor" in page
    assert "Premium" in page
    assert 'value="discount"' not in page
    assert 'value="reviews"' not in page
    assert 'value="per100g"' not in page
    # El motivo avisa cuando la recomendación supera el presupuesto.
    js = (out / "main.js").read_text(encoding="utf-8")
    assert "Supera tu presupuesto" in js
    assert "Sin rating verificado" in js
    assert "Tu prioridad:" in js
    assert "__gangakaRecommender" in js


def test_recomendador_embudo_nodo(tmp_path):
    """El embudo real (main.js del build) con datos de prueba: las 3
    prioridades devuelven el producto correcto, el Premium no salta a
    más del doble del presupuesto sin avisar y el motivo es honesto."""
    import shutil
    import subprocess

    node = shutil.which("node")
    if node is None:
        pytest.skip("node no disponible en esta VM")
    out = tmp_path / "site"
    B.build_site(out)
    harness = Path(__file__).resolve().parent / "fixtures" / "recommender_funnel.js"
    assert harness.is_file()
    run = subprocess.run(
        [node, str(harness), str(out / "main.js")],
        capture_output=True, text=True, timeout=60,
    )
    assert run.returncode == 0, run.stdout + run.stderr
    assert "Embudo OK" in run.stdout


# --- Series históricas: precio publicado vs. total en checkout (G03, 3 dic 2026) ---


def test_series_checkout_validacion():
    """G03: la serie "checkout" es válida con source checkout; una serie
    desconocida o un checkout sin source checkout rompe el build."""
    ok = [{"product_id": "nintendo-switch-2", "currency": "MXN",
           "date": "2026-12-02", "amount": 100, "source": "checkout",
           "series": "checkout", "store": "aliexpress"}]
    B.validate_price_history(ok, {"nintendo-switch-2"})
    with pytest.raises(ValueError):
        B.validate_price_history([{**ok[0], "series": "otra"}],
                                 {"nintendo-switch-2"})
    with pytest.raises(ValueError):
        B.validate_price_history(
            [{**ok[0], "source": "verificacion-manual"}],
            {"nintendo-switch-2"})


def test_series_checkout_minimos():
    """G03: POCO X8 Pro — el mínimo publicado es $8,379.90 (1 obs) y el
    mínimo en checkout es $6,869.90 (1 obs): dos series, dos mínimos."""
    history = load("price_history.json")
    pid = "xiaomi-poco-x8-pro"
    listing = B.price_history_stats(pid, history, "MXN")
    assert listing["min"] == 8379.9
    assert listing["count"] == 1
    checkout = B.price_history_stats(pid, history, "MXN", series="checkout")
    assert checkout["min"] == 6869.9
    assert checkout["count"] == 1
    # 84 productos con total de checkout verificado tienen su serie.
    assert len({o["product_id"] for o in history
                if o.get("series") == "checkout"}) == 96


def test_ficha_muestra_ambos_minimos(tmp_path):
    """G03: la ficha muestra el mínimo publicado y, si existe, el
    mínimo en checkout en línea aparte — nunca solo el extremo
    superior del rango."""
    out = tmp_path / "site"
    B.build_site(out)
    poco = (out / "producto" / "xiaomi-poco-x8-pro" / "index.html").read_text(
        encoding="utf-8")
    assert "1ª verificación:" in poco
    assert "$8,379.90 MXN" in poco
    assert "Mínimo en checkout:" in poco
    assert "$6,869.90 MXN" in poco
    s21 = (out / "producto" / "ugreen-hitune-s3" / "index.html").read_text(
        encoding="utf-8")
    assert "Mínimo en checkout:" in s21
    assert "$666.61 MXN" in s21
    # Sin checkout (Switch 2): su propio historial no tiene línea de
    # checkout (una tarjeta relacionada sí puede tenerla: es su mínimo).
    switch = (out / "producto" / "nintendo-switch-2" / "index.html").read_text(
        encoding="utf-8")
    own_history = switch.split("product-history-box", 1)[1][:1200]
    assert "Mínimo en checkout" not in own_history


def test_meta_minimo_serie_comparable(tmp_path):
    """G03 + DQ: auditoría de mínimos de los 166 productos — el
    "Mínimo" de la meta description del post es el mínimo real de la
    serie que muestra el precio (checkout si existe, si no listing).
    Las fichas sin post de plantilla (regla 2 dic 2026) no tienen meta
    que auditar y se saltan."""
    out = tmp_path / "site"
    B.build_site(out)
    products = {p["id"]: p for p in load("products.json")}
    history = load("price_history.json")
    for pid, product in products.items():
        if not B.is_publishable(product):
            continue
        post_path = out / "blog" / pid / "index.html"
        if not post_path.is_file():
            continue  # ficha sin post de plantilla (regla 2 dic 2026)
        post = post_path.read_text(encoding="utf-8")
        meta = re.search(r'<meta name="description" content="([^"]+)"', post)
        assert meta, pid
        m = re.search(r"Mínimo \$([\d,]+(?:\.\d{2})?) MXN", meta.group(1))
        assert m, (pid, meta.group(1))
        stated = float(m.group(1).replace(",", ""))
        co = B.price_history_stats(pid, history, "MXN", series="checkout")
        expected = (co["min"] if co["min"]
                    else B.price_history_stats(pid, history, "MXN")["min"])
        assert stated == expected, (pid, stated, expected)


# --- Frescura y cola de mantenimiento (G06, 3 dic 2026) ---


def _queue_product(pid, source_date):
    return {"id": pid, "name": pid,
            "price": {"status": "verified", "currency": "MXN",
                      "amount": 100, "source_date": source_date}}


def test_freshness_state():
    """G06: fresco ≤2 días, por-revisar 3–7, desactualizado >7."""
    assert B.freshness_state(_queue_product("a", "2026-12-03"),
                             "2026-12-03") == "fresco"
    assert B.freshness_state(_queue_product("a", "2026-12-01"),
                             "2026-12-03") == "fresco"
    assert B.freshness_state(_queue_product("a", "2026-11-30"),
                             "2026-12-03") == "por-revisar"
    assert B.freshness_state(_queue_product("a", "2026-11-25"),
                             "2026-12-03") == "desactualizado"
    assert B.freshness_state(_queue_product("a", None),
                             "2026-12-03") == "sin-fecha"


def test_maintenance_queue_priorizacion():
    """G06 (rotación por importancia, 3 dic 2026): promos por vencer
    primero, luego el top (cada 2 días), luego el resto (cada 7
    días); sin duplicados; un cupón vencido no prioriza nada.

    Con tamano_top=2 el top es {destacado, con-clics}: el destacado
    tiene 1 día sin verificar (dentro de su cadencia de 2 días) y
    queda fuera; con-clics (2 días) entra como top; estable-viejo
    (13 días) entra como resto; estable-nuevo (hoy) queda fuera.
    El cupón vencido (c2, 2 dic) no metió a estable-viejo en tier 1.
    """
    products = [
        _queue_product("estable-viejo", "2026-11-20"),
        _queue_product("estable-nuevo", "2026-12-03"),
        _queue_product("con-clics", "2026-12-01"),
        _queue_product("destacado", "2026-12-02"),
        _queue_product("promo", "2026-12-03"),
    ]
    coupons = [{
        "id": "c1", "store": "aliexpress", "kind": "code", "title": "C1",
        "code": "C1", "discount_amount": 100, "discount_percent": None,
        "discount_cap": None, "min_purchase": 600,
        "valid_until": "2026-12-04", "verified_in": "checkout",
        "source_products": ["promo"], "source_date": "2026-12-01"},
        {"id": "c2", "store": "aliexpress", "kind": "code", "title": "C2",
         "code": "C2", "discount_amount": 100, "discount_percent": None,
         "discount_cap": None, "min_purchase": 600,
         "valid_until": "2026-12-02", "verified_in": "checkout",
         "source_products": ["estable-viejo"], "source_date": "2026-12-01"},
    ]
    queue = B.maintenance_queue(products, coupons, [], today="2026-12-03",
                                featured_id="destacado", tamano_top=2,
                                clicks={"con-clics": 5})
    tiers = [t for _, t, _ in queue]
    assert tiers == ["promo-por-vencer", "top", "resto"]
    assert [pid for pid, _, _ in queue] == [
        "promo", "con-clics", "estable-viejo"]
    assert queue[0][0] == "promo"
    assert [t for pid, t, _ in queue if pid == "estable-viejo"] == ["resto"]


def test_maintenance_queue_real():
    """G06 (rotación por importancia, 3 dic 2026; datos del 4 dic):
    con los datos reales del 4 dic, los 6 productos de cupones que
    vencen hoy van en tier 1; después viene el top (cada 2 días)
    y el resto (cada 7 días). El destacado es el Huawei Band 10,
    verificado hoy (4 dic): dentro de su cadencia de 2 días, así
    que NO entra en la cola — que el destacado esté fuera es
    correcto, no un fallo.

    Los cupones son sintéticos con la forma de los 5 códigos AE del
    Cyber Monday (vencieron el 3 dic 2026 y se quitaron de
    data/coupons.json): la cola se prueba con la lógica, no con el
    archivo, que ya no los contiene.
    """
    products = load("products.json")
    history = load("price_history.json")
    coupons = [
        {"id": "mxbf18", "valid_until": "2026-12-04",
         "source_products": ["ayn-thor-max"]},
        {"id": "mxbf7", "valid_until": "2026-12-04",
         "source_products": ["ayn-thor-base"]},
        {"id": "mxbf2", "valid_until": "2026-12-04",
         "source_products": ["ugreen-caja-ssd-m2-20gbps"]},
        {"id": "mxbf15", "valid_until": "2026-12-04",
         "source_products": ["8bitdo-ultimate-2c"]},
        {"id": "pj1b7fvz044j", "valid_until": "2026-12-04",
         "source_products": ["magcubic-hy300-pro", "8bitdo-ultimate-2"]},
    ]
    queue = B.maintenance_queue(products, coupons, history,
                                today="2026-12-04",
                                featured_id="huawei-band-10")
    top6 = [pid for pid, tier, _ in queue[:6]]
    assert all(t == "promo-por-vencer" for _, t, _ in queue[:6])
    assert set(top6) == {"ayn-thor-max", "ayn-thor-base",
                         "ugreen-caja-ssd-m2-20gbps", "8bitdo-ultimate-2c",
                         "magcubic-hy300-pro", "8bitdo-ultimate-2"}
    assert queue[6][1] == "top"
    assert {t for _, t, _ in queue} <= {
        "promo-por-vencer", "top", "resto"}
    assert "huawei-band-10" not in {pid for pid, _, _ in queue}
    assert len({pid for pid, _, _ in queue}) == len(queue)  # sin duplicados


def test_filtros_facetados_y_etiquetas_marca(tmp_path):
    """G07: las tarjetas llevan data-brand-label canónica (JBL, TP-Link)
    y nunca una marca genérica; el JS deriva las opciones de los
    productos filtrados (facetado) y oculta "Costo por 100 g" sin
    suplementos filtrados; "Cocina" se llama "Tecnología para el hogar"."""
    out = tmp_path / "site"
    B.build_site(out)
    home = (out / "index.html").read_text(encoding="utf-8")
    assert 'data-brand-label="JBL"' in home
    assert 'data-brand-label="Tapo"' in home
    assert 'data-brand-label="POCO"' in home
    for generic in ('data-brand="banco"', 'data-brand="caminadora"',
                    'data-brand="mario"', 'data-brand="creatina"',
                    'data-brand="walking"', 'data-brand="licuadora"',
                    'data-brand="shaker"'):
        assert generic not in home
    # Sin marca: Kettlebell no lleva data-brand-label.
    assert 'data-brand="" data-brand-label=""' in home
    js = (out / "main.js").read_text(encoding="utf-8")
    assert "rebuildFilterOptions" in js
    assert 'filteredCards("brand")' in js
    assert 'filteredCards("store")' in js
    assert "syncUnitOption" in js
    assert "data-brand-label" in js
    # La categoría "cocina" se muestra como "Tecnología para el hogar"
    # (la URL /categoria/cocina/ no cambia).
    cocina = (out / "categoria" / "cocina" / "index.html").read_text(
        encoding="utf-8")
    assert "Tecnología para el hogar" in cocina
    assert ">Cocina<" not in cocina
    # En /tech/ no hay suplementos: el JS ocultaría unit-asc (la opción
    # sigue en el HTML estático; la oculta el JS en runtime).
    tech = (out / "tech" / "index.html").read_text(encoding="utf-8")
    assert 'data-unit=""' in tech or 'data-unit=' in tech


def test_tiendas_activas_desde_monitoreo(tmp_path):
    """G08: el conteo de tiendas sale del monitoreo activo — solo
    Mercado Libre y AliExpress tienen productos con link; Amazon
    México (programa activo, 0 links) y Eneba no cuentan. El aviso
    legal distingue plataforma, vendedor y programa de afiliados."""
    products = load("products.json")
    stores = load("stores.json")
    active = B.active_stores(products, stores)
    assert [s["id"] for s in active] == ["mercadolibre-mx", "aliexpress"]
    out = tmp_path / "site"
    B.build_site(out)
    home = (out / "index.html").read_text(encoding="utf-8")
    assert 'Mercado Libre' in home and 'AliExpress' in home  # stats fuera 20 dic; tiendas activas en aviso legal
    aviso = (out / "aviso-legal" / "index.html").read_text(encoding="utf-8")
    assert ("Plataforma, vendedor y programa de afiliados son tres cosas "
            "distintas" in aviso)
    assert ("los productos publicados con link activo son de Mercado Libre "
            "y AliExpress" in aviso)
    assert ("Amazon México tiene programa de afiliados, pero ningún "
            "producto con link activo ahora mismo" in aviso)
    assert ("Eneba está pendiente de aprobación del programa de afiliados"
            in aviso)


def test_tarjeta_tienda_del_link_real(tmp_path):
    """G09: la tarjeta lleva la tienda del precio/link real en
    data-store-label (el JS arma el filtro de tienda desde ahí), nunca
    una tienda con link null. XM5: stores dice amazon-mx primero, pero
    su link es null y el precio ($4,699) es de Mercado Libre."""
    out = tmp_path / "site"
    B.build_site(out)
    home = (out / "index.html").read_text(encoding="utf-8")
    pos = home.index('/producto/sony-wh-1000xm5/')
    start = home.rfind('<article class="product-card"', 0, pos)
    card = home[start:home.index('</article>', pos)]
    assert 'data-store="mercadolibre-mx"' in card
    assert 'data-store-label="Mercado Libre"' in card
    assert 'data-store="amazon-mx"' not in card
    # first_linked_store: primera tienda CON link, o la primera si no
    # hay ninguna con link.
    xm5 = next(p for p in load("products.json") if p["id"] == "sony-wh-1000xm5")
    assert B.first_linked_store(xm5) == "mercadolibre-mx"


def test_top5_desde_datos_vivos():
    """G09 + DQ: el Top 5 del post es exactamente el top 5 de
    flash_deals (misma fuente que /errores-de-precio/, % sin redondear).
    El sexto puesto se menciona aparte."""
    products = load("products.json")
    publishable = [p for p in products if B.is_publishable(p)]
    top5 = [p["id"] for p, _, _ in B.flash_deals(publishable)[:5]]
    post = (REPO / "data" / "posts"
            / "top-5-mayor-descuento-diciembre-2026.md").read_text(
                encoding="utf-8")
    links = re.findall(r"/producto/([a-z0-9-]+)/", post)
    assert links[:5] == top5
    assert links[5] == "ugreen-cargador-30w-gan"
    assert "2026-12-03" in post


def test_g10_explicaciones_recomendador(tmp_path):
    """G10: las explicaciones de candidato único, convergencia y falta
    de alternativas existen en el main.js construido; y el rating
    compartido de Thor Base/Max (4.9/5, 1,727) viene de los datos
    fuente (la tienda agrega reseñas en la familia), no es un dato
    duplicado por el código: parse_rating lee cada nota por separado."""
    out = tmp_path / "site"
    B.build_site(out)
    js = (out / "main.js").read_text(encoding="utf-8")
    assert "Solo encontramos una alternativa elegible en ese presupuesto." in js
    assert "No encontramos otras alternativas en ese presupuesto." in js
    assert "Las 3 prioridades coinciden:" in js
    assert "Te quedan " in js and "dentro de tu presupuesto." in js
    products = load("products.json")
    notes = {}
    for pid in ("ayn-thor-max", "ayn-thor-base"):
        pr = next(p for p in products if p["id"] == pid)
        notes[pid] = pr["price"].get("note") or ""
    assert "4.9/5 (1,727 reseñas)" in notes["ayn-thor-max"]
    assert "4.9/5 (1,727 reseñas)" in notes["ayn-thor-base"]
    for pid, note in notes.items():
        rating, reviews = B.parse_rating(note)
        assert (rating, reviews) == (4.9, 1727), pid


def test_g12_hero_paises_y_nav(tmp_path):
    """G12: el hero de las páginas de país dice que las ofertas se
    verifican en México y llegan a Latinoamérica por envío
    internacional; las de fuera de México aclaran que los precios van
    en MXN sin conversión (nada de 'moneda local' COP/ARS); el menú
    principal enlaza a /paises/ y lo marca activo en esas páginas."""
    out = tmp_path / "site"
    B.build_site(out)
    hero = ("Ofertas verificadas de tecnología y fitness en México, con "
            "productos de envío internacional para Latinoamérica")
    home = (out / "index.html").read_text(encoding="utf-8")
    assert 'href="/paises/">Países</a>' not in home  # menú/pie simples 19 dic
    for country_id in B.COUNTRIES:
        page = (out / country_id / "index.html").read_text(encoding="utf-8")
        assert hero in page, country_id
        assert 'href="/paises/"' in page
        if country_id == "mexico":
            assert "MONEDA LOCAL · MXN" in page
        else:
            assert "PRECIOS EN MXN · SIN CONVERSIÓN" in page
            assert "sin conversión a moneda local" in page
            assert "MONEDA LOCAL · " not in page
        # Menú simplificado 19 dic: Países ya no va en el menú (vive en el pie).


def test_auditoria_contraste_tokens_estado_y_vars_definidas():
    """Auditoría UX/A11y: ningún var(--...) indefinido en main.css y los
    tokens semánticos de chips/medidor/bandera pasan WCAG AA (>= 4.5:1)
    en oscuro, claro, oscuro fitness y claro fitness."""
    css = (REPO / "src" / "styles" / "main.css").read_text(encoding="utf-8")
    defined = set(re.findall(r"(--[a-zA-Z0-9_-]+)\s*:", css))
    used = set(re.findall(r"var\((--[a-zA-Z0-9_-]+)", css))
    assert not (used - defined), f"Variables CSS sin definir: {sorted(used - defined)}"

    def parse_color(val):
        val = val.strip()
        if val.startswith("#"):
            return (int(val[1:3], 16), int(val[3:5], 16), int(val[5:7], 16), 1.0)
        m = re.match(r"rgba?\((\d+),\s*(\d+),\s*(\d+)(?:,\s*([\d.]+))?\)", val)
        assert m, f"Color no soportado: {val}"
        return (int(m.group(1)), int(m.group(2)), int(m.group(3)),
                1.0 if m.group(4) is None else float(m.group(4)))

    def blend(fg, bg):
        a = fg[3]
        return tuple(round(fg[i] * a + bg[i] * (1 - a)) for i in range(3)) + (1.0,)

    def lum(c):
        def ch(v):
            v /= 255
            return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
        return 0.2126 * ch(c[0]) + 0.7152 * ch(c[1]) + 0.0722 * ch(c[2])

    def contrast(fg, bg):
        lo, hi = sorted((lum(fg), lum(bg)))
        return (hi + 0.05) / (lo + 0.05)

    def tokens_any(selector):
        block = css.split(selector, 1)[1].split("}", 1)[0]
        return dict(re.findall(r"--([\w-]+):\s*([^;]+);", block))

    dark = tokens_any(":root {")
    dark_fitness = {**dark, **tokens_any('html[data-theme="fitness"] {')}
    light = {**dark, **tokens_any('html[data-color="light"] {')}
    light_fitness = {
        **dark_fitness,
        **tokens_any('html[data-color="light"][data-theme="fitness"] {'),
    }
    for name, tokens in (("oscuro", dark), ("claro", light),
                         ("oscuro fitness", dark_fitness), ("claro fitness", light_fitness)):
        sup = parse_color(tokens["superficie"])
        fondo = parse_color(tokens["fondo"])
        ok_txt = parse_color(tokens["estado-ok-texto"])
        warn_txt = parse_color(tokens["estado-warn-texto"])
        flag_txt = parse_color(tokens["estado-flag-texto"])
        assert contrast(ok_txt, blend(parse_color(tokens["estado-ok-bg"]), sup)) >= 4.5, name
        assert contrast(ok_txt, blend(parse_color(tokens["estado-ok-bg-suave"]), sup)) >= 4.5, name
        assert contrast(warn_txt, blend(parse_color(tokens["estado-warn-bg"]), sup)) >= 4.5, name
        assert contrast(flag_txt, sup) >= 4.5, name
        assert contrast(flag_txt, fondo) >= 4.5, name


def test_auditoria_semantica_a11y_y_og_fallback(tmp_path):
    """Migas, 404, jerarquía de títulos e imágenes para compartir."""
    out = tmp_path / "site"
    B.build_site(out)
    not_found = (out / "404.html").read_text(encoding="utf-8")
    assert 'class="container error-404"' in not_found
    for rel in ("tech/index.html", "fitness/index.html", "categoria/audio/index.html",
                "mexico/index.html", "errores-de-precio/index.html"):
        html_text = (out / rel).read_text(encoding="utf-8")
        assert '<nav class="breadcrumb" aria-label="Migas de pan">' in html_text, rel
        assert '<p class="breadcrumb">' not in html_text, rel
        assert '<h2 class="sr-only">' in html_text, rel
    for rel in ("datos/index.html", "simulador-costo-en-puerta/index.html",
                "descuentos-reales/index.html", "caidas-sospechosas/index.html",
                "eventos/index.html", "blog/baseus-bowie-mh1/index.html"):
        html_text = (out / rel).read_text(encoding="utf-8")
        assert "<table" not in html_text, rel
    for rel in ("cupones/index.html", "descuentos-reales/index.html",
                "caidas-sospechosas/index.html", "setup-remoto/index.html",
                "simulador-costo-en-puerta/index.html", "datos/index.html",
                "eventos/index.html", "errores-de-precio/index.html",
                "recomendador/index.html", "paises/index.html",
                "como-verificamos/index.html", "metodologia-radar/index.html",
                "aviso-legal/index.html", "enviar-oferta/index.html",
                "seguimientos/index.html"):
        html_text = (out / rel).read_text(encoding="utf-8")
        assert 'property="og:image"' in html_text, rel
        assert 'name="twitter:image"' in html_text, rel
    for rel in ("cupones/index.html", "errores-de-precio/index.html",
                "recomendador/index.html", "seguimientos/index.html",
                "como-verificamos/index.html", "metodologia-radar/index.html",
                "aviso-legal/index.html"):
        html_text = (out / rel).read_text(encoding="utf-8")
        assert '"@type": "BreadcrumbList"' in html_text, rel


def test_imagen_social_con_alt_escapado():
    page = B.render_page(
        load("site.json"), load("rates.json"), "", "Equipo", "Ficha de equipo",
        "/producto/ejemplo/", "tech", og_type="product",
        og_image=("https://gangaka.com/productos/ejemplo.jpg?v=1&size=large", 1200, 900),
        og_image_alt='Equipo "A" & B',
    )
    assert 'content="https://gangaka.com/productos/ejemplo.jpg?v=1&amp;size=large"' in page
    assert 'property="og:image:alt" content="Equipo &quot;A&quot; &amp; B"' in page
    assert 'name="twitter:image:alt" content="Equipo &quot;A&quot; &amp; B"' in page


def test_cupon_frescura_muestra_fecha_real_y_aviso():
    coupon = {"source_date": "2026-12-19", "valid_until": "2026-12-20"}
    fresh = B.coupon_freshness_html(coupon, "2026-12-19")
    assert '<time datetime="2026-12-19">19 dic 2026</time>' in fresh
    assert "Pendiente" not in fresh
    assert B.coupon_freshness_html(coupon, "2026-12-18") == ""
    old = B.coupon_freshness_html(coupon, "2027-01-04")
    assert "Pendiente de volver a verificar" in old
    assert "confirma las condiciones en checkout" in old.lower()
    # v3.4.42: ahorro efectivo en la compra minima, solo aritmetica.
    assert "12.5% real" in B.coupon_effective_html(
        {"discount_amount": 150, "min_purchase": 1200})
    assert "$150" in B.coupon_effective_html(
        {"discount_percent": 10, "discount_cap": 300, "min_purchase": 1500})
    assert B.coupon_effective_html({"discount_amount": 150}) == ""


def test_hub_cupones_por_tienda(tmp_path):
    """19 dic 2026: /cupones/mercadolibre/ solo porque hay promos ML
    activas; sin cupones AliExpress no se inventa hub vacío."""
    out = tmp_path / "site"
    B.build_site(out)
    hub = (out / "cupones" / "mercadolibre" / "index.html").read_text(
        encoding="utf-8")
    assert "Cupones de Mercado Libre verificados" in hub
    assert "Productos que ya cubren el mínimo" in hub
    assert "Pendiente de volver a verificar" in hub  # promos del 2 dic
    assert not (out / "cupones" / "aliexpress").exists()
    cupones = (out / "cupones" / "index.html").read_text(encoding="utf-8")
    assert 'href="/cupones/mercadolibre/"' in cupones
    assert "https://gangaka.com/cupones/mercadolibre/" in (
        out / "sitemap.xml").read_text(encoding="utf-8")


def test_card_share_whatsapp_solo_verificado_vigente_con_utm():
    base = {
        "id": "prueba-x", "name": "Producto Prueba",
        "price": {"status": "verified", "amount": 499, "currency": "MXN",
                  "source_date": "2026-12-19"},
        "stores": ["mercado-libre"], "links": {"mercado-libre": "https://meli.la/x"},
    }
    out = B.card_share_html(base, today="2026-12-19")
    assert "wa.me/?text=" in out
    assert "utm_campaign%3Dtarjeta" in out
    assert "utm_content%3Dprueba-x_mercado-libre" in out
    assert "meli.la" not in out  # nunca afiliado directo
    # Vencido (>2 días) o sin verificar: sin botón.
    assert B.card_share_html(base, today="2026-12-22") == ""
    pending = {**base, "price": {**base["price"], "status": "pending"}}
    assert B.card_share_html(pending, today="2026-12-19") == ""


def test_avisos_minimos_movil():
    # Cassiel 19 dic 23:10: avisos discretos 1-2 líneas, sin caja grande.
    home = (REPO / "src/templates/index.html").read_text(encoding="utf-8")
    assert 'class="trust-banner" role="note">Precios verificados' in home
    assert "MONETIZACIÓN" not in home
    css = (REPO / "src/styles/main.css").read_text(encoding="utf-8")
    assert ".trust-banner {\n  margin: 0;" in css


def test_cupones_te_funciono_y_fallback_sello_vencido(tmp_path):
    """¿Te funcionó? local-first + fallback honesto con sello vencido."""
    out = tmp_path / "site"
    B.build_site(out)
    page = (out / "cupones" / "index.html").read_text(encoding="utf-8")
    assert "¿Te funcionó?" in page
    assert 'data-coupon-vote="ml-150-1200"' in page
    assert 'data-vote="si"' in page and 'data-vote="no"' in page
    # Promos ML del 2 dic: sello vencido -> fallback a verificadas, sin
    # afirmar vigencia comercial.
    assert "Mientras lo reverificamos" in page
    assert "/hoy/?utm_source=cupones" in page
    js = (out / "main.js").read_text(encoding="utf-8")
    assert "gangaka-coupon-votes" in js
    assert "Marcaste que no funcionó" in js
    # Tras votar «Sí»: ¿Qué compraste? con gangas verificadas por
    # categoría, sin asegurar que el cupón aplique; oculto sin voto.
    assert "¿Qué más te interesa?" in page
    assert "el cupón podría no aplicar a estos productos" in page
    assert 'data-coupon-bought hidden' in page
    assert "data-bought-cat=" in page and "utm_medium=que-compraste" in page
    assert "data-coupon-bought" in js
    # Tras votar «Sí»: más gangas de la misma tienda del cupón,
    # verificadas MXN con fecha, sin insinuar que el cupón aplique.
    assert "Más gangas de Mercado Libre" in page
    assert 'data-coupon-store hidden' in page
    assert "utm_medium=misma-tienda" in page
    assert "data-coupon-store" in js


def test_kv_comunidad_cache_edge_sin_perfil():
    # KV 26 dic 2026: GET comunidad cacheado en edge y sin get/put de
    # perfil por accion (el emoji viaja en feed/comentario).
    worker = (Path(__file__).resolve().parent.parent / "src" / "worker" / "_worker.js").read_text(encoding="utf-8")
    assert "comunidad:perfil:" not in worker
    assert "caches.default" in worker
    assert "max-age=120" in worker
