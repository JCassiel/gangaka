import re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
def test_hoy_intro_conteo_7_dias():
    src = (ROOT / "scripts/build.py").read_text(encoding="utf-8")
    assert "verificadas en los últimos 7 días" in src
    hoy = (ROOT / "site/hoy/index.html").read_text(encoding="utf-8")
    m = re.search(r"\((\d+) verificadas en los últimos 7 días\)", hoy)
    assert m and int(m.group(1)) >= 0
