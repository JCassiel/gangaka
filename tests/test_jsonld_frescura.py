"""Cortacircuitos de frescura JSON-LD (loop 20 dic 2026): Offer solo
con verificación válida de ≤30 días; sin priceValidUntil inventado."""
import importlib.util, json
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build", ROOT / "scripts/build.py")
B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)
SITE = {"domain": "gangaka.com"}

def prod(source_date):
    return {"id": "test-x", "name": "Test X", "image": None,
            "price": {"status": "verified", "amount": 1000,
                      "currency": "MXN", "note": "Tienda oficial.",
                      "source_date": source_date}}

def ld(product, today="2026-12-20"):
    raw = B.product_jsonld(product, SITE, {}, today=today)
    return json.loads(raw[len('<script type="application/ld+json">'):-len("</script>")])

def test_oferta_fresca_se_declara_sin_vigencia_inventada():
    data = ld(prod("2026-12-02"))
    assert data["offers"]["price"] == 1000
    assert "priceValidUntil" not in data["offers"]
    assert "availability" not in data["offers"]

def test_oferta_vencida_se_omite_product_queda():
    data = ld(prod("2026-11-01"))  # 49 días
    assert data["@type"] == "Product"
    assert "offers" not in data

def test_sin_fecha_valida_no_hay_oferta():
    assert "offers" not in ld(prod(None))
    assert "offers" not in ld(prod("2026-12-25"))  # fecha futura

def test_availability_solo_con_verificacion_reciente():
    # GSC 27 dic 2026: availability InStock solo <=14 dias.
    assert ld(prod("2026-12-10"))["offers"]["availability"] == "https://schema.org/InStock"
    assert "availability" not in ld(prod("2026-12-05"))["offers"]  # 15 dias
