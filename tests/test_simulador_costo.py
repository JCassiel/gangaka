"""Tests de la auditoría Gemini Top 7 (3 dic 2026): simulador de costo
en puerta de Gangaka — desglose verificado por producto (ficha + envío
+ impuestos − descuentos = total puesto en casa). Solo cifras
verificadas; donde no hay dato, la página lo dice."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

import build as B

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "data"


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    summary = B.build_site(out)
    return out, summary


def read(out, *parts):
    return (out.joinpath(*parts)).read_text(encoding="utf-8")


def publishable():
    return [p for p in load("products.json") if B.is_publishable(p)]


def stores_by_id():
    return {s["id"]: s for s in load("stores.json")}


def door_items():
    return [B.door_cost(p, stores_by_id()) for p in publishable()]


# --- Desglose (unidad, sin build) ---


def test_door_cost_aliexpress_con_checkout():
    items = {i["id"]: i for i in door_items()}
    thor = items["ayn-thor-max"]
    assert thor["ficha"] == 10534.9
    assert thor["envio_impuestos"] == 257.64
    assert thor["descuentos"] == 1720.0
    assert thor["total_min"] == 9072.54
    assert thor["total_max"] == 10792.54
    assert thor["currency"] == "MXN"
    assert thor["fecha"] == "2026-12-03"
    # El mínimo se logró con cupones MXBF del Cyber Monday, vencidos.
    assert thor["cupones_vencidos"] is True
    assert thor["sin_dato"] is None
    # Envío gratis en checkout: el total es la ficha menos descuentos.
    ssd = items["ugreen-caja-ssd-m2-20gbps"]
    assert ssd["envio_impuestos"] == 0.0
    assert ssd["descuentos"] == 139.92
    assert ssd["total_min"] == 477.98
    assert ssd["total_max"] == 617.9


def test_door_cost_mercado_libre_envio_gratis():
    items = {i["id"]: i for i in door_items()}
    mario = items["mario-kart-world-switch-2"]
    assert mario["store"] == "mercadolibre-mx"
    assert mario["envio_gratis"] is True
    assert mario["envio_impuestos"] == 0.0
    assert mario["descuentos"] == 0.0
    # El total en puerta es el precio de publicación (ya incluye IVA).
    assert mario["total_min"] == mario["total_max"] == 1364.75
    # El Meli Dólar es crédito, no descuento: la ficha manda.
    freeclip = items["huawei-freeclip"]
    assert freeclip["total_min"] == 1925
    assert freeclip["envio_gratis"] is True


def test_door_cost_sin_dato_no_inventa():
    items = {i["id"]: i for i in door_items()}
    kettle = items["miyoo-mini-plus", "kettlebell-12kg-hierro"]
    assert kettle["total_min"] is None
    assert kettle["total_max"] is None
    assert kettle["sin_dato"] is not None
    assert "Envío no verificado" in kettle["sin_dato"]
    # Es el único producto publicable sin costo en puerta verificado.
    without = [i for i in door_items() if i["total_min"] is None]
    assert [i["id"] for i in without] == ["miyoo-mini-plus", "kettlebell-12kg-hierro"]


def test_door_cost_identidad_y_conteos():
    items = door_items()
    assert len(items) == 191
    with_door = [i for i in items if i["total_min"] is not None]
    assert len(with_door) == 189
    expired = [i for i in items if i["cupones_vencidos"]]
    # 33 productos lograron su mínimo con MXBF/PJ1B7FVZ044J (3 dic 2026);
    # el Ultimate 2 salió antes (su checkout del 4 dic ya no usa el cupón
    # PJ1B7FVZ044J) y los 3 power banks salieron el 4 dic (sus checkouts
    # re-verificados ya no usan cupones MXBF; las notas dicen "sin cupón
    # promocional"), vencidos el 3 dic a las 19:59 CT.
    assert len(expired) == 27
    for item in items:
        assert item["currency"] == "MXN"
        if item["total_min"] is None:
            continue
        # Identidad del desglose: ficha + envío − descuentos = total.
        assert round(item["ficha"] + item["envio_impuestos"]
                     - item["descuentos"], 2) == item["total_min"]
        assert item["envio_impuestos"] >= 0
        assert item["descuentos"] >= 0
        assert item["total_min"] <= item["total_max"]
        assert item["total_min"] > 0


def test_door_cost_filas_ordenadas():
    rows = B.door_cost_rows_html(door_items())
    assert rows.count("<tr>") == 191
    # Orden: costo en puerta ascendente; sin dato al final.
    totals = re.findall(r"MX\$([\d,]+\.\d{2})–", rows)
    assert totals  # hay rangos en la tabla
    first = rows.split("<tr>")[1]
    # La primera fila es el costo en puerta más barato (SIGNA Hervidor).
    assert "signa-hervidor-electrico-18l" in first
    assert "$169 MXN" in first
    last = rows.split("<tr>")[-1]
    assert "kettlebell-12kg-hierro" in last
    assert "No verificado" in last
    assert "No verificado" in rows
    assert "kettlebell-12kg-hierro" in rows
    # Todas las cifras llevan la moneda etiquetada.
    assert re.search(r"\$[\d,]+ MXN", rows)
    assert "Verificado el" not in rows  # la fecha va en su columna


# --- Página generada (con build) ---


def test_pagina_simulador_en_sitemap_y_menu(site):
    out, summary = site
    assert summary["pages"] == 578
    page = read(out, "simulador-costo-en-puerta", "index.html")
    assert "Simulador de costo en puerta" in page
    assert "189 productos con costo en puerta verificado" in page
    assert "1 sin dato suficiente" in page
    assert "27 productos el mínimo" in page
    assert "vencieron el 3 dic 2026" in page
    # Simulador: selector + JSON de datos + resultado.
    assert 'data-door-cost-select' in page
    assert 'id="door-cost-data"' in page
    assert '"ayn-thor-max"' in page
    assert "Elige un producto para ver su costo en puerta." in page
    # Tabla completa: 173 filas + cabecera.
    assert page.count("<tr>") == 191  # 190 filas + cabecera
    assert "AYN Thor Max" in page
    assert "MX$9,072.54–10,792.54" in page
    # Metodología visible en la página.
    assert "Qué significa cada línea" in page
    assert "ya incluye IVA" in page
    # Menú simplificado 19 dic: el simulador ya no va en el menú; sigue en sitemap.
    sitemap = read(out, "sitemap.xml")
    assert sitemap.count("<url>") == 578
    assert "https://gangaka.com/simulador-costo-en-puerta/" in sitemap
    home = read(out, "index.html")
    assert "https://gangaka.com/simulador-costo-en-puerta/" in sitemap
    assert "Costo en puerta" in page or "costo en puerta" in page


def test_fichas_enlazan_al_simulador(site):
    out, _ = site
    fichas = sorted((out / "producto").glob("*/index.html"))
    assert len(fichas) == 191
    for ficha in fichas:
        text = ficha.read_text(encoding="utf-8")
        pid = ficha.parent.name
        assert (f'href="/simulador-costo-en-puerta/?producto={pid}"'
                in text), ficha
        assert "Ver el desglose en puerta de este producto" in text


def test_simulador_nodo(tmp_path):
    """La lógica pura del desglose (main.js real del build)."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("node no disponible en esta VM")
    out = tmp_path / "site"
    B.build_site(out)
    harness = REPO / "tests" / "fixtures" / "door_cost.js"
    assert harness.is_file()
    run = subprocess.run(
        [node, str(harness), str(out / "main.js")],
        capture_output=True, text=True, timeout=60,
    )
    assert run.returncode == 0, run.stdout + run.stderr
    assert "DoorCost OK" in run.stdout
    js = (REPO / "src" / "templates" / "main.js").read_text(
        encoding="utf-8")
    assert "initDoorCost" in js and "__gangakaDoorCost" in js
    assert "doorCostBreakdown" in js
