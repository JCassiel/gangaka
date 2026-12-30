"""Tests para plantillas Discover y linter bloqueante en Gangaka."""
from pathlib import Path
import tempfile
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import scripts.build as B
import scripts.discover_posts as DP


def test_discover_helpers_empty_for_legacy_post():
    legacy = {"type": "listicle", "title": "Legacy", "body_html": "<p>Hola</p>"}
    assert B.discover_verdict_bullets_html(legacy) == ""
    assert B.discover_purchase_top_html(legacy, {}) == ""
    assert B.discover_pros_contras_html(legacy) == ""
    assert B.discover_specs_html(legacy) == ""
    assert B.discover_faq_html(legacy) == ""
    assert B.discover_faq_jsonld(legacy) == ""


def test_discover_helpers_render_blocks_and_disclosure():
    post = {
        "type": "news",
        "template": "xataka_oferta",
        "offer_link": "https://example.com/producto?tag=gangaka-20",
        "offer_store": "Amazon México",
        "verdict_bullets": ["Punto 1", "Punto 2", "Punto 3"],
        "pros": ["Precio bajo"],
        "contras": ["Stock limitado"],
        "specs": [{"label": "Pantalla", "value": "6.5 pulgadas"}],
        "faq": [{"q": "¿Vale la pena?", "a": "Sí, si buscas precio real."}],
    }
    vb = B.discover_verdict_bullets_html(post)
    assert "Punto 1" in vb and "Punto 3" in vb
    cta = B.discover_purchase_top_html(post, {})
    assert "Amazon México" in cta
    assert "Enlace de afiliado" in cta
    pc = B.discover_pros_contras_html(post)
    assert "Precio bajo" in pc and "Stock limitado" in pc
    sp = B.discover_specs_html(post)
    assert "<strong>Pantalla:</strong>" in sp
    fq = B.discover_faq_html(post)
    assert "¿Vale la pena?" in fq
    jld = B.discover_faq_jsonld(post)
    assert '"@type": "FAQPage"' in jld


def test_linter_blocks_incomplete_draft():
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "bad.md"
        p.write_text(
            "---\nslug: bad\ntemplate: xataka_oferta\nprice_checked: 2020-01-01\nimage: null\n---\n"
            "Texto corto sin aviso.\n",
            encoding="utf-8",
        )
        errs = DP.lint_post(p, today="2026-12-29")
        assert any("price_checked" in e for e in errs)
        assert any("imagen grande" in e for e in errs)
        assert any("aviso de afiliación" in e for e in errs)
        assert any("verdict_bullets" in e for e in errs)
        assert any("pros y contras" in e for e in errs)
        assert any("FAQ" in e for e in errs)
