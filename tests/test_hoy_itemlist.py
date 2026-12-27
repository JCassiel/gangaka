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
