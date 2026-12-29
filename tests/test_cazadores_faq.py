from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_cazadores_faq_visible_y_schema_mismo_texto():
    build = (ROOT / "scripts/build.py").read_text(encoding="utf-8")
    assert "cazadores_faq_html()" in build
    assert "build_cazadores_faq_jsonld()" in build
    assert "¿Gangaka pide datos bancarios o contraseñas?" in build
    assert "nunca pide contraseñas, códigos ni datos" in build
    assert "sin plazo" in build and "fijo de respuesta" in build
    assert "No son alertas personalizadas" in build
    # Meta alineada con lo que la página sí ofrece (151 caracteres).
    assert "Tu perfil de cazador en Gangaka: pregunta antes de comprar" in build
    assert "Mayores aportadores del día" not in build
