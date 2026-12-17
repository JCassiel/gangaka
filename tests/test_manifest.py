"""Manifest PWA instalable (loop de mejora 17 dic 2026)."""
import json
from pathlib import Path
import build as B
REPO = Path(__file__).resolve().parent.parent

def test_manifest_valido_desde_site_json():
    site = json.loads((REPO / "data" / "site.json").read_text(encoding="utf-8"))
    manifest = json.loads(B.build_manifest(site))
    assert manifest["short_name"] == "Gangaka"
    assert manifest["start_url"] == "/"
    assert manifest["display"] == "standalone"
    assert manifest["lang"] == "es-MX"
    assert manifest["icons"][0]["src"] == "/favicon.svg"
    assert "Cassiel" not in B.build_manifest(site)

def test_plantilla_enlaza_manifest():
    html = (REPO / "src" / "templates" / "base.html").read_text(encoding="utf-8")
    assert '<link rel="manifest" href="/manifest.webmanifest">' in html
