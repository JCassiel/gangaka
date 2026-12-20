"""Tarjeta compartible canvas en ficha (loop 20 dic 2026): solo precio
MXN verificado <=30 días con tienda y fecha; 9:16/1:1; sin afiliado."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build", ROOT / "scripts/build.py")
B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)

STORES = {"mercadolibre": {"name": "Mercado Libre"}}


def prod(amount=499.9, currency="MXN", status="verified",
         source_date="2026-12-17"):
    return {"id": "demo", "name": "Producto demo",
            "stores": ["mercadolibre"],
            "links": {"mercadolibre": "https://example.com/?ref=x"},
            "price": {"amount": amount, "min": None, "currency": currency,
                      "status": status, "source_date": source_date}}


def test_tarjeta_con_precio_verificado_reciente():
    html = B.share_card_html(prod(), STORES, today="2026-12-20")
    assert "Compartir tarjeta" in html
    assert 'data-price="MX$499.90"' in html
    assert 'data-store="Mercado Libre"' in html
    assert 'data-date="17 dic 2026"' in html
    assert 'data-share-format="9:16"' in html
    assert 'data-share-format="1:1"' in html
    assert "example.com" not in html  # sin afiliado en la tarjeta


def test_sin_tarjeta_si_viejo_o_no_verificado_o_no_mxn():
    assert B.share_card_html(prod(source_date="2026-11-01"), STORES,
                             today="2026-12-20") == ""
    assert B.share_card_html(prod(status="pending"), STORES,
                             today="2026-12-20") == ""
    assert B.share_card_html(prod(currency="USD"), STORES,
                             today="2026-12-20") == ""
    assert B.share_card_html(prod(), {}, today="2026-12-20") == ""


def test_js_canvas_dice_confirma_vigencia():
    js = (ROOT / "src/templates/main.js").read_text(encoding="utf-8")
    assert "Confirma vigencia en gangaka.com" in js
    assert "initShareCard();" in js
    assert "1920" in js and "1080" in js
