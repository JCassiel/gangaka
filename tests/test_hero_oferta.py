"""Hero Gangaka: un solo Ver oferta afiliado vía first_linked_store."""
from pathlib import Path
import build as B
REPO = Path(__file__).resolve().parent.parent

def test_radar_panel_un_solo_ver_oferta():
    build = (REPO / "scripts/build.py").read_text(encoding="utf-8")
    panel = build.split("def radar_panel_html")[1].split("\ndef ")[0]
    assert "first_linked_store(featured)" in panel
    assert panel.count("Ver oferta en") == 1
    assert "radar-offer" in panel and "data-click-store" in panel
    home = (REPO / "src/templates/index.html").read_text(encoding="utf-8")
    assert "hero-swipe" in home  # botón grande swipe se conserva
