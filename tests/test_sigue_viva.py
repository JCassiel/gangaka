from pathlib import Path
import importlib.util
ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("build", ROOT/"scripts/build.py")
B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)
SITE = {"contact_email": "contacto@gangaka.com"}
def test_sigue_viva_solo_verificado_y_deriva_a_reporte():
    ok = B.alive_check_html({"id":"x-1","price":{"status":"verified"}}, SITE)
    assert "¿Sigue viva a este precio?" in ok and 'data-alive="no"' in ok
    assert "mailto:contacto@gangaka.com" in ok and "hidden" in ok
    assert B.alive_check_html({"id":"x-1","price":{"status":"pending"}}, SITE) == ""
    js = (ROOT/"src/templates/main.js").read_text(encoding="utf-8")
    assert "initAliveChecks" in js and "gangaka-alive-checks" in js
