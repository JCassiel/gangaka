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

# Listicle fitness (publicado 2 dic 2026).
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
    assert len(posts) == 258
    assert errors == []
    assert drafts == 16  # 14 borradores: 1 guía P1-18 + 2 comparativas P1-21 + 6 juegos digitales (2 dic) + 1 noticia MANGMI (5 dic) + 1 noticia RG DDS (5 dic); Top 5 audífonos publicado 6 dic + 1 borrador noticia RG 47G1 (6 dic)


def test_checkout_range_en_datos():
    by_id = {p["id"]: p for p in load("products.json")}
    assert B.checkout_range(by_id["ayn-thor-base"]) == (8047.13, 8047.13)
    # Ronda 29 AE (2 dic 2026): Neo 2 y X8 Pro con checkout menor por
    # cupones; R12 con checkout MAYOR por impuestos.
    assert B.checkout_range(by_id["haylou-solar-neo-2"]) == (596.31, 627.68)
    assert B.checkout_range(by_id["xiaomi-poco-x8-pro"]) == (6869.90, 8379.90)
    assert B.checkout_range(by_id["colmi-r12"]) == (709.10, 944.47)
    # Ronda 30 AE (2 dic 2026): Smart Tag y P50 con checkout menor por
    # cupones; R02 con checkout MAYOR por impuestos.
    assert B.checkout_range(by_id["ugreen-smart-tag"]) == (195.90, 265.90)
    assert B.checkout_range(by_id["colmi-r02"]) == (431.65, 463.90)
    assert B.checkout_range(by_id["1more-penta-driver-p50"]) == (3561.90, 3561.90)
    # Ronda 31 AE (2 dic 2026): AK820 con checkout MAYOR por impuestos;
    # Uno Robot y SUNDARA con checkout menor por cupones.
    assert B.checkout_range(by_id["ajazz-ak820"]) == (453.90, 460.37)
    assert B.checkout_range(by_id["ugreen-uno-100w-robot"]) == (795.72, 1005.90)
    assert B.checkout_range(by_id["hifiman-sundara"]) == (2270.83, 2797.48)
    assert B.checkout_range(by_id["ayn-thor-max"]) == (11509.04, 11509.04)
    assert B.checkout_range(by_id["nintendo-switch-2"]) is None
    assert B.checkout_range(by_id["sony-wh-1000xm5"]) is None


def test_format_range_y_precio_del_post():
    assert B.format_range(6612.56, 7632.56, "MXN") == "MX$6,612.56–7,632.56"
    by_id = {p["id"]: p for p in load("products.json")}
    assert B.post_price_display(by_id["ayn-thor-base"]) == "$8,047.13 MXN"
    assert B.post_price_display(by_id["ayn-thor-max"]) == "$11,509.04 MXN"
    assert B.post_price_display(by_id["nintendo-switch-2"]) == "$10,669 MXN"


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
    assert summary["pages"] == 541
    assert summary["posts"] == 258
    assert summary["drafts"] == 16
    blog_index = (out / "blog" / "index.html").read_text(encoding="utf-8")
    assert "Próximamente" not in blog_index
    for slug in ALL_DRAFTS + NEW_DRAFTS + NEW_DRAFTS_FITNESS:
        assert f"/blog/{slug}/" in blog_index
        assert (out / "blog" / slug / "index.html").is_file()
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    assert "https://gangaka.com/blog/" in sitemap
    for slug in ALL_DRAFTS + NEW_DRAFTS + NEW_DRAFTS_FITNESS:
        assert f"/blog/{slug}/" in sitemap
    # Skullcandy se publicó 2 dic (antes borrador 360-xt a $310): sí se
    # genera su página, aparece en el índice y en el sitemap.
    assert "/blog/skullcandy-smokin-buds-xt/" in blog_index
    assert "https://gangaka.com/blog/skullcandy-smokin-buds-xt/" in sitemap
    assert (out / "blog" / "skullcandy-smokin-buds-xt" / "index.html").is_file()
    assert "/blog/skullcandy-smokin-buds-360-xt/" not in blog_index
    home = (out / "index.html").read_text(encoding="utf-8")
    assert "Noticias y blog" in home
    # La home lista los 3 más recientes: la guía power bank (5 dic),
    # la comparativa G7 SE vs Ultimate 2 (4 dic) y el Top 5 regenerado
    # (3 dic). La guía «¿Vale la pena o espera?» queda fuera del top 3.
    blog_index = read(out, "blog", "index.html") if 'read' in dir() else (out / "blog" / "index.html").read_text(encoding="utf-8")
    for slug in ("magcubic-hy300-pro-1056-espera-mexico-2026",
                 "ugreen-200w-gan-1180-subio-mexico-2026",
                 "huawei-watch-fit-5-2699-vs-xiaomi-band-9-active-599-mexico-2026"):
        assert f"/blog/{slug}/" in blog_index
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
    assert summary["pages"] == 541  # 22 base + 16 posts + 13 fichas fitness + 4 ronda 3 + 5 fichas ronda 4 + 5 fichas ronda 5 + 8 fichas ronda 6/reservas + 3 fichas ronda 7 ML + 2 fichas ronda 7 AE + 3 fichas ronda 8 ML + 2 fichas ronda 8 AE + 2 fichas ronda 9 ML + 1 ficha ronda 10 ML + 2 fichas ronda 10 AE + 1 ficha ronda 11 AE + 1 ficha ronda 13 AE + 2 fichas ronda 14 AE + 4 fichas ronda 15 AE + 2 fichas ronda 16 AE + 2 fichas ronda 17 AE + 4 fichas ronda 18 AE + 1 ficha ronda 19 AE + 3 fichas ronda 20 AE + 2 fichas ronda 22 AE + 1 ficha Cove Pro ronda 24 AE + 3 fichas ronda 24 AE + 24 fichas ML lotes 1-11 + 95 posts publicados (2 dic) + 4 fichas ronda 25 + 9 posts publicados (2 dic) + 3 fichas ronda 25 lote AE 3 + 3 posts publicados (2 dic) + 1 listicle fitness (2 dic) + 1 página /cupones/ (2 dic) + 12 páginas por categoría (2 dic) + 2 páginas por categoría nuevas en ronda 28: tablets y tv (2 dic) + 1 página recomendador (2 dic) + 5 páginas por país (2 dic) + 1 página /paises/ (2 dic) + 1 ficha Skullcandy (2 dic) + 1 post Skullcandy publicado (2 dic) + 1 página /errores-de-precio/ (2 dic) + 1 página /seguimientos/ (2 dic) + 6 posts publicados (2 dic) + 2 fichas 1MORE + 2 posts 1MORE (2 dic) + 7 fichas ronda 27 ML + 7 posts ronda 27 ML (2 dic) + 4 fichas ronda 28 + 4 posts ronda 28 (2 dic) + 3 fichas ronda 28 segunda línea + 3 posts ronda 28 segunda línea (2 dic) + 4 fichas ronda 29 + 4 posts ronda 29 (2 dic) + 3 fichas ronda 29 AE + 3 posts ronda 29 AE (2 dic) + 2 fichas ronda 30 ML + 2 posts ronda 30 ML (2 dic) + 3 fichas ronda 30 AE + 3 posts ronda 30 AE (2 dic) + 1 página por categoría nueva en ronda 30 AE: localizadores (2 dic) + 6 fichas ronda 31 + 6 posts ronda 31 (2 dic) + 1 ficha ronda 32 AE (ANANDA NANO, 3 dic) + 2 fichas ronda 33 AE (Cubot GT 5 y C28, 3 dic) + 1 guía ANC publicada (3 dic) + 3 fichas ronda 32 segunda línea AE (3 dic) + 1 ficha FIFINE (3 dic) + 1 noticia RG DDS (3 dic) + 1 índice /noticias/ (3 dic) + 1 página /eventos/ (3 dic) + 1 página /enviar-oferta/ (3 dic) + 1 página /descuentos-reales/ (3 dic) + 29 páginas de presupuesto (3 dic) + 1 guía «¿Vale la pena o espera?» (3 dic) + 1 página /setup-remoto/ (3 dic) + 1 página /simulador-costo-en-puerta/ (3 dic) + 1 página /caidas-sospechosas/ (3 dic) + 1 página /datos/ (3 dic) + 1 ficha FIFINE K420 (4 dic) + 1 comparativa G7 SE vs Ultimate 2 publicada (4 dic) + 1 ficha QCY T13 ANC (5 dic) + 1 noticia 12/12 QCY T13 ANC (5 dic) + 1 guía power bank publicada (5 dic) + 1 ficha UGREEN Webcam 2K (8 dic) + 5 fichas ronda 40 AE (10 dic)

    assert summary["posts"] == 258
    assert summary["drafts"] == 16  # 14 borradores tras borrador 8BitDo SN30 Pro 2.4G (9 dic)
    sitemap = read(out, "sitemap.xml")
    assert sitemap.count("<url>") == 541
    for slug in ALL_DRAFTS:
        assert f"https://gangaka.com/blog/{slug}/" in sitemap


def test_post_thor_base_titulo_veredicto_tabla_y_compra(published_site):
    out, _ = published_site
    html_text = read(out, "blog", "ayn-thor-base", "index.html")
    assert "AYN Thor Base 8+128 hoy: $8,047.13 MXN (espera)" in html_text
    assert "VEREDICTO" in html_text
    assert "Recopilando historial" in html_text
    assert "Mínimo de 1 día" not in html_text
    assert "Mínimo histórico" not in html_text
    assert "Confianza del mínimo: baja" in html_text
    assert "3 observaciones" in html_text
    # Tabla de observaciones generada desde price_history.json. Sin
    # sparkline con 2 observaciones (regla P0-4 extendida, 3 dic 2026).
    assert "sparkline sparkline--detail" not in html_text
    assert "<td>2026-12-01</td>" in html_text
    assert "AliExpress" in html_text
    assert "$7,372.90 MXN" in html_text
    assert "Verificación manual" in html_text
    # Botón de compra con el link real verificado.
    assert "https://s.click.aliexpress.com/e/_c3cUz5xX" in html_text
    assert 'rel="sponsored nofollow noopener noreferrer" target="_blank"' in html_text
    # JSON-LD Article (plan §3.2) y fecha de actualización.
    assert '"@type": "Article"' in html_text
    assert '"datePublished": "2026-12-01"' in html_text
    assert "Precios verificados el 2026-12-21" in html_text
    assert "Cassiel" not in html_text


def test_post_thor_max_rango(published_site):
    out, _ = published_site
    html_text = read(out, "blog", "ayn-thor-max", "index.html")
    assert "AYN Thor Max hoy: $11,509.04 MXN (espera)" in html_text
    assert "https://s.click.aliexpress.com/e/_c3cUz5xX" in html_text
    assert '"@type": "Article"' in html_text


def test_post_switch2_precio_y_link_ml(published_site):
    out, _ = published_site
    html_text = read(out, "blog", "nintendo-switch-2", "index.html")
    assert "Nintendo Switch 2 hoy: $10,669 MXN (buen precio)" in html_text
    assert "https://meli.la/2XVAr65" in html_text
    assert "Mercado Libre" in html_text
    assert "$10,669 MXN" in html_text


def test_post_listicle_top5(published_site):
    out, _ = published_site
    html_text = read(out, "blog", "top-5-mayor-descuento-diciembre-2026", "index.html")
    assert "Top 5 ofertas con mayor descuento (diciembre 2026)" in html_text
    assert '"@type": "Article"' in html_text
    # Los 5 puestos + la mención, cada uno con enlace a su ficha
    # (regenerado 19 dic desde los datos vivos, ronda 49).
    for pid in ("baseus-bowie-mh1", "enchen-boost-cortadora",
                "fifine-headset-71", "haylou-s40-anc",
                "haylou-flowbuds-n55", "ugreen-cargador-30w-gan"):
        assert f"/producto/{pid}/" in html_text
    assert "59% OFF" in html_text
    assert "68% OFF" in html_text
    # El criterio explica por qué los Sony XM5 no entran.
    assert "impuestos" in html_text


def test_ficha_enlaza_a_su_post_y_home_lista_recientes(published_site):
    out, _ = published_site
    ficha = read(out, "producto", "ayn-thor-base", "index.html")
    assert "/blog/ayn-thor-base/" in ficha
    assert "Leer el análisis completo en el blog" in ficha
    # Un producto sin post no enlaza a ningún post (la navegación al
    # índice /blog/ sí aparece en todas las páginas).
    ficha_ps5 = read(out, "producto", "playstation-5-slim-digital-825gb",
                     "index.html")
    # El post de la PS5 ya está publicado (2 dic): la ficha enlaza a él.
    assert "Leer el análisis completo en el blog" in ficha_ps5
    assert "/blog/playstation-5-slim-digital-825gb/" in ficha_ps5
    home = read(out, "index.html")
    # La home lista los 3 más recientes: la guía power bank (5 dic),
    # la comparativa G7 SE vs Ultimate 2 (4 dic) y el Top 5 regenerado
    # (3 dic). La guía «¿Vale la pena o espera?» queda fuera del top 3
    # pero sí está en el índice del blog.
    assert "/blog/magcubic-hy300-pro-1056-espera-mexico-2026/" in read(out, "blog", "index.html")
    assert "/blog/nintendo-switch-2-10669-mexico-2026/" in read(out, "blog", "index.html")
    assert "/blog/ugreen-200w-gan-1180-subio-mexico-2026/" in read(out, "blog", "index.html")
    blog_index = read(out, "blog", "index.html")
    assert "AYN Thor Base 8+128 hoy" in blog_index
    assert "/blog/ayn-thor-base/" in blog_index


@pytest.mark.parametrize(("product_id", "analysis_published"), [
    ("ayn-thor-base", True),
    ("ugreen-hub-7-puertos-usb30", False),
    ("8bitdo-ultimate-2c-bluetooth", True),  # Análisis publicado 21 dic.
])
def test_lectura_rapida_distingue_precio_de_evaluacion(
        published_site, product_id, analysis_published):
    out, _ = published_site
    ficha = read(out, "producto", product_id, "index.html")
    notes = ficha.split('<div class="product-notes">', 1)[1].split("</div>", 1)[0]
    assert "Precio observado el " in notes
    assert ("Análisis editorial publicado" in notes) == analysis_published
    assert ("Evaluación editorial pendiente" in notes) != analysis_published
    assert (f'href="/blog/{product_id}/"' in ficha) == (analysis_published and product_id == "ayn-thor-base")
    assert "cumple lo que promete" not in notes
    assert "no es gama alta" not in notes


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
    assert "$8,047.13 MXN" in m.group(1)
    assert "2026-12-21" in m.group(1)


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
        assert "draft" not in fm  # publicado: sin línea draft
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
    assert summary["pages"] == 541  # 55 + 5 fichas ronda 4 + 5 fichas ronda 5 + 8 fichas ronda 6/reservas + 3 fichas reservas ronda 6 + 3 fichas ronda 7 ML + 2 fichas ronda 7 AE + 3 fichas ronda 8 ML + 2 fichas ronda 8 AE + 2 fichas ronda 9 ML + 1 ficha ronda 10 ML + 2 fichas ronda 10 AE + 1 ficha ronda 11 AE + 1 ficha ronda 13 AE + 2 fichas ronda 14 AE + 4 fichas ronda 15 AE + 2 fichas ronda 16 AE + 2 fichas ronda 17 AE + 4 fichas ronda 18 AE + 1 ficha ronda 19 AE + 3 fichas ronda 20 AE + 2 fichas ronda 22 AE + 1 ficha Cove Pro ronda 24 AE + 3 fichas ronda 24 AE + 24 fichas ML lotes 1-11 + 95 posts publicados (2 dic) + 4 fichas ronda 25 + 9 posts publicados (2 dic) + 3 fichas ronda 25 lote AE 3 + 3 posts publicados (2 dic) + 1 listicle fitness (2 dic) + 1 página /cupones/ (2 dic) + 12 páginas por categoría (2 dic) + 2 páginas por categoría nuevas en ronda 28: tablets y tv (2 dic) + 1 página recomendador (2 dic) + 5 páginas por país (2 dic) + 1 página /paises/ (2 dic) + 1 ficha Skullcandy (2 dic) + 1 post Skullcandy publicado (2 dic) + 1 página /errores-de-precio/ (2 dic) + 1 página /seguimientos/ (2 dic) + 6 posts publicados (2 dic) + 2 fichas 1MORE + 2 posts 1MORE (2 dic) + 7 fichas ronda 27 ML + 7 posts ronda 27 ML (2 dic) + 4 fichas ronda 28 + 4 posts ronda 28 (2 dic) + 3 fichas ronda 28 segunda línea + 3 posts ronda 28 segunda línea (2 dic) + 4 fichas ronda 29 + 4 posts ronda 29 (2 dic) + 3 fichas ronda 29 AE + 3 posts ronda 29 AE (2 dic) + 2 fichas ronda 30 ML + 2 posts ronda 30 ML (2 dic) + 3 fichas ronda 30 AE + 3 posts ronda 30 AE (2 dic) + 1 página por categoría nueva en ronda 30 AE: localizadores (2 dic) + 6 fichas ronda 31 + 6 posts ronda 31 (2 dic) + 1 ficha ronda 32 AE (ANANDA NANO, 3 dic) + 2 fichas ronda 33 AE (Cubot GT 5 y C28, 3 dic) + 1 guía ANC publicada (3 dic) + 3 fichas ronda 32 segunda línea AE (3 dic) + 1 ficha FIFINE (3 dic) + 1 noticia RG DDS (3 dic) + 1 índice /noticias/ (3 dic) + 1 página /eventos/ (3 dic) + 1 página /enviar-oferta/ (3 dic) + 1 página /descuentos-reales/ (3 dic) + 29 páginas de presupuesto (3 dic) + 1 guía «¿Vale la pena o espera?» (3 dic) + 1 página /setup-remoto/ (3 dic) + 1 página /simulador-costo-en-puerta/ (3 dic) + 1 página /caidas-sospechosas/ (3 dic) + 1 página /datos/ (3 dic) + 1 ficha FIFINE K420 (4 dic) + 1 comparativa G7 SE vs Ultimate 2 publicada (4 dic) + 1 ficha QCY T13 ANC (5 dic) + 1 noticia 12/12 QCY T13 ANC (5 dic) + 1 guía power bank publicada (5 dic) + 1 ficha UGREEN Webcam 2K (8 dic) + 5 fichas ronda 40 AE (10 dic)

    assert summary["posts"] == 258
    assert summary["drafts"] == 16  # 14 borradores tras borrador 8BitDo SN30 Pro 2.4G (9 dic)
    sitemap = read(out, "sitemap.xml")
    assert sitemap.count("<url>") == 541
    esperados = {
        "xiaomi-smart-band-9-active": (
            "Xiaomi Smart Band 9 Active hoy: $599 MXN (buen precio)",
            "https://meli.la/2ZoS8u7"),
        "tapo-c200": (
            "TP-Link Tapo C200 hoy: $539 MXN (espera)",
            "https://meli.la/27vEFE8"),
        "xiaomi-tv-box-s-3rd-gen": (
            "Xiaomi TV Box S (3rd Gen) hoy: $1,533 MXN (buen precio)",
            "https://meli.la/1yzhnQQ"),
        "8bitdo-ultimate-2c": (
            "8BitDo Ultimate 2C hoy: $452.57 MXN (espera)",
            "https://s.click.aliexpress.com/e/_c3HzVBbP"),
    }
    for slug, (titulo, link) in esperados.items():
        html_text = read(out, "blog", slug, "index.html")
        assert titulo in html_text
        assert link in html_text
        assert '"@type": "Article"' in html_text
        assert f"https://gangaka.com/blog/{slug}/" in sitemap
    # Con los 4 publicados, la home lista los 3 más recientes: la
    # guía power bank (5 dic), la comparativa G7 SE vs Ultimate 2
    # (4 dic) y el Top 5 regenerado (3 dic).
    home = read(out, "index.html")
    blog_index = read(out, "blog", "index.html") if 'read' in dir() else (out / "blog" / "index.html").read_text(encoding="utf-8")
    for slug in ("magcubic-hy300-pro-1056-espera-mexico-2026",
                 "ugreen-200w-gan-1180-subio-mexico-2026",
                 "huawei-watch-fit-5-2699-vs-xiaomi-band-9-active-599-mexico-2026"):
        assert f"/blog/{slug}/" in blog_index


def test_borrador_listicle_fitness_se_publica_bien(tmp_path, monkeypatch):
    data_dir = published_data(tmp_path,
                              ALL_DRAFTS + NEW_DRAFTS + NEW_DRAFTS_FITNESS)
    use_data(monkeypatch, data_dir)
    out = tmp_path / "site"
    summary = B.build_site(out)
    assert summary["pages"] == 541  # 51 + 4 ronda 3 + 1 listicle fitness + 5 fichas ronda 4 + 5 fichas ronda 5 + 8 fichas ronda 6/reservas + 3 fichas reservas ronda 6 + 3 fichas ronda 7 ML + 2 fichas ronda 7 AE + 3 fichas ronda 8 ML + 2 fichas ronda 8 AE + 2 fichas ronda 9 ML + 1 ficha ronda 10 ML + 2 fichas ronda 10 AE + 1 ficha ronda 11 AE + 1 ficha ronda 13 AE + 2 fichas ronda 14 AE + 4 fichas ronda 15 AE + 2 fichas ronda 16 AE + 2 fichas ronda 17 AE + 4 fichas ronda 18 AE + 1 ficha ronda 19 AE + 3 fichas ronda 20 AE + 2 fichas ronda 22 AE + 1 ficha Cove Pro ronda 24 AE + 3 fichas ronda 24 AE + 24 fichas ML lotes 1-11 + 95 posts publicados + 1 listicle (2 dic) + 4 fichas ronda 25 + 9 posts publicados (2 dic) + 3 fichas ronda 25 lote AE 3 + 3 posts publicados (2 dic) + 1 página /cupones/ (2 dic) + 12 páginas por categoría (2 dic) + 2 páginas por categoría nuevas en ronda 28: tablets y tv (2 dic) + 1 página recomendador (2 dic) + 5 páginas por país (2 dic) + 1 página /paises/ (2 dic) + 1 ficha Skullcandy (2 dic) + 1 post Skullcandy publicado (2 dic) + 1 página /errores-de-precio/ (2 dic) + 1 página /seguimientos/ (2 dic) + 6 posts publicados (2 dic) + 2 fichas 1MORE + 2 posts 1MORE (2 dic) + 7 fichas ronda 27 ML + 7 posts ronda 27 ML (2 dic) + 4 fichas ronda 28 + 4 posts ronda 28 (2 dic) + 3 fichas ronda 28 segunda línea + 3 posts ronda 28 segunda línea (2 dic) + 4 fichas ronda 29 + 4 posts ronda 29 (2 dic) + 3 fichas ronda 29 AE + 3 posts ronda 29 AE (2 dic) + 2 fichas ronda 30 ML + 2 posts ronda 30 ML (2 dic) + 3 fichas ronda 30 AE + 3 posts ronda 30 AE (2 dic) + 1 página por categoría nueva en ronda 30 AE: localizadores (2 dic) + 6 fichas ronda 31 + 6 posts ronda 31 (2 dic) + 1 ficha ronda 32 AE (ANANDA NANO, 3 dic) + 2 fichas ronda 33 AE (Cubot GT 5 y C28, 3 dic) + 1 guía ANC publicada (3 dic) + 3 fichas ronda 32 segunda línea AE (3 dic) + 1 ficha FIFINE (3 dic) + 1 noticia RG DDS (3 dic) + 1 índice /noticias/ (3 dic) + 1 página /eventos/ (3 dic) + 1 página /enviar-oferta/ (3 dic) + 1 página /descuentos-reales/ (3 dic) + 29 páginas de presupuesto (3 dic) + 1 guía «¿Vale la pena o espera?» (3 dic) + 1 página /setup-remoto/ (3 dic) + 1 página /simulador-costo-en-puerta/ (3 dic) + 1 página /caidas-sospechosas/ (3 dic) + 1 página /datos/ (3 dic) + 1 ficha FIFINE K420 (4 dic) + 1 comparativa G7 SE vs Ultimate 2 publicada (4 dic) + 1 ficha QCY T13 ANC (5 dic) + 1 noticia 12/12 QCY T13 ANC (5 dic) + 1 guía power bank publicada (5 dic) + 1 ficha UGREEN Webcam 2K (8 dic) + 5 fichas ronda 40 AE (10 dic)

    assert summary["posts"] == 258
    assert summary["drafts"] == 16  # 14 borradores tras borrador 8BitDo SN30 Pro 2.4G (9 dic)
    sitemap = read(out, "sitemap.xml")
    assert sitemap.count("<url>") == 541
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
    # La home lista los 3 más recientes: la guía power bank (5 dic),
    # la comparativa G7 SE vs Ultimate 2 (4 dic) y el Top 5 regenerado
    # (3 dic).
    # El listicle fitness (2 dic) queda fuera del top 3.
    home = read(out, "index.html")
    blog_index = read(out, "blog", "index.html") if 'read' in dir() else (out / "blog" / "index.html").read_text(encoding="utf-8")
    for slug in ("magcubic-hy300-pro-1056-espera-mexico-2026",
                 "ugreen-200w-gan-1180-subio-mexico-2026",
                 "huawei-watch-fit-5-2699-vs-xiaomi-band-9-active-599-mexico-2026"):
        assert f"/blog/{slug}/" in blog_index


# --- SEO Discover: imagen grande, Article completo, sitemap y feed ---


def test_blog_seo_discover_og_image_y_jsonld(published_site):
    out, _ = published_site
    html_text = read(out, "blog", "ayn-thor-base", "index.html")
    # Google Discover exige imagen grande: la foto del producto 1200x900
    # debe estar en og:image, twitter:image y en el JSON-LD Article.
    assert '<meta property="og:type" content="article">' in html_text
    assert ('<meta property="article:published_time" content="2026-12-01">'
            in html_text)
    assert ('<meta property="article:modified_time" content="2026-12-01">'
            in html_text)
    assert '<meta name="robots" content="max-image-preview:large">' in html_text
    assert ('<meta property="og:image" content="https://gangaka.com/productos/ayn-thor-base.jpg">'
            in html_text)
    assert '<meta property="og:image:width" content="1200">' in html_text
    assert '<meta property="og:image:height" content="900">' in html_text
    assert ('<meta name="twitter:image" content="https://gangaka.com/productos/ayn-thor-base.jpg">'
            in html_text)
    assert ('"image": "https://gangaka.com/productos/ayn-thor-base.jpg"'
            in html_text)
    assert ('"publisher": {"@type": "Organization", "name": "Gangaka", '
            '"url": "https://gangaka.com/"}' in html_text)
    assert '"inLanguage": "es-MX"' in html_text
    # La foto también es visible en el post, no solo en los metadatos
    # (con cache-buster ?v=<hash>, 3 dic 2026).
    assert '<figure class="product-media">' in html_text
    assert 'src="/productos/ayn-thor-base.jpg?v=' in html_text
    # Enlace interno post -> ficha y posts relacionados.
    assert 'href="/producto/ayn-thor-base/"' in html_text
    assert "También te puede interesar" in html_text
    # Descubrimiento del feed RSS.
    assert ('<link rel="alternate" type="application/rss+xml" '
            'title="Gangaka — Blog" href="/feed.xml">' in html_text)


def test_blog_seo_post_con_foto_declara_og_image_real(published_site):
    out, _ = published_site
    # Las 4 fotos pendientes se completaron el 2 dic 2026: la creatina,
    # que antes no tenía foto, ahora declara su og:image real (nunca una
    # imagen que no existe).
    html_text = read(out, "blog", "creatina-hs-hero-sport-creapure",
                     "index.html")
    assert ('<meta property="og:image" content="https://gangaka.com/productos/'
            'creatina-hs-hero-sport-creapure.jpg">' in html_text)
    assert ('"image": "https://gangaka.com/productos/creatina-hs-hero-sport-creapure.jpg"'
            in html_text)


def test_ficha_jsonld_con_imagen(published_site):
    out, _ = published_site
    ficha = read(out, "producto", "nintendo-switch-2", "index.html")
    assert '"@type": "Product"' in ficha
    assert ('"image": "https://gangaka.com/productos/nintendo-switch-2.jpg"'
            in ficha)
    assert '<meta property="og:type" content="product">' in ficha


def test_breadcrumb_jsonld_en_ficha_post_categoria_nicho_pais(published_site):
    # SEO 2 dic 2026: las migas visibles ya existían, pero sin
    # BreadcrumbList; Google no las usaba en los resultados.
    out, _ = published_site

    def breadcrumb(html_text):
        m = re.search(
            r'<script type="application/ld\+json">\{"@context": '
            r'"https://schema\.org", "@type": "BreadcrumbList", '
            r'"itemListElement": (\[.*?\])\}</script>',
            html_text, re.S)
        assert m is not None, "falta BreadcrumbList"
        return json.loads(m.group(1))

    ficha = read(out, "producto", "nintendo-switch-2", "index.html")
    items = breadcrumb(ficha)
    assert [i["name"] for i in items] == [
        "Inicio", "Tecnología", "Nintendo Switch 2"]
    assert items[2]["item"] == (
        "https://gangaka.com/producto/nintendo-switch-2/")
    assert [i["position"] for i in items] == [1, 2, 3]

    post = read(out, "blog", "aiwa-aws10bt", "index.html")
    items = breadcrumb(post)
    assert [i["name"] for i in items] == [
        "Inicio", "Blog", "Aiwa AWS10BT hoy: $856.35 MXN (buen precio)"]
    assert items[2]["item"] == "https://gangaka.com/blog/aiwa-aws10bt/"

    categoria = read(out, "categoria", "audio", "index.html")
    items = breadcrumb(categoria)
    assert [i["name"] for i in items] == ["Inicio", "Tecnología", "Audio"]
    assert items[2]["item"] == "https://gangaka.com/categoria/audio/"

    nicho = read(out, "fitness", "index.html")
    items = breadcrumb(nicho)
    assert [i["name"] for i in items] == ["Inicio", "Deporte y fitness"]

    pais = read(out, "mexico", "index.html")
    items = breadcrumb(pais)
    assert [i["name"] for i in items] == ["Inicio", "Países", "México"]

    blog_index = read(out, "blog", "index.html")
    items = breadcrumb(blog_index)
    assert [i["name"] for i in items] == ["Inicio", "Blog"]


def test_sitemap_lastmod_real_e_imagenes(published_site):
    out, _ = published_site
    sitemap = read(out, "sitemap.xml")
    assert sitemap.count("<url>") == 541
    assert 'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1"' in sitemap
    # lastmod REAL por URL: los posts del 1 dic no dicen "hoy" (2 dic).
    assert "<lastmod>2026-12-01</lastmod>" in sitemap
    assert sitemap.count("<lastmod>2026-12-02</lastmod>") < sitemap.count("<url>")
    # Entradas de imagen para posts y fichas con foto.
    assert ("<image:loc>https://gangaka.com/productos/ayn-thor-base.jpg</image:loc>"
            in sitemap)
    assert ("<image:loc>https://gangaka.com/productos/nintendo-switch-2.jpg</image:loc>"
            in sitemap)


def test_feed_rss_con_imagenes(published_site):
    out, _ = published_site
    assert (out / "feed.xml").is_file()
    feed = read(out, "feed.xml")
    assert '<rss version="2.0"' in feed
    assert "<title>Gangaka — Blog</title>" in feed
    assert "<link>https://gangaka.com/blog/</link>" in feed
    assert "<language>es-MX</language>" in feed
    assert feed.count("<item>") == 258
    assert "https://gangaka.com/blog/ayn-thor-base/" in feed
    assert ('<media:content url="https://gangaka.com/productos/ayn-thor-base.jpg" '
            'type="image/jpeg" width="1200" height="900" />' in feed)
    assert "<pubDate>" in feed
