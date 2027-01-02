"""Tests de higiene SEO y lenguaje prohibido para Gangaka (Semana 1)."""
from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"

FORBIDDEN_PROMISES = [
    re.compile(r"(?<!no\s)(?<!no está\s)(?<!no están\s)(?<!ni\s)\bgarantizad[oa]s?\b", re.I),
    re.compile(r"\bdinero\s+f[aá]cil\b", re.I),
    re.compile(r"\bcontrataci[oó]n\s+segura\b", re.I),
]


def _read_sitemap_urls() -> list[str]:
    sm = SITE / "sitemap.xml"
    assert sm.is_file(), "Falta site/sitemap.xml (ejecuta scripts/build.py)"
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    tree = ET.parse(sm)
    return [el.text for el in tree.findall(".//s:url/s:loc", ns) if el.text]


def test_sitemap_under_300_and_pruned_sections_excluded():
    urls = _read_sitemap_urls()
    assert 150 <= len(urls) < 300, f"Sitemap tiene {len(urls)} URLs (meta: <250-300)"
    assert not any("/noticias/" in u for u in urls), "/noticias/ no debe estar en sitemap"
    assert not any("/blog/pagina/" in u for u in urls), "Paginación >1 del blog no debe estar en sitemap"
    for thin_cat in ("consolas", "hogar", "localizadores", "robot-aspirador", "tablets", "tv"):
        assert not any(f"/categoria/{thin_cat}/" in u for u in urls), (
            f"Categoría thin <5 productos no debe estar en sitemap: {thin_cat}"
        )


def test_pruned_pages_have_noindex_follow_and_content_kept():
    for rel in (
        "noticias/index.html",
        "blog/pagina/2/index.html",
        "categoria/consolas/index.html",
    ):
        p = SITE / rel
        assert p.is_file(), f"No se debe borrar contenido: falta {p}"
        text = p.read_text(encoding="utf-8")
        tags = re.findall(r'<meta\s+name="robots"\s+content="([^"]*)"', text, re.I)
        assert tags == ["noindex, follow"], f"{rel} robots meta inesperado: {tags}"


def test_home_aligned_to_mexico_verified_offers_and_disclosure():
    home = (SITE / "index.html").read_text(encoding="utf-8")
    assert "para Latinoamérica" not in home.split("</title>")[0], "title no debe prometer Latinoamérica"
    assert "México" in home.split("</title>")[0] or "México" in home.split("</h1>")[0]
    assert "afiliado" in home.lower(), "Debe haber aviso visible de enlaces de afiliado en home"


def test_version_semver_bumped():
    site = json.loads((ROOT / "data" / "site.json").read_text(encoding="utf-8"))
    assert re.fullmatch(r"\d+\.\d+\.\d+", site["version"]), f"Versión inválida: {site['version']}"
    assert site["version"] == "3.6.25"


def test_no_forbidden_promises_in_key_templates():
    for path in (ROOT / "src" / "templates" / "index.html",):
        text = path.read_text(encoding="utf-8")
        for pat in FORBIDDEN_PROMISES:
            match = pat.search(text)
            assert not match, f"Promesa prohibida '{match.group(0)}' en {path}"


def test_seo_policy_documents_weekly_cap():
    policy = (ROOT / "docs" / "SEO_POLICY.md").read_text(encoding="utf-8")
    assert "5 URLs editoriales nuevas por semana" in policy


def test_editorial_precio_verificado_reciente_indexable_en_sitemap():
    urls = _read_sitemap_urls()
    assert "https://gangaka.com/blog/ugreen-nexode-165w-volvio-1548-mexico-2027/" in urls
    page = SITE / "blog/ugreen-nexode-165w-volvio-1548-mexico-2027/index.html"
    text = page.read_text(encoding="utf-8")
    assert "noindex" not in text.split("</head>")[0]
    assert "Cassiel" not in text


def test_sin_fuga_nombre_personal_en_sitio_publico():
    href_re = re.compile(r'href="[^"]*"', re.I)
    aff_re = re.compile(r"matt_word=cassielrom|/social/cassiel", re.I)
    for html_path in SITE.rglob("*.html"):
        raw = html_path.read_text(encoding="utf-8")
        cleaned = aff_re.sub("", href_re.sub('href=""', raw))
        assert "cassiel" not in cleaned.lower(), f"Fuga de nombre personal en {html_path}"
    css_path = SITE / "main.css"
    if css_path.is_file():
        assert "cassiel" not in css_path.read_text(encoding="utf-8").lower()

