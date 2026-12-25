import importlib.util
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
spec=importlib.util.spec_from_file_location("build",ROOT/"scripts/build.py")
B=importlib.util.module_from_spec(spec); spec.loader.exec_module(B)
def prod(amount,date,currency="MXN"):
    return {"price":{"amount":amount,"currency":currency,"source_date":date}}
def test_respuesta_rapida_fechada():
    html=B.category_quick_html([prod(500,"2026-12-02"),prod(299,"2026-12-24"),prod(10,"2026-12-25","USD")])
    assert "3 productos" in html and "MX$299" in html and "2026-12-25" in html
    assert B.category_quick_html([])==""
    tpl=(ROOT/"src/templates/category.html").read_text()
    assert "{{{ category_quick_html }}}" in tpl
