"""Tests for Semana 1 positioning plan (Gangaka v3.6.0):
- sitemap-purga.xml exists and only holds noindex URLs outside sitemap.xml
- /metodologia/ exists, is indexable, linked in footer, and has AboutPage JSON-LD
- gone-urls.json is emitted and _worker.js handles 410 Gone
- price_stats_90d_html renders semantic HTML without <table> tags
"""

import json
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"


def _locs(xml_path: Path) -> set[str]:
    root = ET.fromstring(xml_path.read_text(encoding="utf-8"))
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    return {el.text for el in root.findall(".//sm:loc", ns) if el.text}


def test_sitemap_purga_only_outside_main():
    purga = SITE / "sitemap-purga.xml"
    main_sm = SITE / "sitemap.xml"
    assert purga.is_file(), "Falta site/sitemap-purga.xml"
    purga_locs = _locs(purga)
    main_locs = _locs(main_sm)
    assert not (purga_locs & main_locs)
    robots = (SITE / "robots.txt").read_text(encoding="utf-8")
    assert "sitemap-purga.xml" not in robots


def test_metodologia_page_footer_and_schema():
    page = SITE / "metodologia" / "index.html"
    assert page.is_file(), "Falta site/metodologia/index.html"
    html = page.read_text(encoding="utf-8")
    assert "noindex" not in html.lower()
    assert "publishingPrinciples" in html
    home = (SITE / "index.html").read_text(encoding="utf-8")
    assert 'href="/metodologia/"' in home


def test_gone_urls_and_worker_410():
    gone = SITE / "gone-urls.json"
    assert gone.is_file()
    data = json.loads(gone.read_text(encoding="utf-8"))
    assert isinstance(data, list)
    worker = (ROOT / "src" / "worker" / "_worker.js").read_text(encoding="utf-8")
    assert "gone-urls.json" in worker
    assert "status: 410" in worker


def test_price_stats_90d_html_no_table():
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    import build  # type: ignore

    today = build.hoy_mexico()
    product = {"id": "prod-test", "price": {"amount": 900, "currency": "MXN"}}
    history = [
        {"product_id": "prod-test", "currency": "MXN", "series": "listing", "amount": 1000, "date": today},
        {"product_id": "prod-test", "currency": "MXN", "series": "listing", "amount": 1200, "date": today},
    ]
    out = build.price_stats_90d_html(product, history)
    assert "Precio hoy" in out
    assert "Promedio 90d" in out
    assert "Mínimo observado" in out
    assert "Veredicto" in out
    assert "<table" not in out.lower()


def test_descubre_y_cazadores_indexables_en_sitemap():
    # Piezas insignia de distribución/comunidad: la poda las dejaba
    # noindex; deben indexar sin inflar el sitemap (+2 URLs).
    import re as _re
    locs = _locs(SITE / "sitemap.xml")
    for slug in ("descubre", "cazadores"):
        page = (SITE / slug / "index.html").read_text(encoding="utf-8")
        tags = _re.findall(r'<meta\s+name="robots"\s+content="([^"]*)"', page, _re.I)
        assert tags and "noindex" not in tags[0], f"/{slug}/ no debe ser noindex: {tags}"
        assert any(u.endswith(f"/{slug}/") for u in locs), f"/{slug}/ fuera del sitemap"
