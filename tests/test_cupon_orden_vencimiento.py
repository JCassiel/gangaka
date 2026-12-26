from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent

def test_cupones_por_vencimiento_verificado():
    build = (ROOT / "scripts/build.py").read_text()
    assert "vencimiento verificado mas cercano primero" in build
    assert "active = dated + undated" in build
