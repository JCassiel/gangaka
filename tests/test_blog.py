"""Tests de la sección /blog/ de Gangaka: borradores, posts de producto,
listicle, JSON-LD y enlaces internos (plan §3)."""

import json
import re
import shutil
from pathlib import Path

import pytest

import build as B

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "data"


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def published_data(tmp_path, slugs):
    """Copia data/ a tmp y quita `draft: true` de los posts indicados
    (los ya publicados se dejan como están)."""
    dest = tmp_path / "data"
    shutil.copytree(DATA, dest)
    for slug in slugs:
        path = dest / "posts" / f"{slug}.md"
        text = path.read_text(encoding="utf-8")
        path.write_text(text.replace("draft: true", "draft: false"),
                        encoding="utf-8")
    return dest


def use_data(monkeypatch, data_dir):
    monkeypatch.setattr(B, "DATA_DIR", data_dir)
    monkeypatch.setattr(B, "POSTS_DIR", data_dir / "posts")


ALL_DRAFTS = ["ayn-thor-base", "ayn-thor-max", "nintendo-switch-2",
              "top-5-mayor-descuento-diciembre-2026",
              "ugreen-caja-ssd-m2-20gbps",
              "mountup-soporte-doble-brazo-mc8014b",
              "logitech-combo-mk250",
              "signa-hervidor-electrico-18l",
              "ugreen-cargador-65w-gan",
              "ninja-crispi-freidora-aire",
              "amazon-echo-dot-5",
              "ugreen-steam-deck-dock-6-en-1"]


# Posts ronda 3 (publicados 1 dic 2026).
NEW_DRAFTS = ["xiaomi-smart-band-9-active", "tapo-c200",
              "xiaomi-tv-box-s-3rd-gen", "8bitdo-ultimate-2c"]

# Borrador nuevo (listicle fitness): no se genera hasta quitarle draft.
NEW_DRAFTS_FITNESS = ["top-5-fitness-diciembre-2026"]


# --- Frontmatter y carga de posts ---


def test_parse_post_file_frontmatter():
    fm, body = B.parse_post_file(DATA / "posts" / "ayn-thor-base.md")
    assert fm["slug"] == "ayn-thor-base"
    assert fm["date"] == "2026-12-01"
    assert fm["updated"] == "2026-12-01"
    assert fm["type"] == "product"
    assert fm["product_id"] == "ayn-thor-base"
    assert "draft" not in fm  # publicado: sin línea draft
    assert body.startswith('Si llevas meses diciendo "ya no juego como antes"')


def test_parse_post_file_sin_frontmatter_falla(tmp_path):
    bad = tmp_path / "mal.md"
    bad.write_text("Sin frontmatter\n", encoding="utf-8")
    with pytest.raises(ValueError, match="frontmatter"):
        B.parse_post_file(bad)


def test_load_posts_publicados_y_borradores():
    posts, errors, drafts = B.load_posts(
        DATA / "posts", {p["id"]: p for p in load("products.json")})
    assert len(posts) == 16
    assert errors == []
    assert drafts == 77  # listicle fitness + 7 fitness + 7 tech + 5 ronda 4 + 5 ronda 5 + 4 ronda 6 + 3 reservas + 1 Redmi Watch 6 + 3 reservas ronda 6 + 3 ronda 7 ML + 2 ronda 7 AE + 3 ronda 8 ML + 2 ronda 8 AE + 2 ronda 9 ML + 3 ronda 10 + 1 ronda 11 + 1 ronda 13 + 2 ronda 14 + 4 ronda 15 + 2 ronda 16 + 2 ronda 17 + 4 ronda 18 + 1 ronda 19 + 3 ronda 20 + 2 ronda 22 (2 dic) + 1 ronda 24 AE (Cove Pro, 2 dic)


def test_checkout_range_en_datos():
    by_id = {p["id"]: p for p in load("products.json")}
    assert B.checkout_range(by_id["ayn-thor-base"]) == (6612.56, 7632.56)
    assert B.checkout_range(by_id["ayn-thor-max"]) == (9156.64, 10876.64)
    assert B.checkout_range(by_id["nintendo-switch-2"]) is None
    assert B.checkout_range(by_id["sony-wh-1000xm5"]) is None


def test_format_range_y_precio_del_post():
    assert B.format_range(6612.56, 7632.56, "MXN") == "MX$6,612.56–7,632.56"
    by_id = {p["id"]: p for p in load("products.json")}
    assert B.post_price_display(by_id["ayn-thor-base"]) == "MX$6,612.56–7,632.56"
    assert B.post_price_display(by_id["ayn-thor-max"]) == "MX$9,156.64–10,876.64"
    assert B.post_price_display(by_id["nintendo-switch-2"]) == "$10,999 MXN"


def test_validate_products_rango_checkout():
    ok = {"id": "x", "niche": "tech", "category": "audio",
          "price": {"status": "verified", "currency": "MXN", "amount": 100,
                    "min": None, "max": None,
                    "checkout_min": 90, "checkout_max": 110,
                    "source": "s", "source_date": "2026-12-01"},
          "links": {"aliexpress": "https://s.click.aliexpress.com/e/_x"},
          "stores": ["aliexpress"]}
    B.validate_products([ok])  # no lanza
    with pytest.raises(ValueError, match="van juntos"):
        B.validate_products([dict(ok, price={**ok["price"], "checkout_max": None})])
    with pytest.raises(ValueError, match="invertido"):
        B.validate_products([dict(ok, price={**ok["price"],
                                            "checkout_min": 120})])


# --- Posts publicados: contenido generado desde los datos ---


def test_posts_publicados_en_indice_y_sitemap(tmp_path):
    out = tmp_path / "site"
    summary = B.build_site(out)
    assert summary["pages"] == 114
    assert summary["posts"] == 16
    assert summary["drafts"] == 77
    blog_index = (out / "blog" / "index.html").read_text(encoding="utf-8")
    assert "Próximamente" not in blog_index
    for slug in ALL_DRAFTS + NEW_DRAFTS:
        assert f"/blog/{slug}/" in blog_index
        assert (out / "blog" / slug / "index.html").is_file()
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    assert "https://gangaka.com/blog/" in sitemap
    for slug in ALL_DRAFTS + NEW_DRAFTS:
        assert f"/blog/{slug}/" in sitemap
    # Los borradores no se generan: ni página, ni índice, ni sitemap.
    for slug in NEW_DRAFTS_FITNESS:
        assert f"/blog/{slug}/" not in blog_index
        assert f"https://gangaka.com/blog/{slug}/" not in sitemap
        assert not (out / "blog" / slug / "index.html").is_file()
    home = (out / "index.html").read_text(encoding="utf-8")
    assert "Del blog" in home
    # La home lista los 3 más recientes (misma fecha: desempata el slug
    # descendente): TV Box, Band y dock UGREEN.
    for slug in ("xiaomi-tv-box-s-3rd-gen", "xiaomi-smart-band-9-active",
                 "ugreen-steam-deck-dock-6-en-1"):
        assert f"/blog/{slug}/" in home
    assert "/blog/ayn-thor-base/" not in home


@pytest.fixture()
def published_site(tmp_path, monkeypatch):
    data_dir = published_data(tmp_path, ALL_DRAFTS)
    use_data(monkeypatch, data_dir)
    out = tmp_path / "site"
    summary = B.build_site(out)
    return out, summary


def read(out, *parts):
    return (out.joinpath(*parts)).read_text(encoding="utf-8")


def test_posts_publicados_resumen(published_site):
    out, summary = published_site
    assert summary["pages"] == 114  # 22 base + 16 posts + 13 fichas fitness + 4 ronda 3 + 5 fichas ronda 4 + 5 fichas ronda 5 + 8 fichas ronda 6/reservas + 3 fichas ronda 7 ML + 2 fichas ronda 7 AE + 3 fichas ronda 8 ML + 2 fichas ronda 8 AE + 2 fichas ronda 9 ML + 1 ficha ronda 10 ML + 2 fichas ronda 10 AE + 1 ficha ronda 11 AE + 1 ficha ronda 13 AE + 2 fichas ronda 14 AE + 4 fichas ronda 15 AE + 2 fichas ronda 16 AE + 2 fichas ronda 17 AE + 4 fichas ronda 18 AE + 1 ficha ronda 19 AE + 3 fichas ronda 20 AE + 2 fichas ronda 22 AE + 1 ficha Cove Pro ronda 24 AE (2 dic)
    assert summary["posts"] == 16
    assert summary["drafts"] == 77  # listicle fitness + 7 fitness + 7 tech + 5 ronda 4 + 5 ronda 5 + 4 ronda 6 + 3 reservas + 1 Redmi Watch 6 + 3 reservas ronda 6 + 3 ronda 7 ML + 2 ronda 7 AE + 3 ronda 8 ML + 2 ronda 8 AE + 2 ronda 9 ML + 3 ronda 10 + 1 ronda 11 + 1 ronda 13 + 2 ronda 14 + 4 ronda 15 + 2 ronda 16 + 2 ronda 17 + 4 ronda 18 + 1 ronda 19 + 3 ronda 20 + 2 ronda 22 (2 dic) + 1 ronda 24 AE (Cove Pro, 2 dic)
    sitemap = read(out, "sitemap.xml")
    assert sitemap.count("<url>") == 114
    for slug in ALL_DRAFTS:
        assert f"https://gangaka.com/blog/{slug}/" in sitemap


def test_post_thor_base_titulo_veredicto_tabla_y_compra(published_site):
    out, _ = published_site
    html_text = read(out, "blog", "ayn-thor-base", "index.html")
    assert "AYN Thor Base 8+128 hoy: MX$6,612.56–7,632.56 (mínimo histórico)" in html_text
    assert "VEREDICTO" in html_text
    assert "Mínimo histórico" in html_text
    assert "Confianza del mínimo: baja" in html_text
    assert "1 observación" in html_text
    # Sparkline + tabla de observaciones generadas desde price_history.json.
    assert "sparkline sparkline--detail" in html_text
    assert "<td>2026-12-01</td>" in html_text
    assert "AliExpress" in html_text
    assert "$7,372.90 MXN" in html_text
    assert "Verificación manual" in html_text
    # Botón de compra con el link real verificado.
    assert "https://s.click.aliexpress.com/e/_c3cUz5xX" in html_text
    assert 'rel="sponsored nofollow"' in html_text
    # JSON-LD Article (plan §3.2) y fecha de actualización.
    assert '"@type": "Article"' in html_text
    assert '"datePublished": "2026-12-01"' in html_text
    assert "Precios verificados el 2026-12-01" in html_text
    assert "Cassiel" not in html_text


def test_post_thor_max_rango(published_site):
    out, _ = published_site
    html_text = read(out, "blog", "ayn-thor-max", "index.html")
    assert "AYN Thor Max hoy: MX$9,156.64–10,876.64 (mínimo histórico)" in html_text
    assert "https://s.click.aliexpress.com/e/_c3cUz5xX" in html_text
    assert '"@type": "Article"' in html_text


def test_post_switch2_precio_y_link_ml(published_site):
    out, _ = published_site
    html_text = read(out, "blog", "nintendo-switch-2", "index.html")
    assert "Nintendo Switch 2 hoy: $10,999 MXN (mínimo histórico)" in html_text
    assert "https://meli.la/2XVAr65" in html_text
    assert "Mercado Libre" in html_text
    assert "$10,999 MXN" in html_text


def test_post_listicle_top5(published_site):
    out, _ = published_site
    html_text = read(out, "blog", "top-5-mayor-descuento-diciembre-2026", "index.html")
    assert "Top 5 ofertas con mayor descuento (diciembre 2026)" in html_text
    assert '"@type": "Article"' in html_text
    # Los 5 puestos, cada uno con enlace a su ficha.
    for pid in ("huawei-freeclip-2", "huawei-freeclip",
                "mario-kart-world-switch-2", "nintendo-switch-2", "ayn-thor-max"):
        assert f"/producto/{pid}/" in html_text
    assert "42% OFF" in html_text
    assert "35% OFF" in html_text
    # El criterio explica por qué los Sony XM5 no entran.
    assert "WH-1000XM5" in html_text
    assert "no publica precio de lista" in html_text


def test_ficha_enlaza_a_su_post_y_home_lista_recientes(published_site):
    out, _ = published_site
    ficha = read(out, "producto", "ayn-thor-base", "index.html")
    assert "/blog/ayn-thor-base/" in ficha
    assert "Leer el análisis completo en el blog" in ficha
    # Un producto sin post no enlaza a ningún post (la navegación al
    # índice /blog/ sí aparece en todas las páginas).
    ficha_sony = read(out, "producto", "sony-wh-1000xm5", "index.html")
    assert "Leer el análisis completo en el blog" not in ficha_sony
    assert "/blog/sony-wh-1000xm5/" not in ficha_sony
    home = read(out, "index.html")
    # La home lista los 3 más recientes (misma fecha: desempata el slug
    # descendente): TV Box, Band y dock UGREEN. Thor Max queda fuera
    # del top 3 pero sí está en el índice del blog.
    assert "/blog/xiaomi-tv-box-s-3rd-gen/" in home
    assert "/blog/xiaomi-smart-band-9-active/" in home
    assert "/blog/ugreen-steam-deck-dock-6-en-1/" in home
    blog_index = read(out, "blog", "index.html")
    assert "AYN Thor Base 8+128 hoy" in blog_index
    assert "/blog/ayn-thor-base/" in blog_index


def test_blog_sin_nombre_personal(published_site):
    out, _ = published_site
    for page in (out / "blog").rglob("*.html"):
        assert "Cassiel" not in page.read_text(encoding="utf-8")


def test_meta_description_post_producto(published_site):
    out, _ = published_site
    html_text = read(out, "blog", "ayn-thor-base", "index.html")
    m = re.search(r'<meta name="description" content="([^"]+)">', html_text)
    assert m is not None
    assert len(m.group(1)) <= 160
    assert "MX$6,612.56" in m.group(1)
    assert "2026-12-01" in m.group(1)


# --- Enlaces internos y regla de publicación ---


def test_validate_internal_links():
    pages = {"/": "", "/blog/": "", "/producto/x/": ""}
    B.validate_internal_links(pages, '<a href="/blog/">blog</a>', "x")
    B.validate_internal_links(pages, '<link href="/main.css?v=abc">', "x")
    with pytest.raises(ValueError, match="enlace interno roto"):
        B.validate_internal_links(pages, '<a href="/producto/no-existe/">x</a>', "x")


def test_enlace_interno_roto_falla_el_build(tmp_path, monkeypatch):
    data_dir = published_data(tmp_path, ["ayn-thor-base"])
    post = data_dir / "posts" / "ayn-thor-base.md"
    post.write_text(post.read_text(encoding="utf-8")
                    + "\n[Enlace roto](/producto/no-existe/)\n",
                    encoding="utf-8")
    use_data(monkeypatch, data_dir)
    with pytest.raises(ValueError, match="enlace interno roto"):
        B.build_site(tmp_path / "site")


def test_post_de_producto_sin_link_no_se_publica(tmp_path, monkeypatch):
    data_dir = published_data(tmp_path, ["ayn-thor-base"])
    products_path = data_dir / "products.json"
    products = json.loads(products_path.read_text(encoding="utf-8"))
    for p in products:
        if p["id"] == "ayn-thor-base":
            p["links"]["aliexpress"] = None
    products_path.write_text(
        json.dumps(products, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    use_data(monkeypatch, data_dir)
    with pytest.raises(ValueError, match="no tiene link de referido"):
        B.build_site(tmp_path / "site")


def test_listicle_solo_productos_con_link():
    by_id = {p["id"]: p for p in load("products.json")}
    _, body = B.parse_post_file(DATA / "posts"
                                / "top-5-mayor-descuento-diciembre-2026.md")
    linked = set(re.findall(r"/producto/([a-z0-9-]+)/", body))
    assert linked, "el listicle no enlaza a ninguna ficha"
    for pid in linked:
        assert pid in by_id, f"producto inexistente: {pid}"
        assert B.is_publishable(by_id[pid]), f"sin link activo: {pid}"


def test_listicle_fitness_solo_productos_con_link():
    by_id = {p["id"]: p for p in load("products.json")}
    _, body = B.parse_post_file(DATA / "posts"
                                / "top-5-fitness-diciembre-2026.md")
    linked = set(re.findall(r"/producto/([a-z0-9-]+)/", body))
    assert linked == {"shaker-joyee-acero-720ml", "walking-pad-bluelander",
                      "huawei-watch-gt-5", "banco-ejercicio-bywell",
                      "huawei-band-10", "on-whey-gold-standard-5lb"}
    for pid in linked:
        assert pid in by_id, f"producto inexistente: {pid}"
        assert by_id[pid]["niche"] == "fitness", f"no es fitness: {pid}"
        assert B.is_publishable(by_id[pid]), f"sin link activo: {pid}"


def test_borrador_listicle_fitness_frontmatter_y_foto():
    for slug in NEW_DRAFTS_FITNESS:
        fm, body = B.parse_post_file(DATA / "posts" / f"{slug}.md")
        assert fm["slug"] == slug
        assert fm["date"] == "2026-12-01"
        assert fm["updated"] == "2026-12-01"
        assert fm["type"] == "listicle"
        assert fm["draft"] == "true"
        assert fm["image"] == f"{slug}.jpg"
        assert fm["image_alt"]
        assert fm["image_credit"]
        assert (REPO / "src" / "assets" / "blog" / f"{slug}.jpg").is_file()
        assert "Cassiel" not in body
    # El top 5 por descuento coincide con los datos (precio vs lista).
    _, body = B.parse_post_file(DATA / "posts"
                                / "top-5-fitness-diciembre-2026.md")
    for descuento in ("61% OFF", "48% OFF", "47% OFF", "45% OFF",
                      "40% OFF"):
        assert descuento in body
    # Los sin precio de lista no entran y el criterio lo explica.
    assert "no publican precio de lista" in body


# --- Posts ronda 3 (publicados 1 dic 2026) ---


def test_posts_ronda3_frontmatter_foto_y_producto_con_link():
    by_id = {p["id"]: p for p in load("products.json")}
    for slug in NEW_DRAFTS:
        fm, body = B.parse_post_file(DATA / "posts" / f"{slug}.md")
        assert fm["slug"] == slug
        assert fm["date"] == "2026-12-01"
        assert fm["updated"] == "2026-12-01"
        assert fm["type"] == "product"
        assert fm["product_id"] == slug
        assert "draft" not in fm  # publicado: sin línea draft
        assert fm["image"] == f"{slug}.jpg"
        assert fm["image_alt"]
        assert fm["image_credit"]
        assert (REPO / "src" / "assets" / "blog" / f"{slug}.jpg").is_file()
        assert B.is_publishable(by_id[slug])
        assert "Cassiel" not in body


def test_borradores_nuevos_se_publican_bien(tmp_path, monkeypatch):
    data_dir = published_data(tmp_path, ALL_DRAFTS + NEW_DRAFTS)
    use_data(monkeypatch, data_dir)
    out = tmp_path / "site"
    summary = B.build_site(out)
    assert summary["pages"] == 114  # 55 + 5 fichas ronda 4 + 5 fichas ronda 5 + 8 fichas ronda 6/reservas + 3 fichas reservas ronda 6 + 3 fichas ronda 7 ML + 2 fichas ronda 7 AE + 3 fichas ronda 8 ML + 2 fichas ronda 8 AE + 2 fichas ronda 9 ML + 1 ficha ronda 10 ML + 2 fichas ronda 10 AE + 1 ficha ronda 11 AE + 1 ficha ronda 13 AE + 2 fichas ronda 14 AE + 4 fichas ronda 15 AE + 2 fichas ronda 16 AE + 2 fichas ronda 17 AE + 4 fichas ronda 18 AE + 1 ficha ronda 19 AE + 3 fichas ronda 20 AE + 2 fichas ronda 22 AE + 1 ficha Cove Pro ronda 24 AE (2 dic)
    assert summary["posts"] == 16
    assert summary["drafts"] == 77  # listicle fitness + 7 fitness + 7 tech + 5 ronda 4 + 5 ronda 5 + 4 ronda 6 + 3 reservas + 1 Redmi Watch 6 + 3 reservas ronda 6 + 3 ronda 7 ML + 2 ronda 7 AE + 3 ronda 8 ML + 2 ronda 8 AE + 2 ronda 9 ML + 3 ronda 10 + 1 ronda 11 + 1 ronda 13 + 2 ronda 14 + 4 ronda 15 + 2 ronda 16 + 2 ronda 17 + 4 ronda 18 + 1 ronda 19 + 3 ronda 20 + 2 ronda 22 (2 dic) + 1 ronda 24 AE (Cove Pro, 2 dic)
    sitemap = read(out, "sitemap.xml")
    assert sitemap.count("<url>") == 114
    esperados = {
        "xiaomi-smart-band-9-active": (
            "Xiaomi Smart Band 9 Active hoy: $599 MXN (mínimo histórico)",
            "https://meli.la/2ZoS8u7"),
        "tapo-c200": (
            "TP-Link Tapo C200 hoy: $499 MXN (mínimo histórico)",
            "https://meli.la/27vEFE8"),
        "xiaomi-tv-box-s-3rd-gen": (
            "Xiaomi TV Box S (3rd Gen) hoy: $1,689 MXN (mínimo histórico)",
            "https://meli.la/1yzhnQQ"),
        "8bitdo-ultimate-2c": (
            "8BitDo Ultimate 2C hoy: $418.09 MXN (mínimo histórico)",
            "https://s.click.aliexpress.com/e/_c3HzVBbP"),
    }
    for slug, (titulo, link) in esperados.items():
        html_text = read(out, "blog", slug, "index.html")
        assert titulo in html_text
        assert link in html_text
        assert '"@type": "Article"' in html_text
        assert f"https://gangaka.com/blog/{slug}/" in sitemap
    # Con los 4 publicados, la home lista los 3 más recientes (misma
    # fecha: desempata el slug descendente): TV Box, Band y dock UGREEN.
    home = read(out, "index.html")
    for slug in ("xiaomi-tv-box-s-3rd-gen", "xiaomi-smart-band-9-active",
                 "ugreen-steam-deck-dock-6-en-1"):
        assert f"/blog/{slug}/" in home


def test_borrador_listicle_fitness_se_publica_bien(tmp_path, monkeypatch):
    data_dir = published_data(tmp_path,
                              ALL_DRAFTS + NEW_DRAFTS + NEW_DRAFTS_FITNESS)
    use_data(monkeypatch, data_dir)
    out = tmp_path / "site"
    summary = B.build_site(out)
    assert summary["pages"] == 115  # 51 + 4 ronda 3 + 1 listicle fitness + 5 fichas ronda 4 + 5 fichas ronda 5 + 8 fichas ronda 6/reservas + 3 fichas reservas ronda 6 + 3 fichas ronda 7 ML + 2 fichas ronda 7 AE + 3 fichas ronda 8 ML + 2 fichas ronda 8 AE + 2 fichas ronda 9 ML + 1 ficha ronda 10 ML + 2 fichas ronda 10 AE + 1 ficha ronda 11 AE + 1 ficha ronda 13 AE + 2 fichas ronda 14 AE + 4 fichas ronda 15 AE + 2 fichas ronda 16 AE + 2 fichas ronda 17 AE + 4 fichas ronda 18 AE + 1 ficha ronda 19 AE + 3 fichas ronda 20 AE + 2 fichas ronda 22 AE + 1 ficha Cove Pro ronda 24 AE (2 dic)
    assert summary["posts"] == 17
    assert summary["drafts"] == 76  # quedan los 73 borradores (14 + 5 ronda 4 + 5 ronda 5 + 4 ronda 6 + 3 reservas + 1 Redmi Watch 6 + 3 reservas ronda 6 + 3 ronda 7 ML + 2 ronda 7 AE + 3 ronda 8 ML + 2 ronda 8 AE + 2 ronda 9 ML + 3 ronda 10 + 1 ronda 11 + 1 ronda 13 + 2 ronda 14 + 4 ronda 15 + 2 ronda 16 + 2 ronda 17 + 4 ronda 18 + 1 ronda 19 + 3 ronda 20 + 2 ronda 22 + 1 ronda 24 AE (Cove Pro), 2 dic)
    sitemap = read(out, "sitemap.xml")
    assert sitemap.count("<url>") == 115
    assert "https://gangaka.com/blog/top-5-fitness-diciembre-2026/" in sitemap
    html_text = read(out, "blog", "top-5-fitness-diciembre-2026", "index.html")
    assert "Top 5 fitness con mayor descuento (diciembre 2026)" in html_text
    assert '"@type": "Article"' in html_text
    # Los 5 puestos + la mención, cada uno con enlace a su ficha.
    for pid in ("shaker-joyee-acero-720ml", "walking-pad-bluelander",
                "huawei-watch-gt-5", "banco-ejercicio-bywell",
                "huawei-band-10", "on-whey-gold-standard-5lb"):
        assert f"/producto/{pid}/" in html_text
    assert "61% OFF" in html_text
    assert "48% OFF" in html_text
    # La home lista los mismos 3 más recientes (el slug del listicle
    # fitness queda por debajo de los UGREEN al desempatar).
    home = read(out, "index.html")
    for slug in ("xiaomi-tv-box-s-3rd-gen", "xiaomi-smart-band-9-active",
                 "ugreen-steam-deck-dock-6-en-1"):
        assert f"/blog/{slug}/" in home
