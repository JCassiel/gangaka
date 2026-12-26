from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent

def test_vigencia_solo_con_fecha_verificada():
    build = (ROOT / "scripts/build.py").read_text()
    assert "vence hoy" in build and "vence mañana" in build
    assert "no la damos por vigente" in build
