"""Tests de la sección permanente /noticias/ de Gangaka: plantilla de
noticia, caja «Dónde comprar», índice propio y bloque en la home
(RetroHandhelds, 3 dic 2026). Primera noticia: Anbernic RG DDS."""

from pathlib import Path

import pytest

import build as B

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "data"
SLUG = "noticia-anbernic-rg-dds-preventa"


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    summary = B.build_site(out)
    return out, summary


def read(out, *parts):
    return (out.joinpath(*parts)).read_text(encoding="utf-8")


def test_resumen_con_noticia(site):
    out, summary = site
    assert summary["pages"] == 578
    assert summary["posts"] == 254
    assert summary["drafts"] == 17
    sitemap = read(out, "sitemap.xml")
    assert sitemap.count("<url>") == 578
    assert "https://gangaka.com/noticias/noticia-anbernic-rg-dds-preventa/" in sitemap
    assert "https://gangaka.com/noticias/" in sitemap
    feed = read(out, "feed.xml")
    assert feed.count("<item>") == 220


def test_articulo_rg_dds_cifras_verificadas(site):
    out, _ = site
    page = read(out, "noticias", SLUG, "index.html")
    # Precio re-verificado en checkout + ficha + lista (6 dic 2026,
    # Anbernic Official Store): MX$5,900.97 + envío MX$502.57.
    assert "MX$6,403.54" in page
    assert "MX$5,900.97" in page
    assert "MX$7,868.03" in page
    assert "MX$7,246.90" in page
    assert "$284.99" in page
    assert "$349.99" in page
    # Cupón anunciado desde el 6 dic 20:00 CT, no incluido en el total.
    assert "XMAS55" in page
    assert "6 de diciembre de 2026" in page
    # Link de referido verificado (Anbernic Official Store).
    assert "https://s.click.aliexpress.com/e/_c314DOYt" in page
    assert "Anbernic Official Store" in page
    # Specs reales (RetroHandhelds): doble pantalla, G2 Gen 2, 6,000 mAh.
    assert "Snapdragon G2 Gen 2" in page
    assert "6,000 mAh" in page
    assert "Adreno A22" in page
    assert "1200×720" in page
    assert "960×720" in page
    # Envío de preventa según la hoja oficial re-verificada el 6 dic.
    assert "10 de diciembre de 2026" in page
    assert "31 de enero" in page
    assert "Android 16" in page
    # Códigos y specs falsos: no aparecen.
    assert "70RHH" not in page
    assert "RHBF65" not in page
    assert "Unisoc T820" not in page
    assert "5000 mAh" not in page
    # Disponibilidad limitada, en español.
    assert "quedaban 60 unidades" in page


def test_articulo_rg_dds_estructura(site):
    out, _ = site
    page = read(out, "noticias", SLUG, "index.html")
    assert "NOTICIAS · GANGAKA" in page
    assert '<time datetime="2026-12-03">' in page
    assert "3 de diciembre de 2026</time> · Lectura de 2 min" in page
    assert "En corto" in page
    # Video oficial de unboxing incrustado (canal ANBERNIC).
    assert "https://www.youtube-nocookie.com/embed/sQQ214_xz2M" in page
    # Caja «Dónde comprar» con oferta verificada + divulgación.
    assert "DÓNDE COMPRAR" in page
    assert "Anbernic RG DDS 8 GB + 128 GB (preventa)" in page
    assert "total en checkout" in page
    assert "Enlace de afiliado" in page
    # Foto de portada verificada + og:image.
    source = B.BLOG_IMAGES_DIR / "anbernic-rg-dds.jpg"
    cover = (f"/blog-img/{source.name}" if B.jpeg_dimensions(source) == (1600, 900)
             else f"/portadas/{source.parent.name}-{source.stem}-{B.file_hash(source)}.jpg")
    assert f'src="{cover}"' in page
    assert f'<meta property="og:image" content="https://gangaka.com{cover}">' in page
    assert B.jpeg_dimensions(out / cover.lstrip("/")) == (1600, 900)
    assert "Foto oficial del producto (Anbernic)" in page
    # NewsArticle, no Article genérico; breadcrumb y regreso a Noticias.
    assert '"@type": "NewsArticle"' in page
    assert '<a href="/noticias/">Noticias</a>' in page
    assert "← Volver a las noticias" in page
    # La noticia NO vive bajo /blog/.
    assert not (out / "blog" / SLUG).exists()


def test_indice_noticias_y_blog_separados(site):
    out, _ = site
    news = read(out, "noticias", "index.html")
    assert "<h1>Noticias</h1>" in news
    assert f"/noticias/{SLUG}/" in news
    assert 'NOTICIA · <time datetime="2026-12-03">2026-12-03</time>' in news
    # El índice de noticias no lista guías.
    assert "/blog/guia-auriculares-anc-menos-1900/" not in news
    blog = read(out, "blog", "index.html")
    assert "<h1>Noticias y blog</h1>" in blog
    assert 'href="/blog/pagina/2/"' in blog
    archive = blog + "".join(path.read_text(encoding="utf-8")
                             for path in out.glob("blog/pagina/*/index.html"))
    assert "guia-auriculares-anc-menos-1900" in archive
    # El índice del blog no lista noticias.
    assert SLUG not in archive


def test_home_bloque_noticias_y_navegacion(site):
    out, _ = site
    home = read(out, "index.html")
    assert "Últimas noticias" in home
    assert "/noticias/noticia-18-12-ronda-48-precios-descartes/" in home
    assert '<a href="/noticias/">Ver todas las noticias →</a>' in home
    # «Noticias» en navegación principal y en el pie.
    assert 'href="/noticias/"' in home
    assert ">Noticias</a>" in home
    # «Del blog» sigue listando el blog, no noticias.
    assert "/blog/open-ear-vs-smartwatch-amoled-menos-700-mexico-2026/" in home
    assert "/blog/regalos-tech-8000-a-12500-mexico-2026/" in home
    assert "/blog/open-ear-vs-smartwatch-amoled-menos-700-mexico-2026/" in home


def test_guia_anc_reestructurada_sin_cambiar_cifras(site):
    out, _ = site
    page = read(out, "blog", "guia-auriculares-anc-menos-1900", "index.html")
    assert "En corto" in page
    assert "Los tres, lado a lado" in page
    # Las cifras no cambiaron (3 dic 2026).
    assert "MX$899.01" in page
    assert "MX$854.06" in page
    assert "MX$969.04" in page
    assert "MX$1,599.01" in page
    # Una caja «Dónde comprar» por modelo, con su ficha.
    assert page.count("DÓNDE COMPRAR") == 3
    for pid in ("anker-soundcore-life-q30", "anker-soundcore-space-one",
                "anker-soundcore-space-q45"):
        assert f"/producto/{pid}/" in page
    # Foto hero verificada del repo + crédito.
    assert 'src="/portadas/blog-guia-auriculares-anc-menos-1900-' in page
    assert 'href="#opciones-de-compra"' in page
    assert "Foto oficial del producto (Soundcore)" in page


# --- Validación de la plantilla (unitaria) ---


def test_post_url_y_fecha_larga():
    assert B.post_url({"type": "news", "slug": "x"}) == "/noticias/x/"
    assert B.post_url({"type": "listicle", "slug": "x"}) == "/blog/x/"
    assert B.post_url({"type": "product", "slug": "x"}) == "/blog/x/"
    assert B.format_date_long("2026-12-03") == "3 de diciembre de 2026"
    assert B.format_date_long("2026-01-15") == "15 de enero de 2026"


def test_latest_news_html_vacio_sin_noticias():
    assert B.latest_news_html([]) == ""
    assert B.latest_news_html([{"type": "listicle", "slug": "g",
                                "date": "2026-12-03",
                                "display_title": "Guía",
                                "description": "d"}]) == ""


def test_video_embed_html():
    html_text = B.video_embed_html("sQQ214_xz2M")
    assert "youtube-nocookie.com/embed/sQQ214_xz2M" in html_text
    assert "<iframe" in html_text


def test_offer_box_from_manual():
    post = {
        "slug": "noticia-ejemplo",
        "offer_title": "Ejemplo 8GB/128GB (preventa)",
        "offer_amount_f": 5140.90,
        "offer_currency": "MXN",
        "offer_price_label": "total en checkout",
        "offer_list_text": "Precio de ficha MX$6,155.90",
        "offer_store": "Tienda Oficial (AliExpress)",
        "offer_verified": "2026-12-03",
        "offer_link": "https://s.click.aliexpress.com/e/_ejemplo",
        "offer_coupon": "Cupón X −MX$995",
        "offer_note": "Preventa: envíos en diciembre.",
    }
    html_text = B.offer_box_from_manual(post)
    assert "$5,140.90 MXN" in html_text  # format_money, como las fichas
    assert "total en checkout" in html_text
    assert "Precio de ficha MX$6,155.90" in html_text
    assert "Cupón X −MX$995" in html_text
    assert "Preventa: envíos en diciembre." in html_text
    assert "https://s.click.aliexpress.com/e/_ejemplo" in html_text
    assert 'rel="sponsored nofollow noopener noreferrer" target="_blank"' in html_text
    assert "Enlace de afiliado" in html_text


def test_load_posts_rechaza_news_invalida(tmp_path):
    posts_dir = tmp_path / "posts"
    posts_dir.mkdir()
    (posts_dir / "mala.md").write_text(
        "---\n"
        "slug: mala\n"
        "date: 2026-12-03\n"
        "updated: 2026-12-03\n"
        "type: news\n"
        "title: Mala\n"
        "description: Sin oferta válida.\n"
        "offer_amount: no-es-numero\n"
        "offer_store: Tienda X\n"
        "offer_verified: 2026-12-03\n"
        "offer_link: https://ejemplo.com/x\n"
        "---\n\nTexto.\n",
        encoding="utf-8")
    _, errors, _ = B.load_posts(posts_dir, {})
    assert errors
    assert "offer_amount" in errors[0]


def test_load_posts_news_con_video_y_sin_oferta(tmp_path):
    posts_dir = tmp_path / "posts"
    posts_dir.mkdir()
    (posts_dir / "buena.md").write_text(
        "---\n"
        "slug: buena\n"
        "date: 2026-12-03\n"
        "updated: 2026-12-03\n"
        "type: news\n"
        "title: Buena\n"
        "description: Noticia sin oferta todavía.\n"
        "video: https://www.youtube.com/watch?v=sQQ214_xz2M\n"
        "---\n\nTexto de la noticia con suficientes palabras para leer.\n",
        encoding="utf-8")
    posts, errors, _ = B.load_posts(posts_dir, {})
    assert errors == []
    assert len(posts) == 1
    assert posts[0]["video_id"] == "sQQ214_xz2M"
    assert posts[0]["reading_minutes"] >= 1


SLUG_12_12 = "noticia-12-12-qcy-t13-anc"


def test_noticia_12_12_qcy_t13_anc_cifras_verificadas(site):
    out, _ = site
    page = read(out, "noticias", SLUG_12_12, "index.html")
    # Precio verificado en checkout + ficha + lista (5 dic 2026).
    assert "MX$425.90" in page
    assert "MX$1,038.78" in page
    assert "MX$475.90" in page
    # Link de referido verificado (SiteStripe, QCY Official Store).
    assert "https://s.click.aliexpress.com/e/_c4tm4Xep" in page
    assert "QCY Official Store" in page
    # Fechas del 12/12.
    assert "6 de diciembre" in page
    assert "12 de diciembre" in page
    assert "5 de diciembre de 2026" in page
    # Subidas post-Cyber Monday con enlaces a las fichas.
    assert "MX$635.90" in page
    assert "MX$537.90" in page
    assert "MX$952.90" in page
    assert "MX$902.01" in page
    assert "MX$912.87" in page
    assert "MX$10,031.30" in page
    for pid in ("qcy-melobuds-pro", "baseus-ep10-pro-anc",
                "qcy-melobuds-n70", "gamesir-g7-se", "8bitdo-ultimate-2"):
        assert f"/producto/{pid}/" in page
    # La noticia NO vive bajo /blog/.
    assert not (out / "blog" / SLUG_12_12).exists()


def test_noticia_12_12_qcy_t13_anc_estructura(site):
    out, _ = site
    page = read(out, "noticias", SLUG_12_12, "index.html")
    assert "NOTICIAS · GANGAKA" in page
    assert '<time datetime="2026-12-05">' in page
    assert "5 de diciembre de 2026</time> · Lectura de 2 min" in page
    assert "En corto" in page
    # Caja «Dónde comprar» con oferta verificada + divulgación.
    assert "DÓNDE COMPRAR" in page
    assert "QCY T13 ANC (negro)" in page
    assert "total en checkout" in page
    assert "Enlace de afiliado" in page
    # Foto de portada verificada + og:image.
    source = B.PRODUCT_IMAGES_DIR / "qcy-t13-anc.jpg"
    cover = (f"/productos/{source.name}" if B.jpeg_dimensions(source) == (1600, 900)
             else f"/portadas/{source.parent.name}-{source.stem}-{B.file_hash(source)}.jpg")
    assert f'src="{cover}"' in page
    assert f'<meta property="og:image" content="https://gangaka.com{cover}">' in page
    assert B.jpeg_dimensions(out / cover.lstrip("/")) == (1600, 900)
    assert "Foto oficial del producto (QCY)" in page
    # NewsArticle, no Article genérico; breadcrumb y regreso a Noticias.
    assert '"@type": "NewsArticle"' in page
    assert '<a href="/noticias/">Noticias</a>' in page
    assert "← Volver a las noticias" in page


def test_indice_noticias_lista_ambas_noticias(site):
    out, _ = site
    news = read(out, "noticias", "index.html")
    assert f"/noticias/{SLUG_12_12}/" in news
    assert f"/noticias/{SLUG}/" in news
    assert "NOTICIA · 2026-12-05" in news


def test_noticias_feed_diez_items(site):
    out, _ = site
    feed = read(out, "noticias", "feed.xml")
    assert feed.count("<item>") == 10
    assert "/noticias/noticia-19-12-ronda-49-precios-descartes/" in feed
    assert "/noticias/noticia-18-12-ronda-48-precios-descartes/" in feed
    assert "/noticias/noticia-17-12-enchen-boost-8bitdo-volvio/" in feed
    assert "/noticias/noticia-16-12-descartes-ronda-46/" in feed
    assert "/noticias/noticia-15-12-1more-nano-descartes/" in feed
    assert "/noticias/noticia-14-12-1more-p10-ugreen-subidas/" in feed
    assert "/noticias/noticia-13-12-trn-vx-pro-plus-black-pearl/" in feed
    assert "/noticias/noticia-12-12-fifine-m6-ugreen-dac/" in feed
    assert f"/noticias/{SLUG_12_12}/" in feed
    assert f"/noticias/{SLUG}/" in feed


def test_home_ultimas_noticias_ambas(site):
    out, _ = site
    home = read(out, "index.html")
    assert "Últimas noticias" in home
    assert "/noticias/noticia-19-12-ronda-49-precios-descartes/" in home
    assert "/noticias/noticia-18-12-ronda-48-precios-descartes/" in home
    assert "/noticias/noticia-17-12-enchen-boost-8bitdo-volvio/" in home
    assert "/noticias/noticia-16-12-descartes-ronda-46/" in home


def test_noticia_anbernic_rg_47g1_queda_en_borrador(site):
    # + 1 borrador noticia noticia-anbernic-rg-47g1-gameplay (6 dic):
    # sin ficha oficial con precio MX$ ni referido al 6 dic; no se publica.
    out, _ = site
    pagina = out / "noticias" / "noticia-anbernic-rg-47g1-gameplay" / "index.html"
    assert not pagina.exists()


def test_indice_noticias_radar_en_verificacion(site):
    # Plan diario 11 dic 2026: los borradores retenidos se hacen visibles
    # como seguimiento (confianza), sin links a tiendas ni a borradores.
    out, _ = site
    news = read(out, "noticias", "index.html")
    assert "En el radar: lo que estamos verificando" in news
    for nombre in ("MANGMI Air X Pro", "8BitDo SN30 Pro 2.4G",
                   "RØDE NTH-50 Wireless", "Anbernic RG 47G1"):
        assert nombre in news
    assert "US$178.99" in news
    assert 'href="/enviar-oferta/"' in news
    radar = news.split("En el radar", 1)[1]
    assert "mangmi.com" not in radar
    assert "noticia-mangmi" not in radar


def test_noticia_12_12_fifine_ugreen_publicada(site):
    # Plan diario 12 dic 2026: primera noticia desde el 5 dic, con los
    # 2 precios verificados en checkout esa mañana (ronda 42).
    out, _ = site
    page = read(out, "noticias", "noticia-12-12-fifine-m6-ugreen-dac", "index.html")
    assert "MX$413.57" in page
    assert "MX$338.27" in page
    assert "MX$103.90" in page
    assert "https://s.click.aliexpress.com/e/_c4dy0hYp" in page
    assert "https://s.click.aliexpress.com/e/_c35akifx" in page
    assert "/producto/fifine-lavalier-m6-usb-c/" in page
    assert "Lo que no publicamos hoy" in page
    news = read(out, "noticias", "index.html")
    assert "/noticias/noticia-12-12-fifine-m6-ugreen-dac/" in news


def test_noticia_13_12_trn_publicada(site):
    # Plan diario 13 dic 2026: nota con los 2 precios TRN verificados
    # en checkout esa mañana (ronda 43), misma tienda, totales distintos.
    out, _ = site
    page = read(out, "noticias", "noticia-13-12-trn-vx-pro-plus-black-pearl", "index.html")
    assert "MX$677.90" in page
    assert "MX$878.44" in page
    assert "MX$220.54" in page
    assert "https://s.click.aliexpress.com/e/_c3P1wy77" in page
    assert "https://s.click.aliexpress.com/e/_mOhBT1p" in page
    assert "/producto/trn-vx-pro-plus/" in page
    assert "/producto/trn-black-pearl/" in page
    assert "Lo que no publicamos hoy" in page
    news = read(out, "noticias", "index.html")
    assert "/noticias/noticia-13-12-trn-vx-pro-plus-black-pearl/" in news


def test_noticia_14_12_1more_p10_ugreen_publicada(site):
    # Plan diario 14 dic 2026: alta 1MORE P10 + subidas UGREEN +
    # retiro 8BitDo Bluetooth, verificados en checkout (ronda 44).
    out, _ = site
    page = read(out, "noticias", "noticia-14-12-1more-p10-ugreen-subidas", "index.html")
    assert "MX$205.90" in page
    assert "MX$861.53" in page
    assert "MX$598.92" in page
    assert "MX$36.64" in page
    assert "MX$31.03" in page
    assert "https://s.click.aliexpress.com/e/_c3qkcLmh" in page
    assert "https://s.click.aliexpress.com/e/_c3eS3r9b" in page
    assert "https://s.click.aliexpress.com/e/_c35BzkQh" in page
    assert "/producto/1more-p10-piston-fit-usb-c/" in page
    assert "Lo que retiramos hoy" in page
    assert "base todavía delgada" in page
    news = read(out, "noticias", "index.html")
    assert "/noticias/noticia-14-12-1more-p10-ugreen-subidas/" in news


def test_noticia_15_12_1more_nano_publicada(site):
    # Plan diario 15 dic 2026: alta 1MORE NANO + descartes TRN MT1 /
    # 1MORE Q30 + 8BitDo Bluetooth sigue fuera, verificados (ronda 45).
    out, _ = site
    page = read(out, "noticias", "noticia-15-12-1more-nano-descartes", "index.html")
    assert "MX$773.29" in page
    assert "MX$1,663.18" in page
    assert "MX$152.57" in page
    assert "MX$693.42" in page
    assert "https://s.click.aliexpress.com/e/_c3BpnwRX" in page
    assert "/producto/1more-nano-bocina-bluetooth/" in page
    assert "Lo que no publicamos hoy" in page
    assert "base delgada" in page
    news = read(out, "noticias", "index.html")
    assert "/noticias/noticia-15-12-1more-nano-descartes/" in news


def test_noticia_16_12_descartes_publicada(site):
    # Plan diario 16 dic 2026: nota de confianza, 0 de 4 pasa en la
    # ronda 46; sin oferta ni link de afiliado (ninguno se generó).
    out, _ = site
    page = read(out, "noticias", "noticia-16-12-descartes-ronda-46", "index.html")
    assert "MX$3,880.82" in page
    assert "MX$728.92" in page
    assert "MX$2,950.65" in page
    assert "MX$50,278.30" in page
    assert "MX$12,602.40" in page
    assert "Lo que no publicamos hoy" in page
    assert "s.click.aliexpress.com" not in page
    news = read(out, "noticias", "index.html")
    assert "/noticias/noticia-16-12-descartes-ronda-46/" in news


def test_noticia_17_12_enchen_8bitdo_publicada(site):
    # Plan diario 17 dic 2026: alta ENCHEN Boost + regreso 8BitDo 2C
    # Bluetooth + subidas HQ31/FIFINE + DOOGEE sigue fuera (ronda 47).
    out, _ = site
    page = read(out, "noticias", "noticia-17-12-enchen-boost-8bitdo-volvio", "index.html")
    assert "MX$258.36" in page
    assert "MX$193.90" in page
    assert "MX$499.90" in page
    assert "MX$806.34" in page
    assert "MX$879.40" in page
    assert "MX$3,889.48" in page
    assert "https://s.click.aliexpress.com/e/_mK8R94r" in page
    assert "/producto/enchen-boost-cortadora/" in page
    assert "/producto/8bitdo-ultimate-2c-bluetooth/" in page
    assert "Lo que no publicamos hoy" in page
    news = read(out, "noticias", "index.html")
    assert "/noticias/noticia-17-12-enchen-boost-8bitdo-volvio/" in news


def test_noticia_18_12_ronda_48_publicada(site):
    # Plan diario 18 dic 2026: 0 productos nuevos; Bowie MH1 baja,
    # Flowbuds/UGREEN 30W/Cyclone 2 suben, G502 y S200 Ultra fuera
    # (ronda 48, verificados en checkout esa mañana).
    out, _ = site
    page = read(out, "noticias", "noticia-18-12-ronda-48-precios-descartes", "index.html")
    assert "MX$1,092.41" in page
    assert "MX$505.63" in page
    assert "MX$386.85" in page
    assert "MX$1,045.01" in page
    assert "MX$9,372.42" in page
    assert "https://s.click.aliexpress.com/e/_mrt6003" in page
    assert "/producto/baseus-bowie-mh1/" in page
    assert "/producto/gamesir-cyclone-2/" in page
    assert "Lo que no publicamos hoy" in page
    news = read(out, "noticias", "index.html")
    assert "/noticias/noticia-18-12-ronda-48-precios-descartes/" in news

def test_miniaturas_con_nombre_dimensiones_y_prioridad(monkeypatch):
    site = {"domain": "gangaka.com"}
    post = {
        "type": "news", "slug": "equipo", "display_title": 'Equipo "A"',
        "description": "Descripción", "date": "2026-12-03",
        "image_alt": "Vista del equipo",
    }
    monkeypatch.setattr(
        B, "post_image",
        lambda post, site: ("https://gangaka.com/blog-img/equipo.jpg", 1600, 900),
    )
    page = B.news_index_html([post, {**post, "slug": "otra-nota"}], site)
    assert 'href="/noticias/equipo/" aria-label="Equipo &quot;A&quot;"' in page
    assert 'alt="Vista del equipo" width="1600" height="900"' in page
    assert page.count('fetchpriority="high"') == 1
    assert page.count('loading="lazy"') == 1
