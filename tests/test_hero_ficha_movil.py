"""Jerarquía de ficha en el orden de lectura del documento."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSS = (ROOT / "src/styles/main.css").read_text(encoding="utf-8")
TEMPLATE = (ROOT / "src/templates/product.html").read_text(encoding="utf-8")


def test_foto_movil_arriba_compacta():
    bloque = CSS.split("@media (max-width: 899px)")[1].split("@media")[0]
    assert "height: 180px" in bloque


def test_orden_de_lectura_y_columnas_en_escritorio():
    blocks = ("{{{ product_image_html }}}", "{{{ price_html }}}",
              'class="product-notes"', "{{{ buy_html }}}",
              "{{{ price_comparison_html }}}", "{{{ related_html }}}")
    positions = [TEMPLATE.index(block) for block in blocks]
    assert positions == sorted(positions)
    assert "grid-template-columns: minmax(280px, 0.9fr) minmax(0, 1.4fr)" in CSS
