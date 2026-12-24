from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_ficha_enlaza_canal_telegram():
    html = (ROOT / "src/templates/product.html").read_text(encoding="utf-8")
    assert "https://t.me/gangakaoficial" in html
