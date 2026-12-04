"""Tests para el feed RSS dedicado a noticias (/noticias/feed.xml)."""
import xml.etree.ElementTree as ET
import pytest

import build as B


@pytest.fixture(scope="module")
def built_site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site_noticias_feed")
    summary = B.build_site(out)
    return out, summary


def test_noticias_feed_exists_and_is_valid_rss(built_site):
    out, _ = built_site
    feed_path = out / "noticias" / "feed.xml"
    assert feed_path.exists()

    xml_text = feed_path.read_text(encoding="utf-8")
    assert xml_text.startswith('<?xml version="1.0" encoding="UTF-8"?>')
    assert '<rss version="2.0"' in xml_text
    assert "<channel>" in xml_text

    root = ET.fromstring(xml_text)
    assert root.tag == "rss"
    assert root.attrib.get("version") == "2.0"

    channel = root.find("channel")
    assert channel is not None
    assert channel.findtext("title") == "Gangaka — Noticias"
    assert channel.findtext("link") == "https://gangaka.com/noticias/"
    assert channel.findtext("language") == "es-MX"
    assert channel.findtext("lastBuildDate")


def test_noticias_feed_contains_only_news(built_site):
    out, _ = built_site
    xml_text = (out / "noticias" / "feed.xml").read_text(encoding="utf-8")
    root = ET.fromstring(xml_text)
    items = root.findall("./channel/item")
    assert len(items) >= 1

    links = [item.findtext("link") or "" for item in items]
    titles = [item.findtext("title") or "" for item in items]

    # Incluye la noticia real de Anbernic RG DDS
    assert any("noticia-anbernic-rg-dds-preventa" in link for link in links)
    assert any("Anbernic RG DDS" in title for title in titles)

    # No incluye ningún post del blog (solo rutas /noticias/)
    assert all("/noticias/" in link for link in links)
    assert all("/blog/" not in link for link in links)


def test_noticias_feed_items_have_required_fields(built_site):
    out, _ = built_site
    xml_text = (out / "noticias" / "feed.xml").read_text(encoding="utf-8")
    root = ET.fromstring(xml_text)
    items = root.findall("./channel/item")
    assert len(items) >= 1

    for item in items:
        title = item.findtext("title")
        link = item.findtext("link")
        guid = item.find("guid")
        pub_date = item.findtext("pubDate")
        description = item.findtext("description")

        assert title and title.strip()
        assert link and link.startswith("https://gangaka.com/noticias/")
        assert link.endswith("/")
        assert guid is not None
        assert guid.attrib.get("isPermaLink") == "true"
        assert guid.text == link
        assert pub_date and pub_date.strip()
        assert description and description.strip()


def test_autodiscovery_only_in_noticias_index(built_site):
    out, _ = built_site
    expected_tag = (
        '<link rel="alternate" type="application/rss+xml" '
        'title="Gangaka — Noticias" '
        'href="https://gangaka.com/noticias/feed.xml">'
    )
    noticias_html = (out / "noticias" / "index.html").read_text(encoding="utf-8")
    blog_html = (out / "blog" / "index.html").read_text(encoding="utf-8")

    assert expected_tag in noticias_html
    assert expected_tag not in blog_html


def test_visible_subscription_link_in_noticias_index(built_site):
    out, _ = built_site
    noticias_html = (out / "noticias" / "index.html").read_text(encoding="utf-8")
    assert (
        '<a href="/noticias/feed.xml">Suscribirse al feed de noticias (RSS)</a>'
        in noticias_html
    )


def test_general_feed_still_includes_news_and_blog(built_site):
    out, _ = built_site
    xml_text = (out / "feed.xml").read_text(encoding="utf-8")
    root = ET.fromstring(xml_text)
    links = [item.findtext("link") or "" for item in root.findall("./channel/item")]

    assert any("/noticias/noticia-anbernic-rg-dds-preventa/" in link for link in links)
    assert any("/blog/" in link for link in links)


def test_empty_noticias_feed_is_valid_rss():
    site = {
        "site_name": "Gangaka",
        "domain": "gangaka.com",
        "subtitle": "Ofertas de tecnología y fitness en México",
    }
    xml_text = B.news_feed_xml([], site)

    assert xml_text.startswith('<?xml version="1.0" encoding="UTF-8"?>')
    assert "<item>" not in xml_text
    assert xml_text.strip().endswith("</channel>\n</rss>")

    root = ET.fromstring(xml_text)
    channel = root.find("channel")
    assert channel is not None
    assert channel.findall("item") == []
    assert channel.findtext("lastBuildDate")
