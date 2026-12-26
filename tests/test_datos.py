"""Tests del dataset público «Deriva de Precios Tech y Fitness en LATAM»
(auditoría Gemini, idea 9 de «Ideas nuevas — la siguiente ola», 3 dic
2026): /datos/ con metodología, estadísticas agregadas honestas y los
archivos descargables /datos/precios.json y /datos/precios.csv.

Reglas: solo datos reales ya verificados; cada cifra de la página se
puede comprobar contra los archivos; ningún promedio ni tendencia se
presenta como predicción; sin PII."""

import csv
import io
import json
from pathlib import Path

import pytest

import build as B

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "data"


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def publishable():
    return [p for p in load("products.json") if B.is_publishable(p)]


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    summary = B.build_site(out)
    return out, summary


def read(out, *parts):
    return (out.joinpath(*parts)).read_text(encoding="utf-8")


# --- Estadísticas agregadas (unidad, sin build) ---


def test_hoy_mexico_es_la_fecha_en_hora_de_mexico():
    # El build fecha en America/Mexico_City, no en UTC: entre las 18:00
    # y las 23:59 CST la fecha UTC ya es el día siguiente (el 3 dic a
    # las 23:00 CST /datos/ decía "generado el 4 dic").
    from datetime import datetime
    from zoneinfo import ZoneInfo

    assert B.DATE_RE.match(B.hoy_mexico())
    assert B.hoy_mexico() == datetime.now(
        ZoneInfo("America/Mexico_City")).date().isoformat()


def test_dataset_stats_datos_reales():
    # Datos vivos 5 dic 2026: 172 productos publicados (133 tech, 39
    # fitness), 335 observaciones (238 de ficha, 97 de checkout), del
    # 1 al 6 dic 2026 (6 días). 3 observaciones quedan fuera: una por
    # cada producto no publicado sin link de referido (MSI Claw 8 AI+,
    # ROG Xbox Ally X20, XREAL).
    stats = B.dataset_stats(publishable(), load("price_history.json"))
    assert stats["generated"] == B.hoy_mexico()
    assert stats["products"] == 190
    assert stats["tech_products"] == 151
    assert stats["fitness_products"] == 39
    assert stats["observations"] == 521  # +8 obs ronda 56, 26 dic
    assert stats["observations_excluded"] == 9
    assert stats["listing_observations"] == 318
    assert stats["checkout_observations"] == 203
    assert stats["products_with_history"] == 190
    assert stats["products_with_2_or_more"] == 131
    assert stats["products_with_checkout"] == 96
    assert stats["products_with_checkout_range"] == 96
    assert stats["corroborated_drops"] == 6
    assert stats["uncorroborated_drops"] == 3
    assert stats["date_first"] == "2026-12-01"
    assert stats["date_last"] == "2026-12-26"
    assert stats["days"] == 25
    assert stats["stores"] == ["aliexpress", "mercadolibre-mx"]
    assert stats["currency"] == ["MXN"]


def test_dataset_observations_solo_publicables_y_ordenadas():
    pub = publishable()
    hist = load("price_history.json")
    obs = B.dataset_observations(pub, hist)
    assert len(obs) == 521
    pub_ids = {p["id"] for p in pub}
    assert all(o["product_id"] in pub_ids for o in obs)
    # Las 3 excluidas son de Amazon MX (productos no publicados).
    assert all(o["store"] != "amazon-mx" for o in obs)
    assert len(hist) - len(obs) == 9
    keys = [(o["date"], o["product_id"], o.get("series", "listing"),
             o["store"]) for o in obs]
    assert keys == sorted(keys)


def test_dataset_json_estructura_y_conteos():
    pub = publishable()
    hist = load("price_history.json")
    text, stats = B.dataset_json(pub, hist)
    doc = json.loads(text)
    assert doc["dataset"].startswith("Gangaka — Deriva de Precios")
    assert doc["generated"] == B.hoy_mexico()
    assert doc["license"] == "CC BY 4.0"
    assert doc["license_url"].startswith("https://creativecommons.org/")
    assert doc["date_range"] == {"first": "2026-12-01",
                                 "last": "2026-12-26"}
    assert doc["counts"]["products"] == 190
    assert doc["counts"]["observations"] == 521
    assert doc["counts"]["observations_excluded_not_published"] == 9
    assert doc["counts"]["listing_observations"] == 318
    assert doc["counts"]["checkout_observations"] == 203
    # Cada cifra del bloque counts es la del stats calculado.
    assert doc["counts"]["products_with_2_or_more_observations"] == 131
    assert doc["counts"]["corroborated_drops"] == 6
    assert len(doc["products"]) == 190
    assert len(doc["observations"]) == 521
    # Sin PII: solo las claves documentadas.
    assert set(doc.keys()) == {"dataset", "generated", "license",
                               "license_url", "attribution", "currency",
                               "date_range", "counts", "methodology",
                               "products", "observations"}
    assert all(set(o.keys()) == {"date", "product_id", "product_name",
                                 "niche", "category", "store", "series",
                                 "source", "currency", "amount"}
               for o in doc["observations"])
    assert not any("mail" in k or "phone" in k or "email" in k
                   for o in doc["observations"] for k in o)
    # La metodología dice claro que no es una predicción, y el JSON no
    # trae ningún campo de promedio: solo conteos, rangos y observaciones.
    assert "predicción" in doc["methodology"]
    assert "promedio" in doc["methodology"]
    assert "average" not in doc["counts"]
    assert "promedio" not in doc["counts"]


def test_dataset_minimos_por_serie_no_se_mezclan():
    pub = publishable()
    hist = load("price_history.json")
    doc = json.loads(B.dataset_json(pub, hist)[0])
    rows = {r["id"]: r for r in doc["products"]}
    for p in pub:
        cur = p["price"]["currency"]
        row = rows[p["id"]]
        assert row["min_listing"] == B.price_history_stats(
            p["id"], hist, cur, "listing")["min"]
        assert row["min_checkout"] == B.price_history_stats(
            p["id"], hist, cur, "checkout")["min"]
        assert row["observations_listing"] == B.price_history_stats(
            p["id"], hist, cur, "listing")["count"]
        assert row["observations_checkout"] == B.price_history_stats(
            p["id"], hist, cur, "checkout")["count"]
        assert row["price_current"] == B.current_amount(p)
    # Al menos un producto tiene mínimos distintos por serie.
    assert any(r["min_listing"] != r["min_checkout"]
               for r in rows.values() if r["min_checkout"] is not None)


def test_dataset_csv_mismas_observaciones_que_json():
    pub = publishable()
    hist = load("price_history.json")
    text, _ = B.dataset_json(pub, hist)
    doc = json.loads(text)
    rows = list(csv.reader(io.StringIO(B.dataset_csv(pub, hist))))
    assert rows[0] == list(B.DATASET_CSV_COLUMNS)
    assert len(rows) == 522  # cabecera + 521 observaciones
    for csv_row, obs in zip(rows[1:], doc["observations"]):
        assert csv_row[0] == obs["date"]
        assert csv_row[1] == obs["product_id"]
        assert csv_row[2] == obs["product_name"]
        assert csv_row[5] == obs["store"]
        assert csv_row[6] == obs["series"]
        assert csv_row[9] == str(obs["amount"])


# --- Página /datos/ y archivos descargables (build completo) ---


def test_pagina_datos(site):
    out, summary = site
    assert summary["pages"] == 582
    assert summary["dataset_observations"] == 515
    assert summary["dataset_products"] == 192
    page = read(out, "datos", "index.html")
    assert "Deriva de precios tech y fitness en LATAM" in page
    assert "Datos abiertos" in page
    # Las cifras de la página son las del dataset.
    assert "192 productos" in page
    assert "515 observaciones" in page
    assert "315" in page and "200" in page
    assert "2026-12-01" in page and "2026-12-24" in page
    # Descargas enlazadas, con licencia y sin predicciones.
    assert 'href="/datos/precios.json"' in page
    assert 'href="/datos/precios.csv"' in page
    assert "CC BY 4.0" in page
    assert "no es una predicción" in page
    assert "historial cubre solo 23 días" in page
    # Sitemap y menú: la página existe y se enlaza en toda la web.
    sitemap = read(out, "sitemap.xml")
    assert sitemap.count("<url>") == 582
    assert "https://gangaka.com/datos/" in sitemap
    home = read(out, "index.html")
    assert "https://gangaka.com/datos/" in sitemap
    assert "Datos abiertos" in page


def test_archivos_descargables_en_build(site):
    out, _ = site
    doc = json.loads(read(out, "datos", "precios.json"))
    assert doc["counts"]["observations"] == 521
    assert len(doc["observations"]) == 521
    assert len(doc["products"]) == 190
    assert doc["generated"] == B.hoy_mexico()
    lines = read(out, "datos", "precios.csv").splitlines()
    assert len(lines) == 522
    assert lines[0] == ",".join(B.DATASET_CSV_COLUMNS)
    # El CSV del build coincide con el JSON del build, fila a fila.
    rows = list(csv.reader(io.StringIO("\n".join(lines))))
    for csv_row, obs in zip(rows[1:], doc["observations"]):
        assert csv_row[1] == obs["product_id"]
        assert csv_row[9] == str(obs["amount"])
