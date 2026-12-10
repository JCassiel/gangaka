"""Data Quality Gate (DQ-01 a DQ-15, auditoría ChatGPT V2, 3 dic 2026).

Un solo archivo = la lista de controles que bloquea la publicación:
si uno falla, el build falla y nada se despliega. Cada control cita su
origen (G01–G12) y se apoya en las funciones reales del build, no en
copias de la lógica.
"""
import re
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import build as B

REPO = Path(__file__).resolve().parent.parent


def load(name):
    import json
    return json.loads((REPO / "data" / name).read_text(encoding="utf-8"))


def publishable():
    return [p for p in load("products.json") if B.is_publishable(p)]


def test_dq01_precios_positivos_y_rangos_coherentes():
    """DQ-01/02: ningún precio negativo o cero; el extremo inferior de
    un rango no supera al superior."""
    for p in publishable():
        price = p["price"]
        amount = B.current_amount(p)
        assert amount is not None and amount > 0, p["id"]
        rng = B.checkout_range(p)
        if rng is not None:
            lo, hi = rng
            assert lo > 0 and hi > 0, p["id"]
            assert lo <= hi, p["id"]


def test_dq03_minimos_con_serie_identificada():
    """DQ-03: cada mínimo pertenece a una serie histórica identificada
    (listing o checkout); el historial valida series y fuentes."""
    history = load("price_history.json")
    products = load("products.json")
    B.validate_price_history(history, {p["id"] for p in products})
    series = {o.get("series", "listing") for o in history}
    assert series <= {"listing", "checkout"}
    for o in history:
        if o.get("series") == "checkout":
            assert o.get("source") == "checkout", o
    # El mínimo de cada serie es el mínimo real de esa serie.
    for p in publishable():
        for s in ("listing", "checkout"):
            stats = B.price_history_stats(
                p["id"], history, p["price"]["currency"], series=s)
            obs = [o["amount"] for o in history
                   if o["product_id"] == p["id"]
                   and o.get("series", "listing") == s]
            if obs:
                assert stats["min"] == min(obs), (p["id"], s)
            else:
                assert stats["min"] is None, (p["id"], s)


def test_dq04_cupon_sin_minimo_fuera_de_calculadora():
    """DQ-04 (G01): un cupón sin mínimo confirmado no entra en la
    calculadora; el precio efectivo nunca baja de 0."""
    coupons = load("coupons.json")
    calc = B.calculator_coupons(coupons)
    assert all(c.get("min_purchase") is not None for c in calc)
    # G-SELL: los mínimos de MXBF18/MXBF7 se confirmaron en checkout el
    # 3 dic 2026 (lote 10) y PJ1B7FVZ044J nació con mínimo confirmado.
    # Los 5 códigos AE vencieron ese mismo día a las 19:59 CT: desde
    # el 4 dic solo quedan las 3 promos de Mercado Libre.
    assert {c["id"] for c in calc} == {
        "ml-150-1200", "ml-10-electronicos",
        "ml-5-electronicos"}
    for c in calc:
        if c.get("discount_amount"):
            assert c["discount_amount"] > 0
    # El gate sigue vivo a nivel unitario: un cupón sin mínimo no entra.
    assert B.calculator_coupons([{
        "id": "x", "store": "aliexpress", "kind": "code", "title": "X",
        "code": "X", "discount_amount": 500, "discount_percent": None,
        "discount_cap": None, "min_purchase": None,
        "valid_until": None, "verified_in": "listing",
        "source_products": ["nintendo-switch-2"],
        "source_date": "2026-12-03"}]) == []


def test_dq05_cupon_vencido_no_aplicable():
    """DQ-05 (G01/G06): un cupón vencido no aparece como aplicable.
    Los 5 códigos AE del Cyber Monday vencieron el 3 dic 2026 y se
    quitaron del archivo (el archivo solo guarda cupones vigentes):
    el 4 dic solo quedan las 4 promos de Mercado Libre."""
    coupons = load("coupons.json")
    assert {c["id"] for c in B.active_coupons(coupons, "2026-12-04")} == {
        "ml-150-1200", "ml-10-electronicos", "ml-5-electronicos",
        "meli-dolar"}
    assert not {c["id"] for c in coupons} & {
        "mxbf18", "mxbf7", "mxbf2", "mxbf15", "pj1b7fvz044j"}


def test_dq06_descuento_consistente_en_todas_las_superficies(tmp_path):
    """DQ-06 (G04): el % de descuento coincide en fichas y artículos —
    una única función (list_discount, ROUND_HALF_UP) y el % sin
    redondear solo para ordenar/filtrar. En la tarjeta simplificada
    (mobile-first, 3 dic 2026) el % OFF ya no se muestra como texto:
    vive en data-discount (crudo, redondea al mismo entero) y en la
    ficha."""
    out = tmp_path / "site"
    B.build_site(out)
    rates = load("rates.json")
    history = load("price_history.json")
    for p in publishable():
        disc = B.list_discount(p)
        if disc is None:
            continue
        lista, pct = disc
        # Tarjeta: data-discount crudo que al redondear (half-up) da
        # el mismo entero; sin badge "% OFF" visible.
        card = B.product_card(p, rates, history)
        assert f">{pct}% OFF<" not in card, p["id"]
        raw = re.search(r'data-discount="([\d.]+)"', card)
        assert raw is not None, p["id"]
        assert int(Decimal(raw.group(1)).quantize(
            Decimal("1"), rounding=ROUND_HALF_UP)) == pct, p["id"]
        # Ficha: el medidor muestra el mismo entero.
        ficha = (out / "producto" / p["id"] / "index.html").read_text(
            encoding="utf-8")
        assert f"{pct}% OFF vs precio de lista" in ficha, p["id"]


def test_dq07_tienda_del_precio_coincide_con_la_fuente():
    """DQ-07 (G09): la tienda del precio coincide con la fuente — la
    primera tienda CON link, nunca una con link null."""
    stores = {s["id"]: s for s in load("stores.json")}
    for p in publishable():
        store = B.first_linked_store(p)
        assert store is not None, p["id"]
        assert store in stores, p["id"]
        assert p["links"].get(store) is not None, p["id"]


def test_dq08_score_entre_0_y_100():
    """DQ-08: el score Valor está entre 0 y 100."""
    history = load("price_history.json")
    for p in publishable():
        score = B.value_score(p, history)
        assert 0 <= score["total"] <= 100, (p["id"], score)
        assert score["label"] in (
            "Excelente valor", "Buen valor", "Valor regular",
            "Mejor esperar")


def test_dq09_marca_normalizada():
    """DQ-09 (G07): la marca corresponde a una entidad normalizada —
    nada de 'Banco', 'Bicicleta', 'Caminadora', 'Mario' o 'Creatina'."""
    generics = {"banco", "bicicleta", "caminadora", "mario", "creatina",
                "walking", "kettlebell", "tapete", "mancuerna", "shaker",
                "set", "licuadora"}
    for p in load("products.json"):
        assert B.brand_key(p["name"]) not in generics, p["name"]


def test_dq10_relacionados_compatibles(tmp_path):
    """DQ-10 (G11): los relacionados pertenecen a tipos compatibles —
    misma categoría o mismo nicho que la ficha, nunca del resto del
    catálogo (el catálogo real da ≥37 candidatos compatibles por
    producto, así que el tier 'resto' no se usa)."""
    out = tmp_path / "site"
    B.build_site(out)
    by_id = {p["id"]: p for p in publishable()}
    for pid, p in by_id.items():
        ficha = (out / "producto" / pid / "index.html").read_text(
            encoding="utf-8")
        section = ficha.split("También te puede interesar")[1].split(
            "</section>")[0]
        for rel_id in set(re.findall(r"/producto/([a-z0-9-]+)/", section)):
            rel = by_id[rel_id]
            assert (rel["category"] == p["category"]
                    or rel["niche"] == p["niche"]), (pid, rel_id)


def test_dq11_estadisticas_desde_el_catalogo_real(tmp_path):
    """DQ-11 (G08): las estadísticas se calculan desde el catálogo
    real — el conteo de tiendas es el de tiendas con productos vivos."""
    products = load("products.json")
    stores = load("stores.json")
    active = B.active_stores(products, stores)
    assert [s["id"] for s in active] == ["mercadolibre-mx", "aliexpress"]
    out = tmp_path / "site"
    B.build_site(out)
    home = (out / "index.html").read_text(encoding="utf-8")
    assert "<dd>2</dd>\n          <dt>Tiendas monitoreadas</dt>" in home


def test_dq12_top5_coincide_con_su_criterio():
    """DQ-12 (G09): un Top 5 coincide con su criterio — los 5 enlaces
    del post son el top 5 de flash_deals (% sin redondear)."""
    top5 = [p["id"] for p, _, _ in B.flash_deals(publishable())[:5]]
    post = (REPO / "data" / "posts"
            / "top-5-mayor-descuento-diciembre-2026.md").read_text(
                encoding="utf-8")
    links = re.findall(r"/producto/([a-z0-9-]+)/", post)
    assert links[:5] == top5


def test_dq13_precios_condicionados_con_su_condicion(tmp_path):
    """DQ-13 (G02): los precios condicionados incluyen su condición —
    toda ficha de AliExpress con checkout verificado dice que el total
    final varía según cuenta, cupones e impuestos."""
    out = tmp_path / "site"
    B.build_site(out)
    for p in publishable():
        if "aliexpress" not in (p.get("stores") or []):
            continue
        if B.checkout_range(p) is None:
            continue
        ficha = (out / "producto" / p["id"] / "index.html").read_text(
            encoding="utf-8")
        assert "El total final varía según tu cuenta, cupones e impuestos." in ficha, p["id"]


def test_dq14_sin_etiqueta_de_minimo_fuera_de_cobertura(tmp_path):
    """DQ-14 (P0-4): ninguna etiqueta de mínimo supera la cobertura
    disponible — con <7 observaciones ningún título generado dice
    'mínimo histórico', y el sitio construido no contiene la frase
    (la prosa editorial del post de Birdman ya se corrigió a 'precio
    más bajo registrado')."""
    out = tmp_path / "site"
    B.build_site(out)
    history = load("price_history.json")
    for p in publishable():
        stats = B.price_history_stats(
            p["id"], history, p["price"]["currency"], series="listing")
        verdict, tone = B.featured_verdict(p, history)
        if stats["count"] < 7:
            assert tone != "min", (p["id"], verdict)
    hits = [str(f) for f in out.rglob("*.html")
            if "mínimo histórico" in f.read_text(encoding="utf-8")]
    assert hits == [], hits


def test_dq15_fichas_y_enlaces_comerciales_accesibles(tmp_path):
    """DQ-15: fichas y enlaces comerciales accesibles — una ficha por
    producto publicable y al menos un link comercial no null."""
    out = tmp_path / "site"
    B.build_site(out)
    fichas = sorted((out / "producto").glob("*/index.html"))
    assert len(fichas) == len(publishable()) == 179
    for p in publishable():
        assert (out / "producto" / p["id"] / "index.html").is_file()
        assert any(v for v in (p.get("links") or {}).values()), p["id"]
