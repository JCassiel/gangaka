#!/usr/bin/env python3
# scripts/poll_prices.py
"""Sondeo diario de precios de Gangaka por APIs oficiales. Solo stdlib.

Uso: python3 scripts/poll_prices.py
Lee data/products.json, consulta la API que toca por tienda y agrega UNA
observación por producto/tienda/día a data/price_history.json (append-only,
mismo formato que las filas manuales: amount, currency, date, product_id,
source, store).

Fuentes:
- Mercado Libre (ACTIVA, sin clave): GET api.mercadolibre.com/items/{MLA}.
  Necesita external_ids {"mercadolibre-mx": "MLM..."} por producto.
- AliExpress Portals (PREPARADA, sin activar): aliexpress.affiliate.product.query
  (POST a api-sg.aliexpress.com/sync, firmado MD5 con app key/secret).
  Necesita ALIEXPRESS_APP_KEY y ALIEXPRESS_APP_SECRET en el entorno y
  external_ids {"aliexpress": "<product_id>"}. Sin credenciales, los
  productos de AliExpress se omiten con un aviso claro y el resto sigue.
- Amazon PA-API (BLOQUEADA): 0 ventas + información fiscal incompleta.
  NO se implementa; los productos de Amazon MX se omiten con aviso.

Reglas duras:
- SOLO APIs oficiales, NUNCA scraping (pone en riesgo la cuenta de Afiliados).
- Si una API falla o no devuelve precio (anuncio pausado, sin stock), ese día
  NO se registra fila: jamás se inventa un precio ni se reutiliza el de ayer.
- Una observación por producto/tienda/día: si la fila de hoy ya existe
  (cualquier source), se salta.
- Credenciales solo por entorno, nunca en el repo.
- Solo se sondean productos publicados (con al menos un link no null) y, por
  tienda, solo si el link de esa tienda existe y hay external_ids para ella.

Nota sobre la moneda de AliExpress: el plan (docs/PLAN_POLLING_PRECIOS.md §2)
decía guardar las filas en USD porque "el build ya convierte a MXN", pero el
build NO convierte las filas del historial: price_history_stats y el sparkline
solo cuentan observaciones en la moneda del producto. Una fila en USD para un
producto en MXN sería invisible (ni mínimo ni sparkline). Por eso el script
convierte el precio de AliExpress a la moneda del producto con data/rates.json
(actualizado por update_rates.py antes del sondeo) y guarda la fila ya en esa
moneda. Si el build convierte el historial en el futuro, este paso sobra.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
PRODUCTS_FILE = DATA_DIR / "products.json"
HISTORY_FILE = DATA_DIR / "price_history.json"
RATES_FILE = DATA_DIR / "rates.json"

ML_ITEM_URL = "https://api.mercadolibre.com/items/{}"
ML_SOURCE = "polling-ml-api"
ALIEXPRESS_API_URL = "https://api-sg.aliexpress.com/sync"
ALIEXPRESS_METHOD = "aliexpress.affiliate.product.query"
ALIEXPRESS_SOURCE = "polling-aliexpress-api"
ALIEXPRESS_APP_KEY_ENV = "ALIEXPRESS_APP_KEY"
ALIEXPRESS_APP_SECRET_ENV = "ALIEXPRESS_APP_SECRET"
USER_AGENT = "Gangaka/1.0 (sondeo diario de precios por API oficial)"
CURRENCY_RE = re.compile(r"^[A-Z]{3}$")

# Amazon PA-API no se implementa: cuenta con 0 ventas e información fiscal
# incompleta (ver docs/PLAN_POLLING_PRECIOS.md §3). Esta constante existe solo
# para que el aviso del log cite la razón exacta.
AMAZON_BLOCKED_REASON = "PA-API bloqueada (0 ventas + fiscal incompleto)"


class PollError(Exception):
    """La API falló o devolvió un dato inutilizable: sin fila ese día."""


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def save_history(history: list) -> None:
    HISTORY_FILE.write_text(
        json.dumps(history, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def http_get_json(url: str, timeout: int = 20):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def http_post_form(url: str, params: dict, timeout: int = 30):
    data = urllib.parse.urlencode(params).encode("utf-8")
    req = urllib.request.Request(
        url, data=data, headers={"User-Agent": USER_AGENT,
                                 "Content-Type": "application/x-www-form-urlencoded"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def is_publishable(product: dict) -> bool:
    """Un producto se publica solo si tiene al menos un link no null."""
    return any(url is not None for url in (product.get("links") or {}).values())


def _valid_price(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0


def fetch_ml_price(item_id: str, get_json=http_get_json):
    """Precio de un anuncio ML. Devuelve (amount, currency) o None si no hay
    precio válido que registrar (pausado / sin stock). Lanza PollError si la
    API falla o devuelve un dato inutilizable."""
    try:
        payload = get_json(ML_ITEM_URL.format(item_id))
    except urllib.error.HTTPError as exc:
        raise PollError(f"ML {item_id}: la API devolvió HTTP {exc.code}") from exc
    except Exception as exc:  # noqa: BLE001 - cualquier fallo de red es "sin fila"
        raise PollError(f"ML {item_id}: la API falló ({exc})") from exc
    if not isinstance(payload, dict):
        raise PollError(f"ML {item_id}: la API no devolvió un objeto JSON")
    if payload.get("status") != "active":
        return None  # anuncio pausado/cerrado: sin fila, sin error
    available = payload.get("available_quantity")
    if isinstance(available, (int, float)) and available <= 0:
        return None  # sin stock: sin fila, sin error
    price = payload.get("price")
    currency = payload.get("currency_id")
    if not _valid_price(price):
        raise PollError(f"ML {item_id}: la API no devolvió precio válido")
    if not isinstance(currency, str) or not CURRENCY_RE.match(currency):
        raise PollError(f"ML {item_id}: la API no devolvió moneda válida")
    return (price, currency)


def aliexpress_sign(params: dict, app_secret: str) -> str:
    """Firma MD5 de AliExpress Open Platform: MD5(secret + k1v1k2v2... + secret),
    claves ordenadas, en mayúsculas."""
    raw = app_secret + "".join(k + str(params[k]) for k in sorted(params)) + app_secret
    return hashlib.md5(raw.encode("utf-8")).hexdigest().upper()


def fetch_aliexpress_price(product_id: str, app_key: str, app_secret: str,
                           post_form=http_post_form):
    """Precio de un producto AliExpress vía Portals API. Devuelve
    (amount, currency) en la moneda que publica AliExpress (normalmente USD)
    o None si no hay precio válido. Lanza PollError si la API falla."""
    from datetime import datetime, timezone
    params = {
        "method": ALIEXPRESS_METHOD,
        "app_key": app_key,
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
        "format": "json",
        "v": "2.0",
        "sign_method": "md5",
        "product_ids": product_id,
        "target_currency": "USD",
        "target_language": "es",
    }
    params["sign"] = aliexpress_sign(params, app_secret)
    try:
        payload = post_form(ALIEXPRESS_API_URL, params)
    except urllib.error.HTTPError as exc:
        raise PollError(f"AliExpress {product_id}: la API devolvió HTTP {exc.code}") from exc
    except Exception as exc:  # noqa: BLE001 - cualquier fallo de red es "sin fila"
        raise PollError(f"AliExpress {product_id}: la API falló ({exc})") from exc
    try:
        resp = payload["aliexpress_affiliate_product_query_response"]
        result = resp["resp_result"]["result"]
        products = result["products"]["product"]
    except (KeyError, TypeError) as exc:
        raise PollError(f"AliExpress {product_id}: respuesta inesperada de la API") from exc
    if isinstance(products, dict):
        products = [products]
    if not products:
        return None  # producto sin resultado: sin fila, sin error
    item = products[0]
    price = item.get("sale_price")
    currency = item.get("sale_price_currency")
    try:
        price = float(price)
    except (TypeError, ValueError):
        raise PollError(f"AliExpress {product_id}: la API no devolvió precio válido") from None
    if not _valid_price(price):
        raise PollError(f"AliExpress {product_id}: la API no devolvió precio válido")
    if not isinstance(currency, str) or not CURRENCY_RE.match(currency):
        raise PollError(f"AliExpress {product_id}: la API no devolvió moneda válida")
    return (price, currency)


def to_product_currency(amount: float, currency: str, product_currency: str,
                        rates: dict) -> float:
    """Convierte un precio a la moneda del producto con data/rates.json
    (base USD: rates["MXN"] = MXN por USD). Sin conversión si ya coincide;
    redondea a 2 decimales. Solo convierte vía USD."""
    if currency == product_currency:
        return amount
    table = rates.get("rates") or {}
    if currency == "USD":
        rate = table.get(product_currency)
        if not isinstance(rate, (int, float)) or rate <= 0:
            raise PollError(f"sin tasa USD->{product_currency} en rates.json")
        return round(amount * rate, 2)
    if product_currency == "USD":
        rate = table.get(currency)
        if not isinstance(rate, (int, float)) or rate <= 0:
            raise PollError(f"sin tasa {currency}->USD en rates.json")
        return round(amount / rate, 2)
    raise PollError(f"sin conversión {currency}->{product_currency} (solo vía USD)")


def run_poll(products: list, history: list, today: str, rates: dict,
             get_json=http_get_json, post_form=http_post_form,
             aliexpress_creds: tuple | None = None) -> tuple[list, dict]:
    """Una pasada de sondeo (sin tocar archivos). Devuelve
    (historial_nuevo, reporte) con el log de la corrida."""
    seen = {(o.get("product_id"), o.get("store"), o.get("date")) for o in history}
    new_history = list(history)
    report = {"consulted": 0, "added": 0, "skipped": [], "errors": [], "log": []}

    def log(msg: str) -> None:
        report["log"].append(msg)

    aliexpress_ready = bool(aliexpress_creds and all(aliexpress_creds))
    for product in products:
        pid = product.get("id", "?")
        if not is_publishable(product):
            continue
        for store in product.get("stores") or []:
            if (product.get("links") or {}).get(store) is None:
                continue  # sin link de esa tienda: no se sondea
            if (pid, store, today) in seen:
                report["skipped"].append(f"{pid} [{store}]: ya hay observación de hoy")
                continue
            external_id = (product.get("external_ids") or {}).get(store)
            if store == "amazon-mx":
                log(f"{pid} [amazon-mx]: se omite ({AMAZON_BLOCKED_REASON})")
                continue
            if not external_id:
                report["skipped"].append(f"{pid} [{store}]: sin external_ids, se omite")
                continue
            product_currency = (product.get("price") or {}).get("currency") or "MXN"
            report["consulted"] += 1
            try:
                if store == "mercadolibre-mx":
                    found = fetch_ml_price(external_id, get_json)
                elif store == "aliexpress":
                    if not aliexpress_ready:
                        log(f"{pid} [aliexpress]: se omite (sin credenciales "
                            f"{ALIEXPRESS_APP_KEY_ENV}/{ALIEXPRESS_APP_SECRET_ENV}; "
                            f"la fuente está preparada, no activa)")
                        continue
                    found = fetch_aliexpress_price(external_id, aliexpress_creds[0],
                                                   aliexpress_creds[1], post_form)
                else:
                    report["skipped"].append(f"{pid} [{store}]: tienda sin sondeo")
                    continue
            except PollError as exc:
                report["errors"].append(str(exc))
                continue
            if found is None:
                log(f"{pid} [{store}]: sin precio válido hoy (pausado/sin stock); sin fila")
                continue
            amount, currency = found
            try:
                amount = to_product_currency(amount, currency, product_currency, rates)
            except PollError as exc:
                report["errors"].append(f"{pid} [{store}]: {exc}")
                continue
            row = {"amount": amount, "currency": product_currency, "date": today,
                   "product_id": pid, "source": ML_SOURCE if store == "mercadolibre-mx"
                   else ALIEXPRESS_SOURCE, "store": store}
            new_history.append(row)
            seen.add((pid, store, today))
            report["added"] += 1
            log(f"{pid} [{store}]: {amount} {product_currency} ({row['source']})")
    return new_history, report


def today_cst() -> str:
    """Fecha de hoy en America/Mexico_City (la zona del sitio y del cron).
    Si el sistema no tiene la zona horaria, usa la fecha local."""
    try:
        from datetime import datetime
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo("America/Mexico_City")).date().isoformat()
    except Exception:  # noqa: BLE001 - sin tzdata, fecha local
        return date.today().isoformat()


def main() -> int:
    today = today_cst()
    try:
        products = load_json(PRODUCTS_FILE)
        history = load_json(HISTORY_FILE)
        rates = load_json(RATES_FILE)
    except Exception as exc:  # noqa: BLE001 - sin datos no hay sondeo
        print(f"error: no se pudieron leer los datos ({exc})")
        return 1
    creds = (os.environ.get(ALIEXPRESS_APP_KEY_ENV),
             os.environ.get(ALIEXPRESS_APP_SECRET_ENV))
    new_history, report = run_poll(products, history, today, rates,
                                   aliexpress_creds=creds)
    if report["added"]:
        save_history(new_history)
    print(f"sondeo {today}: {report['consulted']} consultados, "
          f"{report['added']} filas nuevas, {len(report['errors'])} errores, "
          f"{len(report['skipped'])} omitidos.")
    prev_min = {}
    for h in history:
        if h.get("amount") is not None:
            key = (h.get("product_id"), h.get("store"), h.get("currency"))
            prev_min[key] = min(prev_min[key], h["amount"]) if key in prev_min else h["amount"]
    nuevos_min = [
        r for r in new_history[len(history):]
        if r.get("amount") is not None
        and (r.get("product_id"), r.get("store"), r.get("currency")) in prev_min
        and r["amount"] < prev_min[(r.get("product_id"), r.get("store"), r.get("currency"))]
    ]
    if nuevos_min:
        print(f"nuevos mínimos hoy ({len(nuevos_min)}): "
              + ", ".join(f"{r['product_id']} [{r['store']}] {r['amount']} {r['currency']}"
                          for r in nuevos_min))
    for line in report["log"]:
        print(f"  - {line}")
    for err in report["errors"]:
        print(f"  ! error: {err}")
    for skip in report["skipped"]:
        print(f"  - omitido: {skip}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
