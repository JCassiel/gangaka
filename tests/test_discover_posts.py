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


def test_discover_comparison_html_honest_verb_and_disclosure():
    post = {
        "template": "expansion_comparativo",
        "title": "Comparé dos audífonos: barato vs caro",
        "price_checked": "2026-12-30",
        "cheap_item": {"name": "QCY T13 ANC", "price": "MX$442.90", "price_checked": "2026-12-30", "offer_link": "https://example.com/a"},
        "expensive_item": {"name": "Sony WH", "price": "MX$2,999", "price_checked": "2026-12-30", "offer_link": "https://example.com/b"},
        "market_context": {"text": "El segmento ANC subió en gama media.", "source": "Estudio interno"},
        "comparison_table": [{"feature": "Precio", "cheap": "MX$442.90", "expensive": "MX$2,999"}],
        "big_difference": "La cancelación de ruido en transporte público es el salto real.",
        "verdict_profiles": [
            {"profile": "Presupuesto ajustado", "pick": "QCY T13 ANC", "reason": "cubre lo básico"},
            {"profile": "Viaje diario", "pick": "Sony WH", "reason": "mejor aislamiento"},
        ],
    }
    html_out = B.discover_comparison_html(post, {})
    assert "Comparé lado a lado" in html_out
    assert "Probé lado a lado" not in html_out
    assert "Contexto de mercado" in html_out
    assert "La gran diferencia que justifica el precio" in html_out
    assert "Veredicto por perfil" in html_out
    assert "Enlaces de afiliado" in html_out
    assert "https://example.com/a" in html_out and "https://example.com/b" in html_out


def test_linter_blocks_comparison_without_today_prices_or_unrecorded_probe():
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "cmp_bad.md"
        p.write_text(
            "---\nslug: cmp-bad\ntemplate: expansion_comparativo\ntitle: \"Probé dos modelos\"\n"
            "price_checked: 2026-12-30\nimage: null\n---\n"
            "Probé ambos equipos hoy.\n",
            encoding="utf-8",
        )
        errs = DP.lint_post(p, today="2026-12-30")
        assert any("probé" in e for e in errs)
        assert any("cheap_item" in e for e in errs)
        assert any("expensive_item" in e for e in errs)
        assert any("market_context" in e for e in errs)
        assert any("big_difference" in e for e in errs)
        assert any("verdict_profiles" in e for e in errs)
        assert any("comparison_table" in e for e in errs)

