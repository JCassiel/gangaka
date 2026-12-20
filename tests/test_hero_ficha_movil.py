"""Hero de ficha móvil (loop 20 dic 2026, AntiGravity 390px en vivo:
foto UGREEN en y=5,751px tras toda la decisión). En móvil la foto
sube compacta antes del precio; escritorio conserva el sidebar."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSS = (ROOT / "src/styles/main.css").read_text(encoding="utf-8")


def test_foto_movil_arriba_compacta():
    bloque = CSS.split("@media (max-width: 899px)")[1].split("@media")[0]
    assert ".product-sidebar" in bloque and "display: contents" in bloque
    assert ".product-media" in bloque and "order: -1" in bloque
    assert "height: 180px" in bloque
    assert ".product-notes" in bloque and "order: 1" in bloque


def test_escritorio_sin_cambio():
    assert "grid-template-columns: minmax(0, 1.4fr) minmax(280px, 0.9fr)" in CSS
