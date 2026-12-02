"""Tests de la sección de juegos digitales: datos, puerta de publicación
y que nada se construya mientras todos los juegos son borradores."""

import json
from pathlib import Path

import build as B
import itad

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "data"


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def _game(**overrides):
    game = {
        "id": "hades",
        "steam_app_id": 1145360,
        "name": "Hades",
        "developer": "Supergiant Games",
        "genres": ["Acción", "Indie", "Rol"],
        "steam_price_mxn": 282.99,
        "steam_price_initial_mxn": 282.99,
        "steam_discount_pct": 0,
        "steam_price_source": "Steam API appdetails cc=MX",
        "steam_price_date": "2026-12-02",
        "reviews_positive_pct": 98,
        "reviews_total": 288614,
        "reviews_source": "SteamSpy",
        "reviews_date": "2026-12-02",
        "itad_id": "018d937f-012f-73b8-ab2c-898516969e6a",
        "itad_low_mxn": None,
        "key_region": "global",
        "eneba_url": "https://www.eneba.com/example-hades-key",
        "draft": False,
    }
    game.update(overrides)
    return game


def test_piloto_juegos_datos_verificados():
    """6 pilotos con cifras reales de Steam (2 dic 2026): todos pasan el
    criterio (≥80% positivas y ≥1.000 reseñas) y todos son borradores."""
    games = load("games.json")
    assert len(games) == 6
    assert {g["id"] for g in games} == {
        "stardew-valley", "hades", "hollow-knight", "terraria",
        "celeste", "vampire-survivors",
    }
    by_id = {g["id"]: g for g in games}
    assert by_id["stardew-valley"]["steam_price_mxn"] == 149.99
    assert by_id["hades"]["steam_price_mxn"] == 282.99
    assert by_id["hollow-knight"]["steam_price_mxn"] == 178.99
    assert by_id["terraria"]["steam_price_mxn"] == 123.99
    assert by_id["celeste"]["steam_price_mxn"] == 57.25
    assert by_id["vampire-survivors"]["steam_price_mxn"] == 59.0
    for g in games:
        assert g["reviews_positive_pct"] >= 97
        assert g["reviews_total"] >= 135000
        assert g["draft"] is True
        assert g["key_region"] == "por-verificar"
        assert g["eneba_url"] is None
        assert g["itad_id"] is None
        assert B.is_game_publishable(g) is False
    B.validate_games(games)


def test_puerta_publicacion_juegos():
    """is_game_publishable: solo juego completo, con región MX, link de
    Eneba y precio Steam. Cualquier hueco lo deja fuera."""
    assert B.is_game_publishable(_game()) is True
    assert B.is_game_publishable(_game(draft=True)) is False
    assert B.is_game_publishable(_game(key_region="por-verificar")) is False
    assert B.is_game_publishable(_game(key_region="eu")) is False
    assert B.is_game_publishable(_game(eneba_url=None)) is False
    assert B.is_game_publishable(_game(eneba_url="not-a-url")) is False
    assert B.is_game_publishable(_game(steam_price_mxn=None)) is False
    assert B.is_game_publishable(_game(key_region="latam")) is True
    assert B.is_game_publishable(_game(key_region="mx")) is True


def test_sin_paginas_de_juegos_mientras_todo_es_borrador(tmp_path):
    """Con los 6 pilotos en borrador no se construye nada de juegos: ni
    página de sección, ni fichas, ni menú, ni entradas en el sitemap."""
    out = tmp_path / "site"
    summary = B.build_site(out)
    assert summary["pages"] == 304
    assert summary["games"] == 0
    assert summary["game_drafts"] == 6
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    assert "juegos-digitales" not in sitemap
    home = (out / "index.html").read_text(encoding="utf-8")
    assert "Juegos digitales" not in home
    assert not (out / "juegos-digitales").exists()


def test_eneba_en_stores_sin_link():
    """Eneba está en stores.json como pendiente: sin link y sin inventar."""
    stores = {s["id"]: s for s in load("stores.json")}
    assert stores["eneba"]["referral_url"] is None
    assert stores["eneba"]["status"] == "pending-link"


def test_itad_cache_vacia_sin_archivo():
    """Sin data/games/itad_cache.json el build lee {} (la caché se
    refresca desde una red no bloqueada)."""
    assert B.load_itad_cache() == {}


def test_itad_cache_payload():
    """build_cache_payload extrae el mínimo histórico del overview v2
    (lowest.price.amount / shop.name / timestamp) y deja null lo que
    no trae."""
    entries = [
        {"id": "uuid-1",
         "current": {"price": {"amount": 149.99, "currency": "MXN"}},
         "lowest": {"price": {"amount": 89.99, "currency": "MXN"},
                    "shop": {"name": "Steam"},
                    "timestamp": "2025-06-15T00:00:00Z"}},
        {"id": "uuid-2",
         "current": {"price": {"amount": 59.0, "currency": "MXN"}},
         "lowest": None},
    ]
    payload = itad.build_cache_payload(
        entries, {"uuid-1": "stardew-valley", "uuid-2": "hades"},
        "2026-12-02")
    assert payload["stardew-valley"] == {
        "itad_id": "uuid-1", "low_mxn": 89.99, "low_currency": "MXN",
        "low_shop": "Steam", "low_date": "2025-06-15",
        "fetched_at": "2026-12-02",
    }
    assert payload["hades"]["low_mxn"] is None
    assert payload["hades"]["itad_id"] == "uuid-2"


def test_tarjeta_y_ficha_de_juego():
    """La tarjeta y la ficha usan cifras reales y no muestran mínimo
    histórico sin caché; con caché, lo muestran con atribución ITAD."""
    game = _game()
    card = B.game_card_html(game, {})
    assert "Hades" in card
    assert "$282.99 MXN" in card
    assert "Mínimo histórico" not in card
    ficha = B.game_ficha_html(game, {})
    assert "Comprar la clave en Eneba" in ficha
    assert "Mínimo histórico" not in ficha
    cache = {"hades": {"itad_id": "uuid-1", "low_mxn": 150.0,
                       "low_currency": "MXN", "low_shop": "Steam",
                       "low_date": "2025-06-15"}}
    assert "Mínimo histórico" in B.game_card_html(game, cache)
    ficha_con_low = B.game_ficha_html(game, cache)
    assert "$150 MXN" in ficha_con_low
    assert "IsThereAnyDeal" in ficha_con_low
