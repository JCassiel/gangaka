import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import build

def picks(verified):
    return [{"name": "X", "detailUrl": "/producto/x/", "image": "/img/x.jpg",
             "price": 499, "verified": verified}]

def ld(verified):
    html = build.build_hoy_itemlist_jsonld(picks(verified), "gangaka.com", today="2026-12-27")
    return json.loads(re.search(r">(.+)</script>", html).group(1))

def test_itemlist_hoy_availability_solo_reciente():
    d = ld("2026-12-20")
    assert d["@type"] == "ItemList" and d["numberOfItems"] == 1
    offer = d["itemListElement"][0]["item"]["offers"]
    assert offer["priceCurrency"] == "MXN"
    assert offer["availability"] == "https://schema.org/InStock"
    offer15 = ld("2026-12-05")["itemListElement"][0]["item"]["offers"]
    assert "availability" not in offer15
    assert "offers" not in ld("2026-11-01")["itemListElement"][0]["item"]

def test_itemlist_colecciones_kits_nombre_y_ruta():
    html = build.build_hoy_itemlist_jsonld(
        picks("2026-12-20"), "gangaka.com", today="2026-12-27",
        name="Kit home office", path="/kits/home-office/")
    d = json.loads(re.search(r">(.+)</script>", html).group(1))
    assert d["name"] == "Kit home office"
    assert d["url"] == "https://gangaka.com/kits/home-office/"
    src = (Path(__file__).resolve().parent.parent / "scripts/build.py").read_text()
    assert 'path="/colecciones/"' in src and 'path="/kits/"' in src

def test_itemlist_cupones_solo_activos_sin_codigo():
    coupons = [
        {"id": "a", "title": "$150 OFF", "store": "mercadolibre-mx",
         "code": "SECRETO", "valid_until": None,
         "source_date": "2026-12-20"},
        {"id": "b", "title": "Viejo", "store": "mercadolibre-mx",
         "valid_until": None, "source_date": "2026-11-01"},
    ]
    stores = {"mercadolibre-mx": {"name": "Mercado Libre"}}
    html = build.build_coupons_itemlist_jsonld(
        coupons, stores, "gangaka.com", today="2026-12-28")
    d = json.loads(re.search(r">(.+)</script>", html).group(1))
    assert d["numberOfItems"] == 1
    assert d["itemListElement"][0]["name"] == "$150 OFF — Mercado Libre"
    assert "SECRETO" not in html and "Cassiel" not in html
    assert build.build_coupons_itemlist_jsonld(
        coupons[1:], stores, "gangaka.com", today="2026-12-28") == ""

def test_itemlist_descubre_solo_recientes():
    src = (Path(__file__).resolve().parent.parent / "scripts/build.py").read_text()
    assert 'path="/descubre/"' in src
    assert "Gangas para deslizar verificadas" in src
    html = build.build_hoy_itemlist_jsonld(
        picks("2026-12-20"), "gangaka.com", today="2026-12-28",
        name="Gangas para deslizar verificadas", path="/descubre/")
    d = json.loads(re.search(r">(.+)</script>", html).group(1))
    assert d["url"] == "https://gangaka.com/descubre/"
    assert d["itemListElement"][0]["item"]["offers"]["availability"] == "https://schema.org/InStock"
