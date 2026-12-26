from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent

def test_pregunta_bien_y_reglas():
    tpl = (ROOT / "src/templates/cazadores.html").read_text()
    assert "Pregunta bien, compra mejor" in tpl or "PREGUNTA BIEN, COMPRA MEJOR" in tpl
    assert "Así cuidamos la comunidad" in tpl
    assert "nunca te pedirá contraseñas" in tpl
    assert "/como-verificamos/" in tpl and "/enviar-oferta/" in tpl
    assert "utm_source=cazadores" in tpl
