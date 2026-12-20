"""Promesa de alertas sin contradicción (loop 20 dic 2026): la ficha
no niega las alertas locales por palabra clave de /seguimientos/."""
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent

def test_ficha_y_blog_no_niegan_alertas_locales():
    for name in ("product.html", "blog_post.html"):
        tpl = (ROOT / "src/templates" / name).read_text()
        assert "Todavía no hay alertas" not in tpl
        assert 'href="/seguimientos/"' in tpl
        assert "Sin correo ni Telegram" in tpl

def test_bloque_seguir_no_promete_avisos():
    build = (ROOT / "scripts/build.py").read_text()
    assert "todavía no hay canal de avisos" not in build
    assert "sin avisos fuera de él" in build
