import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build import expired_coupons_html

def _c(**kw):
    base = {"id": "x", "title": "10% OFF", "store": "ml", "code": "SECRETO",
            "valid_until": "2026-12-20", "source_date": "2026-12-01"}
    base.update(kw); return base

def test_expirado_sin_codigo():
    out = expired_coupons_html([_c()], {"ml": {"name": "Mercado Libre"}}, today="2026-12-27")
    assert "Cupones expirados recientes" in out and "SECRETO" not in out

def test_vigente_no_aparece():
    assert expired_coupons_html([_c(valid_until="2027-01-10")], {}, today="2026-12-27") == ""

def test_sin_fecha_retirado():
    out = expired_coupons_html([_c(valid_until=None, source_date="2026-11-20")], {}, today="2026-12-27")
    assert "expiró" in out
