"""Bajada reciente honesta (loop 20 dic 2026): solo historial
verificado, misma tienda, <=3 días; «Volvió» exige bajada previa."""
import importlib.util
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build", ROOT / "scripts/build.py")
B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)

def prod(amount=749, source_date="2026-12-18"):
    return {"id": "x", "price": {"status": "verified", "currency": "MXN",
            "amount": amount, "source_date": source_date}}

def obs(date, amount, store="aliexpress"):
    return {"product_id": "x", "date": date, "amount": amount,
            "currency": "MXN", "store": store}

def test_bajo_sin_volvio_con_una_bajada():
    h = [obs("2026-12-02", 899), obs("2026-12-18", 749)]
    out = B.recent_drop_html(prod(), h, today="2026-12-20")
    assert "Bajó de precio" in out and "Volvió" not in out
    assert "$899 MXN" in out and "$749 MXN" in out and "18 dic" in out

def test_volvio_con_bajada_previa_documentada():
    h = [obs("2026-11-20", 760), obs("2026-12-02", 899),
         obs("2026-12-18", 749)]
    assert "Volvió a bajar" in B.recent_drop_html(prod(), h, today="2026-12-20")

def test_no_afirma_si_vieja_otra_tienda_o_no_coincide():
    h = [obs("2026-12-02", 899), obs("2026-12-18", 749)]
    assert B.recent_drop_html(prod(), h, today="2026-12-22") == ""  # >3 días
    h2 = [obs("2026-12-02", 899, store="mercadolibre-mx"),
          obs("2026-12-18", 749)]
    assert B.recent_drop_html(prod(), h2, today="2026-12-20") == ""
    assert B.recent_drop_html(prod(amount=700), h, today="2026-12-20") == ""
    assert B.recent_drop_html(prod(source_date="2026-12-19"), h,
                              today="2026-12-20") == ""
