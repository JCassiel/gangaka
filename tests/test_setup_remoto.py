"""Tests de la auditoría Gemini Top 6 (3 dic 2026): página
/setup-remoto/ de Gangaka, colección conjunta con la guía de TrabajaIA."""

import html
import json
from pathlib import Path

import pytest

import build as B

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "data"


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


# --- Grupos (unidad, sin build) ---


def test_setup_groups_solo_categorias_de_escritorio():
    history = load("price_history.json")
    groups = B.setup_groups(publishable_verified(), history)
    assert [g["category"] for g in groups] == [
        "audio", "pc-hardware", "tablets", "celulares", "hogar-inteligente"]
    # Conteos conocidos (3 dic 2026, catálogo real).
    by_cat = {g["category"]: g for g in groups}
    assert len(by_cat["audio"]["products"]) == 68
    assert len(by_cat["pc-hardware"]["products"]) == 31
    assert len(by_cat["tablets"]["products"]) == 3
    assert len(by_cat["celulares"]["products"]) == 7
    assert len(by_cat["hogar-inteligente"]["products"]) == 6
    for group in groups:
        # Orden: Valor desc, precio asc, id.
        totals = [B.value_score(p, history)["total"]
                  for p in group["products"]]
        assert totals == sorted(totals, reverse=True)
        for p in group["products"]:
            assert p["category"] == group["category"]
            assert p["price"]["status"] == "verified"
    # Fuera: wearables, equipo, juegos y demás no son escritorio.
    assert "wearables" not in [g["category"] for g in groups]
    assert "equipo" not in [g["category"] for g in groups]


# --- Página generada (con build) ---


def test_pagina_setup_remoto_en_sitemap_y_menu(site):
    out, summary = site
    assert summary["pages"] == 496
    page = read(out, "setup-remoto", "index.html")
    assert "Setup remoto" in page
    assert "115 productos para tu setup" in page
    for label in ("Audio", "PC y hardware", "Tablets", "Celulares",
                  "Hogar inteligente"):
        assert label in page
    # Enlace a la guía conjunta de TrabajaIA (y de vuelta, la guía
    # enlaza aquí).
    assert ("https://trabajaia.com/guias/setup-remoto-para-entrenar-ia/"
            in page)
    # Cada producto del grupo aparece con enlace a su ficha.
    # (La tarjeta escapa el nombre en HTML: apóstrofes y demás.)
    history = load("price_history.json")
    for group in B.setup_groups(publishable_verified(), history):
        for p in group["products"]:
            assert html.escape(p["name"]) in page
            assert f'href="/producto/{p["id"]}/"' in page
    # Sitemap y menú: la página existe y se enlaza en toda la web.
    sitemap = read(out, "sitemap.xml")
    assert sitemap.count("<url>") == 496
    assert "https://gangaka.com/setup-remoto/" in sitemap
    home = read(out, "index.html")
    assert "https://gangaka.com/setup-remoto/" in sitemap
    assert "Setup remoto" in page
