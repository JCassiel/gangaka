import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "build", Path(__file__).resolve().parents[1] / "scripts" / "build.py")
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)

BASE = {"id": "x", "valid_until": None, "source_date": "2026-12-02"}


def test_sin_vigencia_sale_sola_a_los_30_dias():
    assert B.active_coupons([BASE], "2026-12-27") == [BASE]
    assert B.active_coupons([BASE], "2027-01-01") == [BASE]
    assert B.active_coupons([BASE], "2027-01-02") == []


def test_con_vigencia_manda_la_fecha():
    c = dict(BASE, valid_until="2027-02-01")
    assert B.active_coupons([c], "2027-01-15") == [c]
    assert B.active_coupons([c], "2027-02-02") == []
