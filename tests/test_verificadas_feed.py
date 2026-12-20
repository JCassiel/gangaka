"""RSS /verificadas.xml: gangas verificadas recientes, ficha no afiliado."""
import xml.etree.ElementTree as ET

import scripts.build as B


def test_verificadas_feed(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    feed = (out / "verificadas.xml").read_text(encoding="utf-8")
    root = ET.fromstring(feed)
    items = root.findall("./channel/item")
    assert 0 < len(items) <= 30
    for item in items:
        link = item.findtext("link")
        assert "/producto/" in link and "utm_medium=verificadas" in link
        assert "MX$" in item.findtext("title")
        assert "verificado el" in item.findtext("description")
    hoy = (out / "hoy" / "index.html").read_text(encoding="utf-8")
    assert 'href="/verificadas.xml"' in hoy
