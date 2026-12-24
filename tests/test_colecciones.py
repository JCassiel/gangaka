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
    # Enlace en la sorpresa del feed generada por build (20 dic), no en hero.
    assert "/colecciones/caprichos-menos-de-300/?utm_source=home" in build
    assert "Descubre gangas deslizando" in home


def test_sorpresas_intercaladas_en_feed_sin_filtros():
    build = (REPO / "scripts/build.py").read_text(encoding="utf-8")
    assert 'class="feed-surprise{variant_class}"' in build
    for variant in ("caprichos", "presupuesto", "alerta"):
        assert f'("{variant}",' in build
    assert "utm_medium=feed-sorpresa" in build
    assert "/colecciones/que-comprar-con-500/" in build
    js = (REPO / "src/templates/main.js").read_text(encoding="utf-8")
    assert 'querySelectorAll(".feed-surprise:not(.feed-joya)")' in js
    assert "slot < capsulesPerPage" in js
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


def test_sin_sorpresas_vitrina_vs_checkout(tmp_path):
    """Loop 20 dic 2026: /sin-sorpresas/ solo checkout real verificado
    MXN <=14 días, diferencias en ambos sentidos, sin garantía."""
    import build as B
    B.build_site(tmp_path)
    page = tmp_path / "sin-sorpresas" / "index.html"
    assert page.is_file()
    html_out = page.read_text(encoding="utf-8")
    assert "Vitrina vs. checkout real" in html_out
    assert "no un precio garantizado" in html_out
    assert "código postal" in html_out
    assert "Vitrina MX$" in html_out
    assert "Checkout MX$" in html_out or "Checkout " in html_out
    assert "Revisado el 2026-12-" in html_out
    # Diferencias en ambos sentidos o igualdad declarada, nunca solo caídas.
    assert ("arriba de vitrina" in html_out
            or "igual a vitrina" in html_out
            or "bajo vitrina" in html_out)
    assert "Precio garantizado" not in html_out.replace(
        "no un precio garantizado", "").replace("Sin precios garantizados", "")
    sitemap = (tmp_path / "sitemap.xml").read_text(encoding="utf-8")
    assert "https://gangaka.com/sin-sorpresas/" in sitemap
    colecciones = (tmp_path / "colecciones" / "index.html").read_text(encoding="utf-8")
    assert 'href="/sin-sorpresas/"' in colecciones


def test_con500_por_categoria_solo_frescas():
    build = (REPO / "scripts/build.py").read_text(encoding="utf-8")
    bloque = build.split("por categoría (loop 20 dic 2026")[1][:2000]
    assert 'c["price"] <= 500' in bloque
    assert "<= 30" in bloque and "len(items) >= 3" in bloque
    assert "/colecciones/que-comprar-con-500/{cat}/" in build
    assert "no siempre incluye envío" in build
    assert "utm_source=whatsapp" in build  # comparte la página, no afiliado
