"""Tests de la rotación de mantenimiento por importancia (G06).

Código generado por Gemini (Neon, esfuerzo máximo) a partir del
brief de Manolo y aplicado con correcciones: la nota verificada se
lee de price["note"] (los productos del repo no tienen nota en el
nivel superior) y el valor (value_score total) entra como criterio
defensivo. Estilo del repo: cada prueba fija `today` explícito
para ser determinista. `tamano_top` se pasa pequeño (1) en la
mayoría de las pruebas para distinguir top y resto sin fabricar
31 productos; la prueba del límite por defecto usa 31 productos.
"""
from datetime import date, timedelta
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import build as B

HOY = "2026-12-03"


def _fecha_hace(dias):
    return (date.fromisoformat(HOY) - timedelta(days=dias)).isoformat()


def _producto(pid, dias, nota=""):
    # currency MXN: value_score -> featured_verdict la exige, como
    # la tienen todos los productos reales (sin ella, _valor
    # devuelve 0 por diseño defensivo y el test de valor no probaría
    # nada). La nota vive en price["note"], como en los datos reales
    # (value_score la lee de ahí, no del nivel superior).
    return {"id": pid, "name": pid,
            "price": {"status": "verified", "currency": "MXN",
                      "note": nota,
                      "source_date": _fecha_hace(dias) if dias is not None else None}}


def _cupon(pid, vence_en_dias=1, codigo="GAN20", cupon_id="cupon-1"):
    return {"id": cupon_id, "code": codigo,
            "valid_from": _fecha_hace(2),
            "valid_until": _fecha_hace(-vence_en_dias),
            "source_products": [pid]}


def _por_id(cola):
    return {pid: (tier, motivo) for pid, tier, motivo in cola}


def test_top_con_3_dias_sin_verificar_entra_en_cola():
    productos = [_producto("p-top", 3), _producto("p-resto", 3)]
    cola = B.maintenance_queue(productos, [], [], today=HOY,
                               featured_id="p-top", tamano_top=1)
    por_id = _por_id(cola)
    assert por_id["p-top"][0] == "top"
    assert "cadencia 2 días" in por_id["p-top"][1]
    assert "p-resto" not in por_id


def test_top_verificado_ayer_fuera_de_cola():
    productos = [_producto("p-top", 1), _producto("p-resto", 1)]
    cola = B.maintenance_queue(productos, [], [], today=HOY,
                               featured_id="p-top", tamano_top=1)
    assert cola == []


def test_resto_con_8_dias_entra_en_cola():
    productos = [_producto("p-top", 1), _producto("p-resto", 8)]
    cola = B.maintenance_queue(productos, [], [], today=HOY,
                               featured_id="p-top", tamano_top=1)
    por_id = _por_id(cola)
    assert por_id["p-resto"][0] == "resto"
    assert "cadencia 7 días" in por_id["p-resto"][1]
    assert "p-top" not in por_id


def test_resto_con_3_dias_fuera_de_cola():
    productos = [_producto("p-top", 1), _producto("p-resto", 3)]
    cola = B.maintenance_queue(productos, [], [], today=HOY,
                               featured_id="p-top", tamano_top=1)
    assert cola == []


def test_promo_por_vencer_sigue_primera():
    productos = [_producto("p-promo", 0), _producto("p-top", 3),
                 _producto("p-resto", 8)]
    cola = B.maintenance_queue(productos, [_cupon("p-promo")], [],
                               today=HOY, featured_id="p-promo", tamano_top=1)
    assert cola[0][0] == "p-promo"
    assert cola[0][1] == "promo-por-vencer"
    assert "GAN20" in cola[0][2] and "2026-12-04" in cola[0][2]
    assert cola[1][0] == "p-resto"


def test_sin_duplicados():
    productos = [_producto("p-promo", 3), _producto("p-top", 3)]
    cupones = [_cupon("p-promo", vence_en_dias=1, codigo="GAN20", cupon_id="cupon-1"),
               _cupon("p-promo", vence_en_dias=2, codigo="GAN10", cupon_id="cupon-2")]
    cola = B.maintenance_queue(productos, cupones, [], today=HOY,
                               featured_id="p-promo", tamano_top=1)
    ids = [pid for pid, _, _ in cola]
    assert ids.count("p-promo") == 1
    assert len(ids) == len(set(ids))
    assert cola[0][0] == "p-promo"


def test_top_por_mas_resenas():
    # La nota real trae el formato "4.9/5 (1500 reseñas)": sin el
    # "/5", parse_rating devuelve (None, None) y el test no probaría
    # nada (corrección de Manolo al aplicar el código de Gemini).
    productos = [_producto("p-muchas", 3, nota="4.9/5 (1500 reseñas)"),
                 _producto("p-pocas", 3, nota="4.5/5 (20 reseñas)")]
    cola = B.maintenance_queue(productos, [], [], today=HOY, tamano_top=1)
    por_id = _por_id(cola)
    assert por_id["p-muchas"][0] == "top"
    assert "p-pocas" not in por_id


def test_top_por_clics():
    productos = [_producto("p-clics", 3), _producto("p-sin-clics", 3)]
    cola = B.maintenance_queue(productos, [], [], today=HOY,
                               clicks={"p-clics": 120, "p-sin-clics": 0},
                               tamano_top=1)
    por_id = _por_id(cola)
    assert por_id["p-clics"][0] == "top"
    assert "p-sin-clics" not in por_id


def test_destacado_siempre_en_top():
    productos = [_producto("p-destacado", 3), _producto("p-popular", 3)]
    cola = B.maintenance_queue(productos, [], [], today=HOY,
                               featured_id="p-destacado",
                               clicks={"p-popular": 500}, tamano_top=1)
    por_id = _por_id(cola)
    assert por_id["p-destacado"][0] == "top"
    assert "p-popular" not in por_id


def test_top_por_valor():
    # Mismas reseñas (100), mismo rating en parseo no: el rating
    # difiere (4.9 vs 4.0) pero el valor decide ANTES que el rating
    # en el orden de importancia. Sin descuento ni precio (sin
    # amount), el valor es solo el componente de calidad: 25 para
    # 4.9/5 con 100 opiniones, 12 para 4.0/5. El descuento no se usa
    # aquí: list_discount valida el % contra el precio real y el
    # producto sintético no tiene amount.
    productos = [_producto("p-alto", 3, nota="4.9/5 (100 opiniones)"),
                 _producto("p-medio", 3, nota="4.0/5 (100 opiniones)")]
    cola = B.maintenance_queue(productos, [], [], today=HOY, tamano_top=1)
    por_id = _por_id(cola)
    assert por_id["p-alto"][0] == "top"
    assert "p-medio" not in por_id


def test_limite_top_por_defecto_es_30():
    productos = [_producto(f"p-{i:02d}", 3) for i in range(31)]
    clics = {f"p-{i:02d}": 310 - 10 * i for i in range(31)}
    cola = B.maintenance_queue(productos, [], [], today=HOY, clicks=clics)
    por_id = _por_id(cola)
    assert len(cola) == 30
    assert all(tier == "top" for tier, _ in por_id.values())
    assert "p-30" not in por_id


def test_limites_de_cadencia_son_inclusivos():
    productos = [_producto("p-top", 2), _producto("p-resto", 7)]
    cola = B.maintenance_queue(productos, [], [], today=HOY,
                               featured_id="p-top", tamano_top=1)
    por_id = _por_id(cola)
    assert por_id["p-top"][0] == "top"
    assert por_id["p-resto"][0] == "resto"


def test_sin_fecha_de_verificacion_entra_en_cola():
    productos = [_producto("p-top", 1), _producto("p-sin-fecha", None)]
    cola = B.maintenance_queue(productos, [], [], today=HOY,
                               featured_id="p-top", tamano_top=1)
    por_id = _por_id(cola)
    assert por_id["p-sin-fecha"][0] == "resto"
    assert "sin fecha" in por_id["p-sin-fecha"][1]
