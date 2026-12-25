"""Alertas honestas con Telegram en vivo (23 dic 2026): el canal
t.me/gangakaoficial publica avisos generales; las alertas por palabra
clave/precio objetivo siguen locales. Nada promete avisos personalizados."""
import re
from pathlib import Path
from urllib.parse import urlsplit
ROOT = Path(__file__).resolve().parent.parent

def test_blog_invita_telegram_sin_prometer_alertas_personales():
    tpl = (ROOT / "src/templates/blog_post.html").read_text()
    assert "Sin correo ni Telegram" not in tpl
    links = [urlsplit(url) for url in re.findall(r'href="([^"]+)"', tpl)]
    assert any(link.scheme == "https" and link.netloc == "t.me"
               and link.path == "/gangakaoficial" for link in links)
    assert 'class="community-btn"' in tpl
    assert 'href="/seguimientos/"' in tpl
    assert 'href="/feed.xml"' in tpl
    assert "avisos generales, no alertas personalizadas" in tpl
    assert "solo en este navegador" in tpl

def test_ficha_invita_telegram_y_objetivo_es_local():
    build = (ROOT / "scripts/build.py").read_text()
    assert "todavía no hay canal de avisos" not in build
    assert "https://t.me/gangakaoficial" in build
    assert "avisos generales del día" in build
    assert "local, solo en este navegador" in build
