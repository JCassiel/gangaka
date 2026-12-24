"""Tests de la auditoría Gemini Top 4 (3 dic 2026): guía
«¿Vale la pena o espera?» + páginas «Alternativas por presupuesto
y uso» por categoría × banda."""

import json
from pathlib import Path

import pytest

import build as B

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "data"
SLUG = "guia-vale-la-pena-o-espera"


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    summary = B.build_site(out)
    return out, summary


def read(out, *parts):
    return (out.joinpath(*parts)).read_text(encoding="utf-8")


def publishable_verified():
    return [p for p in load("products.json")
            if B.is_publishable(p) and p["price"]["status"] == "verified"]


# --- Bandas (unidad, sin build) ---


def test_budget_band_fronteras():
    assert B.budget_band(499.99)[2] == "menos-de-500"
    assert B.budget_band(500)[2] == "500-a-1000"
    assert B.budget_band(999.99)[2] == "500-a-1000"
    assert B.budget_band(1000)[2] == "1000-a-2500"
    assert B.budget_band(2499.99)[2] == "1000-a-2500"
    assert B.budget_band(2500)[2] == "2500-a-5000"
    assert B.budget_band(4999.99)[2] == "2500-a-5000"
    assert B.budget_band(5000)[2] == "mas-de-5000"
    assert B.budget_band(25690.24)[2] == "mas-de-5000"


def test_budget_pages_solo_bandas_con_alternativas():
    history = load("price_history.json")
    pages = B.budget_pages(publishable_verified(), history)
    assert len(pages) == 29
    urls = [bp["url"] for bp in pages]
    assert len(urls) == len(set(urls))
    for bp in pages:
        # Cada página tiene al menos 2 productos: con 1 no hay
        # alternativas que comparar.
        assert len(bp["products"]) >= 2
        for p in bp["products"]:
            assert p["category"] == bp["category"]
            assert p["price"]["status"] == "verified"
            cur = B.current_amount(p)
            lo, hi, _slug, _label = bp["band"]
            assert (lo is None or cur >= lo) and (hi is None or cur < hi)
        # Orden: Valor desc, precio asc, id.
        totals = [B.value_score(p, history)["total"]
                  for p in bp["products"]]
        assert totals == sorted(totals, reverse=True)
    # Bandas conocidas (3 dic 2026, catálogo real).
    by_url = {bp["url"]: bp for bp in pages}
    assert len(by_url["/alternativas/audio/menos-de-500/"]["products"]) == 16
    assert len(by_url["/alternativas/audio/500-a-1000/"]["products"]) == 29
    assert len(by_url["/alternativas/wearables/menos-de-500/"]["products"]) == 5
    # Bandas de 1 producto NO se crean: no hay alternativas.
    assert "/alternativas/consolas/mas-de-5000/" not in by_url
    assert "/alternativas/localizadores/menos-de-500/" not in by_url
    assert "/alternativas/celulares/1000-a-2500/" not in by_url
    assert "/alternativas/celulares/2500-a-5000/" not in by_url
    assert "/alternativas/cocina/menos-de-500/" not in by_url


# --- Páginas generadas (con build) ---


def test_paginas_presupuesto_en_sitemap_y_categorias(site):
    out, summary = site
    assert summary["pages"] == 578
    sitemap = read(out, "sitemap.xml")
    assert sitemap.count("<url>") == 578
    for url in ("/alternativas/audio/menos-de-500/",
                "/alternativas/audio/500-a-1000/",
                "/alternativas/wearables/menos-de-500/",
                "/alternativas/pc-hardware/500-a-1000/"):
        assert f"https://gangaka.com{url}" in sitemap
    # La página de categoría enlaza a sus bandas; consolas y
    # localizadores no tienen sección (1 producto cada una).
    audio = read(out, "categoria", "audio", "index.html")
    assert 'href="/alternativas/audio/menos-de-500/"' in audio
    assert 'href="/alternativas/audio/500-a-1000/"' in audio
    assert "Alternativas por presupuesto" in audio
    consolas = read(out, "categoria", "consolas", "index.html")
    assert "Alternativas por presupuesto" not in consolas
    localizadores = read(out, "categoria", "localizadores", "index.html")
    assert "Alternativas por presupuesto" not in localizadores


def test_pagina_presupuesto_contenido(site):
    out, _ = site
    page = read(out, "alternativas", "audio", "menos-de-500", "index.html")
    assert "Audio por menos de MX$500" in page
    assert "16 productos en esta banda" in page
    assert "ORDENADOS POR VALOR" in page
    # 14 tarjetas con precio actual, mínimo observado y chip de Valor.
    assert page.count('<article class="product-card"') == 16
    assert page.count('class="value-chip') == 16
    assert page.count('class="card-minimum"') == 16
    # Dentro de la banda: Skullcandy a MX$279. Fuera: Q45 a MX$1,599.
    assert 'href="/producto/skullcandy-smokin-buds-xt/"' in page
    assert 'href="/producto/anker-soundcore-space-q45/"' not in page
    # Enlaza a la guía y a la categoría; no se enlaza a sí misma.
    assert 'href="/blog/guia-vale-la-pena-o-espera/"' in page
    assert 'href="/categoria/audio/"' in page
    assert 'href="/alternativas/audio/menos-de-500/"' not in page
    # Meta description corta (límite 160).
    import re
    desc = re.search(r'name="description" content="([^"]*)"', page)
    assert desc is not None
    assert len(desc.group(1)) <= 160


# --- Guía «¿Vale la pena o espera?» ---


def test_guia_cifras_coinciden_con_catalogo():
    by_id = {p["id"]: p for p in load("products.json")}
    history = load("price_history.json")
    # (hoy, mínimo observado) de cada ejemplo de la tabla.
    casos = {
        "gamesir-g7-se": (940.63, 768.52), # reverificado 21 dic 2026
        "mario-kart-world-switch-2": (1364.75, 1364.75),
        "anker-soundcore-space-q45": (1599.01, 1557.69),
        "huawei-freeclip-2": (2451.34, 2299.00),
        "tapo-c200": (558.16, 499.00),
    }
    for pid, (hoy, minimo) in casos.items():
        p = by_id[pid]
        assert p["price"]["amount"] == hoy
        rd = B.real_discount(p, history)
        assert rd["status"] == "ok"
        assert rd["min"] == minimo
    # Ultimate 2: lista inflada 12.7× el mínimo (reverificado 21 dic).
    rd = B.real_discount(by_id["8bitdo-ultimate-2"], history)
    assert rd["inflada"] is True
    assert round(rd["ratio"], 1) == 12.7
    # FreeClip 2: el tope de coherencia (79 -> 59).
    score = B.value_score(by_id["huawei-freeclip-2"], history)
    assert score["capped"] is True
    assert score["total"] == 59


def test_guia_calendario_coincide_con_events():
    events = load("events.json")["events"]
    by_id = {e["id"]: e for e in events}
    assert by_id["navidad-ae-2026"]["fecha_inicio"] == "2026-12-07"
    assert by_id["navidad-ae-2026"]["fecha_fin"] == "2026-12-13"
    assert by_id["temporada-ae-2026"]["fecha_inicio"] == "2026-12-15"
    assert by_id["temporada-ae-2026"]["fecha_fin"] == "2026-12-18"
    assert by_id["brand-day-ae-2026"]["fecha_inicio"] == "2026-12-20"
    assert by_id["brand-day-ae-2026"]["fecha_fin"] == "2026-12-23"
    assert by_id["payday-ae-2026"]["fecha_inicio"] == "2026-12-25"
    assert by_id["payday-ae-2026"]["fecha_fin"] == "2026-12-28"
    assert by_id["payday-ae-2026"]["por_confirmar"] is True


def test_guia_contenido_y_sin_promesas(site):
    out, _ = site
    page = read(out, "blog", SLUG, "index.html")
    # Cifras verificadas el 2, 3 y 4 de diciembre de 2026.
    for figure in ("MX$768.52", "MX$920.50", "MX$1,364.75", "MX$1,599.01",
                   "MX$1,557.69", "MX$2,451.34", "MX$2,299.00",
                   "MX$558.16", "MX$499.00", "MX$912.87", "MX$806.04",
                   "MX$10,031.30"):
        assert figure in page, figure
    # La regla: umbrales del medidor y del veredicto, sin contradecirlos.
    assert "más de 5% arriba" in page
    assert "32 de los 172 productos" in page
    # Sin promesas: no se garantiza que un precio vaya a bajar.
    assert "no garantiza que un precio baje" in page
    assert "garantizamos que baje" not in page
    # El −92% del Ultimate 2 se marca como falso, nunca como argumento.
    assert "es falso" in page
    # Calendario real de diciembre (data/events.json).
    assert "sábado 12 de diciembre" in page
    assert "15–18 de diciembre" in page
    assert "20–23 de diciembre" in page
    assert "por confirmar para México" in page
    # La lista inflada: 12.4 veces el mínimo.
    assert "12.4 veces" in page
    # Enlaces a las páginas de presupuesto y a las fichas.
    assert 'href="/alternativas/audio/menos-de-500/"' in page
    assert 'href="/alternativas/wearables/menos-de-500/"' in page
    # La portada editorial deriva de la foto del G7 SE y conserva el original.
    source = B.BLOG_IMAGES_DIR / "guia-vale-la-pena-o-espera.jpg"
    cover = f"portadas/blog-{source.stem}-{B.file_hash(source)}.jpg"
    assert f'src="/{cover}"' in page
    assert B.jpeg_dimensions(out / cover) == (1600, 900)
    assert (out / "blog-img" / source.name).is_file()
    # La guía está en el índice del blog y en el feed.
    blog_pages = [out / "blog/index.html", *out.glob("blog/pagina/*/index.html")]
    assert any(f'href="/blog/{SLUG}/"' in path.read_text(encoding="utf-8")
               for path in blog_pages)
    feed = read(out, "feed.xml")
    assert f"https://gangaka.com/blog/{SLUG}/" in feed
