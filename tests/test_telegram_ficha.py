from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_ficha_enlaza_canal_telegram():
    html = (ROOT / "src/templates/product.html").read_text(encoding="utf-8")
    assert "https://t.me/gangakaoficial" in html


def test_blog_enlaza_swipe_y_hoy():
    html = (ROOT / "src/templates/blog_post.html").read_text(encoding="utf-8")
    assert "/descubre/?utm_source=blog" in html
    assert "/hoy/?utm_source=blog" in html
