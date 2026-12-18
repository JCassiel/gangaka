"""WebSite/SearchAction + búsqueda enlazable ?q= (loop 17 dic 2026)."""
import json
from pathlib import Path

import build as B

ROOT = Path(__file__).resolve().parents[1]


def test_website_jsonld_search_action():
    html = B.build_website_jsonld(
        {"site_name": "Gangaka", "domain": "gangaka.com", "language": "es-MX"})
    data = json.loads(html.removeprefix('<script type="application/ld+json">')
                      .removesuffix("</script>"))
    assert data["@type"] == "WebSite"
    action = data["potentialAction"]
    assert action["@type"] == "SearchAction"
    assert action["target"]["urlTemplate"] == \
        "https://gangaka.com/?q={search_term_string}"
    assert "Cassiel" not in html


def test_catalogo_lee_y_sincroniza_q():
    js = (ROOT / "src/templates/main.js").read_text(encoding="utf-8")
    assert 'params.get("q")' in js
    assert 'url.searchParams.set("q", rawQ)' in js
