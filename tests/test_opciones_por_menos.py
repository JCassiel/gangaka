"""Bloque bajo CTA «Opciones por menos» (loop 20 dic 2026): misma
categoría, precio verificado MXN menor, máx. 3, diferencia real."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build", ROOT / "scripts/build.py")
B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)

def prod(pid, cat, amount, currency="MXN", status="verified"):
    return {"id": pid, "name": f"Prod {pid}", "category": cat,
            "price": {"status": status, "amount": amount, "currency": currency,
                      "source_date": "2026-12-19"},
            "stores": ["ml"], "links": {"ml": "https://example.com/x"}}

def test_solo_misma_categoria_mas_baratas_max3():
    base = prod("base", "audio", 1000)
    pool = [base, prod("a", "audio", 900), prod("b", "audio", 800),
            prod("c", "audio", 700), prod("d", "audio", 100),
            prod("cara", "audio", 1500), prod("otra", "hogar", 500),
            prod("usd", "audio", 500, "USD"),
            prod("sinver", "audio", 400, status="pending")]
    html = B.cheaper_alternatives_html(base, pool, {"ml": {"name": "Mercado Libre"}})
    assert "Opciones por menos" in html
    assert html.count("cta-more-row") == 3
    assert "Prod a" in html and "Prod d" not in html  # cercanas primero
    assert "cara" not in html and "otra" not in html and "usd" not in html
    assert "$100 MXN menos" in html and "verificado el 2026-12-19" in html
    assert "%" not in html

def test_sin_candidatas_o_sin_precio_se_oculta():
    base = prod("base", "audio", 1000)
    assert B.cheaper_alternatives_html(base, [base], {}) == ""
    assert B.cheaper_alternatives_html(prod("x", "audio", None), [base], {}) == ""

def test_ficha_solo_compara_pares_documentados(tmp_path):
    B.build_site(tmp_path)

    def ficha(product_id):
        return (tmp_path / "producto" / product_id / "index.html").read_text(
            encoding="utf-8")

    # Compartir categoría o marca no basta, ni siquiera si hay un artículo
    # que contrapone controles para distintas plataformas.
    for product_id in ("ugreen-hub-7-puertos-usb30", "8bitdo-ultimate-2c-bluetooth"):
        page = ficha(product_id)
        assert 'class="product-comparison"' not in page
        assert 'class="cta-more"' not in page
        assert "<span data-cpu-compare" not in page

    page = ficha("ugreen-uno-hub-6-en-1")
    comparison = page.split('class="product-comparison"', 1)[1].split(
        'class="related-products"', 1)[0]
    assert "/blog/hub-usb-c-416-vs-487-ugreen-4k30-vs-uno-10gbps-mexico-2026/" in comparison
    assert "/producto/ugreen-hub-usb-c-6-en-1-4k30hz/" in comparison
    assert "precios de publicación" in comparison
    for unrelated in ("ugreen-hub-7-puertos-usb30", "amazon-fire-tv-stick-4k-select",
                      "fifine-headset-71", "ugreen-cargador-65w-gan"):
        assert f"/producto/{unrelated}/" not in comparison

def test_escalon_arriba_mas_cercano_hasta_60():
    base = prod("base", "audio", 1000)
    pool = [base, prod("cerca", "audio", 1200), prod("lejos", "audio", 1500),
            prod("fuera", "audio", 2000), prod("otra", "hogar", 1100),
            prod("usd", "audio", 1100, "USD"),
            prod("sinver", "audio", 1100, status="pending")]
    html = B.step_up_html(base, pool, {"ml": {"name": "Mercado Libre"}})
    assert "Opción de mayor precio" in html and "Prod cerca" in html
    assert "lejos" not in html and "fuera" not in html and "otra" not in html
    assert "$200 MXN más" in html
    assert B.step_up_html(base, [base, prod("x", "audio", 2000)], {}) == ""

def test_por_hasta_100_excluye_escalon_y_frescura():
    base = prod("base", "audio", 1000)
    pool = [base, prod("escalon", "audio", 1030), prod("a", "audio", 1060),
            prod("b", "audio", 1100), prod("fuera", "audio", 1101),
            prod("otra", "hogar", 1050), prod("usd", "audio", 1050, "USD")]
    html = B.plus_100_html(base, pool, {"ml": {"name": "Mercado Libre"}})
    assert "Por hasta MX$100 más" in html
    assert "Prod a" in html and "Prod b" in html
    assert "escalon" not in html and "fuera" not in html and "otra" not in html
    assert "+$60 MXN" in html
    # Solo el escalón dentro de +100: bloque oculto, sin duplicar.
    assert B.plus_100_html(base, [base, prod("e", "audio", 1050)], {}) == ""
