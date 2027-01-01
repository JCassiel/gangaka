from pathlib import Path

TPL = Path(__file__).resolve().parents[1] / "src/templates/cazadores.html"


def test_trae_a_un_cazador_block():
    html = TPL.read_text(encoding="utf-8")
    assert "Trae a un cazador" in html or "TRAE A UN CAZADOR" in html
    assert "utm_source%3Dcazadores-invita" in html
    assert "https://wa.me/?text=" in html
    assert "https://t.me/share/url?" in html
    assert "0029Vb9jcg13AzNT0kwAMI0k" in html
    assert "mínimos reales verificados ese mismo día" in html
