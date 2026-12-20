"""Colecciones por impulso: solo precio verificado MXN con foto y afiliado."""
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def test_colecciones_en_build_y_home():
    build = (REPO / "scripts/build.py").read_text(encoding="utf-8")
    for slug in ("caprichos-menos-de-300", "que-comprar-con-500",
                 "que-comprar-con-1000", "para-tu-setup", "para-regalar"):
        assert slug in build
    assert 'pages["/colecciones/"]' in build
    bloque = build.split("Colecciones por impulso")[1][:2500]
    assert 'price["status"] != "verified"' in bloque
    assert '"MXN"' in bloque
    tpl = (REPO / "src/templates/colecciones.html").read_text(encoding="utf-8")
    for needle in ("mínimo observado", "Sin descuentos inventados",
                   "prefers-reduced-motion", "/descubre/"):
        assert needle in tpl
    assert "Verificado {" in build  # chip con fecha generado por tarjeta
    home = (REPO / "src/templates/index.html").read_text(encoding="utf-8")
    assert "/colecciones/caprichos-menos-de-300/" in home
    # Swipe sigue siendo la acción principal del hero.
    assert home.index("Descubre gangas deslizando") < home.index("/colecciones/")


def test_sorpresas_intercaladas_en_feed_sin_filtros():
    build = (REPO / "scripts/build.py").read_text(encoding="utf-8")
    assert 'class="feed-surprise"' in build
    assert "utm_medium=feed-sorpresa" in build
    assert "/colecciones/que-comprar-con-500/" in build
    js = (REPO / "src/templates/main.js").read_text(encoding="utf-8")
    assert 'querySelectorAll(".feed-surprise")' in js
    assert "countActiveFilters() === 0" in js
    css = (REPO / "src/styles/main.css").read_text(encoding="utf-8")
    assert ".feed-surprise[hidden]" in css


def test_joya_escondida_una_sola_verificada_vigente():
    build = (REPO / "scripts/build.py").read_text(encoding="utf-8")
    assert "feed-joya" in build and "Joya escondida" in build
    # Una sola, tras la tarjeta 12, otra categoría, precio MXN <=7 días.
    assert "_i + 1 == 12 and _joya_html" in build
    assert "_age > 7" in build
    assert "utm_campaign=joya-escondida" in build
    # WhatsApp a la ficha de Gangaka, nunca afiliado directo.
    assert "https://gangaka.com/producto/{_cand['id']}/" in build
    css = (REPO / "src/styles/main.css").read_text(encoding="utf-8")
    assert ".feed-joya-wa" in css


def test_kits_presupuesto_total_real():
    build = (REPO / "scripts/build.py").read_text(encoding="utf-8")
    assert 'pages["/kits/"]' in build
    assert "home-office-menos-de-1500" in build
    assert "fitness-en-casa-menos-de-2000" in build
    # Solo si junta >=3 y el total cabe; frescura <=30 días.
    assert "len(kit_picks) >= 3 and kit_total <= kit_budget" in build
    assert "<= 30" in build
    assert 'href="/kits/"' in build  # enlazado desde colecciones


def test_kits_sobrante_vigencia_y_sin_kit_total_literal():
    build = (REPO / "scripts/build.py").read_text(encoding="utf-8")
    assert "te sobran MX$" in build
    assert "verificación más antigua" in build
    assert "el envío no está incluido" in build
    assert "kit_total MX$" not in build  # no filtrar nombre de variable


def test_kit_whatsapp_no_va_en_intro_escapada():
    build = (REPO / "scripts/build.py").read_text(encoding="utf-8")
    assert "Compartir por WhatsApp" in build
    assert 'compartir: "' not in build  # la intro se escapa: HTML literal
