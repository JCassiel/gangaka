from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_ficha_enlaza_canal_telegram():
    html = (ROOT / "src/templates/product.html").read_text(encoding="utf-8")
    assert "https://t.me/gangakaoficial" in html


def test_blog_enlaza_swipe_y_hoy():
    html = (ROOT / "src/templates/blog_post.html").read_text(encoding="utf-8")
    assert "/descubre/?utm_source=blog" in html
    assert "/hoy/?utm_source=blog" in html


def test_blog_hub_reyes_por_presupuesto():
    html = (ROOT / "src/templates/blog_index.html").read_text(encoding="utf-8")
    assert "Reyes por presupuesto" in html
    for slug in [
        "regalos-tech-menos-500-mexico-2026",
        "regalos-tech-500-a-1000-mexico-2026",
        "regalos-tech-12500-o-mas-mexico-2026",
    ]:
        assert f"/blog/{slug}/" in html
        assert (ROOT / "data/posts" / f"{slug}.md").exists()


def test_hoy_enlaza_canal_telegram():
    html = (ROOT / "src/templates/hoy.html").read_text(encoding="utf-8")
    assert "https://t.me/gangakaoficial" in html


def test_noticias_enlaza_canal_telegram_tras_la_lista():
    html = (ROOT / "src/templates/news_index.html").read_text(encoding="utf-8")
    assert html.count("https://t.me/gangakaoficial") == 1
    assert html.index("{{{ news_list_html }}}") < html.index("https://t.me/gangakaoficial")
    assert 'target="_blank" rel="noopener"' in html
    assert "no alertas personalizadas" in html


def test_blog_index_enlaza_canal_telegram_tras_la_lista():
    html = (ROOT / "src/templates/blog_index.html").read_text(encoding="utf-8")
    assert html.count("https://t.me/gangakaoficial") == 1
    assert html.index("{{{ blog_list_html }}}") < html.index("https://t.me/gangakaoficial")
    assert 'target="_blank" rel="noopener"' in html
    assert "no alertas personalizadas" in html


def test_descubre_enlaza_canal_telegram():
    html = (ROOT / "src/templates/descubre.html").read_text(encoding="utf-8")
    assert html.count("https://t.me/gangakaoficial") == 1
    assert "no alertas personalizadas" in html


def test_cazadores_enlaza_canal_telegram():
    html = (ROOT / "src/templates/cazadores.html").read_text(encoding="utf-8")
    assert html.count("https://t.me/gangakaoficial") == 1
    assert "no alertas personalizadas" in html


def test_cupones_enlaza_canal_telegram():
    html = (ROOT / "src/templates/cupones.html").read_text(encoding="utf-8")
    assert html.count("https://t.me/gangakaoficial") == 1
    assert "no alertas personalizadas" in html


def test_radar_minimos_enlaza_canal_telegram():
    html = (ROOT / "src/templates/descuentos-reales.html").read_text(encoding="utf-8")
    assert html.count("https://t.me/gangakaoficial") == 1
    assert "utm_source=radar-minimos" in html
    assert "no alertas personalizadas" in html


def test_colecciones_enlaza_canal_telegram():
    html = (ROOT / "src/templates/colecciones.html").read_text(encoding="utf-8")
    assert html.count("https://t.me/gangakaoficial") == 1
    assert "utm_source=colecciones" in html
    assert "no alertas personalizadas" in html


def test_categoria_enlaza_canal_telegram():
    html = (ROOT / "src/templates/category.html").read_text(encoding="utf-8")
    assert html.count("https://t.me/gangakaoficial") == 1
    assert "utm_source=categoria" in html
    assert "no alertas personalizadas" in html
