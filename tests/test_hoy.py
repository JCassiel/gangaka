"""Selección del día /hoy/: verificadas, compartir WhatsApp con UTM."""
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def test_hoy_en_build_y_home():
    build = (REPO / "scripts/build.py").read_text(encoding="utf-8")
    assert 'pages["/hoy/"]' in build
    bloque = build.split("Selección del día (/hoy/)")[1][:6000]
    assert "col_items" in bloque  # solo verified MXN + foto + afiliado
    assert "wa.me/?text=" in bloque
    assert "utm_source=whatsapp" in build  # vive en hoy_share_text
    tpl = (REPO / "src/templates/hoy.html").read_text(encoding="utf-8")
    for needle in ("Compartir por WhatsApp", "Sin descuentos inventados",
                   "prefers-reduced-motion", "/descubre/", "/colecciones/"):
        assert needle in tpl
    home = (REPO / "src/templates/index.html").read_text(encoding="utf-8")
    assert "/hoy/?utm_source=home" in build  # sorpresa del feed, no hero
    assert "Descubre gangas deslizando" in home


def test_mas_barata_compartida_intro_whatsapp():
    import sys
    sys.path.insert(0, str(REPO / "scripts"))
    import build
    picks = [
        {"name": "Cara", "price": 900, "store": "Amazon México",
         "category": "audio", "verified": "2026-12-30"},
        {"name": "Barata", "price": 300, "store": "AliExpress",
         "category": "hogar", "verified": "2026-12-30"},
        {"name": "Sin precio", "price": 0, "store": "X",
         "category": "hogar", "verified": "2026-12-30"},
        {"name": "Media", "price": 500, "store": "Mercado Libre",
         "category": "setup", "verified": "2026-12-30"},
    ]
    assert build.mas_barata(picks)["name"] == "Barata"
    assert build.mas_barata(picks[2:3]) is None
    intro = build.hoy_intro_text(picks, picks, "2026-12-30")
    assert "La más barata: Barata a MX$300.00 en AliExpress" in intro
    share = build.hoy_share_text(picks, "gangaka.com", "2026-12-30")
    # Barata va entre los 3 listados: no se duplica en el gancho.
    assert share.count("Barata") == 1


def test_ahorro_conjunto_compartido_intro_whatsapp():
    import sys
    sys.path.insert(0, str(REPO / "scripts"))
    import build
    picks = [
        {"name": "A", "price": 300, "store": "AliExpress",
         "category": "audio", "verified": "2026-12-30", "savingVsMax": 100},
        {"name": "B", "price": 400, "store": "Amazon México",
         "category": "hogar", "verified": "2026-12-30", "savingVsMax": 50},
        {"name": "C", "price": 500, "store": "Mercado Libre",
         "category": "setup", "verified": "2026-12-30", "savingVsMax": 0},
    ]
    assert build.ahorro_conjunto(picks) == 150
    assert build.ahorro_conjunto(picks[:1]) is None
    assert "MX$150.00 bajo el máximo observado" in build.hoy_intro_text(picks, picks, "2026-12-30")
    assert "ahorro conjunto MX$150.00" in build.hoy_share_text(picks, "gangaka.com", "2026-12-30")


def test_bajo_500_compartido_intro_whatsapp():
    import sys
    sys.path.insert(0, str(REPO / "scripts"))
    import build
    picks = [
        {"name": "A", "price": 300, "store": "AliExpress",
         "category": "audio", "verified": "2026-12-30"},
        {"name": "B", "price": 500, "store": "Amazon México",
         "category": "hogar", "verified": "2026-12-30"},
        {"name": "C", "price": 0, "store": "Mercado Libre",
         "category": "setup", "verified": "2026-12-30"},
    ]
    assert build.bajo_500(picks) == 1
    assert "1 de los 3 cuesta menos de MX$500" in build.hoy_intro_text(picks, picks, "2026-12-30")
    assert "1 por menos de MX$500" in build.hoy_share_text(picks, "gangaka.com", "2026-12-30")


def test_en_minimo_compartido_intro_whatsapp():
    import sys
    sys.path.insert(0, str(REPO / "scripts"))
    import build
    picks = [
        {"name": "A", "price": 300, "store": "AliExpress",
         "category": "audio", "verified": "2026-12-30", "atMin": True},
        {"name": "B", "price": 600, "store": "Amazon México",
         "category": "hogar", "verified": "2026-12-30", "atMin": True},
        {"name": "C", "price": 700, "store": "Mercado Libre",
         "category": "setup", "verified": "2026-12-30"},
    ]
    assert build.en_minimo(picks) == 2
    assert "2 en su mínimo observado" in build.hoy_intro_text(picks, picks, "2026-12-30")
    assert "2 en su mínimo observado" in build.hoy_share_text(picks, "gangaka.com", "2026-12-30")


def test_picks_hoy_compartido_intro_whatsapp():
    import sys
    sys.path.insert(0, str(REPO / "scripts"))
    import build
    picks = [
        {"name": "A", "price": 300, "store": "AliExpress",
         "category": "audio", "verified": "2026-12-30"},
        {"name": "B", "price": 600, "store": "Amazon México",
         "category": "hogar", "verified": "2026-12-30"},
        {"name": "C", "price": 700, "store": "Mercado Libre",
         "category": "setup", "verified": "2026-12-29"},
    ]
    assert build.picks_hoy(picks, "2026-12-30") == 2
    assert build.picks_hoy(picks, "") == 0
    assert "2 de la selección con precio revisados hoy" in build.hoy_intro_text(picks, picks, "2026-12-30")
    assert "2 verificadas hoy" in build.hoy_share_text(picks, "gangaka.com", "2026-12-30")


def test_rango_precios_compartido_intro_whatsapp():
    import sys
    sys.path.insert(0, str(REPO / "scripts"))
    import build
    picks = [
        {"name": "A", "price": 300, "store": "AliExpress",
         "category": "audio", "verified": "2026-12-30"},
        {"name": "B", "price": 900, "store": "Amazon México",
         "category": "hogar", "verified": "2026-12-30"},
        {"name": "C", "price": 0, "store": "Mercado Libre",
         "category": "setup", "verified": "2026-12-30"},
    ]
    assert build.rango_precios(picks) == (300, 900)
    assert build.rango_precios(picks[:1]) is None
    assert "con precios de MX$300.00 a MX$900.00" in build.hoy_intro_text(picks, picks, "2026-12-30")
    assert "desde MX$300.00 hasta MX$900.00" in build.hoy_share_text(picks, "gangaka.com", "2026-12-30")


def test_diversidad_compartida_intro_whatsapp():
    import sys
    sys.path.insert(0, str(REPO / "scripts"))
    import build
    picks = [
        {"name": "A", "price": 300, "store": "AliExpress",
         "category": "audio", "verified": "2026-12-30"},
        {"name": "B", "price": 900, "store": "Amazon México",
         "category": "hogar", "verified": "2026-12-30"},
        {"name": "C", "price": 700, "store": "AliExpress",
         "category": "audio", "verified": "2026-12-30"},
    ]
    assert build.diversidad(picks) == (2, 2)
    assert build.diversidad([{"verified": "2026-12-30"}]) == (0, 0)
    assert "de 2 categorías en 2 tiendas" in build.hoy_intro_text(picks, picks, "2026-12-30")
    assert "2 categorías en 2 tiendas" in build.hoy_share_text(picks, "gangaka.com", "2026-12-30")


def test_verificadas_7d_compartida_intro_whatsapp():
    import sys
    sys.path.insert(0, str(REPO / "scripts"))
    import build
    picks = [
        {"name": "A", "price": 300, "store": "AliExpress",
         "category": "audio", "verified": "2026-12-30"},
        {"name": "B", "price": 900, "store": "Amazon México",
         "category": "hogar", "verified": "2026-12-20"},
        {"name": "C", "price": 700, "store": "AliExpress",
         "category": "audio", "verified": "basura"},
    ]
    assert build.verificadas_7d(picks, "2026-12-30") == 1
    assert build.verificadas_7d(picks, "") == 0
    assert "(1 verificadas en los últimos 7 días" in build.hoy_intro_text(picks, picks, "2026-12-30")
    assert "1 verificada en 7 días" in build.hoy_share_text(picks, "gangaka.com", "2026-12-30")
