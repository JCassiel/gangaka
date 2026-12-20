"""Procedencia honesta en tarjeta (loop 20 dic 2026): monitor propio +
fecha real, sello solo <=14 días, sin inventar comunidad."""
import importlib.util
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build", ROOT / "scripts/build.py")
B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)

def prod(status="verified", source_date="2026-12-18"):
    return {"id": "x", "price": {"status": status, "currency": "MXN",
            "amount": 749, "source_date": source_date}}

def test_vigente_muestra_monitor_y_fecha():
    out = B.card_provenance_html(prod(), today="2026-12-20")
    assert "Monitor Gangaka · precio verificado el 18 dic 2026" in out
    assert 'datetime="2026-12-18"' in out

def test_vieja_declara_ultima_revision():
    out = B.card_provenance_html(prod(source_date="2026-12-02"),
                                 today="2026-12-20")
    assert "última revisión el 2 dic 2026" in out
    assert "verificado el" not in out

def test_sin_verificar_o_fecha_invalida_vacio():
    assert B.card_provenance_html(prod(status="pending"),
                                  today="2026-12-20") == ""
    assert B.card_provenance_html(prod(source_date=""),
                                  today="2026-12-20") == ""
    assert B.card_provenance_html(prod(source_date="ayer"),
                                  today="2026-12-20") == ""
