import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import build

COUPONS = [{"id": "a", "title": "$150 OFF", "store": "mercadolibre-mx",
            "code": None, "valid_until": None,
            "source_date": "2026-12-20"}]


def test_cupones_faq_visible_y_schema_coinciden(monkeypatch):
    monkeypatch.setattr(build, "hoy_mexico", lambda: "2026-12-28")
    visible = build.coupons_faq_html(COUPONS)
    assert "Preguntas frecuentes" in visible
    assert "listamos 1 promos" in visible
    assert "usado hace" not in visible.lower()
    d = json.loads(re.search(
        r">(.+)</script>", build.build_coupons_faq_jsonld(COUPONS)
    ).group(1))
    assert d["@type"] == "FAQPage" and len(d["mainEntity"]) == 3
    assert "Cassiel" not in visible


def test_cupones_faq_sin_activos(monkeypatch):
    monkeypatch.setattr(build, "hoy_mexico", lambda: "2026-12-28")
    assert "no hay cupones verificados" in build.coupons_faq_html([])
