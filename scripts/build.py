#!/usr/bin/env python3
# scripts/build.py
"""Generador estático mínimo para Gangaka.

Lee los JSON de data/, valida el esquema documentado en docs/DATA_SCHEMA.md
y las reglas de calidad de datos (nunca inventar precios, links ni
comisiones), renderiza las plantillas de src/templates/ y escribe el sitio
en site/ de forma atómica.

Requiere Python 3.11+, Markdown para los posts y Pillow para las portadas.
Uso:
  python3 scripts/build.py            # genera site/
  python3 scripts/build.py --check    # solo valida, no escribe nada
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import html
import io
import json
import math
import re
import shutil
import statistics
import sys
import tempfile
import unicodedata
import urllib.parse
from collections import Counter
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from decimal import Decimal, ROUND_HALF_UP
from functools import lru_cache
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree

# Zona horaria del sitio: America/Mexico_City. El build corría en UTC
# y fechaba un día después entre las 18:00 y las 23:59 CST (p. ej.
# /datos/ decía "generado el 4 dic" a las 23:00 del 3 dic). TODAS
# las fechas que produce el build (no las fechas verificadas de los
# datos) salen del helper hoy_mexico().
ZONA_HORARIA_SITIO = ZoneInfo("America/Mexico_City")


def hoy_mexico() -> str:
    """Fecha de hoy en America/Mexico_City, ISO (AAAA-MM-DD).

    Si el sistema no tiene la zona horaria (sin tzdata), usa la fecha
    local en vez de romper el build.
    """
    try:
        return datetime.now(ZONA_HORARIA_SITIO).date().isoformat()
    except Exception:  # noqa: BLE001 - sin tzdata, fecha local
        return date.today().isoformat()

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
POSTS_DIR = DATA_DIR / "posts"
SCHEMAS_DIR = DATA_DIR / "schemas"
SRC_DIR = ROOT_DIR / "src"
TEMPLATES_DIR = SRC_DIR / "templates"
PARTIALS_DIR = TEMPLATES_DIR / "partials"
ASSETS_DIR = SRC_DIR / "assets"
STYLES_FILE = SRC_DIR / "styles" / "main.css"
JS_FILE = TEMPLATES_DIR / "main.js"
FAVICON_FILE = ASSETS_DIR / "favicon.svg"
OG_IMAGE_FILE = ASSETS_DIR / "og-image.jpg"
# Fotos de producto: JPEG 1200x900 (4:3), calidad 85, sin EXIF.
PRODUCT_IMAGES_DIR = ASSETS_DIR / "productos"
PRODUCT_IMAGE_WIDTH = 1200
PRODUCT_IMAGE_HEIGHT = 900
# Imágenes de listicles (frontmatter `image:` opcional): JPEG en
# src/assets/blog/, se copian a /blog-img/. Para Google Discover la
# imagen debe medir al menos 1200 px de ancho.
BLOG_IMAGES_DIR = ASSETS_DIR / "blog"
# Pages Advanced Mode (P0-3): el colector de clics salientes /api/clicks.
# Un directorio functions/ NO se compila en Direct Upload (se serviría
# como archivo estático); en cambio, un _worker.js autocontenido en la
# raíz de la salida sí se despliega como Worker del proyecto.
WORKER_FILE = SRC_DIR / "worker" / "_worker.js"

SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
CURRENCY_RE = re.compile(r"^[A-Z]{3}$")
RAW_TOKEN_RE = re.compile(r"\{\{\{\s*([a-zA-Z0-9_]+)\s*\}\}\}")
ESC_TOKEN_RE = re.compile(r"\{\{\s*([a-zA-Z0-9_]+)\s*\}\}")

NICHES = {
    "tech": {
        "title": "Tecnología",
        "description": "Handhelds, consolas, juegos, audio y hardware para PC, con seguimiento real de precios.",
    },
    "fitness": {
        "title": "Deporte y fitness",
        "description": "Descubre ofertas verificadas de suplementos, equipo de entrenamiento y wearables. Compara precios, costo por porción y reseñas antes de comprar.",
    },
}
CATEGORY_LABELS = {
    "handhelds": "Handhelds",
    "juegos": "Juegos",
    "juegos-digitales": "Juegos digitales",
    "audio": "Audio",
    "pc-hardware": "PC y hardware",
    "cocina": "Tecnología para el hogar",
    "hogar-inteligente": "Hogar inteligente",
    "suplementos": "Suplementos",
    "equipo": "Equipo de entrenamiento",
    "wearables": "Wearables",
    "celulares": "Celulares",
    "laptops": "Laptops",
    "tv": "TV",
    "conectividad": "Conectividad",
    "hogar": "Hogar",
    "robot-aspirador": "Robots aspiradores",
    "localizadores": "Localizadores",
    "tablets": "Tablets",
    "consolas": "Consolas",
}
VALID_CATEGORIES = tuple(CATEGORY_LABELS)
# Países con página propia (P1-19): solo los verificables. México recibe
# todo el catálogo (ML + AliExpress + Amazon MX); Colombia, Argentina,
# Chile y Perú solo los productos de AliExpress, porque Mercado Libre
# México y Amazon México solo envían dentro de México.
COUNTRIES = {
    "mexico": {"name": "México", "currency": "MXN", "hreflang": "es-MX"},
    "colombia": {"name": "Colombia", "currency": "COP", "hreflang": "es-CO"},
    "argentina": {"name": "Argentina", "currency": "ARS", "hreflang": "es-AR"},
    "chile": {"name": "Chile", "currency": "CLP", "hreflang": "es-CL"},
    "peru": {"name": "Perú", "currency": "PEN", "hreflang": "es-PE"},
}
COUNTRIES_WITH_LOCAL_PRICES = {"mexico"}
COUNTRY_DESCRIPTIONS = {
    # G12: el hero es el mismo para todos los países — las ofertas se
    # verifican en México y llegan a Latinoamérica por envío
    # internacional; los precios se muestran en MXN, sin conversión a
    # moneda local. México es el único mercado completo en diciembre.
    "mexico": "Ofertas verificadas de tecnología y fitness en México, con productos de envío internacional para Latinoamérica. Todos los productos verificados de Gangaka llegan a México: Mercado Libre, AliExpress y Amazon México. Precios en pesos mexicanos.",
    "colombia": "Ofertas verificadas de tecnología y fitness en México, con productos de envío internacional para Latinoamérica. Estos productos llegan a Colombia vía AliExpress, con envío internacional. Los de Mercado Libre México y Amazon México solo envían dentro de México, por eso no aparecen aquí. Los precios se muestran en pesos mexicanos (MXN), sin conversión a moneda local.",
    "argentina": "Ofertas verificadas de tecnología y fitness en México, con productos de envío internacional para Latinoamérica. Estos productos llegan a Argentina vía AliExpress, con envío internacional. Los de Mercado Libre México y Amazon México solo envían dentro de México, por eso no aparecen aquí. Los precios se muestran en pesos mexicanos (MXN), sin conversión a moneda local.",
    "chile": "Ofertas verificadas de tecnología y fitness en México, con productos de envío internacional para Latinoamérica. Estos productos llegan a Chile vía AliExpress, con envío internacional. Los de Mercado Libre México y Amazon México solo envían dentro de México, por eso no aparecen aquí. Los precios se muestran en pesos mexicanos (MXN), sin conversión a moneda local.",
    "peru": "Ofertas verificadas de tecnología y fitness en México, con productos de envío internacional para Latinoamérica. Estos productos llegan a Perú vía AliExpress, con envío internacional. Los de Mercado Libre México y Amazon México solo envían dentro de México, por eso no aparecen aquí. Los precios se muestran en pesos mexicanos (MXN), sin conversión a moneda local.",
}
# Descripción corta por categoría (P1-15): subtítulo y meta description de
# la página /categoria/<slug>/. Sin cifras inventadas: solo la promesa
# del sitio (precio verificado + seguimiento).
CATEGORY_DESCRIPTIONS = {
    "handhelds": "Consolas portátiles y handhelds para jugar en cualquier lugar, con precio verificado y seguimiento diario.",
    "juegos": "Juegos físicos y accesorios para consolas, con precio verificado y seguimiento diario.",
    "audio": "Audífonos, bocinas y audio portátil con precio verificado y seguimiento diario.",
    "pc-hardware": "Componentes y hardware para PC con precio verificado y seguimiento diario.",
    "cocina": "Electrodomésticos y utensilios de cocina con precio verificado y seguimiento diario.",
    "hogar-inteligente": "Dispositivos de hogar inteligente con precio verificado y seguimiento diario.",
    "suplementos": "Suplementos y nutrición deportiva con precio verificado y seguimiento diario.",
    "equipo": "Equipo de entrenamiento y fitness con precio verificado y seguimiento diario.",
    "wearables": "Relojes inteligentes y wearables con precio verificado y seguimiento diario.",
    "celulares": "Celulares y accesorios con precio verificado y seguimiento diario.",
    "laptops": "Laptops con precio verificado y seguimiento diario.",
    "tv": "Televisores con precio verificado y seguimiento diario.",
    "conectividad": "Routers, cables y accesorios de conectividad con precio verificado y seguimiento diario.",
    "hogar": "Productos para el hogar con precio verificado y seguimiento diario.",
    "robot-aspirador": "Robots aspiradores con precio verificado y seguimiento diario.",
    "localizadores": "Localizadores y rastreadores con precio verificado y seguimiento diario.",
    "tablets": "Tablets con precio verificado y seguimiento diario.",
    "consolas": "Consolas de videojuegos con precio verificado y seguimiento diario.",
}
# Monedas que rates.json debe traer siempre (además de la base USD).
REQUIRED_CURRENCIES = ("MXN", "BRL", "COP", "ARS", "CLP", "PEN", "EUR")
# Etiquetas legibles de las fuentes de price_history.json.
HISTORY_SOURCE_LABELS = {
    "verificacion-manual": "Verificación manual",
    "polling-ml-api": "Sondeo diario · API de Mercado Libre",
    "polling-aliexpress-api": "Sondeo diario · API de AliExpress",
    "polling-amazon-paapi": "Sondeo diario · Amazon PA-API",
    # G03: el total visto en checkout es su propia serie histórica.
    "checkout": "Total en checkout",
}
# Texto del veredicto para el título SEO del post (plan §3.2).
VERDICT_LABELS = {"min": "mínimo histórico", "good": "buen precio", "wait": "espera"}

# Escalera de mínimo por antigüedad (auditorías 2 dic 2026): con 1
# observación no hay mínimo que presumir ("Nuevo en el Radar"); con
# menos de 7 días distintos, "Recopilando historial"; con 7/30/90 días
# distintos, "Mínimo de 7/30/90 días". MIN_OBSERVATIONS_HISTORICO
# sigue siendo el umbral del medidor de valor (38/50 con historial
# corto) y de la confianza "alta" del veredicto del post.
MIN_OBSERVATIONS_HISTORICO = 7


# --- Utilidades puras ---


def slugify(text: str) -> str:
    """Normaliza un texto a slug: minúsculas, sin acentos, guiones."""
    import unicodedata

    folded = unicodedata.normalize("NFD", text or "")
    folded = "".join(c for c in folded if unicodedata.category(c) != "Mn")
    folded = re.sub(r"[^a-z0-9]+", "-", folded.lower()).strip("-")
    return folded or "otros"


def is_valid_date(value: str | None) -> bool:
    if not isinstance(value, str) or not DATE_RE.match(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def format_money(amount: float, currency: str) -> str:
    """$18,904 MXN / $4,870.39 MXN / $961 USD."""
    if float(amount) == int(amount):
        num = f"${amount:,.0f}"
    else:
        num = f"${amount:,.2f}"
    return f"{num} {currency}"


MESES_ES_CORTOS = ("ene", "feb", "mar", "abr", "may", "jun",
                   "jul", "ago", "sep", "oct", "nov", "dic")


def format_date_es(iso_date: str) -> str:
    """'2026-12-03' -> '3 dic 2026' (fecha corta en español)."""
    y, m, d = iso_date.split("-")
    return f"{int(d)} {MESES_ES_CORTOS[int(m) - 1]} {y}"


def to_usd(amount: float, currency: str, rates: dict) -> float | None:
    """Convierte un monto a USD con rates.json (base USD)."""
    if currency == "USD":
        return float(amount)
    rate = rates.get("rates", {}).get(currency)
    if not rate:
        return None
    return float(amount) / rate


def render_template(text: str, ctx: dict) -> str:
    """Sustituye {{{ token }}} en crudo y {{ token }} escapado en HTML.

    Falla si queda un token sin resolver: un token sin valor es un bug,
    no un silencio.
    """

    def raw(m: re.Match) -> str:
        key = m.group(1)
        if key not in ctx:
            raise ValueError(f"token sin resolver: {{{{{key}}}}}")
        return str(ctx[key])

    def esc(m: re.Match) -> str:
        key = m.group(1)
        if key not in ctx:
            raise ValueError(f"token sin resolver: {{{key}}}")
        return html.escape(str(ctx[key]), quote=True)

    out = RAW_TOKEN_RE.sub(raw, text)
    out = ESC_TOKEN_RE.sub(esc, out)
    return out


def json_for_html(data: object) -> str:
    """Serializa datos para un bloque script sin introducir etiquetas HTML."""
    return json.dumps(data, ensure_ascii=False).replace("<", r"\u003c")


# --- Carga y validación de datos ---


def load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ValueError(f"falta el archivo de datos: {path}")
    except json.JSONDecodeError as exc:
        raise ValueError(f"JSON inválido en {path}: {exc}")


def validate_with_schema(data, schema_path: Path, name: str) -> None:
    """Valida contra el JSON Schema si jsonschema está instalado.

    Sin jsonschema, avisa y sigue: la validación de reglas propias de
    validate_data() siempre corre.
    """
    try:
        import jsonschema
    except ImportError:
        print(f"aviso: jsonschema no instalado, sin validación de esquema para {name}")
        return
    schema = load_json(schema_path)
    validator = jsonschema.Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(data), key=lambda e: list(e.path))
    if errors:
        detail = "; ".join(f"{'/'.join(map(str, e.path))}: {e.message}" for e in errors[:5])
        raise ValueError(f"esquema inválido en {name}: {detail}")


def validate_products(products: list) -> None:
    if not isinstance(products, list):
        raise ValueError("products.json debe ser una lista")
    seen = set()
    for p in products:
        pid = p.get("id", "")
        if not SLUG_RE.match(pid or ""):
            raise ValueError(f"producto con id inválido: {pid!r}")
        if pid in seen:
            raise ValueError(f"id de producto duplicado: {pid}")
        seen.add(pid)
        if p.get("niche") not in NICHES:
            raise ValueError(f"{pid}: niche inválido: {p.get('niche')!r}")
        if p.get("category") not in VALID_CATEGORIES:
            raise ValueError(f"{pid}: categoría inválida: {p.get('category')!r}")
        price = p.get("price") or {}
        status = price.get("status")
        amount, lo, hi = price.get("amount"), price.get("min"), price.get("max")
        currency = price.get("currency", "")
        if not CURRENCY_RE.match(currency or ""):
            raise ValueError(f"{pid}: moneda inválida: {currency!r}")
        has_price = amount is not None or lo is not None or hi is not None
        if status == "verified":
            if not has_price:
                raise ValueError(f"{pid}: status verified sin precio")
            if not price.get("source") or not is_valid_date(price.get("source_date")):
                raise ValueError(f"{pid}: precio verificado sin fuente o fecha válida")
            if lo is not None and hi is not None and lo > hi:
                raise ValueError(f"{pid}: rango invertido ({lo} > {hi})")
        elif status == "pending":
            if has_price:
                raise ValueError(f"{pid}: status pending con precio (nunca inventar precios)")
        else:
            raise ValueError(f"{pid}: status de precio inválido: {status!r}")
        cmin, cmax = price.get("checkout_min"), price.get("checkout_max")
        if (cmin is None) != (cmax is None):
            raise ValueError(f"{pid}: checkout_min y checkout_max van juntos")
        if cmin is not None and cmax is not None and cmin > cmax:
            raise ValueError(f"{pid}: rango de checkout invertido ({cmin} > {cmax})")
        for store_id, url in (p.get("links") or {}).items():
            if url is not None and not str(url).startswith("https://"):
                raise ValueError(f"{pid}: link no https para {store_id}: {url!r}")
        for store_id in p.get("stores") or []:
            if store_id not in (p.get("links") or {}):
                raise ValueError(f"{pid}: tienda {store_id} sin entrada en links (usa null)")


def validate_stores(stores: list) -> None:
    if not isinstance(stores, list):
        raise ValueError("stores.json debe ser una lista")
    seen = set()
    for s in stores:
        sid = s.get("id", "")
        if not SLUG_RE.match(sid or ""):
            raise ValueError(f"tienda con id inválido: {sid!r}")
        if sid in seen:
            raise ValueError(f"id de tienda duplicado: {sid}")
        seen.add(sid)
        if s.get("status") not in ("active", "pending-link"):
            raise ValueError(f"{sid}: status inválido: {s.get('status')!r}")
        url = s.get("referral_url")
        if url is not None and not str(url).startswith("https://"):
            raise ValueError(f"{sid}: referral_url no https: {url!r}")
        if s.get("status") == "active" and not url:
            raise ValueError(f"{sid}: status active sin referral_url")


KNOWN_HISTORY_SOURCES = (
    "verificacion-manual",
    "polling-ml-api",
    "polling-aliexpress-api",
    "polling-amazon-paapi",
    # G03: fuente de las observaciones de la serie "checkout".
    "checkout",
)

# Series históricas (G03, auditoría ChatGPT 3 dic 2026): el precio
# publicado y el total en checkout son series distintas — nunca se
# mezclan en un mismo mínimo. "listing" es la serie por defecto.
HISTORY_SERIES = ("listing", "checkout")


def validate_price_history(history: list, product_ids: set) -> None:
    if not isinstance(history, list):
        raise ValueError("price_history.json debe ser una lista")
    for obs in history:
        if obs.get("product_id") not in product_ids:
            raise ValueError(f"historial para producto inexistente: {obs.get('product_id')!r}")
        if not is_valid_date(obs.get("date")):
            raise ValueError(f"historial con fecha inválida: {obs}")
        amount = obs.get("amount")
        if not isinstance(amount, (int, float)) or amount <= 0:
            raise ValueError(f"historial con monto inválido: {obs}")
        if not CURRENCY_RE.match(obs.get("currency") or ""):
            raise ValueError(f"historial con moneda inválida: {obs}")
        if obs.get("source") not in KNOWN_HISTORY_SOURCES:
            raise ValueError(f"historial con source desconocido: {obs.get('source')!r}")
        series = obs.get("series", "listing")
        if series not in HISTORY_SERIES:
            raise ValueError(f"historial con serie desconocida: {series!r}")
        if series == "checkout" and obs.get("source") != "checkout":
            raise ValueError(f"observación checkout sin source checkout: {obs}")


def validate_coupons(coupons: list, store_ids: set, product_ids: set) -> None:
    """Cupones y promos (P0-8): tienda y productos de origen existen; el
    descuento es fijo o porcentual (no ambos); la vigencia es fecha válida."""
    if not isinstance(coupons, list):
        raise ValueError("coupons.json debe ser una lista")
    seen = set()
    for c in coupons:
        cid = c.get("id", "")
        if not SLUG_RE.match(cid or ""):
            raise ValueError(f"cupón con id inválido: {cid!r}")
        if cid in seen:
            raise ValueError(f"id de cupón duplicado: {cid}")
        seen.add(cid)
        if c.get("store") not in store_ids:
            raise ValueError(f"{cid}: tienda inexistente: {c.get('store')!r}")
        if c.get("kind") == "code" and not c.get("code"):
            raise ValueError(f"{cid}: kind code sin código")
        if (c.get("discount_amount") is not None
                and c.get("discount_percent") is not None):
            raise ValueError(f"{cid}: descuento fijo y porcentual a la vez")
        if c.get("discount_percent") is not None and c.get("discount_cap") is None:
            raise ValueError(f"{cid}: descuento porcentual sin tope")
        if c.get("valid_until") is not None and not is_valid_date(c.get("valid_until")):
            raise ValueError(f"{cid}: valid_until inválida: {c.get('valid_until')!r}")
        if not is_valid_date(c.get("source_date")):
            raise ValueError(f"{cid}: source_date inválida")
        # G-SELL: un cupón marcado "verificado en checkout" exige evidencia
        # en los datos: la verificación en checkout siempre establece la
        # compra mínima (G01) y la nota debe narrar la verificación. Sin
        # eso, el sello no puede aparecer: marcarlo sería inventarlo.
        if c.get("verified_in") == "checkout":
            if c.get("min_purchase") is None:
                raise ValueError(
                    f"{cid}: verificado en checkout sin mínimo confirmado")
            if "checkout" not in (c.get("note") or "").lower():
                raise ValueError(
                    f"{cid}: verificado en checkout sin evidencia en la nota")
        for pid in c.get("source_products") or []:
            if pid not in product_ids:
                raise ValueError(f"{cid}: producto de origen inexistente: {pid!r}")


def active_coupons(coupons: list, today: str | None = None) -> list:
    """Cupones vigentes (P0-8): con vencimiento hoy o después, o sin
    fecha publicada pero revisados hace 30 días o menos. Loop 27 dic
    2026: una promo sin vigencia confirmada deja de mostrarse sola a
    los 30 días de su revisión (no se presenta como vigente para
    siempre); reverificarla actualiza source_date y la revive. Los
    vencidos no se muestran ni entran en la calculadora."""
    today = today or hoy_mexico()
    out = []
    for c in coupons:
        if c.get("valid_until"):
            if c["valid_until"] >= today:
                out.append(c)
            continue
        try:
            age = (date.fromisoformat(today)
                   - date.fromisoformat(c["source_date"])).days
        except (KeyError, ValueError):
            continue
        if age <= 30:
            out.append(c)
    return out


def validate_rates(rates: dict) -> None:
    if rates.get("base") != "USD":
        raise ValueError("rates.json: base debe ser USD")
    if not is_valid_date(rates.get("date")):
        raise ValueError("rates.json: fecha inválida")
    missing = [c for c in REQUIRED_CURRENCIES if c not in rates.get("rates", {})]
    if missing:
        raise ValueError(f"rates.json: faltan monedas: {', '.join(missing)}")


def load_data() -> dict:
    site = load_json(DATA_DIR / "site.json")
    products = load_json(DATA_DIR / "products.json")
    stores = load_json(DATA_DIR / "stores.json")
    history = load_json(DATA_DIR / "price_history.json")
    rates = load_json(DATA_DIR / "rates.json")
    coupons = load_json(DATA_DIR / "coupons.json")
    validate_with_schema(products, SCHEMAS_DIR / "products.schema.json", "products.json")
    validate_with_schema(stores, SCHEMAS_DIR / "stores.schema.json", "stores.json")
    validate_with_schema(coupons, SCHEMAS_DIR / "coupons.schema.json", "coupons.json")
    validate_products(products)
    validate_product_images(products)
    validate_stores(stores)
    validate_coupons(coupons, {s["id"] for s in stores},
                     {p["id"] for p in products})
    validate_price_history(history, {p["id"] for p in products})
    validate_rates(rates)
    games = load_json(DATA_DIR / "games.json")
    validate_games(games)
    events = load_json(DATA_DIR / "events.json")
    validate_with_schema(events, SCHEMAS_DIR / "events.schema.json", "events.json")
    validate_events(events)
    return {"site": site, "products": products, "stores": stores,
            "history": history, "rates": rates, "coupons": coupons,
            "games": games, "events": events}


# --- Precios e historial ---


def price_history_stats(product_id: str, history: list, currency: str,
                        series: str = "listing") -> dict:
    """Mínimo observado, conteo de observaciones, días distintos con
    observación y primera fecha, en la moneda del producto y en UNA
    serie (G03): el mínimo de la serie "listing" y el de "checkout"
    nunca se mezclan."""
    obs = [o for o in history
           if o["product_id"] == product_id and o["currency"] == currency
           and o.get("series", "listing") == series]
    if not obs:
        return {"min": None, "count": 0, "days": 0, "first_date": None}
    return {"min": min(o["amount"] for o in obs),
            "count": len(obs),
            "days": len({o["date"] for o in obs}),
            "first_date": min(o["date"] for o in obs)}


def _dia_word(n: int) -> str:
    return "día" if n == 1 else "días"


def price_stats_90d_html(product: dict, history: list) -> str:
    """Bloque HTML semántico (sin <table>) con precio hoy, promedio 90d real,
    mínimo histórico observado y veredicto en productos con historial."""
    price = product.get("price") or {}
    cur = price.get("currency")
    amount = price.get("amount")
    if not cur or amount is None:
        return ""
    cutoff = (date.fromisoformat(hoy_mexico()) - timedelta(days=90)).isoformat()
    obs_all = [
        o for o in history
        if o.get("product_id") == product.get("id")
        and o.get("currency") == cur
        and o.get("series", "listing") == "listing"
        and isinstance(o.get("amount"), (int, float))
    ]
    if not obs_all:
        return ""
    obs_90 = [o for o in obs_all if str(o.get("date") or "") >= cutoff]
    min_obs = min(o["amount"] for o in obs_all)
    if len(obs_90) >= 2:
        avg_90 = sum(o["amount"] for o in obs_90) / len(obs_90)
        avg_label = format_money(round(avg_90, 2), cur)
        if amount <= min_obs:
            veredicto = "En mínimo observado — buen momento"
        elif amount < avg_90:
            veredicto = "Por debajo del promedio 90d"
        else:
            veredicto = "En o arriba del promedio 90d — conviene esperar"
    else:
        avg_label = "Sin historial 90d suficiente"
        veredicto = "En monitoreo (faltan registros en 90d)"
    hoy_label = format_money(amount, cur)
    min_label = format_money(min_obs, cur)
    return (
        '<section class="product-price-stats-90d" aria-label="Resumen de precio 90 días">'
        '<p class="eyebrow">HISTORIAL 90 DÍAS</p>'
        '<dl class="price-stats-90d-grid">'
        f'<div><dt>Precio hoy</dt><dd>{html.escape(hoy_label)}</dd></div>'
        f'<div><dt>Promedio 90d</dt><dd>{html.escape(avg_label)}</dd></div>'
        f'<div><dt>Mínimo observado</dt><dd>{html.escape(min_label)}</dd></div>'
        f'<div><dt>Veredicto</dt><dd>{html.escape(veredicto)}</dd></div>'
        '</dl>'
        '</section>'
    )


def _observacion_word(n: int) -> str:
    return "observación" if n == 1 else "observaciones"


def normalize_search_text(text: str) -> str:
    """Nombre normalizado para la búsqueda (P0-7): minúsculas y sin
    acentos, igual que la normalización del JS del cliente."""
    decomposed = unicodedata.normalize("NFD", text or "")
    return "".join(c for c in decomposed
                   if unicodedata.category(c) != "Mn").lower()


def price_html(product: dict, rates: dict) -> str:
    """Bloque de precio: monto + equivalente USD (build) + gancho para moneda local (JS)."""
    price = product["price"]
    if price["status"] == "pending":
        return '<p class="product-price-pending">Precio por verificar</p>'
    cur = price["currency"]
    if price["amount"] is not None:
        main = format_money(price["amount"], cur)
        data_amount, data_label = price["amount"], main
    else:
        main = f"{format_money(price['min'], cur)}–{format_money(price['max'], cur)}"
        data_amount, data_label = price["min"], main
    usd = to_usd(data_amount, cur, rates)
    usd_html = f'<span class="product-price-usd">≈ {format_money(usd, "USD")}</span>' if usd else ""
    return (
        f'<p class="product-price">'
        f'<span data-price-amount="{data_amount}" data-price-currency="{cur}">{data_label}</span>'
        f" {usd_html}</p>"
    )


def card_price_html(product: dict) -> str:
    """Precio actual en la tarjeta simplificada (mobile-first, 3 dic
    2026): solo el monto. Sin equivalente USD ni atributos de
    conversión local: la tarjeta muestra solo 3 datos (precio actual,
    mínimo y valor). La ficha y los posts siguen usando price_html."""
    price = product["price"]
    if price["status"] == "pending":
        return '<p class="card-price card-price--pending">Precio por verificar</p>'
    cur = price["currency"]
    if price["amount"] is not None:
        main = format_money(price["amount"], cur)
    else:
        main = f"{format_money(price['min'], cur)}–{format_money(price['max'], cur)}"
    return f'<p class="card-price">{main}</p>'


def card_provenance_html(product: dict, today: str | None = None) -> str:
    """Procedencia honesta en tarjeta (Gemini+Astra 20 dic, patrón
    Dealabs/Slickdeals sin inventar comunidad): quién revisó el precio
    y cuándo, con la fecha real de verificación. Sello vigente solo
    <=14 días; más viejo se declara última revisión y se pide confirmar.
    Sin precio verificado o fecha válida: vacío (la tarjeta ya dice
    «Precio por verificar»)."""
    price = product["price"]
    source_date = price.get("source_date") or ""
    if price["status"] != "verified" or not source_date:
        return ""
    try:
        verified = date.fromisoformat(source_date)
        ref = date.fromisoformat(today or hoy_mexico())
    except ValueError:
        return ""
    fecha = format_date_es(source_date)
    if (ref - verified).days <= 14:
        text = f"Monitor Gangaka · precio verificado el {fecha}"
    else:
        # Sin alarma (regla Cassiel 19 dic: el aviso de vejez en rojo
        # solo crea desconfianza): fecha real, tono neutro.
        text = f"Monitor Gangaka · última revisión el {fecha}"
    return (f'<p class="card-provenance">'
            f'<time datetime="{source_date}">{text}</time></p>')


def _to_grams(value: str, unit: str) -> float | None:
    amount = float(value.replace(",", "."))
    unit = unit.lower()
    if unit == "kg":
        grams = amount * 1000
    elif unit == "lb":
        grams = amount * 453.59237
    else:
        grams = amount
    return grams if grams > 0 else None


def parse_weight_grams(name: str, note: str | None = None) -> float | None:
    """Gramaje del producto en gramos, o None si no se puede determinar.

    Se busca en el nombre ("1.14 kg", "330 g", "5 lb"); si la nota
    verificada corrige el gramaje ("la ficha indica 470 g"), manda la
    nota — es el dato verificado del listing, no el nombre.
    """
    if note:
        override = re.search(
            r"indica\s+(\d[.,]?\d*)\s*(kg|g|lb)", note, re.IGNORECASE
        )
        if override:
            return _to_grams(override.group(1), override.group(2))
    matches = re.findall(r"(\d[.,]?\d*)\s*(kg|g|lb)", name, re.IGNORECASE)
    if not matches:
        return None
    # El último gramaje del nombre (evita "100% Whey" y en rangos
    # "2.5–24 kg" el peso útil es el máximo).
    value, unit = matches[-1]
    return _to_grams(value, unit)


def price_per_100g(product: dict) -> float | None:
    """Costo por cada 100 g en MXN (P1-20): solo suplementos con
    gramaje determinable y precio verificado de monto único. None si
    no aplica. El orden "Costo por 100 g" de los filtros lo usa."""
    if product.get("category") != "suplementos":
        return None
    price = product["price"]
    if price["status"] != "verified" or price["amount"] is None:
        return None
    grams = parse_weight_grams(product["name"], price.get("note"))
    if not grams:
        return None
    return round(float(price["amount"]) / grams * 100, 2)


def price_per_unit_html(product: dict) -> str:
    """Precio por cada 100 g (P1-20): solo suplementos con gramaje
    determinable y precio verificado de monto único. Vacío si no aplica
    (otras categorías, sin gramaje o precio por verificar)."""
    if product.get("category") != "suplementos":
        return ""
    price = product["price"]
    if price["status"] != "verified" or price["amount"] is None:
        return ""
    per_100g = price_per_100g(product)
    if per_100g is None:
        return ""
    return (
        '<p class="price-per-unit">≈ '
        f"{format_money(per_100g, price['currency'])} por cada 100 g</p>"
    )


def cost_per_use_html(product: dict, publishable: list | None = None) -> str:
    """Calculadora de costo por uso (loop 19 dic; comparación 20 dic,
    Astra 6.3 Light + Gemini Helio Alto + AntiGravity): precio
    verificado en costo por uso según usos/semana durante un año.
    La comparación va fusionada en la nota existente (crecimiento
    neto ~0 en móvil, AntiGravity): mediana de >=2 alternativas
    verificadas MXN de la misma categoría y precio parecido
    (0.5x-2x, excluye accesorios), verificadas <=30 días respecto a
    la más reciente del pool, mismo periodo/frecuencia para todos;
    el slider actualiza la diferencia. Compara precios, no calidad
    ni duración (durabilidad equivalente no se asume). Sin
    comparables la línea se oculta. Enlace de afiliado intacto."""
    price = product["price"]
    if price["status"] != "verified" or price["amount"] is None:
        return ""
    amount = float(price["amount"])
    currency = price.get("currency") or "MXN"
    price_description = "último precio verificado"
    source_date = price.get("source_date")
    if is_valid_date(source_date):
        price_description += f" ({format_date_es(source_date)})"
    default = amount / (52 * 3)
    needed_default = max(1, math.ceil(amount / 10))
    # «Tu límite de usos» (Astra 6.3 Light 20 dic): usos previstos x
    # objetivo por uso = precio máximo personal; veredicto contra el
    # último precio verificado, todo local. Defecto: 156 usos (3/sem
    # un año) x objetivo 10, el mismo objetivo editable de arriba.
    planned_default = 156
    max_default = planned_default * 10
    if amount == max_default:
        verdict_default = (
            "En tu tope exacto. Sin envío ni consumibles.")
        cat_hidden = " hidden"
    elif amount < max_default:
        verdict_default = (
            f"El {price_description} queda "
            f"{format_money(max_default - amount, currency)} por debajo de tu tope.")
        cat_hidden = " hidden"
    else:
        verdict_default = (
            f"El {price_description} queda "
            f"{format_money(amount - max_default, currency)} por encima de tu "
            "tope: espera una baja o mira gangas de esta categoría.")
        cat_hidden = ""
    # «Precio para que convenga» (Astra 6.3 Light + Gemini Helio Alto
    # 20 dic): brecha en pesos y % (redondeado hacia arriba, Gemini)
    # hasta tu tope; meta matemática, nunca pronóstico de baja.
    if amount > max_default:
        pct_default = math.ceil((amount - max_default) / amount * 100)
        gap_default = (
            f"Precio para que convenga: {format_money(max_default, currency)} "
            f"— tendría que bajar {format_money(amount - max_default, currency)} "
            f"(−{pct_default}% sobre el {price_description}). "
            "Es tu meta matemática, no un pronóstico: nada indica que vaya a bajar.")
    elif amount == max_default:
        gap_default = "Está justo en tu límite."
    else:
        gap_default = "Ya cumple tu objetivo por uso."
    category = (product.get("category") or "").strip()
    cat_link = (
        f' <a data-cpu-cat href="/categoria/{html.escape(category, quote=True)}'
        f'/?utm_source=ficha&amp;utm_medium=limite-usos"{cat_hidden}>'
        "Ver gangas de esta categoría ›</a>" if category else "")
    # AntiGravity en vivo: con rango de checkout, la calculadora usa el
    # precio base de la ficha, no el total con impuestos/envío: decirlo.
    base_note = (" Usa el precio base de la ficha, no el total de "
                 "checkout." if checkout_range(product) else "")
    compare_html = ""
    median = None
    n_alt = 0
    if publishable and currency == "MXN":
        dates = [q["price"].get("source_date") for q in publishable
                 if is_valid_date((q.get("price") or {}).get("source_date"))]
        ref = max(dates) if dates else None

        def fresh(q):
            d = (q.get("price") or {}).get("source_date")
            if not ref or not is_valid_date(d):
                return False
            return (date.fromisoformat(ref) - date.fromisoformat(d)).days <= 30

        if fresh(product):
            alts = []
            for q in publishable:
                if q["id"] == product["id"] or q["category"] != product["category"]:
                    continue
                qp = q.get("price") or {}
                if qp.get("status") != "verified" or qp.get("currency") != "MXN":
                    continue
                amt = qp.get("amount")
                if amt is None or not (amount * 0.5 <= float(amt) <= amount * 2):
                    continue
                if not fresh(q):
                    continue
                alts.append(float(amt))
            if len(alts) >= 2:
                median = statistics.median(alts)
                n_alt = len(alts)
    if median is not None:
        diff = (amount - median) / (52 * 3)
        if round(abs(diff), 2) == 0:
            text = "Costo por uso similar al de las alternativas."
        elif diff < 0:
            text = (f"{format_money(abs(diff), currency)} menos por uso que "
                    f"la mediana de {n_alt} alternativas verificadas de "
                    "esta categoría y precio parecido.")
        else:
            text = (f"{format_money(diff, currency)} más por uso que "
                    f"la mediana de {n_alt} alternativas verificadas de "
                    "esta categoría y precio parecido.")
        compare_html = (
            f' <span data-cpu-compare data-median="{median}" '
            f'data-n-alt="{n_alt}">{html.escape(text)}</span> '
            "Compara precios, no calidad ni duración."
        )
    return (
        # Compresión 390px (AntiGravity 20 dic): bloque de ~522px
        # colapsado; el gancho con la cifra queda visible en el
        # resumen y el detalle se abre al tocar. Sin JS el details
        # sigue abriéndose y las cifras por defecto ya vienen.
        '<div class="cost-per-use" data-amount="%s" data-currency="%s" '
        'data-price-description="%s">'
        '<details class="cpu-box"><summary>'
        '<span class="eyebrow">COSTO POR USO</span> '
        "<span>Si lo usas <b data-cpu-uses>3</b> veces por semana "
        "durante un año, cada uso te cuesta "
        "<strong data-cpu-result>%s</strong> · Ajustar</span>"
        "</summary>"
        '<label>Usos por semana '
        '<input type="range" min="1" max="14" value="3" data-cpu-slider '
        'aria-label="Usos por semana"></label>'
        '<p class="cpu-inverse">¿Cuántas veces usarlo para que cada '
        'uso te cueste <label class="cpu-target">$<input type="number" '
        'min="1" step="1" value="10" data-cpu-target '
        'aria-label="Costo objetivo por uso"> %s</label>? '
        '<b data-cpu-needed>%s veces</b> en total '
        '(<span data-cpu-weeks>≈ %s semanas</span> a tu ritmo).</p>'
        '<details class="cpu-limit"><summary>Tu límite de usos</summary>'
        '<p>Si piensas usarlo '
        '<label class="cpu-target"><input type="number" min="1" step="1" '
        'value="%s" data-cpu-planned aria-label="Usos totales previstos"> '
        "veces</label> a ese objetivo, tu precio máximo es "
        "<b data-cpu-max>%s</b>. "
        '<span data-cpu-verdict>%s</span>%s</p>'
        '<p data-cpu-gap>%s</p>'
        '<p class="cpu-limit-note">Cálculo local, sin cuenta; no se '
        "guarda en ningún servidor. Ese precio máximo puede ser tu "
        "precio objetivo en «Define tu precio ideal», abajo.</p>"
        "</details>"
        '<p class="cost-per-use-note">Estimación con el %s. '
        "No incluye envío ni consumibles.%s"
        "%s</p>"
        "</details></div>"
        "<script>(function(){var b=document.currentScript.previousElementSibling;"
        "if(!b||!b.dataset.amount)return;"
        "var s=b.querySelector('[data-cpu-slider]'),"
        "u=b.querySelector('[data-cpu-uses]'),"
        "r=b.querySelector('[data-cpu-result]'),"
        "cmp=b.querySelector('[data-cpu-compare]'),"
        "tg=b.querySelector('[data-cpu-target]'),"
        "pl=b.querySelector('[data-cpu-planned]'),"
        "mx=b.querySelector('[data-cpu-max]'),"
        "vd=b.querySelector('[data-cpu-verdict]'),"
        "ct=b.querySelector('[data-cpu-cat]'),"
        "gp=b.querySelector('[data-cpu-gap]'),"
        "nd=b.querySelector('[data-cpu-needed]'),"
        "wk=b.querySelector('[data-cpu-weeks]'),"
        "a=parseFloat(b.dataset.amount),c=b.dataset.currency,"
        "priceDescription=b.dataset.priceDescription;"
        "function m(v){return '$'+v.toLocaleString('es-MX',"
        "{minimumFractionDigits:2,maximumFractionDigits:2})+' '+c;}"
        "function f(){u.textContent=s.value;"
        "if(wk&&tg){var tv=parseFloat(tg.value);"
        "wk.textContent=tv>0?'≈ '+Math.max(1,Math.ceil(Math.max(1,Math.ceil(a/tv))/s.value))+' semanas':'ingresa un monto mayor a cero';}"
        "r.textContent=m(a/(52*s.value));"
        "if(pl&&mx&&vd){var pv=parseFloat(pl.value),tv2=tg?parseFloat(tg.value):0;"
        "if(pv>0&&tv2>0){var cap=pv*tv2;mx.textContent=m(cap);"
        "vd.textContent=a===cap?'En tu tope exacto. Sin envío ni consumibles.'"
        ":'El '+priceDescription+' queda '+(a<cap?m(cap-a)+' por debajo de tu tope.'"
        ":m(a-cap)+' por encima de tu tope: espera una baja o mira gangas de esta categoría.');"
        "if(ct)ct.hidden=a<=cap;"
        "if(gp)gp.textContent=a>cap?'Precio para que convenga: '+m(cap)+' — tendría que bajar '+m(a-cap)+' (−'+Math.ceil((a-cap)/a*100)+'%% sobre el '+priceDescription+'). Es tu meta matemática, no un pronóstico: nada indica que vaya a bajar.':(a===cap?'Está justo en tu límite.':'Ya cumple tu objetivo por uso.');}"
        "else{mx.textContent='—';vd.textContent='Ingresa usos y un objetivo mayor a cero.';if(ct)ct.hidden=true;if(gp)gp.textContent='Ingresa al menos 1 uso y un objetivo mayor a cero.';}}"
        "if(cmp){var d=(a-parseFloat(cmp.dataset.median))/(52*s.value);"
        "var n=cmp.dataset.nAlt;"
        "cmp.textContent=Math.round(Math.abs(d)*100)===0?"
        "'Costo por uso similar al de las alternativas.':"
        "m(Math.abs(d))+(d<0?' menos':' más')+' por uso que la mediana de '"
        "+n+' alternativas verificadas de esta categoría y precio parecido.';}}"
        "s.addEventListener('input',f);"
        "if(pl)pl.addEventListener('input',f);"
        "if(tg&&nd){tg.addEventListener('input',function(){"
        "var v=parseFloat(tg.value);"
        "nd.textContent=v>0?Math.max(1,Math.ceil(a/v))+' veces':'—';f();});}"
        "f();})();</script>"
    ) % (amount, currency, html.escape(price_description, quote=True),
         format_money(default, currency), currency,
         needed_default,
         max(1, math.ceil(needed_default / 3)),
         planned_default, format_money(max_default, currency),
         verdict_default, cat_link, gap_default, price_description, base_note,
         compare_html)

def warning_html(product: dict) -> str:
    """Banner ámbar junto al precio (P0-7): advertencias verificadas
    (región japonesa, variante, vendedor no oficial…). Vacío sin
    `warning` en el producto."""
    warning = (product.get("warning") or "").strip()
    if not warning:
        return ""
    return (
        '<p class="product-warning" role="alert">'
        f"{html.escape(warning)}</p>"
    )


def first_linked_store(product: dict) -> str | None:
    """Primera tienda del producto con link de referido efectivo (G09).

    La tarjeta y la ficha atribuyen el precio a ESTA tienda, nunca a
    una con link null (caso XM5: stores decía amazon-mx pero el link
    era null y el precio real era de Mercado Libre). None sin tiendas.
    """
    stores = product.get("stores") or []
    links = product.get("links") or {}
    for store in stores:
        if links.get(store) is not None:
            return store
    return stores[0] if stores else None


def ficha_price_html(product: dict, rates: dict) -> str:
    """Precio principal de la ficha (G02, auditoría ChatGPT 3 dic 2026).

    En AliExpress el precio de ficha NO es lo que se paga: cuando hay
    total de checkout verificado, ese rango es el precio principal y el
    precio de ficha queda como referencia secundaria. En Mercado Libre
    (sin checkout) el precio principal sigue siendo el de publicación.
    """
    rng = checkout_range(product)
    if rng is None:
        return price_html(product, rates)
    price = product["price"]
    cur = price["currency"]
    main = format_range(rng[0], rng[1], cur)
    usd = to_usd(rng[0], cur, rates)
    usd_html = f'<span class="product-price-usd">≈ {format_money(usd, "USD")}</span>' if usd else ""
    if price["amount"] is not None:
        listing = format_money(price["amount"], cur)
    else:
        listing = format_range(price["min"], price["max"], cur)
    return (
        f'<p class="product-price">'
        f'<span data-price-amount="{rng[0]}" data-price-currency="{cur}">{main}</span>'
        f" {usd_html}</p>"
        '<p class="checkout-listing">Total observado en checkout. '
        f"Precio de ficha: {listing}.</p>"
        '<p class="checkout-total"><span>El total final varía según tu '
        "cuenta, cupones e impuestos.</span></p>"
    )


def checkout_html(product: dict) -> str:
    """Bloque junto al precio de la ficha (G02).

    AliExpress con checkout: vacío — el total ya es el precio principal
    de ficha_price_html. Mercado Libre: etiqueta honesta de que lo
    verificado es el precio de publicación (no hay total de checkout) y,
    si la nota menciona Meli Dólar, se aclara que es crédito, no un
    descuento sobre el importe pagado. Vacío sin checkout verificado
    y sin etiqueta aplicable."""
    rng = checkout_range(product)
    if rng is not None:
        return ""
    store = first_linked_store(product)
    if store != "mercadolibre-mx":
        return ""
    out = ('<p class="price-label">Precio de publicación verificado '
           "en Mercado Libre</p>")
    note = product["price"].get("note") or ""
    if "Meli Dólar" in note:
        out += ('<p class="meli-dolar-note">El Meli Dólar es crédito de '
                "Mercado Libre para otra compra: no baja el precio que "
                "pagas por este producto.</p>")
    return out


def supplement_type(product: dict) -> str | None:
    """Tipo de suplemento por nombre+nota: proteína, creatina o
    pre-entreno. Solo clasifica lo que el nombre o la nota verificada
    dicen; si no es claro, None."""
    text = (product["name"] + " " + (product["price"].get("note") or "")).lower()
    if "creatina" in text or "creatine" in text:
        return "creatina"
    if "pre-entreno" in text or "preentreno" in text:
        return "pre-entreno"
    if "whey" in text or "proteína" in text or "protein" in text:
        return "proteína"
    return None


def recommender_data(publishable: list, history: list) -> dict:
    """Datos del recomendador (P1-23): candidatos con precio, precio por
    100 g (suplementos), rating/reseñas y ratio vs. mínimo — todo desde
    datos verificados, sin inventar atributos."""
    def item(p, extra=None):
        stats = price_history_stats(p["id"], history, p["price"]["currency"])
        rating, reviews = parse_rating(p["price"].get("note") or "")
        cur = current_amount(p)
        ratio = None
        if cur is not None and stats["min"]:
            ratio = round(cur / stats["min"], 4)
        data = {
            "id": p["id"],
            "name": p["name"],
            "url": f"/producto/{p['id']}/",
            "price": cur,
            "currency": p["price"]["currency"],
            "rating": rating,
            "reviews": reviews,
            "ratio": ratio,
            # Para la tarjeta de resultado: foto real y puntaje Valor.
            # La imagen lleva ?v=<hash> (cache-buster); main.js la usa
            # como "/productos/" + image.
            "image": (product_image_version(p["image"])
                      if p.get("image") else None),
            "value": value_score(p, history)["total"],
        }
        if extra:
            data.update(extra)
        return data

    handhelds = [item(p) for p in publishable if p["category"] == "handhelds"]
    sups = []
    for p in publishable:
        if p["category"] != "suplementos":
            continue
        grams = parse_weight_grams(p["name"], p["price"].get("note"))
        per100 = None
        if grams and p["price"]["amount"] is not None:
            per100 = round(float(p["price"]["amount"]) / grams * 100, 2)
        sups.append(item(p, {"type": supplement_type(p), "per100g": per100}))
    return {"handhelds": handhelds, "suplementos": sups}


def history_label(stats: dict) -> tuple[str, str]:
    """(etiqueta, clase CSS) del mínimo según la antigüedad del historial.

    1 observación: "Nuevo en el Radar" (sin pretender un mínimo);
    <7 días distintos: "Recopilando historial"; 7/30/90 días distintos:
    "Mínimo de 7/30/90 días". Nunca "Mínimo histórico" con 1 dato."""
    n = stats["count"]
    days = stats["days"]
    if n <= 1:
        return "Nuevo en el Radar", "radar-badge--new"
    if days >= 90:
        return "Mínimo de 90 días", "radar-badge--min"
    if days >= 30:
        return "Mínimo de 30 días", "radar-badge--min"
    if days >= 7:
        return "Mínimo de 7 días", "radar-badge--min"
    return "Recopilando historial", "radar-badge--good"


def history_html(product: dict, history: list) -> str:
    """Línea de mínimo por antigüedad: con 1 observación no hay mínimo
    que presumir ("En monitoreo desde… · 1ª verificación: $X"); con
    menos de 7 días, "Recopilando historial"; con 7/30/90 días,
    "Mínimo de 7/30/90 días".

    G03: el mínimo es SIEMPRE de la serie comparable. La línea
    principal es el mínimo publicado; si existe serie de checkout, se
    añade su propio mínimo en línea aparte — nunca se presenta el
    extremo superior de un rango como "el mínimo" del producto."""
    drop_html = recent_drop_html(product, history)
    stats = price_history_stats(product["id"], history, product["price"]["currency"])
    if not stats["min"]:
        return drop_html
    cur = product["price"]["currency"]
    n = stats["count"]
    if n <= 1:
        out = ""
    else:
        label, _ = history_label(stats)
        out = (
            f'<p class="product-history">{label}: '
            f'<span class="badge-min">{format_money(stats["min"], cur)}</span> · '
            f'{n} {_observacion_word(n)} desde {stats["first_date"]}</p>'
        )
    out = drop_html + out
    co_stats = price_history_stats(
        product["id"], history, cur, series="checkout")
    if co_stats["min"]:
        m = co_stats["count"]
        out += (
            '<p class="product-history product-history--checkout">'
            "Mínimo en checkout: "
            f'<span class="badge-min">{format_money(co_stats["min"], cur)}</span> · '
            f'{m} {_observacion_word(m)} desde {co_stats["first_date"]}</p>'
        )
    return out


def recent_drop_html(product: dict, history: list,
                     today: str | None = None) -> str:
    """«Bajó de precio» automática y honesta (loop 20 dic 2026,
    Astra 6.3: «Volvió a bajar» solo si hubo una bajada previa
    documentada; con una sola bajada se dice «Bajó de precio»).
    Solo serie listing, misma tienda/moneda, última observación =
    precio actual verificado (source_date coincide), bajada >=2%
    contra la observación anterior de otro día y verificación de
    hace <=3 días (el historial puede omitir verificaciones intermedias: ventana corta o la bajada afirmada puede ya no ser la última real). Sin eso, vacío: nunca urgencia inventada."""
    price = product.get("price") or {}
    if price.get("status") != "verified" or price.get("amount") is None:
        return ""
    cur = price["currency"]
    obs = [o for o in history
           if o["product_id"] == product["id"] and o["currency"] == cur
           and o.get("series", "listing") == "listing"]
    if len(obs) < 2:
        return ""
    obs.sort(key=lambda o: o["date"])
    latest = obs[-1]
    if price.get("source_date") != latest["date"]:
        return ""
    if abs(float(price["amount"]) - float(latest["amount"])) > 0.01:
        return ""
    today_d = date.fromisoformat(today or hoy_mexico())
    age = (today_d - date.fromisoformat(latest["date"])).days
    if age < 0 or age > 3:
        return ""
    prev = next((o for o in reversed(obs[:-1])
                 if o["date"] < latest["date"]
                 and (not o.get("store") or not latest.get("store")
                      or o["store"] == latest["store"])), None)
    if prev is None or float(prev["amount"]) <= float(latest["amount"]):
        return ""
    drop = 1 - float(latest["amount"]) / float(prev["amount"])
    if drop < 0.02:
        return ""
    earlier = [o for o in obs if o["date"] < prev["date"]]
    volvio = any(float(o["amount"]) < float(prev["amount"])
                 and float(o["amount"]) <= float(latest["amount"]) * 1.05
                 for o in earlier)
    label = "Volvió a bajar" if volvio else "Bajó de precio"
    meses = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago",
             "sep", "oct", "nov", "dic"]
    d = date.fromisoformat(latest["date"])
    fecha = f"{d.day} {meses[d.month - 1]}"
    return (
        f'<p class="card-minimum"><strong>{label}</strong> · '
        f'{format_money(float(prev["amount"]), cur)} → '
        f'{format_money(float(latest["amount"]), cur)} · {fecha}</p>'
    )


def card_minimum_html(product: dict, history: list) -> str:
    """Mínimo compacto para la tarjeta simplificada (mobile-first, 3 dic
    2026): una sola línea con la etiqueta honesta de antigüedad y el
    monto. Con 1 observación no hay mínimo que presumir: se muestra la
    1ª verificación. Sin historial: vacío. El mínimo en checkout y el
    resto del historial viven en la ficha."""
    drop_html = recent_drop_html(product, history)
    stats = price_history_stats(product["id"], history,
                                product["price"]["currency"])
    if not stats["min"]:
        return drop_html
    amount = format_money(stats["min"], product["price"]["currency"])
    if stats["count"] <= 1:
        return drop_html + (
            '<p class="card-minimum">Precio más bajo visto: '
            f'<span class="badge-min">{amount}</span></p>'
        )
    label, _ = history_label(stats)
    return drop_html + (
        '<p class="card-minimum">Precio más bajo visto: '
        f'<span class="badge-min">{amount}</span></p>'
    )


def price_observations(product_id: str, history: list, currency: str,
                       series: str | None = None) -> list:
    """Observaciones de un producto en su moneda, ordenadas por fecha.

    Sin serie: todas (la tabla del post muestra ambas, con su fuente).
    Con serie: solo esa serie (la gráfica usa solo "listing")."""
    obs = [o for o in history
           if o["product_id"] == product_id and o["currency"] == currency
           and (series is None or o.get("series", "listing") == series)]
    return sorted(obs, key=lambda o: o["date"])


def current_amount(product: dict) -> float | None:
    """Precio actual para comparar con el mínimo: monto único o min del rango."""
    price = product["price"]
    if price["status"] != "verified":
        return None
    amount = price.get("amount")
    return amount if amount is not None else price.get("min")


LIST_DISCOUNT_RES = [
    # Canónico: "Lista $3,999 (47% OFF)" (con texto extra tras OFF,
    # p. ej. "(47% OFF, Cyber Monday...)"). Acepta "MX$" y "MXN"
    # ("Lista MX$1,075.54 (26% OFF...)", "Lista $441 MXN (36% OFF)").
    re.compile(r"Lista (?:MX)?\$?([\d,]+(?:\.\d+)?)\s*(?:MXN)?\s*\((\d+)% OFF[^)]*\)",
               re.IGNORECASE),
    # ML: "Precio de lista $6,999 MXN, 47% OFF" (sin paréntesis).
    re.compile(r"Precio de lista \$?([\d,]+(?:\.\d+)?)\s*MXN?,?\s*(\d+)% OFF",
               re.IGNORECASE),
    # AliExpress: "ficha MX$1,263.75 (lista MX$3,413.59, 63% OFF)".
    # Con texto extra tras OFF ("; precio sin impuestos...").
    re.compile(r"\(lista (?:MX)?\$([\d,]+(?:\.\d+)?),\s*(\d+)% OFF[^)]*\)",
               re.IGNORECASE),
    # "Lista $1,319 (−47%)" (guion menos Unicode, sin OFF).
    re.compile(r"Lista (?:MX)?\$?([\d,]+(?:\.\d+)?)\s*(?:MXN)?\s*\(−(\d+)%\)",
               re.IGNORECASE),
]
FLASH_MIN_PCT = 40
FLASH_WINDOW_DAYS = 3


def discount_pct_raw(lista: float, amount: float) -> float:
    """% de descuento sin redondear (para ordenar y filtrar, G04)."""
    return (lista - amount) / lista * 100


def discount_pct(lista: float, amount: float) -> int:
    """% de descuento con ROUND_HALF_UP (G04, auditoría ChatGPT 3 dic
    2026): UNA sola función para tarjetas, fichas, blog y rankings —
    nunca round() de Python (redondeo bancario: 62.5% daba 62)."""
    raw = (Decimal(str(lista)) - Decimal(str(amount))) / Decimal(str(lista)) * 100
    return int(raw.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def _list_discount_parsed(product: dict):
    """(lista, pct_redondeado, pct_sin_redondear, pct_declarado) o None.

    Núcleo compartido de list_discount y list_discount_raw: el % de la
    nota debe estar a ≤2 puntos del calculado, si no la nota es
    inconsistente y no hay descuento fiable."""
    price = product["price"]
    if price["status"] != "verified":
        return None
    amount = current_amount(product)
    if amount is None:
        return None
    m = None
    for pattern in LIST_DISCOUNT_RES:
        m = pattern.search(price.get("note") or "")
        if m:
            break
    if not m:
        return None
    lista = float(m.group(1).replace(",", ""))
    if lista <= 0 or amount >= lista:
        return None
    raw = discount_pct_raw(lista, amount)
    pct = discount_pct(lista, amount)
    if abs(int(m.group(2)) - pct) > 2:
        return None
    return (lista, pct, raw, int(m.group(2)))


def list_discount(product: dict) -> tuple[float, int] | None:
    """Descuento vs precio de lista de un producto verificado.

    Devuelve (lista, pct) con el % CALCULADO del precio actual y la
    lista, no copiado de la nota: si el % de la nota difiere más de 2
    puntos del calculado, la nota es inconsistente y no se usa (nunca
    publicar un descuento dudoso). None sin lista parseable o sin
    precio verificado. Las notas usan varias redacciones ("Lista $X
    (N% OFF)", "Precio de lista $X MXN, N% OFF", "(lista MX$X, N%
    OFF)", "Lista $X (−N%)"); todas declaran el % y pasan la misma
    validación. El % sale de discount_pct (ROUND_HALF_UP, G04)."""
    parsed = _list_discount_parsed(product)
    if parsed is None:
        return None
    return (parsed[0], parsed[1])


def list_discount_raw(product: dict) -> tuple[float, float] | None:
    """(lista, % sin redondear) para ordenar y filtrar (G04): el ranking
    y el umbral de 40% usan el % real, no el redondeado."""
    parsed = _list_discount_parsed(product)
    if parsed is None:
        return None
    return (parsed[0], parsed[2])


# --- Descuento real (auditoría Gemini, 3 dic 2026, Top 3) ---
#
# El % OFF anunciado es contra el precio de lista, y hay listas
# infladas (8BitDo Ultimate 2: lista MX$9,940.13 contra precio vivo
# MX$806.04). El índice «Descuento real» mide otra cosa que el
# medidor de Valor: la HONESTIDAD del precio de lista, comparando el
# precio actual contra el MÍNIMO OBSERVADO en la tienda, no contra
# la lista. Detalle y umbrales en docs/DESCUENTOS_REALES.md.
#
# Umbrales (conservadores, documentados):
# - REAL_DISCOUNT_MIN_OBS / MIN_DAYS: el mínimo debe estar
#   corroborado en al menos 2 observaciones en 2 días distintos; con
#   1 sola observación el "mínimo" es trivialmente el precio actual
#   y no se puede afirmar nada.
# - LISTA_INFLADA_RATIO: lista >= 5x el mínimo observado. Una lista
#   5 veces el precio que se ha visto en la tienda no es una
#   referencia real; a ese ratio el descuento anunciado es humo.
# La regla de "mínimo histórico" (>= 7 observaciones) sigue intacta:
# nada se llama "histórico" sin 7 observaciones; aquí se habla de
# "mínimo observado", siempre con su conteo de observaciones visible.
REAL_DISCOUNT_MIN_OBS = 2
REAL_DISCOUNT_MIN_DAYS = 2
LISTA_INFLADA_RATIO = 5.0

# Precio de lista DECLARADO en la nota, sin exigir el %: mismas
# redacciones que LIST_DISCOUNT_RES, solo el grupo del precio. Sin
# la validación del % (esa solo la pasa list_discount). Se usa SOLO
# para comparar la lista declarada contra el mínimo observado; NUNCA
# para publicar un % OFF (eso solo sale de list_discount).
LIST_PRICE_RES = [
    re.compile(r"Lista (?:MX)?\$?([\d,]+(?:\.\d+)?)\s*(?:MXN)?",
               re.IGNORECASE),
    re.compile(r"Precio de lista \$?([\d,]+(?:\.\d+)?)\s*MXN?",
               re.IGNORECASE),
    re.compile(r"\(lista (?:MX)?\$([\d,]+(?:\.\d+)?)",
               re.IGNORECASE),
]


def list_price_only(product: dict) -> float | None:
    """Precio de lista declarado en la nota verificada, o None.

    No exige el % OFF ni valida consistencia: es la cifra declarada
    por la tienda, y solo sirve para contrastarla con el mínimo
    observado (bandera de lista inflada). Publicar un % OFF a partir
    de aquí está prohibido: para eso existe list_discount."""
    price = product["price"]
    if price["status"] != "verified":
        return None
    note = price.get("note") or ""
    for pattern in LIST_PRICE_RES:
        m = pattern.search(note)
        if m:
            lista = float(m.group(1).replace(",", ""))
            if lista > 0:
                return lista
    return None


def real_discount(product: dict, history: list) -> dict:
    """Índice «Descuento real» de una ficha: precio actual contra el
    mínimo OBSERVADO (serie "listing"), no contra la lista.

    status "sin_historial": menos de REAL_DISCOUNT_MIN_OBS
    observaciones o menos de REAL_DISCOUNT_MIN_DAYS días distintos:
    no se afirma nada (ni %, ni lista inflada); el dict solo trae el
    conteo para el texto honesto.
    status "ok": above_min_pct = % que el precio actual está SOBRE
    su mínimo observado (0 = en su mínimo), ROUND_HALF_UP; lista =
    precio de lista declarado (o None); pct_lista = % OFF validado
    (o None); inflada = lista >= LISTA_INFLADA_RATIO x mínimo.
    Sin precio verificado: "sin_historial" con count 0."""
    cur = current_amount(product)
    stats = price_history_stats(product["id"], history,
                                product["price"]["currency"])
    base = {"status": "sin_historial", "count": stats["count"],
            "days": stats["days"], "min": stats["min"],
            "current": cur, "above_min_pct": None, "lista": None,
            "pct_lista": None, "inflada": False, "ratio": None}
    if cur is None or not stats["min"]:
        return base
    if (stats["count"] < REAL_DISCOUNT_MIN_OBS
            or stats["days"] < REAL_DISCOUNT_MIN_DAYS):
        return base
    lo = stats["min"]
    raw = (Decimal(str(cur - lo)) / Decimal(str(lo)) * 100)
    above = int(raw.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    lista = list_price_only(product)
    disc = list_discount(product)
    ratio = (lista / lo) if lista else None
    return {**base, "status": "ok", "above_min_pct": above,
            "lista": lista,
            "pct_lista": disc[1] if disc else None,
            "inflada": ratio is not None and ratio >= LISTA_INFLADA_RATIO,
            "ratio": ratio}


def real_discount_html(product: dict, history: list) -> str:
    """Bloque «Descuento real» para la ficha. Vacío si el precio está
    pendiente (sin precio no hay descuento que medir). Sin historial
    suficiente: texto honesto sin cifras afirmadas. Con historial: el
    precio actual contra el mínimo observado, el % OFF anunciado
    (solo si está validado) y la bandera de lista inflada."""
    if product["price"]["status"] != "verified":
        return ""
    rd = real_discount(product, history)
    cur = product["price"]["currency"]
    # Detector de caídas: si esta ficha tuvo una caída marcada (ficha
    # bajó sin que el checkout se moviera, rebotó, o cambió de
    # tienda), se señala aquí con enlace al detector, con el texto
    # que corresponde a cada veredicto. La bajada corroborada y la
    # sin checkout no manchan la ficha.
    nota_caida = ""
    sospechosas = caidas_sospechosas_producto(product, history)
    if sospechosas:
        tipos = {c["tipo"] for c in sospechosas}
        if "rebote" in tipos:
            texto_caida = "de precio que luego rebotó."
        elif "cambio_tienda" in tipos:
            texto_caida = "de precio que vino de otra tienda."
        else:
            texto_caida = "de precio que no se corroboró en checkout."
        nota_caida = (
            '<p class="real-discount-flag">Esta ficha tuvo una caída '
            f"{texto_caida} "
            '<a href="/caidas-sospechosas/">Ver el detector de '
            "caídas</a>.</p>"
        )
    head = ('<div class="real-discount">'
            '<p class="eyebrow">DESCUENTO REAL</p>')
    if rd["status"] == "sin_historial":
        n = rd["count"]
        return (
            head
            + "<p><strong>Sin historial suficiente.</strong> Solo "
            f"{n} {_observacion_word(n)} en {rd['days']} "
            f"{_dia_word(rd['days'])}: todavía no se puede contrastar "
            "el precio de lista con precios observados. El % OFF "
            "anunciado es contra el precio de lista, no contra un "
            "precio que hayamos visto bajar.</p>"
            + nota_caida + "</div>"
        )
    if rd["above_min_pct"] == 0:
        main = (f"Hoy está en su mínimo observado "
                f"({format_money(rd['min'], cur)}).")
    else:
        main = (f"Hoy: {format_money(rd['current'], cur)} · mínimo "
                f"observado: {format_money(rd['min'], cur)}. Hoy estás "
                f"{rd['above_min_pct']}% sobre el mínimo.")
    body = (f"<p>{main} Mínimo de {rd['count']} "
            f"{_observacion_word(rd['count'])} en {rd['days']} "
            f"{_dia_word(rd['days'])}.</p>")
    if rd["lista"] is not None:
        if rd["pct_lista"] is not None:
            body += (f"<p>El anuncio dice {rd['pct_lista']}% OFF contra "
                     f"un precio de lista declarado de "
                     f"{format_money(rd['lista'], cur)}. No mide ahorro histórico.</p>")
        else:
            body += (f"<p>El precio de lista declarado es "
                     f"{format_money(rd['lista'], cur)} (sin % OFF "
                     "verificado en la nota).</p>")
    if rd["inflada"]:
        body += (
            '<p class="real-discount-flag">Ese precio de lista está '
            f"inflado: es {rd['ratio']:.1f} veces el mínimo observado. "
            "El descuento anunciado contra esa lista no es un ahorro "
            "real.</p>"
        )
    return head + body + nota_caida + "</div>"


def real_discount_ranking(publishable: list, history: list) -> list:
    """Ranking para /descuentos-reales/: productos verificados con
    índice "ok", ordenados por % sobre el mínimo (0% primero = en su
    mínimo = mejor descuento real), desempate por Valor desc y luego
    id. Devuelve [(producto, real_discount)]. Los productos sin
    historial suficiente no entran: no se les inventa un cero."""
    ranked = []
    for p in publishable:
        if p["price"]["status"] != "verified":
            continue
        rd = real_discount(p, history)
        if rd["status"] != "ok":
            continue
        ranked.append((p, rd))
    ranked.sort(key=lambda pr: (pr[1]["above_min_pct"],
                                -value_score(pr[0], history)["total"],
                                pr[0]["id"]))
    return ranked


def minimum_radar_html(ranking: list) -> str:
    cards = []
    for idx, (product, price) in enumerate(ranking):
        currency = product["price"]["currency"]
        current = format_money(price["current"], currency)
        minimum = format_money(price["min"], currency)
        gap = price["above_min_pct"]
        at_minimum = price["current"] <= price["min"]
        gap_val = 0 if at_minimum else gap
        position = "En su mínimo"
        if not at_minimum:
            position = f"+{gap}% sobre su mínimo" if gap else "Menos de 1% sobre su mínimo"
        reference = ""
        if price["lista"] is not None:
            reference = f'Lista anunciada: {format_money(price["lista"], currency)}'
            if price["inflada"]:
                reference += f' · Lista inflada: {price["ratio"]:.1f}× el mínimo'
        escaped_name = html.escape(product["name"])
        search_name = html.escape(product["name"].lower())
        obs_text = f'{price["count"]} {_observacion_word(price["count"])}'
        href = f'/producto/{product["id"]}/'
        cards.append(
            f'<li class="discount-card" data-radar-card=""'
            f' data-index="{idx}"'
            f' data-name="{search_name}"'
            f' data-gap="{gap_val}"'
            f' data-at-min="{"1" if at_minimum else "0"}"'
            f' data-price="{price["current"]}"'
            f' data-obs="{price["count"]}">'
            f'<div class="discount-card-top">'
            f'<span class="discount-position{" discount-position--min" if at_minimum else ""}">{position}</span>'
            f'</div>'
            f'<div class="discount-card-title">'
            f'<a class="discount-card-link" href="{href}">{escaped_name}</a>'
            f'</div>'
            f'<dl class="discount-prices">'
            f'<div><dt>Precio actual</dt><dd class="discount-price-now">{current}</dd></div>'
            f'<div><dt>Mínimo observado</dt><dd class="discount-price-min">{minimum}</dd></div>'
            f'</dl>'
            f'<p class="discount-reference">'
            f'{obs_text}'
            + (f' · {reference}' if reference else "")
            + '</p>'
            f'<a class="discount-card-cta" href="{href}" aria-label="Ver ficha de {escaped_name}">'
            f'Ver ficha <span aria-hidden="true">→</span></a>'
            f'</li>'
        )
    return '<ol class="discount-grid" data-radar-grid="">' + "".join(cards) + "</ol>"


# --- Detector de caídas sospechosas (auditoría Gemini, idea restante,
# 3 dic 2026): una bajada de la ficha no siempre es un ahorro. La
# ficha puede bajar porque cambió la variante seleccionada, porque el
# listado anterior se agotó, o porque el descuento es solo de fachada.
# El historial NO guarda variante ni listing por observación, así que
# el detector nunca afirma la causa: solo contrasta la bajada con lo
# que se paga de verdad (serie "checkout") y marca el patrón con su
# evidencia. CAIDA_MIN_PCT: una caída menor es ruido, no una bajada.
CAIDA_MIN_PCT = 5.0
CAIDA_CHECKOUT_MIN_PCT = 1.0
CAIDA_REBOTE_TOLERANCIA = 0.05


def _serie_obs(product_id: str, history: list, series: str) -> list:
    """Observaciones de un producto en UNA serie, ordenadas por fecha.
    El orden es estable: dos observaciones del mismo día conservan el
    orden del archivo (el orden en que se verificaron)."""
    obs = [o for o in history
           if o["product_id"] == product_id
           and o.get("series", "listing") == series]
    return sorted(obs, key=lambda o: o["date"])


def caidas_de_ficha(product: dict, history: list) -> list:
    """Caídas de la serie de ficha: pares consecutivos donde el precio
    baja >= CAIDA_MIN_PCT %. Cada caída trae fechas, montos, % y
    tiendas, más dos patrones que se leen en la misma pasada:
    cambio_tienda (la observación barata es de OTRA tienda: no es el
    mismo listado bajando, es otra oferta) y rebote (la siguiente
    observación vuelve al 95% del precio previo: la bajada no se
    sostuvo). La caída en sí no es sospechosa: puede ser una bajada
    real; la sospecha la decide caida_veredicto con el checkout."""
    cur = product["price"]["currency"]
    obs = [o for o in _serie_obs(product["id"], history, "listing")
           if o["currency"] == cur and o["amount"]]
    caidas = []
    for i in range(len(obs) - 1):
        a, b = obs[i], obs[i + 1]
        if b["amount"] >= a["amount"]:
            continue
        pct = (a["amount"] - b["amount"]) / a["amount"] * 100
        if pct < CAIDA_MIN_PCT:
            continue
        rebote = (i + 2 < len(obs)
                  and obs[i + 2]["amount"]
                  >= a["amount"] * (1 - CAIDA_REBOTE_TOLERANCIA))
        caidas.append({
            "de_fecha": a["date"], "de_monto": a["amount"],
            "a_fecha": b["date"], "a_monto": b["amount"],
            "pct": pct,
            "de_tienda": a.get("store"), "a_tienda": b.get("store"),
            "cambio_tienda": a.get("store") != b.get("store"),
            "rebote": rebote,
        })
    return caidas


def _checkout_alrededor(product: dict, history: list,
                        de_fecha: str, a_fecha: str):
    """Checkout antes y después de la ventana de la caída: el último
    total de checkout con fecha <= de_fecha y el primero con fecha >=
    a_fecha. (None, None) si falta alguno: no se puede corroborar."""
    cur = product["price"]["currency"]
    obs = [o for o in _serie_obs(product["id"], history, "checkout")
           if o["currency"] == cur and o["amount"]]
    antes = [o for o in obs if o["date"] <= de_fecha]
    despues = [o for o in obs if o["date"] >= a_fecha]
    if not antes or not despues:
        return None, None
    return antes[-1]["amount"], despues[0]["amount"]


def caida_veredicto(product: dict, history: list, caida: dict) -> dict:
    """Veredicto de UNA caída, por precedencia: cambio_tienda, rebote,
    y luego el checkout en la misma ventana. Tipos:
    - cambio_tienda: otra tienda, no una bajada del mismo listado.
    - rebote: la bajada no se sostuvo en la siguiente observación.
    - no_corrobora: el checkout no bajó >= 1% (o subió): la ficha
      bajó pero lo que se paga, no.
    - corrobora: el checkout bajó >= 1% en la misma ventana.
    - sin_checkout: no hay checkout que rodee la ventana (Mercado
      Libre no verifica checkout): no se afirma nada, ni a favor ni
      en contra. checkout_pct es positivo cuando el checkout bajó."""
    v = dict(caida)
    antes, despues = _checkout_alrededor(
        product, history, caida["de_fecha"], caida["a_fecha"])
    v["checkout_antes"] = antes
    v["checkout_despues"] = despues
    v["checkout_pct"] = None
    if antes and despues:
        v["checkout_pct"] = (antes - despues) / antes * 100
    if caida["cambio_tienda"]:
        v["tipo"] = "cambio_tienda"
    elif caida["rebote"]:
        v["tipo"] = "rebote"
    elif antes is None or despues is None:
        v["tipo"] = "sin_checkout"
    elif v["checkout_pct"] >= CAIDA_CHECKOUT_MIN_PCT:
        v["tipo"] = "corrobora"
    else:
        v["tipo"] = "no_corrobora"
    return v


def caidas_analisis(publishable: list, history: list) -> dict:
    """Toda la evidencia del detector para la página: una lista por
    tipo de veredicto, cada entrada (producto, veredicto), ordenadas
    por % de caída desc y luego id. Solo productos verificados; las
    caídas < 5% no entran."""
    out = {"no_corrobora": [], "rebote": [], "cambio_tienda": [],
           "corrobora": [], "sin_checkout": []}
    for p in publishable:
        if p["price"]["status"] != "verified":
            continue
        for c in caidas_de_ficha(p, history):
            v = caida_veredicto(p, history, c)
            out[v["tipo"]].append((p, v))
    for tipo in out:
        out[tipo].sort(key=lambda pv: (-pv[1]["pct"], pv[0]["id"]))
    return out


def caidas_sospechosas_producto(product: dict, history: list) -> list:
    """Caídas marcadas de UN producto (para la nota en su ficha): solo
    los tipos que señalan un problema (no_corrobora, rebote,
    cambio_tienda). La bajada corroborada y la sin checkout no
    manchan la ficha."""
    marcadas = []
    for c in caidas_de_ficha(product, history):
        v = caida_veredicto(product, history, c)
        if v["tipo"] in ("no_corrobora", "rebote", "cambio_tienda"):
            marcadas.append(v)
    return marcadas


def _caida_celda_ficha(p: dict, v: dict) -> str:
    cur = p["price"]["currency"]
    return (f"{format_money(v['de_monto'], cur)} "
            f"({v['de_fecha']}) → {format_money(v['a_monto'], cur)} "
            f"({v['a_fecha']})<br><span class=\"real-discount-meta\">"
            f"−{v['pct']:.1f}%</span>")


def _caida_celda_checkout(p: dict, v: dict) -> str:
    cur = p["price"]["currency"]
    if v["checkout_antes"] is None or v["checkout_despues"] is None:
        return "sin datos de checkout"
    signo = "−" if v["checkout_pct"] >= 0 else "+"
    return (f"{format_money(v['checkout_antes'], cur)} → "
            f"{format_money(v['checkout_despues'], cur)}"
            f"<br><span class=\"real-discount-meta\">"
            f"{signo}{abs(v['checkout_pct']):.1f}%</span>")


def caidas_secciones_html(analisis: dict) -> str:
    """Las cinco secciones de /caidas-sospechosas/: cada una con su
    tabla (producto, caída, checkout, qué significa) o, si no hay
    casos, una línea honesta que dice que no hay ninguno hoy. El
    orden pone primero lo que señala un problema y al final lo que
    tranquiliza (corroborada) y lo que no se puede juzgar
    (sin_checkout)."""
    textos = {
        "no_corrobora": (
            "Caídas que no se corroboran en checkout",
            "La ficha bajó, pero el total que se paga no se movió (o "
            "subió): esa bajada no es un ahorro. Revisa la ficha antes "
            "de comprar.",
        ),
        "rebote": (
            "Caídas que rebotaron",
            "La ficha bajó y en la siguiente observación volvió a su "
            "nivel: la bajada no se sostuvo. Pudo ser una variante "
            "distinta en esa verificación — el historial no guarda la "
            "variante, así que no se afirma la causa.",
        ),
        "cambio_tienda": (
            "Otro listado, no una bajada",
            "La observación barata es de otra tienda: no es el mismo "
            "listado bajando de precio, es otra oferta distinta.",
        ),
        "corrobora": (
            "Bajadas corroboradas",
            "La ficha bajó y el total en checkout bajó también: estas "
            "sí son bajadas reales. El detector no grita a todo: cuando "
            "la bajada es de verdad, lo dice.",
        ),
        "sin_checkout": (
            "Sin forma de corroborar",
            "La ficha bajó pero no hay total de checkout que rodee la "
            "ventana — en Mercado Libre no verificamos checkout. Estos "
            "precios sí se verificaron en la publicación; lo que no se "
            "puede contrastar es lo que se paga al final. No se les "
            "llama falsos.",
        ),
    }
    partes = []
    for tipo in ("no_corrobora", "rebote", "cambio_tienda",
                 "corrobora", "sin_checkout"):
        titulo, nota = textos[tipo]
        items = analisis[tipo]
        partes.append(
            f'<h2>{titulo} ({len(items)})</h2><p>{nota}</p>')
        if not items:
            partes.append(
                "<p>Hoy ningún caso: ninguna caída de ficha cae en "
                "esta categoría.</p>")
            continue
        filas = []
        for p, v in items:
            filas.append(
                '<li><dl>'
                f'<dt>Producto</dt><dd><a href="/producto/{p["id"]}/">'
                f"{html.escape(p['name'])}</a></dd>"
                f"<dt>Caída en ficha</dt><dd>{_caida_celda_ficha(p, v)}</dd>"
                f"<dt>Total en checkout</dt><dd>{_caida_celda_checkout(p, v)}</dd>"
                "</dl></li>"
            )
        partes.append('<ul class="comparison-list">' + "".join(filas) + "</ul>")
    return "".join(partes)


# --- Dataset público «Deriva de Precios Tech y Fitness en LATAM» ---
# (auditoría Gemini, idea 9 de «Ideas nuevas — la siguiente ola», 3 dic
# 2026): los precios que Gangaka ya verifica, publicados como datos
# abiertos descargables en /datos/ (JSON + CSV). Solo observaciones
# reales de productos publicados; nada estimado, nada de PII (los datos
# ya son públicos y no contienen datos personales) y ningún promedio ni
# tendencia se presenta como predicción.

DATASET_LICENSE = "CC BY 4.0"
DATASET_LICENSE_URL = "https://creativecommons.org/licenses/by/4.0/deed.es"
DATASET_CSV_COLUMNS = ("date", "product_id", "product_name", "niche",
                       "category", "store", "series", "source", "currency",
                       "amount")


def dataset_observations(publishable: list, history: list) -> list:
    """Observaciones del dataset: solo productos publicables, ordenadas
    por fecha, producto, serie y tienda (orden determinista). Las 3
    observaciones de productos NO publicados (sin link de referido:
    MSI Claw 8 AI+, ROG Xbox Ally X20 y XREAL) quedan fuera y se
    cuentan en dataset_stats como «excluded»."""
    pub_ids = {p["id"] for p in publishable}
    obs = [o for o in history if o["product_id"] in pub_ids]
    return sorted(obs, key=lambda o: (o["date"], o["product_id"],
                                      o.get("series", "listing"),
                                      o["store"]))


def dataset_stats(publishable: list, history: list) -> dict:
    """Estadísticas agregadas del dataset, calculadas del dataset real
    con los helpers existentes (price_history_stats, checkout_range,
    caidas_analisis): cada cifra se puede comprobar contra los archivos
    descargables. Solo conteos y rangos de fechas; ningún promedio."""
    obs = dataset_observations(publishable, history)
    listing = [o for o in obs if o.get("series", "listing") == "listing"]
    checkout = [o for o in obs if o.get("series") == "checkout"]
    with_history = {o["product_id"] for o in obs}
    counts = Counter(o["product_id"] for o in obs)
    analisis = caidas_analisis(publishable, history)
    return {
        "generated": hoy_mexico(),
        "products": len(publishable),
        "observations": len(obs),
        "observations_excluded": len(history) - len(obs),
        "listing_observations": len(listing),
        "checkout_observations": len(checkout),
        "products_with_history": len(with_history),
        "products_with_2_or_more": sum(1 for n in counts.values() if n >= 2),
        "products_with_checkout": len({o["product_id"] for o in checkout}),
        "products_with_checkout_range": sum(
            1 for p in publishable if checkout_range(p) is not None),
        "corroborated_drops": len(analisis["corrobora"]),
        "uncorroborated_drops": len(analisis["no_corrobora"]),
        "date_first": min((o["date"] for o in obs), default=None),
        "date_last": max((o["date"] for o in obs), default=None),
        "days": len({o["date"] for o in obs}),
        "stores": sorted({o["store"] for o in obs}),
        "tech_products": sum(1 for p in publishable if p["niche"] == "tech"),
        "fitness_products": sum(
            1 for p in publishable if p["niche"] == "fitness"),
        "currency": sorted({p["price"]["currency"] for p in publishable}),
    }


def dataset_product_rows(publishable: list, history: list) -> list:
    """Una fila por producto publicado: precio actual de ficha, mínimos
    por serie (listing y checkout nunca se mezclan: price_history_stats
    con su serie) y conteos. Ordenadas por nombre."""
    rows = []
    for p in sorted(publishable, key=lambda p: p["name"]):
        cur = p["price"]["currency"]
        listing = price_history_stats(p["id"], history, cur, "listing")
        checkout = price_history_stats(p["id"], history, cur, "checkout")
        obs = price_observations(p["id"], history, cur)
        rows.append({
            "id": p["id"],
            "name": p["name"],
            "niche": p["niche"],
            "category": p["category"],
            "stores": sorted(p["stores"]),
            "url": f"/producto/{p['id']}/",
            "price_current": current_amount(p),
            "price_source_date": p["price"].get("source_date"),
            "currency": cur,
            "min_listing": listing["min"],
            "min_checkout": checkout["min"],
            "observations_listing": listing["count"],
            "observations_checkout": checkout["count"],
            "first_date": obs[0]["date"] if obs else None,
            "last_date": obs[-1]["date"] if obs else None,
        })
    return rows


def dataset_json(publishable: list, history: list) -> tuple[str, dict]:
    """El archivo /datos/precios.json: metadatos (fecha de generación y
    conteos), resumen por producto y todas las observaciones. Devuelve
    (texto JSON, stats)."""
    stats = dataset_stats(publishable, history)
    by_product = {p["id"]: p for p in publishable}
    observations = [{
        "date": o["date"],
        "product_id": o["product_id"],
        "product_name": by_product[o["product_id"]]["name"],
        "niche": by_product[o["product_id"]]["niche"],
        "category": by_product[o["product_id"]]["category"],
        "store": o["store"],
        "series": o.get("series", "listing"),
        "source": o["source"],
        "currency": o["currency"],
        "amount": o["amount"],
    } for o in dataset_observations(publishable, history)]
    doc = {
        "dataset": "Gangaka — Deriva de Precios Tech y Fitness en LATAM",
        "generated": stats["generated"],
        "license": DATASET_LICENSE,
        "license_url": DATASET_LICENSE_URL,
        "attribution": "Gangaka (https://gangaka.com/datos/)",
        "currency": stats["currency"],
        "date_range": {"first": stats["date_first"],
                       "last": stats["date_last"]},
        "counts": {
            "products": stats["products"],
            "observations": stats["observations"],
            "observations_excluded_not_published": (
                stats["observations_excluded"]),
            "listing_observations": stats["listing_observations"],
            "checkout_observations": stats["checkout_observations"],
            "products_with_history": stats["products_with_history"],
            "products_with_2_or_more_observations": (
                stats["products_with_2_or_more"]),
            "products_with_checkout_observations": (
                stats["products_with_checkout"]),
            "products_with_checkout_range": (
                stats["products_with_checkout_range"]),
            "corroborated_drops": stats["corroborated_drops"],
            "uncorroborated_drops": stats["uncorroborated_drops"],
            "days_with_observations": stats["days"],
        },
        "methodology": (
            "Cada observación es un precio verificado manualmente en la "
            "tienda (serie listing: precio de ficha) o un total verificado "
            "en checkout (serie checkout: ficha + envío + impuestos − "
            "descuentos). Solo productos publicados en gangaka.com (con "
            "link de referido verificado); las observaciones de productos "
            "no publicados quedan fuera y se cuentan aparte. Los mínimos "
            "de listing y de checkout nunca se mezclan. Ningún promedio "
            "ni tendencia de este dataset es una predicción."),
        "products": dataset_product_rows(publishable, history),
        "observations": observations,
    }
    return json.dumps(doc, ensure_ascii=False, indent=2) + "\n", stats


def dataset_csv(publishable: list, history: list) -> str:
    """El archivo /datos/precios.csv: una fila por observación, mismas
    columnas y mismo orden que el JSON."""
    by_product = {p["id"]: p for p in publishable}
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(DATASET_CSV_COLUMNS)
    for o in dataset_observations(publishable, history):
        p = by_product[o["product_id"]]
        writer.writerow([o["date"], o["product_id"], p["name"], p["niche"],
                         p["category"], o["store"],
                         o.get("series", "listing"), o["source"],
                         o["currency"], o["amount"]])
    return buf.getvalue()


def format_kb(n_bytes: int) -> str:
    """Tamaño de archivo en KB, sin decimales («182 KB»)."""
    return f"{max(1, round(n_bytes / 1024))} KB"


def flash_deals(publishable: list) -> list:
    """Ofertas relámpago (P1-17): productos verificados con ≥40% OFF vs
    lista y verificación reciente (≤3 días desde la verificación más
    reciente del catálogo — determinista, no depende de la fecha de la
    corrida). Ordenados por % OFF descendente. Devuelve
    [(producto, lista, pct_sin_redondear)] (G04)."""
    dates = [p["price"].get("source_date") for p in publishable
             if is_valid_date(p["price"].get("source_date"))]
    if not dates:
        return []
    ref = date.fromisoformat(max(dates))
    deals = []
    for p in publishable:
        disc = list_discount_raw(p)
        if disc is None or disc[1] < FLASH_MIN_PCT:
            continue
        sd = p["price"].get("source_date")
        if not is_valid_date(sd):
            continue
        if (ref - date.fromisoformat(sd)).days > FLASH_WINDOW_DAYS:
            continue
        deals.append((p, disc[0], disc[1]))
    # G04: el orden usa el % sin redondear (un 70.26% va antes que un
    # 69.29%, aunque ambos se muestren como 70% y 69%).
    deals.sort(key=lambda t: (-t[2], t[0]["name"]))
    return deals


def flash_teaser_html(deals: list, rates: dict, history: list,
                      stores_by_id: dict | None = None) -> str:
    """Teaser de ofertas relámpago para la home (P1-17): vacío si no hay
    ofertas vigentes — la home nunca promete lo que no hay."""
    if not deals:
        return ""
    cards = "".join(product_card(p, rates, history, stores_by_id)
                    for p, _, _ in deals[:4])
    return (
        '<section class="section-block container" aria-labelledby="titulo-relampago">'
        '<div class="section-head"><div>'
        '<p class="eyebrow">OFERTAS RELÁMPAGO</p>'
        '<h2 id="titulo-relampago">Grandes descuentos</h2>'
        '<p class="section-note">Descuentos de 40% o más contra el precio '
        'de lista declarado. El porcentaje no mide ahorro histórico.</p></div>'
        '<a class="section-link" href="/errores-de-precio/">Ver todas →</a>'
        '</div>'
        f'<div class="product-grid">{cards}</div></section>'
    )


def sparkline_svg(observations: list, width: int, height: int, variant: str) -> str:
    """Sparkline SVG del historial: línea + punto del mínimo + punto actual.

    variant: card | hero | detail (clase .sparkline--*).
    Sin observaciones devuelve "" (el contenedor se oculta con :empty).
    Con 1 observación dibuja solo el punto (sin línea).
    """
    if not observations:
        return ""
    amounts = [float(o["amount"]) for o in observations]
    lo, hi = min(amounts), max(amounts)
    pad = 6
    x0, x1 = pad, width - pad
    y0, y1 = pad, height - pad
    n = len(amounts)

    def x(i):
        return x0 if n == 1 else x0 + (x1 - x0) * i / (n - 1)

    def y(v):
        if hi == lo:
            return (y0 + y1) / 2
        return y1 - (y1 - y0) * (v - lo) / (hi - lo)

    pts = [(x(i), y(v)) for i, v in enumerate(amounts)]
    min_i = amounts.index(lo)
    last_cls = "sparkline-last"
    cur = amounts[-1]
    if cur <= lo:
        last_cls += " sparkline-last--min"
    elif cur > lo * 1.05:
        last_cls += " sparkline-last--wait"
    parts = [
        f'<svg class="sparkline sparkline--{variant}" viewBox="0 0 {width} {height}" '
        f'role="img" aria-label="Historial de precio">'
    ]
    if n > 1:
        d = "M " + " L ".join(f"{px:.1f} {py:.1f}" for px, py in pts)
        parts.append(f'<path class="sparkline-line" pathLength="100" d="{d}"/>')
    mx, my = pts[min_i]
    parts.append(f'<circle class="sparkline-min" cx="{mx:.1f}" cy="{my:.1f}" r="3.5"/>')
    lx, ly = pts[-1]
    parts.append(f'<circle class="{last_cls}" cx="{lx:.1f}" cy="{ly:.1f}" r="3.5"/>')
    parts.append("</svg>")
    return "".join(parts)


def history_sparkline_html(product: dict, history: list,
                           width: int, height: int, variant: str) -> str:
    """Sparkline con la regla P0-4 (auditorías 2 dic 2026): sin gráfica
    con <5 observaciones o <7 días distintos — un punto (o dos) no es
    un historial y el rectángulo vacío con un solo punto parece roto.
    La línea 'En monitoreo desde…' de history_html ya está visible
    junto a la gráfica, así que ocultar el SVG basta. La misma regla
    vale para tarjetas, ficha, posts y Radar del día. La gráfica es
    solo de la serie "listing" (G03): el total en checkout no se
    mezcla en la línea del precio publicado."""
    stats = price_history_stats(product["id"], history,
                                product["price"]["currency"], series="listing")
    if stats["count"] < 5 or stats["days"] < 7:
        return ""
    return sparkline_svg(
        price_observations(product["id"], history,
                           product["price"]["currency"], series="listing"),
        width, height, variant,
    )


def price_badge(product: dict, history: list) -> str:
    """Badge de radar por antigüedad: "Nuevo en el Radar" (1 obs) |
    "Recopilando historial" (<7 días) | "Mínimo de 7/30/90 días" |
    "Buen precio" (≤5% sobre el mínimo) | '' (sin historial)."""
    cur = current_amount(product)
    if cur is None:
        return ""
    stats = price_history_stats(product["id"], history, product["price"]["currency"])
    if not stats["min"]:
        return ""
    lo = stats["min"]
    if cur <= lo:
        label, cls = history_label(stats)
        return f'<span class="radar-badge {cls}">{label}</span>'
    if cur <= lo * 1.05:
        return '<span class="radar-badge radar-badge--good">Buen precio</span>'
    return ""


def product_price_signal(product: dict, history: list) -> str:
    """Semáforo de ficha para precios únicos con siete días observados."""
    price = product["price"]
    cur = current_amount(product)
    if cur is None or price.get("amount") is None:
        return price_badge(product, history)
    obs = price_observations(product["id"], history, price["currency"], "listing")
    # «Estuvo más barato N de D días» (loop 20 dic): hecho registrado,
    # nunca predicción ni «conviene esperar». Mínimo por día, serie
    # listing y misma moneda; solo con >=7 días distintos (umbral
    # histórico del sitio; Gemini/Astra 20 dic: con menos suena a
    # monitoreo profundo). Hoy el máximo real es ~5: queda dormido.
    by_day: dict[str, float] = {}
    for o in obs:
        by_day[o["date"]] = min(by_day.get(o["date"], o["amount"]), o["amount"])
    days = len(by_day)
    if not days:
        return ""
    cheaper = sum(1 for amount in by_day.values() if amount < cur)
    cheaper_html = ""
    if days >= MIN_OBSERVATIONS_HISTORICO:
        if cheaper:
            # Última vez más barato (loop 20 dic): fecha histórica real
            # del mínimo diario, solo con >=7 días; nunca predicción.
            last_cheaper = max(d for d, amount in by_day.items() if amount < cur)
            cheaper_html = (f" · Estuvo más barato {cheaper} de {days} "
                            f"días registrados · Última vez más barato: "
                            f"{format_date_es(last_cheaper)}")
        else:
            cheaper_html = f" · No estuvo más barato en {days} días registrados"
    if days < MIN_OBSERVATIONS_HISTORICO:
        return ""  # sin historial no se muestra nada (Cassiel 21 dic)

    amounts = [o["amount"] for o in obs]
    typical = statistics.median(amounts)
    if cur <= min(amounts):
        light, label = "🟢", "Mínimo observado"
    elif cur > typical * 1.10:
        light, label = "🔴", "Alto vs. historial"
    else:
        light, label = "🟡", "Normal o bajo"
    return (f'<span class="price-signal"><span aria-hidden="true">{light}</span> '
            f'{label} · Mediana {format_money(typical, price["currency"])}'
            f'{cheaper_html}</span>')


def _date_num(value: str | None) -> int:
    try:
        return int((value or "0000-00-00").replace("-", ""))
    except ValueError:
        return 0


def featured_order(verified: list, history: list) -> list:
    """Verificados ordenados por valor (G05 etapa 1, auditoría ChatGPT
    3 dic 2026): mismo orden que el sort "value" del JS — Valor desc,
    luego % real de descuento desc (un 70% no vale lo mismo que un 40%
    aunque el Valor empate), luego ratio precio/mínimo asc, luego precio
    asc y nombre. Sin historial van al final de su banda de valor."""
    def key(p):
        cur = current_amount(p)
        stats = price_history_stats(p["id"], history, p["price"]["currency"])
        value = value_score(p, history)["total"]
        raw = list_discount_raw(p)
        raw_pct = raw[1] if raw else -1
        ratio = (cur / stats["min"]
                 if stats["min"] and cur is not None else float("inf"))
        price = cur if cur is not None else float("inf")
        return (-value, -raw_pct, ratio, price, p["name"])

    return sorted(verified, key=key)


def featured_verdict(product: dict, history: list, _for_score: bool = False) -> tuple[str, str]:
    """(veredicto, tono) para el producto del día. Tono: min | good | wait."""
    cur = current_amount(product)
    stats = price_history_stats(product["id"], history, product["price"]["currency"])
    if cur is None or not stats["min"]:
        source_date = product["price"].get("source_date") or "—"
        return f"Precio verificado el {source_date}", "good"
    lo = stats["min"]
    cur_money = product["price"]["currency"]
    days = stats["days"]
    if cur <= lo:
        if cur < lo:
            diff = format_money(lo - cur, cur_money)
            if stats["days"] >= 7:
                return f"Hoy está {diff} bajo su mínimo de {days} {_dia_word(days)}", "min"
            return f"Hoy está {diff} bajo su mínimo de {days} {_dia_word(days)}", "good"
        if stats["count"] <= 1:
            if _for_score:
                return "Calidad-precio Gangaka", "good"
            score = value_score(product, history)["total"]
            return f"Calidad-precio Gangaka: {score / 10:.1f}", "good"
        if stats["days"] >= 7:
            return f"Está en su mínimo de {days} {_dia_word(days)}", "min"
        n = stats["count"]
        return (f"Recopilando historial: en su mínimo de {days} "
                f"{_dia_word(days)} ({n} {_observacion_word(n)})", "good")
    diff = format_money(cur - lo, cur_money)
    if cur <= lo * 1.05:
        return f"Está {diff} sobre su mínimo: buen precio", "good"
    return f"Está {diff} sobre su mínimo: espera", "wait"


VALUE_MAX_PRICE = 50
VALUE_MAX_DISCOUNT = 25
VALUE_MAX_QUALITY = 25
VALUE_MAX_TOTAL = VALUE_MAX_PRICE + VALUE_MAX_DISCOUNT + VALUE_MAX_QUALITY


def value_label(total: int) -> str:
    """Etiqueta del puntaje total del medidor de valor."""
    if total >= 80:
        return "Excelente valor"
    if total >= 60:
        return "Buen valor"
    if total >= 40:
        return "Valor regular"
    return "Mejor esperar"


def value_score(product: dict, history: list) -> dict:
    """Medidor de valor (calidad/precio) de una ficha, 0–100.

    Tres componentes, todos desde datos ya verificados, sin inventar
    nada: precio vs mínimo observado (50), descuento vs precio de
    lista (25) y calidad verificada por rating/reseñas (25). Cada
    componente lleva su nota honesta; sin dato, el componente vale
    8/25 (valor neutro: no es un suspenso, es que no hay dato) y la
    nota lo dice explícitamente.

    OPTIMISMO DELIBERADO (3 dic 2026, a petición de Cassiel): si el
    precio es el mejor de nuestro registro (en su mínimo), eso cuenta
    como positivo aunque el historial sea corto: 38/50 en vez del
    tope de 34. No son 50/50 porque con 1 sola observación "mínimo"
    es trivialmente cierto; la nota sigue diciendo "historial corto".
    Por encima del mínimo con historial corto el tope de 34 se
    mantiene. Medido: con 50/50, 135 de 163 productos saldrían
    "Excelente valor" y el medidor dejaría de discriminar.

    REGLA DE COHERENCIA: si el tono de featured_verdict es "wait"
    (el precio está más de 5% sobre su mínimo), el total se topa en
    59. Un producto sobre su mínimo no puede ser "Excelente valor"
    ni "Buen valor" hoy, por muy buen descuento o rating que tenga.
    El tope queda marcado en "capped" y el medidor lo explica.
    """
    price = product["price"]
    cur = current_amount(product)
    stats = price_history_stats(
        product["id"], history, price.get("currency") or "MXN")

    # 1) Precio vs mínimo — 50 pts.
    if price["status"] != "verified" or cur is None:
        price_pts, price_note = 0, "sin precio verificado"
    elif not stats["min"]:
        price_pts, price_note = 0, "sin historial todavía"
    else:
        ratio = cur / stats["min"]
        if ratio <= 1.00:
            price_pts, price_note = 50, "En su mínimo observado"
        elif ratio <= 1.05:
            price_pts, price_note = 42, "A menos de 5% de su mínimo"
        elif ratio <= 1.10:
            price_pts, price_note = 34, "A menos de 10% de su mínimo"
        elif ratio <= 1.20:
            price_pts = 22
            price_note = (f"{round((ratio - 1) * 100)}% sobre su mínimo "
                          "observado")
        elif ratio <= 1.35:
            price_pts = 10
            price_note = (f"{round((ratio - 1) * 100)}% sobre su mínimo "
                          "observado")
        else:
            price_pts = 0
            price_note = (f"{round((ratio - 1) * 100)}% sobre su mínimo "
                          "observado")
        if stats["count"] < MIN_OBSERVATIONS_HISTORICO:
            n = stats["count"]
            if ratio <= 1.00:
                # Mejor precio en nuestro registro: positivo aunque el
                # historial sea corto (38/50, no 50/50: con 1 obs el
                # mínimo es trivialmente cierto; la nota lo aclara).
                price_pts = 38
            else:
                price_pts = min(price_pts, 34)
            price_note += (f" · historial corto "
                           f"({n} {_observacion_word(n)})")

    # 2) Descuento vs lista — 25 pts.
    disc = list_discount(product)
    if disc is None:
        discount_pts = 8
        discount_note = "sin precio de lista publicado (valor neutro)"
    else:
        pct = disc[1]
        if pct >= 40:
            discount_pts = 25
        elif pct >= 30:
            discount_pts = 20
        elif pct >= 20:
            discount_pts = 14
        elif pct >= 10:
            discount_pts = 8
        else:
            discount_pts = 4
        discount_note = f"{pct}% OFF frente al precio de lista declarado. No mide ahorro histórico."

    # 3) Calidad verificada — 25 pts.
    rating, reviews = parse_rating(price.get("note"))
    if rating is None or reviews is None:
        quality_pts = 8
        quality_note = "sin rating verificado (valor neutro)"
    else:
        if rating >= 4.8 and reviews >= 100:
            quality_pts = 25
        elif rating >= 4.5 and reviews >= 100:
            quality_pts = 20
        elif rating >= 4.5:
            quality_pts = 16
        elif rating >= 4.0:
            quality_pts = 12
        elif rating >= 3.5:
            quality_pts = 6
        else:
            quality_pts = 0
        quality_note = f"{rating}/5 con {reviews:,} opiniones"
        if reviews < 20:
            quality_note += f" (base pequeña: {reviews} reseñas)"

    total = price_pts + discount_pts + quality_pts
    capped = False
    _, verdict_tone = featured_verdict(product, history, _for_score=True)
    if verdict_tone == "wait" and total > 59:
        total = 59
        capped = True
    label = value_label(total)
    tone = {"Excelente valor": "excelente", "Buen valor": "bueno",
            "Valor regular": "regular",
            "Mejor esperar": "espera"}[label]
    return {
        "total": total,
        "label": label,
        "tone": tone,
        "capped": capped,
        "price": {"points": price_pts, "max": VALUE_MAX_PRICE,
                  "note": price_note},
        "discount": {"points": discount_pts, "max": VALUE_MAX_DISCOUNT,
                     "note": discount_note},
        "quality": {"points": quality_pts, "max": VALUE_MAX_QUALITY,
                    "note": quality_note},
    }


def value_meter_html(product: dict, history: list) -> str:
    """Bloque del medidor de valor para la ficha. Vacío si el precio
    está pendiente (sin precio no hay valor que medir). El puntaje se
    calcula en el build, no en el cliente."""
    if product["price"]["status"] != "verified":
        return ""
    score = value_score(product, history)
    total = score["total"]

    def row(title, comp):
        return (
            '<div class="value-meter-row">'
            f"<dt>{html.escape(title)}</dt>"
            "<dd>"
            f'<strong>{comp["points"] / 10:.1f}/{comp["max"] / 10:.1f}</strong>'
            f'<span>{html.escape(comp["note"])}</span>'
            "</dd></div>"
        )

    capped_note = ""
    if score["capped"]:
        capped_note = (
            '<p class="value-meter-cap">Tope aplicado: el precio está '
            "sobre su mínimo, así que hoy no puede ser buen valor "
            "aunque el descuento o el rating sean altos.</p>"
        )
    return (
        f'<div class="value-meter value-meter--{score["tone"]}">'
        '<div class="value-meter-head">'
        '<p class="eyebrow">VALOR POR TU DINERO</p>'
        f'<p class="value-meter-score"><strong>{total / 10:.1f}</strong></p>'
        f'<p class="value-meter-label">{html.escape(score["label"])}</p>'
        "</div>"
        f'<div class="value-meter-track" role="img" aria-label="Valor '
        f'{total / 10:.1f} sobre 10: {html.escape(score["label"], quote=True)}">'
        '<span class="value-meter-tick" style="left: 40%"></span>'
        '<span class="value-meter-tick" style="left: 60%"></span>'
        '<span class="value-meter-tick" style="left: 80%"></span>'
        f'<span class="value-meter-marker" style="left: {total}%"></span>'
        "</div>"
        '<div class="value-meter-scale" aria-hidden="true">'
        "<span>Mejor esperar</span><span>Valor regular</span>"
        "<span>Buen valor</span><span>Excelente valor</span>"
        "</div>"
        '<dl class="value-meter-breakdown">'
        + row("Precio vs mínimo", score["price"])
        + row("Descuento vs lista", score["discount"])
        + row("Calidad verificada", score["quality"])
        + "</dl>"
        + capped_note
        + "</div>"
    )


def active_stores(products: list, stores: list) -> list:
    """Tiendas con monitoreo activo (G08, auditoría ChatGPT 3 dic 2026):
    solo las que tienen al menos un producto verificado y publicable
    con link efectivo en esa tienda. Amazon México tiene programa de
    afiliados pero 0 links activos; Eneba y Amazon US están pendientes:
    no cuentan como monitoreadas. Devuelve los dicts de stores.json en
    su orden."""
    live = set()
    for p in products:
        if p["price"]["status"] != "verified" or not is_publishable(p):
            continue
        links = p.get("links") or {}
        for store in p.get("stores") or []:
            if links.get(store) is not None:
                live.add(store)
    return [s for s in stores if s["id"] in live]


def active_stores_sentence(products: list, stores: list) -> str:
    """Frase honesta para el aviso legal (G08): qué tiendas tienen
    productos con link activo hoy y qué pasa con las demás. Se genera
    en el build desde los datos, no se escribe a mano."""
    active = active_stores(products, stores)
    active_names = [html.escape(s["name"]) for s in active]
    if len(active_names) == 1:
        act = active_names[0]
    elif len(active_names) >= 2:
        act = ", ".join(active_names[:-1]) + " y " + active_names[-1]
    else:
        act = "ninguna tienda"
    parts = [f"Hoy, los productos publicados con link activo son de {act}."]
    inactive = [s for s in stores if s not in active]
    if inactive:
        descs = []
        for s in inactive:
            if s.get("status") == "active":
                descs.append(
                    f"{html.escape(s['name'])} tiene programa de afiliados, "
                    "pero ningún producto con link activo ahora mismo")
            else:
                descs.append(
                    f"{html.escape(s['name'])} está pendiente de aprobación "
                    "del programa de afiliados")
        parts.append(" ".join(descs) + ".")
    return " ".join(parts)


def is_publishable(product: dict) -> bool:
    """Solo se publica un producto con link de referido efectivo.

    Regla del dueño (1 dic 2026): un producto sin al menos un link
    no-null en links{} no aparece en el sitio (home, nichos, fichas
    ni sitemap). Si el link no se puede generar o no funciona para
    un producto, el producto se omite y se busca otro similar.
    """
    return any((product.get("links") or {}).values())


def jpeg_dimensions(path: Path) -> tuple[int, int] | None:
    """Lee (ancho, alto) de un JPEG sin dependencias (marcador SOF0/SOF1/SOF2).

    Mismo código que usa TrabajaIA para las dimensiones reales de las
    imágenes de sus posts.
    """
    try:
        data = path.read_bytes()
    except OSError:
        return None
    if len(data) < 4 or data[:2] != b"\xff\xd8":
        return None
    i = 2
    while i + 9 < len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xC0, 0xC1, 0xC2):  # SOF0/1/2
            height = int.from_bytes(data[i + 5:i + 7], "big")
            width = int.from_bytes(data[i + 7:i + 9], "big")
            return width, height
        if marker == 0xDA:  # SOS: empieza el escaneo, no hay más SOF
            return None
        length = int.from_bytes(data[i + 2:i + 4], "big")
        i += 2 + length
    return None


def validate_product_images(products: list) -> None:
    """Foto de producto: si `image` está puesto, el archivo debe existir
    en src/assets/productos/ y medir 1200x900.

    La regla completa (publicado => foto o registro en
    data/pending_photos.json) la exige el test test_product_images.py;
    aquí solo se valida lo declarado, para que un archivo ausente o con
    otras dimensiones rompa el build en vez de publicar una ficha rota.
    """
    for p in products:
        image = p.get("image")
        if image is None:
            continue
        path = PRODUCT_IMAGES_DIR / image
        if not path.is_file():
            raise ValueError(
                f"{p['id']}: image declarado pero falta el archivo: {path}")
        dims = jpeg_dimensions(path)
        if dims != (PRODUCT_IMAGE_WIDTH, PRODUCT_IMAGE_HEIGHT):
            raise ValueError(
                f"{p['id']}: image debe medir "
                f"{PRODUCT_IMAGE_WIDTH}x{PRODUCT_IMAGE_HEIGHT}, mide {dims}")


def product_image_html(product: dict) -> str:
    """Foto de la ficha: <img> estándar si hay image, o el hueco
    reservado (mismo que antes) mientras la foto está pendiente."""
    image = product.get("image")
    if image:
        return (
            '<figure class="product-media">'
            f'<img class="product-image" src="{html.escape(product_image_url(image), quote=True)}" '
            f'alt="{html.escape(product["name"], quote=True)}" '
            f'width="{PRODUCT_IMAGE_WIDTH}" height="{PRODUCT_IMAGE_HEIGHT}" '
            f'loading="eager" fetchpriority="high" decoding="async">'
            "</figure>"
        )
    return (
        '<div class="product-media-slot" aria-label="Espacio reservado para imagen oficial del producto">'
        "<div>"
        f'<p class="eyebrow">{html.escape(NICHES[product["niche"]]["title"])} · {html.escape(CATEGORY_LABELS[product["category"]])}</p>'
        f'<p class="product-media-title">{html.escape(product["name"])}</p>'
        "</div>"
        '<p class="product-media-caption">Imagen oficial pendiente del pipeline de APIs de tiendas.</p>'
        "</div>"
    )


def buy_html(product: dict, stores_by_id: dict, *, first_only: bool = False) -> str:
    """Botones de compra solo con links reales.

    Solo se llama con productos publicables (con al menos un link),
    así que siempre hay al menos un botón; sin botones devuelve "".
    """
    buttons = []
    for store_id in product.get("stores") or []:
        url = (product.get("links") or {}).get(store_id)
        if url:
            store = stores_by_id.get(store_id, {})
            # data-click-* (P0-3): main.js envía un beacon a /api/clicks
            # con el producto y la tienda, sin bloquear la navegación.
            buttons.append(
                f'<li><a href="{html.escape(url, quote=True)}" rel="sponsored nofollow noopener noreferrer" target="_blank"'
                f' data-click-product="{html.escape(product["id"], quote=True)}"'
                f' data-click-store="{html.escape(store_id, quote=True)}">'
                f'Comprar en {html.escape(store.get("name", store_id))}</a></li>'
            )
            if first_only:
                break
    if not buttons:
        return ""
    return '<ul class="buy-list">' + "".join(buttons) + "</ul>"



def sticky_buy_html(product: dict, stores_by_id: dict) -> str:
    """Barra fija móvil de compra (loop 19 dic 2026, conversión): precio
    verificado + botón a la primera tienda, al alcance del pulgar mientras
    se lee la ficha. Mismo enlace de afiliado y mismos data-click-* que
    buy_html (beacon de clics), sin tocar atribución. Sin precio verificado
    o sin enlace devuelve "" (no se promete un precio que no hay)."""
    price = product.get("price") or {}
    if price.get("status") != "verified" or price.get("amount") is None:
        return ""
    for store_id in product.get("stores") or []:
        url = (product.get("links") or {}).get(store_id)
        if url:
            store = stores_by_id.get(store_id, {})
            return (
                '<div class="sticky-buy" role="region" aria-label="Comprar este producto">'
                f'<span class="sticky-buy-price">{html.escape(format_money(price["amount"], price.get("currency", "MXN")))}</span>'
                f'<a class="sticky-buy-btn" href="{html.escape(url, quote=True)}" '
                'rel="sponsored nofollow noopener noreferrer" target="_blank"'
                f' data-click-product="{html.escape(product["id"], quote=True)}"'
                f' data-click-store="{html.escape(store_id, quote=True)}">'
                f'Comprar en {html.escape(store.get("name", store_id))}</a></div>'
            )
    return ""

VERIFIED_IN_LABELS = {
    "checkout": "Verificado en checkout",
    "listing": "Visto en la ficha",
    "cupones-page": "Visto en la página de Cupones",
}


def coupon_discount_text(coupon: dict) -> str:
    """Texto del descuento: fijo, porcentual con tope, o sin monto registrado.

    Si el descuento existe pero la tienda no publica la compra mínima,
    se dice explícito: sin mínimo confirmado el cupón no entra en la
    calculadora (G01, auditoría ChatGPT 3 dic 2026)."""
    cur = coupon.get("currency", "MXN")
    if coupon.get("discount_amount") is not None:
        text = format_money(coupon["discount_amount"], cur) + " OFF"
        if coupon.get("min_purchase"):
            text += f" en compras de {format_money(coupon['min_purchase'], cur)}+"
        else:
            text += " (compra mínima no publicada)"
        return text
    if coupon.get("discount_percent") is not None:
        text = f"{coupon['discount_percent']}% OFF"
        if coupon.get("min_purchase"):
            text += f" en compras de {format_money(coupon['min_purchase'], cur)}+"
        else:
            text += " (compra mínima no publicada)"
        if coupon.get("discount_cap"):
            text += f" (tope {format_money(coupon['discount_cap'], cur)})"
        return text
    return "Ver ficha del producto"


def coupon_freshness_html(coupon: dict, today: str | None = None) -> str:
    """Fecha de la comprobación y aviso si han pasado más de 14 días."""
    source = coupon.get("source_date")
    if not is_valid_date(source):
        return ""
    checked = date.fromisoformat(source)
    age = (date.fromisoformat(today or hoy_mexico()) - checked).days
    if age < 0:
        return ""
    revision = (
        f'<p class="coupon-source">Última revisión: <time datetime="{source}">'
        f'{format_date_es(source)}</time></p>'
    )
    if age > 14:
        revision += (
            '<p class="coupon-note coupon-note--warn">Pendiente de volver a verificar. '
            'Confirma las condiciones en checkout.</p>'
        )
    return revision


def coupon_bought_html(products_by_id: dict, stores_by_id: dict) -> str:
    """«¿Qué compraste?» tras votar «Sí» (loop 20 dic, Astra 6.3):
    chips de categoría con >=3 gangas verificadas MXN de <=30 días;
    cada chip revela 3 fichas recientes con precio y fecha. Nunca se
    asegura que el cupón aplique a esas gangas. Oculto hasta el voto
    «sí» (JS local); sin JS no estorba ni promete nada."""
    try:
        ref = date.fromisoformat(hoy_mexico())
    except ValueError:
        return ""
    by_cat: dict = {}
    for prod in products_by_id.values():
        price = prod.get("price") or {}
        if price.get("status") != "verified" or price.get("currency") != "MXN":
            continue
        amount = current_amount(prod)
        try:
            verified = date.fromisoformat(price.get("source_date") or "")
        except ValueError:
            continue
        if amount is None or not (0 <= (ref - verified).days <= 30):
            continue
        by_cat.setdefault(prod["category"], []).append((verified, prod, amount))
    cats = [(c, sorted(v, reverse=True, key=lambda x: x[0]))
            for c, v in by_cat.items() if len(v) >= 3]
    if not cats:
        return ""
    cats.sort(key=lambda kv: len(kv[1]), reverse=True)
    chips, panels = [], []
    for cat, items in cats[:4]:
        label = CATEGORY_LABELS[cat]
        chips.append(
            f'<button type="button" class="coupon-bought-chip" '
            f'data-bought-cat="{cat}" aria-expanded="false">'
            f'{html.escape(label)}</button>')
        rows = "".join(
            f'<li><a href="/producto/{prod["id"]}/?utm_source=cupones'
            f'&utm_medium=que-compraste">{html.escape(prod["name"])}</a> '
            f'· MX${amount:,.2f}'.removesuffix(".00") +
            f' · {html.escape((stores_by_id.get(first_linked_store(prod) or "") or {}).get("name", ""))}'
            f' · verificado el {verified.day} '
            f'{MESES_ES_CORTOS[verified.month - 1]}</li>'
            for verified, prod, amount in items[:3])
        panels.append(
            f'<div class="coupon-bought-panel" data-bought-panel="{cat}" '
            f'hidden><ul>{rows}</ul></div>')
    return (
        '<div class="coupon-bought" data-coupon-bought hidden>'
        '<p>¿Qué más te interesa? Gangas verificadas de esa categoría; '
        'el cupón podría no aplicar a estos productos, confirma en '
        'checkout.</p>'
        f'<p class="coupon-bought-chips">{" ".join(chips)}</p>'
        f'{"".join(panels)}</div>')


def coupon_store_html(coupon: dict, products_by_id: dict,
                      stores_by_id: dict) -> str:
    """«Más gangas de esta tienda» tras votar «Sí» (loop 20 dic, Astra
    6.3): hasta 3 productos verificados MXN de <=30 días cuya tienda
    atribuida (first_linked_store) es la misma del cupón, excluyendo
    los productos origen. Nunca insinúa que el cupón aplique ni que
    sean compatibles; precio, tienda y fecha en cada renglón."""
    try:
        ref = date.fromisoformat(hoy_mexico())
    except ValueError:
        return ""
    store_id = coupon.get("store") or ""
    source = set(coupon.get("source_products") or [])
    items = []
    for prod in products_by_id.values():
        if prod.get("id") in source or first_linked_store(prod) != store_id:
            continue
        price = prod.get("price") or {}
        if price.get("status") != "verified" or price.get("currency") != "MXN":
            continue
        amount = current_amount(prod)
        try:
            verified = date.fromisoformat(price.get("source_date") or "")
        except ValueError:
            continue
        if amount is None or not (0 <= (ref - verified).days <= 30):
            continue
        items.append((verified, prod, amount))
    if not items:
        return ""
    items.sort(key=lambda x: x[0], reverse=True)
    store_name = (stores_by_id.get(store_id) or {}).get("name", store_id)
    rows = "".join(
        f'<li><a href="/producto/{prod["id"]}/?utm_source=cupones'
        f'&utm_medium=misma-tienda">{html.escape(prod["name"])}</a> '
        f'· MX${amount:,.2f}'.removesuffix(".00") +
        f' · {html.escape(store_name)}'
        f' · verificado el {verified.day} '
        f'{MESES_ES_CORTOS[verified.month - 1]}</li>'
        for verified, prod, amount in items[:3])
    title = (f"Otra ganga de {store_name}" if len(items) == 1
             else f"Más gangas de {store_name}")
    return (
        '<div class="coupon-bought coupon-store" data-coupon-store hidden>'
        f'<p>{html.escape(title)} verificadas recientemente. '
        'El cupón podría no aplicar a estos productos (según vendedor, '
        'categoría, mínimo o vigencia); los precios no incluyen el '
        'cupón y los enlaces pueden ser de afiliado. Confirma en '
        'checkout.</p>'
        f'<ul>{rows}</ul></div>')


def coupons_quick_html(coupons: list) -> str:
    """En corto honesto de /cupones/ (loop 25 dic 2026, adaptado de
    Xataka cupon con vigencia visible): n promos listadas, revision mas
    reciente y cuantas no tienen vigencia confirmada. No afirma que una
    promo sin fecha siga activa: manda el checkout."""
    active = active_coupons(coupons)
    if not active:
        return ""
    latest = max(c["source_date"] for c in active if c.get("source_date"))
    sin_fecha = sum(1 for c in active if not c.get("valid_until"))
    # Loop 27 dic 2026: si la revision mas reciente ya paso 14 dias,
    # decirlo arriba y dar salida a gangas recientes en vez de que el
    # visitante persiga promos posiblemente vencidas (Promodescuentos
    # muestra vigencia por cupon; aqui no se inventa ninguna).
    try:
        stale = (date.fromisoformat(hoy_mexico())
                 - date.fromisoformat(latest)).days > 14
    except ValueError:
        stale = False
    # Loop 27 dic 2026 07:53: PromoDescuentos destaca cupones que
    # vencen hoy/manana; aqui el conteo «vencen pronto» solo nace de
    # una vigencia verificada registrada (valid_until), nunca de la
    # fecha de revision, para no inventar urgencia.
    try:
        _hoy = date.fromisoformat(hoy_mexico())
        vence_pronto = sum(
            1 for c in active if c.get("valid_until")
            and 0 <= (date.fromisoformat(c["valid_until"]) - _hoy).days <= 3)
    except ValueError:
        vence_pronto = 0
    pronto = (f' <strong>{vence_pronto} '
              f'{"vence" if vence_pronto == 1 else "vencen"} en 3 días o menos</strong> '
              'según la vigencia registrada por la tienda.'
              if vence_pronto else "")
    aviso = (' <strong>Ojo:</strong> esa revisión ya tiene más de dos '
             'semanas; alguna promo puede haber vencido. '
             '<a href="/hoy/?utm_source=cupones&amp;utm_medium=en-corto-vencido">'
             'Ver gangas verificadas recientes</a>.'
             if stale else "")
    return (f'<p class="section-note"><strong>En corto:</strong> '
            f'{len(active)} promos listadas, revisión más reciente el '
            f'{latest}; {sin_fecha} sin vigencia confirmada por la tienda. '
            f'Confirma el descuento en checkout antes de pagar.{pronto}{aviso} '
            # Loop 27 dic 11:53: PromoDescuentos empuja combinar
            # codigos con ofertas; aqui salida honesta a /hoy/ sin
            # afirmar que el cupon aplique a esos productos.
            '<a href="/hoy/?utm_source=cupones&amp;utm_medium=en-corto-combina">'
            'Combina: mira las gangas de hoy</a> y prueba el cupón en '
            'checkout (podría no aplicar). '
            '<a href="https://t.me/gangakaoficial?utm_source=cupones&amp;utm_medium=en-corto" '
            'target="_blank" rel="noopener">Gangas en Telegram</a> o en el '
            # Loop 30 dic 2026 23:53 v3.6.5: canal WhatsApp creado
            # 29 dic junto a Telegram en cupones (audiencia propia).
            '<a href="https://whatsapp.com/channel/0029Vb9jcg13AzNT0kwAMI0k'
            '?utm_source=cupones&amp;utm_medium=whatsapp-channel" '
            'target="_blank" rel="noopener">canal de WhatsApp</a>.</p>')


def tiendas_revisadas_7d(picks: list, today: str):
    """Loop 30 dic 2026 07:53 v3.5.5, idea ronda 05:53: una sola
    fuente para intro y WhatsApp de /hoy/: tiendas distintas de
    ESTA seleccion con store y verified en 7 dias registrados.
    Devuelve (conteo, detalle) con nombres solo si son 2-3; sin
    >=2 el conteo se devuelve igual y cada superficie omite."""
    def _d(c):
        try:
            return (date.fromisoformat(today)
                    - date.fromisoformat(c["verified"])).days
        except (ValueError, TypeError, KeyError):
            return None
    tiendas = sorted({c["store"] for c in picks if c.get("store")
                      and _d(c) is not None and 0 <= _d(c) <= 7})
    detalle = f" ({', '.join(tiendas)})" if 2 <= len(tiendas) <= 3 else ""
    return len(tiendas), detalle



def mas_barata(picks: list):
    """Loop 30 dic 2026 09:53 v3.5.7, idea ronda 07:53: una sola
    fuente para intro y WhatsApp de /hoy/: la mas barata de la
    seleccion solo con nombre y precio numerico real mayor a
    cero; sin candidata, None y cada superficie omite."""
    return min((c for c in picks if c.get("name")
                and isinstance(c.get("price"), (int, float))
                and c["price"] > 0),
               key=lambda c: c["price"], default=None)


def ahorro_conjunto(picks: list):
    """Loop 30 dic 2026 15:53 v3.5.10, idea ronda 09:53: una sola
    fuente para intro y WhatsApp de /hoy/: suma savingVsMax solo
    con >=2 picks con ahorro registrado mayor a cero; si no,
    None y cada superficie omite, nunca se presume."""
    ahorros = [c["savingVsMax"] for c in picks
               if isinstance(c.get("savingVsMax"), (int, float))
               and c["savingVsMax"] > 0]
    return sum(ahorros) if len(ahorros) >= 2 else None


def en_minimo(picks: list) -> int:
    """Loop 30 dic 2026 19:53 v3.6.2, idea ronda 17:53: una
    sola fuente para intro y WhatsApp de /hoy/: picks con
    atMin real (historial suficiente), nunca presunto."""
    return sum(1 for c in picks if c.get("atMin"))


def picks_hoy(picks: list, today: str) -> int:
    """Loop 30 dic 2026 21:53 v3.6.3, idea ronda 19:53: una
    sola fuente para intro y WhatsApp de /hoy/: picks de ESTA
    seleccion con fecha de verificacion igual a hoy; sin
    today o sin ninguna, 0 y cada superficie omite."""
    if not today:
        return 0
    return sum(1 for c in picks if c.get("verified") == today)


def rango_precios(picks: list):
    """Loop 31 dic 2026 01:53 v3.6.6, idea ronda 30 dic 21:53:
    una sola fuente para intro y WhatsApp de /hoy/: (min, max)
    solo con >=2 precios numericos reales distintos de la
    seleccion; si no, None y cada superficie omite el rango."""
    precios = [c["price"] for c in picks
               if isinstance(c.get("price"), (int, float))
               and c["price"] > 0]
    if len(precios) >= 2 and min(precios) < max(precios):
        return min(precios), max(precios)
    return None


def diversidad(picks: list):
    """Loop 31 dic 2026 07:53 v3.6.7, idea ronda 01:53: una sola
    fuente para intro y WhatsApp de /hoy/: (categorias, tiendas)
    distintas registradas en ESTA seleccion; sin registro, 0 y
    cada superficie omite, nunca de todo el catalogo."""
    cats = len({c.get("category") for c in picks if c.get("category")})
    tiendas = len({c.get("store") for c in picks if c.get("store")})
    return cats, tiendas


def verificadas_7d(items: list, today: str) -> int:
    """Loop 31 dic 2026 11:53 v3.6.10, idea ronda 07:53: una
    sola fuente para intro y WhatsApp de /hoy/: cuantas traen
    fecha de verificacion parseable dentro de los ultimos
    7 dias (hoy incluido); sin today o fecha mala, 0/no cuenta,
    nunca se presume frescura."""
    if not today:
        return 0
    n = 0
    for c in items:
        try:
            d = (date.fromisoformat(today)
                 - date.fromisoformat(c["verified"])).days
        except (ValueError, TypeError, KeyError):
            continue
        if 0 <= d <= 7:
            n += 1
    return n


def bajo_500(picks: list) -> int:
    """Loop 30 dic 2026 17:53 v3.5.11, idea ronda 15:53: una
    sola fuente para intro y WhatsApp de /hoy/: picks con precio
    numerico real mayor a cero y menor a MX$500, nunca de todo
    el catalogo ni de un precio sin verificar."""
    return sum(1 for c in picks
               if isinstance(c.get("price"), (int, float))
               and 0 < c["price"] < 500)


def hoy_intro_text(picks: list, items: list, today: str) -> str:
    """Intro de /hoy/ (loop 28 dic 2026 09:53, competencia
    PromoDescuentos: «X ofertas activas, Y agregadas hoy»).
    Aqui «verificadas hoy» solo cuenta precios con fecha de
    verificacion igual a hoy (America/Mexico_City); sin ninguna
    de hoy se omite la frase, nunca se presume frescura."""
    en7 = verificadas_7d(items, today)
    hoy_n = sum(1 for c in items if c.get("verified") == today)
    hoy_txt = (f", {hoy_n} verificada{'s' if hoy_n != 1 else ''} hoy"
               if hoy_n else "")
    # Loop 28 dic 2026 11:53: PromoDescuentos presume variedad de
    # tiendas en su feed; aqui la diversidad sale de la seleccion
    # real de hoy (categorias y tiendas distintas de picks), nunca
    # de todo el catalogo.
    cats, tiendas = diversidad(picks)
    diversidad_txt = ""
    if cats and tiendas:
        diversidad_txt = (f" de {cats} {'categoría' if cats == 1 else 'categorías'}"
                      f" en {tiendas} {'tienda' if tiendas == 1 else 'tiendas'}")
    # Loop 28 dic 2026 15:53: PromoDescuentos ordena por presupuesto;
    # aqui el rango sale solo de los precios verificados de la
    # seleccion de hoy (min<max, >=2 precios numericos), nunca de
    # todo el catalogo ni de un precio sin verificar.
    _rango = rango_precios(picks)
    rango = ""
    if _rango:
        rango = (f", con precios de MX${_rango[0]:,.2f} "
                 f"a MX${_rango[1]:,.2f}")
    # Loop 28 dic 17:53: PromoDescuentos empuja "minimo historico";
    # aqui solo el conteo real de picks con atMin (historial
    # suficiente segun _col_items), nunca sin ese dato.
    en_min = en_minimo(picks)
    min_txt = (f", {en_min} en su mínimo observado" if en_min else "")
    # Loop 28 dic 2026 19:53 v3.4.56: PromoDescuentos empuja por
    # presupuesto; aqui solo el conteo real de picks con precio
    # verificado menor a MX$500, nunca de todo el catalogo.
    bajo500 = bajo_500(picks)
    bajo_txt = (f"{bajo500} de los {len(picks)} "
                f"{'cuesta' if bajo500 == 1 else 'cuestan'} menos de "
                "MX$500. " if bajo500 else "")
    # Loop 29 dic 2026 11:53 v3.4.65, idea ronda 09:53: el mismo
    # ahorro conjunto real que viaja en el WhatsApp (suma
    # savingVsMax, >=2 picks con historial suficiente) se ve en
    # la intro sin compartir; sin >=2 se omite, nunca se presume.
    ahorro = ahorro_conjunto(picks)
    ahorro_txt = (f"Entre todas suman MX${ahorro:,.2f} bajo el "
                  "máximo observado de su historial. "
                  if ahorro is not None else "")
    # Loop 29 dic 2026 13:53 v3.4.66: PromoDescuentos empuja
    # por presupuesto; aqui la ganga mas barata de la seleccion
    # viaja con nombre y precio verificado en la intro, solo
    # con nombre y precio numerico real mayor a cero.
    barata = mas_barata(picks)
    # Loop 29 dic 2026 19:53 v3.4.69, idea ronda 17:53: la tienda
    # de la mas barata viaja en la intro solo con store registrado
    # (nombre visible de stores_by_id), para decidir envio sin
    # abrir la ficha; sin store se omite, nunca se infiere.
    tienda_txt = f" en {barata['store']}" if barata and barata.get("store") else ""
    barata_txt = (f"La más barata: {barata['name']} a MX${barata['price']:,.2f}{tienda_txt}. "
                  if barata else "")
    # Loop 29 dic 2026 15:53 v3.4.67, idea ronda 11:53:
    # PromoDescuentos presume «X agregadas hoy» por tienda; aqui
    # solo viaja el conteo de ESTA seleccion con fecha de
    # verificacion igual a hoy, no el de todo el catalogo.
    n_hoy = picks_hoy(picks, today)
    picks_hoy_txt = (f"{n_hoy} de la selección con precio "
                     f"{'revisado' if n_hoy == 1 else 'revisados'} hoy. "
                     if n_hoy else "")
    # Loop 30 dic 2026 07:53 v3.5.5: misma funcion que WhatsApp.
    tiendas7, detalle7 = tiendas_revisadas_7d(picks, today)
    tiendas7_txt = (f"{tiendas7} tiendas de la selección con precio "
                    f"revisado en 7 días{detalle7}. " if tiendas7 >= 2 else "")
    return (f"{len(picks)} productos{diversidad_txt}{rango}{min_txt} elegidos de {len(items)} con precio "
            f"verificado ({en7} verificadas en los últimos 7 días{hoy_txt}): "
            "mínimo observado y ahorro real contra su historial, con fecha "
            f"en cada tarjeta. {tiendas7_txt}{picks_hoy_txt}{barata_txt}{ahorro_txt}{bajo_txt}Compártela y vuelve mañana: la selección se "
            "regenera sola.")


def hoy_share_text(picks: list, domain: str, today: str = "") -> str:
    """Texto WhatsApp de /hoy/ (loop 28 dic 2026 21:53 v3.4.57, idea de la
    ronda 17:53; competencia PromoDescuentos: su seleccion del dia
    viaja por WhatsApp). El gancho «en su minimo observado» solo
    viaja si picks trae atMin real; sin atMin se omite, nunca se
    presume minimo. Precios: los verificados de la seleccion."""
    en_min = en_minimo(picks)
    # Loop 28 dic 2026 23:53 v3.4.58: PromoDescuentos empuja su
    # Seleccion del Dia por presupuesto; aqui el conteo bajo
    # MX$500 de la seleccion verificada viaja en el WhatsApp,
    # solo con precio numerico real menor a 500.
    bajo500 = bajo_500(picks)
    # Loop 29 dic 2026 01:53 v3.4.59, idea ronda 23:53: la ganga
    # mas barata verificada de la seleccion viaja con su precio,
    # solo con precio numerico real mayor a cero.
    precios = [c["price"] for c in picks
               if isinstance(c.get("price"), (int, float)) and c["price"] > 0]
    _rango = rango_precios(picks)
    hooks = []
    # Loop 29 dic 2026 03:53 v3.4.60: PromoDescuentos presume
    # vigencia/actualizacion por cupon; aqui la frescura que
    # viaja es el conteo real de la seleccion verificado en
    # 7 dias, solo con fechas parseables y today dado.
    if today:
        en7 = verificadas_7d(picks, today)
        # Loop 29 dic 2026 07:53 v3.4.62, idea ronda 05:53:
        # PromoDescuentos presume «actualizado hoy»; aqui solo
        # viaja el conteo con fecha de verificacion igual a hoy.
        hoy_n = picks_hoy(picks, today)
        if hoy_n:
            hooks.append(f"{hoy_n} verificada{'s' if hoy_n != 1 else ''} hoy")
        if en7:
            hooks.append(f"{en7} verificada{'s' if en7 != 1 else ''}"
                         " en 7 días")
        # Loop 30 dic 2026 07:53 v3.5.5: misma funcion que intro.
        tiendas7, detalle = tiendas_revisadas_7d(picks, today)
        if tiendas7 >= 2:
            hooks.append(f"{tiendas7} tiendas con precio revisado"
                         f" en 7 días{detalle}")
    if precios:
        # Loop 31 dic 2026 01:53 v3.6.6: el WhatsApp suma el
        # techo del rango (misma funcion que la intro) solo con
        # >=2 precios distintos; con uno solo queda «desde».
        hooks.append(f"desde MX${min(precios):,.2f}"
                     + (f" hasta MX${_rango[1]:,.2f}" if _rango else ""))
        # Loop 29 dic 2026 17:53 v3.4.68, idea ronda 15:53:
        # PromoDescuentos nombra el producto concreto en su
        # gancho de presupuesto; aqui la mas barata viaja con
        # nombre en el WhatsApp solo con precio real y solo si
        # no va ya entre los 3 nombres listados al final.
        barata = mas_barata(picks)
        if barata and barata not in picks[:3]:
            # Loop 29 dic 2026 21:53 v3.4.70, idea ronda 19:53:
            # la tienda de la mas barata (ya en la intro) viaja
            # tambien en el WhatsApp solo con store registrado,
            # para decidir envio sin abrir el link.
            tienda_txt = f" en {barata['store']}" if barata.get("store") else ""
            hooks.append(f"la más barata: {barata['name']} "
                         f"MX${barata['price']:,.2f}{tienda_txt}")
    if en_min:
        hooks.append(f"{en_min} en su mínimo observado")
    if bajo500:
        hooks.append(f"{bajo500} por menos de MX$500")
    # Loop 29 dic 2026 09:53 v3.4.64, idea ronda 07:53:
    # PromoDescuentos presume el ahorro en pesos; aqui solo viaja
    # la suma real savingVsMax (contra el maximo observado del
    # historial, >=5 obs/>=7 dias en _col_items) de la seleccion,
    # solo con >=2 picks con ahorro registrado mayor a cero.
    ahorro = ahorro_conjunto(picks)
    if ahorro is not None:
        hooks.append(f"ahorro conjunto MX${ahorro:,.2f} contra "
                     "el máximo observado de su historial")
    # Loop 29 dic 2026 05:53 v3.4.61: PromoDescuentos presume
    # variedad de tiendas/categorias en su feed; aqui esa
    # diversidad real de la seleccion viaja en el WhatsApp,
    # solo con categoria y tienda registradas en picks.
    cats, tiendas = diversidad(picks)
    if cats >= 2 and tiendas:
        hooks.append(f"{cats} categorías en {tiendas} "
                     f"{'tienda' if tiendas == 1 else 'tiendas'}")
    min_txt = (f" ({', '.join(hooks)})" if hooks else "")
    return ("Las gangas verificadas de hoy en Gangaka" + min_txt + ": "
            + "; ".join(f'{c["name"]} MX${c["price"]:,.2f}'
                        for c in picks[:3])
            + f" — https://{domain}/hoy/"
              "?utm_source=whatsapp&utm_medium=share&utm_campaign=hoy")


def coupon_store_quick_html(store_name: str, coupons: list) -> str:
    """«En corto» del hub de cupones por tienda (loop 28 dic 2026
    07:53, competencia PromoDescuentos: «X ofertas activas» y
    «termina en N días» por tienda). Aquí el conteo y la revisión
    salen de los cupones registrados de ESA tienda y «termina en»
    solo nace de una vigencia valid_until registrada; sin vigencia
    se dice que no está confirmada, nunca se inventa urgencia ni
    «usado hace X» sin medición real de clics."""
    active = active_coupons(coupons)
    if not active:
        return ""
    latest = max((c["source_date"] for c in active if c.get("source_date")),
                 default="")
    sin_fecha = sum(1 for c in active if not c.get("valid_until"))
    try:
        hoy = date.fromisoformat(hoy_mexico())
        dias = [(date.fromisoformat(c["valid_until"]) - hoy).days
                for c in active if c.get("valid_until")]
        dias = [d for d in dias if d >= 0]
    except ValueError:
        dias = []
    if dias:
        d = min(dias)
        vigencia = ("la próxima vigencia registrada termina hoy"
                    if d == 0 else
                    f"la próxima vigencia registrada termina en {d} "
                    f"{'día' if d == 1 else 'días'}")
    elif sin_fecha:
        vigencia = (f"{sin_fecha} sin vigencia confirmada por la tienda"
                    if sin_fecha > 1 else
                    "1 sin vigencia confirmada por la tienda")
    else:
        vigencia = "vigencia registrada en cada tarjeta"
    n = len(active)
    return ('<p class="section-note"><strong>En corto:</strong> '
            f'{n} {"promo listada" if n == 1 else "promos listadas"} de '
            f'{html.escape(store_name)}'
            + (f", revisión más reciente el {latest}" if latest else "")
            + f"; {vigencia}. Confirma el descuento en checkout antes "
            'de pagar. <a href="/hoy/?utm_source=cupones-tienda'
            '&amp;utm_medium=en-corto">Ver gangas de hoy</a>.</p>')


def coupon_effective_html(coupon: dict) -> str:
    """Ahorro efectivo en la compra minima (loop 27 dic 2026 15:53,
    v3.4.42; PromoDescuentos compara el % real): monto fijo -> % real
    sobre el minimo; % con tope -> monto que da en el minimo. Solo
    aritmetica de condiciones registradas, sin prometer aplicacion."""
    minimo = coupon.get("min_purchase")
    if not minimo:
        return ""
    cur = coupon.get("currency", "MXN")
    if coupon.get("discount_amount") is not None:
        pct = 100 * coupon["discount_amount"] / minimo
        return (f'<p class="coupon-note">En la compra mínima eso es '
                f'<strong>{pct:g}% real</strong> de ahorro si aplica '
                f'en checkout.</p>')
    if coupon.get("discount_percent") is not None:
        monto = minimo * coupon["discount_percent"] / 100
        if coupon.get("discount_cap") is not None:
            monto = min(monto, coupon["discount_cap"])
        return (f'<p class="coupon-note">En la compra mínima daría '
                f'<strong>{format_money(monto, cur)}</strong> si aplica '
                f'en checkout.</p>')
    return ""


def coupons_list_html(coupons: list, stores_by_id: dict, products_by_id: dict) -> str:
    """Lista de cupones vigentes (P0-8) con tienda, descuento, vigencia,
    verificación y productos de origen."""
    today = hoy_mexico()
    # Loop 26 dic ronda 07:53: Gangometro lista por «hasta el»;
    # aqui vencimiento verificado mas cercano primero y sin fecha
    # al final (por revision reciente), sin inventar vigencia.
    def _coupon_order(c):
        vu = c.get("valid_until")
        return (0, vu, "") if vu else (1, "", c["source_date"])
    active = sorted(active_coupons(coupons, today), key=_coupon_order)
    # sin fecha: revision mas reciente primero dentro de su grupo
    dated = [c for c in active if c.get("valid_until")]
    undated = sorted((c for c in active if not c.get("valid_until")),
                     key=lambda c: c["source_date"], reverse=True)
    active = dated + undated
    if not active:
        return ('<p class="empty-state"><strong>Sin cupones activos ahora mismo</strong>'
                "No hay cupones verificados vigentes. Cuando se verifique uno "
                "nuevo, aparece aquí.</p>")
    items = []
    for c in active:
        store = stores_by_id.get(c["store"], {})
        code_html = (
            f'<code class="coupon-code">{html.escape(c["code"])}</code>'
            f' <button type="button" class="coupon-copy-btn" '
            f'data-copy-code="{html.escape(c["code"], quote=True)}">Copiar código</button>'
            '<span class="sr-only" role="status" data-copy-status></span>'
            if c.get("code")
            else '<span class="coupon-code coupon-code--none">Promoción sin código</span>')
        sources = " · ".join(
            f'<a href="/producto/{pid}/">{html.escape(products_by_id[pid]["name"])}</a>'
            for pid in c["source_products"] if pid in products_by_id)
        # G01: cupón con descuento pero sin mínimo confirmado — se avisa
        # que no entra en la calculadora (no se puede aplicar a ciegas).
        no_min = ((c.get("discount_amount") is not None
                   or c.get("discount_percent") is not None)
                  and c.get("min_purchase") is None)
        min_note = (
            '<p class="coupon-note coupon-note--warn">Este código no entra '
            "en la calculadora: la tienda no publica su compra mínima. "
            "Verifica en checkout cuánto descuenta antes de pagar.</p>"
            if no_min else ""
        )
        # ¿Te funcionó? (loop 20 dic, Astra 6.3): voto local-first sin
        # cuenta; un «No» marca en este navegador que urge reverificar.
        # Fallback honesto: con el sello de verificación vencido (>14
        # días) no se promete vigencia; se ofrece la selección
        # verificada reciente en vez de dejar al visitante en un callejón.
        try:
            seal_expired = (date.fromisoformat(today)
                            - date.fromisoformat(c["source_date"])).days > 14
        except (KeyError, ValueError):
            seal_expired = False
        fallback_html = (
            '<p class="coupon-fallback">Mientras lo reverificamos: '
            '<a href="/hoy/?utm_source=cupones&utm_medium=sello-vencido">'
            "ver gangas verificadas recientes</a></p>"
            if seal_expired else "")
        vote_html = (
            f'<p class="coupon-vote" data-coupon-vote="{html.escape(c["id"], quote=True)}">'
            "<span>¿Te funcionó?</span> "
            '<button type="button" data-vote="si">Sí</button> '
            '<button type="button" data-vote="no">No</button> '
            '<span class="coupon-vote-status" role="status"></span></p>')
        store_name = html.escape(store.get("name", c["store"]), quote=True)
        valid_until = c.get("valid_until")
        # Loop 26 dic ronda 05:53: PromoDescuentos muestra «Valido
        # hasta» por cupon; aqui la cuenta regresiva solo nace de una
        # vigencia verificada en tienda, nunca se inventa urgencia.
        if valid_until:
            try:
                dias = (date.fromisoformat(valid_until)
                        - date.fromisoformat(today)).days
            except ValueError:
                dias = None
            vence = (" · vence hoy" if dias == 0 else
                     " · vence mañana" if dias == 1 else
                     f" · vence en {dias} días" if dias and dias > 1 else "")
            validity = (f'Hasta el <time datetime="{valid_until}">'
                        f'{format_date_es(valid_until)}</time>{vence}')
        else:
            # Loop 27 dic 2026 05:53: PromoDescuentos da vigencia por
            # cupon; sin fecha de tienda no inventamos una, pero si
            # decimos cuando la retiramos nosotros (revision + 31 dias,
            # active_coupons la deja de mostrar) si no se reverifica.
            try:
                retira = (date.fromisoformat(c["source_date"])
                          + timedelta(days=31)).isoformat()
                validity = ("Sin fecha confirmada: no la damos por vigente"
                            f' · la retiramos el <time datetime="{retira}">'
                            f'{format_date_es(retira)}</time> '
                            "si no se reverifica")
            except (KeyError, ValueError):
                validity = "Sin fecha confirmada: no la damos por vigente"
        minimum = (
            f'<p class="coupon-discount">Compra mínima: '
            f'{format_money(c["min_purchase"], c.get("currency", "MXN"))}</p>'
            if c.get("min_purchase") else ""
        )
        valid_note = (f'<p class="coupon-note">{html.escape(c["valid_note"])}</p>'
                      if c.get("valid_note") else "")
        # Retiro en el navegador (1 ene 2027): la pagina es estatica y
        # si no hay rebuild el dia del retiro, la tarjeta seguiria
        # mostrandose como vigente; el JS la oculta desde esta fecha
        # (valid_until+1 o revision+31, misma regla que active_coupons).
        try:
            retires = ((date.fromisoformat(valid_until) + timedelta(days=1))
                       if valid_until else
                       date.fromisoformat(c["source_date"]) + timedelta(days=31)
                       ).isoformat()
        except (KeyError, ValueError):
            retires = ""
        items.append(
            f'<article class="coupon-card" data-coupon-store-name="{store_name}" '
            f'data-coupon-until="{valid_until or ""}" '
            f'data-coupon-retires="{retires}">'
            f'<p class="eyebrow">{store_name} · '
            f'{VERIFIED_IN_LABELS[c["verified_in"]]}</p>'
            f"<h3>{html.escape(c['title'])}</h3>"
            f'<div class="coupon-code-row">{code_html}</div>'
            f"{coupon_seal_html(c, detail=False) if c.get('verified_in') == 'checkout' else ''}"
            f'{minimum}{coupon_effective_html(c)}<p class="coupon-valid">{validity}</p>'
            f'{coupon_freshness_html(c, today)}'
            '<details class="coupon-evidence"><summary>Condiciones y fuentes</summary>'
            + (f'<p class="coupon-note">{html.escape(coupon_discount_text(c))}</p>'
               if c.get("discount_amount") is not None or c.get("discount_percent") is not None else "")
            + f'{valid_note}{min_note}'
            f'<p class="coupon-note">{html.escape(c.get("note") or "")}</p>'
            f'<p class="coupon-source">Verificado el {html.escape(c["source_date"])} en: {sources}</p>'
            '</details>'
            f"{fallback_html}{vote_html}{coupon_bought_html(products_by_id, stores_by_id)}{coupon_store_html(c, products_by_id, stores_by_id)}"
            "</article>"
        )
    return '<div class="coupon-grid">' + "".join(items) + "</div>"


def coupon_store_nav_html(coupons: list, stores_by_id: dict) -> str:
    """Enlaces a hubs por tienda solo si el hub se genera (cupones
    activos); sin activos el enlace seria roto (2 ene 2027: los 4 de
    Mercado Libre retiraron y /cupones/mercadolibre/ dejo de existir)."""
    links = []
    for store_id, slug in (("mercadolibre-mx", "mercadolibre"),
                           ("aliexpress", "aliexpress")):
        if any(c["store"] == store_id for c in active_coupons(coupons)):
            name = stores_by_id.get(store_id, {}).get("name", store_id)
            links.append(f'<a href="/cupones/{slug}/">{html.escape(name)} '
                         '<span class="out-arrow" aria-hidden="true"></span></a>')
    return "".join(links)

def expired_coupons_html(coupons: list, stores_by_id: dict,
                         today: str | None = None) -> str:
    """Cupones expirados recientes (loop 27 dic 2026 21:53,
    PromoDescuentos separa expirados): captura la busqueda «cupon X»
    sin presentarlos como vigentes. Sin codigo copiable, max 8,
    solo expirados/retirados en los ultimos 60 dias; salida a /hoy/."""
    today = today or hoy_mexico()
    try:
        hoy = date.fromisoformat(today)
    except ValueError:
        return ""
    expired = []
    for c in coupons:
        if c.get("valid_until"):
            try:
                delta = (hoy - date.fromisoformat(c["valid_until"])).days
            except ValueError:
                continue
            if 0 < delta <= 60:
                expired.append((c["valid_until"], c))
        else:
            try:
                retira = date.fromisoformat(c["source_date"]) + timedelta(days=31)
            except (KeyError, ValueError):
                continue
            if 0 < (hoy - retira).days <= 60:
                expired.append((retira.isoformat(), c))
    if not expired:
        return ""
    expired.sort(key=lambda x: x[0], reverse=True)
    items = "".join(
        f'<li><strong>{html.escape(c["title"])}</strong> · '
        f'{html.escape(stores_by_id.get(c["store"], {}).get("name", c["store"]))}'
        f' — expiró el {format_date_es(fecha)}; ya no lo damos por vigente.</li>'
        for fecha, c in expired[:8])
    return ('<section class="container section-block" '
            'aria-labelledby="titulo-cupones-expirados">'
            '<h2 id="titulo-cupones-expirados">Cupones expirados recientes</h2>'
            '<p class="section-note">Estos ya vencieron o se retiraron sin '
            'reverificar; no intentes usarlos. '
            '<a href="/hoy/?utm_source=cupones&amp;utm_medium=expirados">'
            'Ver gangas verificadas de hoy</a>.</p>'
            f'<ul>{items}</ul></section>')


def coupon_seal_html(coupon: dict, detail: bool = True) -> str:
    """Sello "Cupón verificado en checkout" (G-SELL, 3 dic 2026).

    Solo se llama con cupones con verified_in == 'checkout': la puerta
    de evidencia está en validate_coupons. En la ficha lleva el código,
    el descuento y la fecha de verificación; en la tarjeta de /cupones/
    solo la insignia (el código y el descuento ya están en la tarjeta).
    """
    badge = ('<span class="coupon-seal__badge">'
             "✓ Cupón verificado en checkout</span>")
    if not detail:
        return f'<p class="coupon-seal coupon-seal--card">{badge}</p>'
    code = html.escape(coupon.get("code") or coupon["id"])
    return (
        '<p class="coupon-seal">'
        f"{badge} "
        f'<code class="coupon-seal__code">{code}</code> '
        f"{html.escape(coupon_discount_text(coupon))} · "
        f"verificado el {format_date_es(coupon['source_date'])} · "
        "sello válido hasta el "
        f"{format_date_es((date.fromisoformat(coupon['source_date']) + timedelta(days=14)).isoformat())}</p>"
    )


def coupons_for_product(coupons: list, product_id: str,
                        today: str | None = None) -> list:
    """Cupones vigentes verificados en checkout para un producto."""
    return [c for c in active_coupons(coupons, today)
            if c.get("verified_in") == "checkout"
            and product_id in (c.get("source_products") or [])]


def product_coupon_seal_html(product: dict, coupons: list) -> str:
    """Sello(s) de cupón verificado en la ficha, junto a la caja de compra.

    Vacío si ningún cupón verificado en checkout aplica a este producto.
    """
    seals = [coupon_seal_html(c)
             for c in coupons_for_product(coupons, product["id"])]
    return "".join(seals)


def validate_events(data: dict) -> None:
    """Eventos y MSI (G-EVENT): cada evento tiene id único, fechas válidas
    (fin >= inicio cuando hay fin) y fuente documentada — sin fuente no
    se publica, para no inventar fechas. Cada fila MSI tiene fuente."""
    if not isinstance(data, dict):
        raise ValueError("events.json debe ser un objeto")
    events = data.get("events")
    if not isinstance(events, list):
        raise ValueError("events.json: events debe ser una lista")
    seen = set()
    for e in events:
        eid = e.get("id", "")
        if not SLUG_RE.match(eid or ""):
            raise ValueError(f"evento con id inválido: {eid!r}")
        if eid in seen:
            raise ValueError(f"id de evento duplicado: {eid}")
        seen.add(eid)
        if e.get("tienda") not in ("aliexpress", "mercadolibre-mx", "amazon-mx"):
            raise ValueError(f"{eid}: tienda inexistente: {e.get('tienda')!r}")
        if not is_valid_date(e.get("fecha_inicio")):
            raise ValueError(f"{eid}: fecha_inicio inválida")
        fin = e.get("fecha_fin")
        if fin is not None:
            if not is_valid_date(fin):
                raise ValueError(f"{eid}: fecha_fin inválida")
            if fin < e["fecha_inicio"]:
                raise ValueError(f"{eid}: fecha_fin anterior a fecha_inicio")
        if not (e.get("fuente") or "").strip():
            raise ValueError(f"{eid}: evento sin fuente documentada")
    msi = data.get("msi")
    if not isinstance(msi, list) or not msi:
        raise ValueError("events.json: msi debe ser una lista no vacía")
    for m in msi:
        for field in ("banco", "tarjeta", "plazo", "nota", "fuente"):
            if not (m.get(field) or "").strip():
                raise ValueError(f"MSI sin {field}: {m.get('banco')!r}")


EVENT_STATUS_LABELS = {
    "por confirmar": "Por confirmar",
    "próximo": "Próximo",
    "en curso": "En curso",
    "termina hoy": "Termina hoy",
    "terminado": "Terminado",
}


def event_status(event: dict, today: str | None = None) -> str:
    """Estado de un evento según las fechas: por confirmar, próximo,
    en curso, termina hoy o terminado."""
    today = today or hoy_mexico()
    if event.get("por_confirmar"):
        return "por confirmar"
    inicio = event["fecha_inicio"]
    fin = event.get("fecha_fin")
    if fin is not None and fin < today:
        return "terminado"
    if fin == today:
        return "termina hoy"
    if inicio <= today and (fin is None or fin >= today):
        return "en curso"
    return "próximo"


def event_dates_text(event: dict) -> str:
    """'2026-12-07'–'2026-12-13' -> '7–13 dic 2026'; sin fin, abierto."""
    y1, m1, d1 = event["fecha_inicio"].split("-")
    fin = event.get("fecha_fin")
    if fin is None:
        return (f"Desde el {format_date_es(event['fecha_inicio'])} "
                "(todo diciembre)")
    y2, m2, d2 = fin.split("-")
    if event["fecha_inicio"] == fin:
        return format_date_es(fin)
    if y1 == y2 and m1 == m2:
        return f"{int(d1)}–{int(d2)} {MESES_ES_CORTOS[int(m1) - 1]} {y1}"
    return f"{format_date_es(event['fecha_inicio'])} – {format_date_es(fin)}"


def events_list_html(events: list, stores_by_id: dict,
                     today: str | None = None) -> str:
    """Calendario de eventos (G-EVENT): ordenados por fecha de inicio,
    con estado, tienda, fechas y fuente. Sin evento no hay tarjeta."""
    today = today or hoy_mexico()
    ordered = sorted(events, key=lambda e: e["fecha_inicio"])
    items = []
    for e in ordered:
        store = stores_by_id.get(e["tienda"], {})
        status = event_status(e, today)
        items.append(
            '<article class="coupon-card">'
            f'<p class="eyebrow">{html.escape(store.get("name", e["tienda"]))} · '
            f'{html.escape(EVENT_STATUS_LABELS[status])}</p>'
            f"<h3>{html.escape(e['nombre'])}</h3>"
            f'<p class="event-dates">{html.escape(event_dates_text(e))}</p>'
            f'<p class="event-desc">{html.escape(e["descripcion"])}</p>'
            f'<p class="coupon-source">Fuente: {html.escape(e["fuente"])}</p>'
            "</article>"
        )
    return '<div class="coupon-grid">' + "".join(items) + "</div>"


def msi_list_html(msi: list) -> str:
    """Meses sin intereses por banco con fuente documentada."""
    items = "".join(
        "<li><dl>"
        f"<dt>Banco</dt><dd>{html.escape(m['banco'])}</dd>"
        f"<dt>Tarjeta</dt><dd>{html.escape(m['tarjeta'])}</dd>"
        f"<dt>Plazo</dt><dd>{html.escape(m['plazo'])}</dd>"
        f"<dt>Nota</dt><dd>{html.escape(m['nota'])}</dd>"
        "</dl></li>"
        for m in msi
    )
    return f'<ul class="comparison-list">{items}</ul>'


def calculator_coupons(coupons: list) -> list:
    """Cupones que entran en la calculadora: descuento fijo o porcentual
    CON compra mínima confirmada.

    G01 (auditoría ChatGPT 3 dic 2026): un cupón sin mínimo confirmado
    NO entra — la calculadora lo aplicaba a cualquier precio y llegaba a
    dar $0.00. Sin mínimo no se puede saber si aplica: fuera de la
    calculadora hasta verificarlo. Los mínimos de MXBF18 ($10,000) y
    MXBF7 ($6,200) se confirmaron en checkout el 3 dic 2026 (lote 10),
    así que ya entran (G-SELL).
    El JS además bloquea el cupón si el precio no alcanza el mínimo y
    el efectivo nunca baja de 0 (Math.max)."""
    return [{
        "id": c["id"],
        "code": c.get("code"),
        "title": c["title"],
        "discount_amount": c.get("discount_amount"),
        "discount_percent": c.get("discount_percent"),
        "discount_cap": c.get("discount_cap"),
        "min_purchase": c.get("min_purchase"),
    } for c in active_coupons(coupons)
        if (c.get("discount_amount") is not None
            or c.get("discount_percent") is not None)
        and c.get("min_purchase") is not None]


def calculator_options_html(coupons: list) -> str:
    options = []
    for c in calculator_coupons(coupons):
        label = c.get("code") or c["title"]
        label += f" — {coupon_discount_text(c)}"
        options.append(
            f'<option value="{html.escape(c["id"], quote=True)}">'
            f"{html.escape(label)}</option>")
    return "".join(options)


def comparator_html(product: dict, stores_by_id: dict) -> str:
    """Comparador multi-tienda (P0-9): una fila por tienda del producto.

    Solo la tienda con link de referido efectivo muestra el precio
    verificado; las demás se marcan "Sin verificar": el modelo de datos
    tiene UN precio por producto y no se inventa un precio por tienda.
    Solo aparece en productos con más de una tienda (hoy, 4 de 163)."""
    stores = product.get("stores") or []
    if len(stores) < 2:
        return ""
    price = product["price"]
    if price.get("amount") is not None:
        display = format_money(price["amount"], price["currency"])
    elif price.get("min") is not None:
        display = format_range(price["min"], price["max"], price["currency"])
    else:
        display = "—"
    items = []
    verified_names = []
    for store_id in stores:
        url = (product.get("links") or {}).get(store_id)
        store = stores_by_id.get(store_id, {})
        name = store.get("name", store_id)
        purchase = ""
        store_price = "Sin verificar"
        if url:
            verified_names.append(name)
            store_price = html.escape(display)
            purchase = (
                f'<dt>Enlace</dt><dd><a href="{html.escape(url, quote=True)}" '
                'rel="sponsored nofollow noopener noreferrer" target="_blank">'
                f'Comprar en {html.escape(name)} →</a></dd>'
            )
        items.append(
            f"<li><dl><dt>Tienda</dt><dd>{html.escape(name)}</dd>"
            f"<dt>Precio</dt><dd>{store_price}</dd>{purchase}</dl></li>"
        )
    verified = " y ".join(verified_names) if verified_names else "ninguna tienda"
    return (
        '<div class="product-comparator">'
        '<p class="eyebrow">COMPARAR</p>'
        '<h2 class="product-buy-title">Comparar tiendas</h2>'
        f'<ul class="comparison-list">{"".join(items)}</ul>'
        f'<p class="comparator-note">El precio mostrado es el único precio '
        f"verificado del producto (verificado en {html.escape(verified)}). "
        "Las demás tiendas no tienen su precio verificado por separado y no "
        "se publica hasta verificarlo en la ronda diaria.</p>"
        "</div>"
    )


def vote_html(product: dict, variant: str = "detail") -> str:
    """Widget de voto comunitario (G-VOTO, 3 dic 2026).

    Dos botones, "Vale la pena" y "No tanto", con contador. Sin JS los
    botones no aparecen (hidden; main.js initVotes los muestra). Los
    conteos se cargan en vivo desde GET /api/votes y el voto propio se
    guarda en localStorage (gangaka:voto:<id>). El medidor de Valor
    editorial NO se toca: el voto lo complementa, no lo sustituye.
    """
    pid = html.escape(product["id"], quote=True)
    up_btn = (
        '<button type="button" class="vote-btn vote-btn--up" '
        'data-vote="up" aria-pressed="false">Vale la pena '
        '<span class="vote-count" data-vote-count="up">0</span></button>'
    )
    down_btn = (
        '<button type="button" class="vote-btn vote-btn--down" '
        'data-vote="down" aria-pressed="false">No tanto '
        '<span class="vote-count" data-vote-count="down">0</span></button>'
    )
    if variant == "card":
        return (
            f'<div class="vote-box vote-box--card" data-vote-box '
            f'data-product-id="{pid}" hidden>'
            f"{up_btn}{down_btn}</div>"
        )
    return (
        f'<div class="vote-box" data-vote-box data-product-id="{pid}" hidden>'
        '<p class="eyebrow">¿VALE LA PENA?</p>'
        "<p>¿Esta oferta vale la pena? Tu voto ayuda a otros a decidir.</p>"
        '<div class="vote-buttons">'
        f"{up_btn}{down_btn}</div>"
        "<p class=\"vote-note\">Voto anónimo: se guarda solo en tu "
        "navegador, sin cuenta ni correo.</p>"
        "</div>"
    )


REPORT_TYPES = (
    ("agotado", "Agotado"),
    ("precio", "El precio cambió"),
    ("enlace", "Enlace roto"),
    ("producto", "Producto equivocado"),
    ("otro", "Otro"),
)

# Tiendas vivas para el envío de ofertas (G-USER): solo las dos con
# productos verificados y publicables. Sin "Otra": una propuesta de
# otra tienda no se podría publicar.
SUBMIT_STORES = (
    ("aliexpress", "AliExpress"),
    ("mercadolibre-mx", "Mercado Libre"),
)


def submit_offer_form_html(site: dict) -> str:
    """Formulario de envío de ofertas por usuarios (G-USER, 3 dic 2026).

    Nombre, enlace, precio visto y tienda (solo las dos vivas).
    Al enviar, main.js (initSubmitOffer) abre el correo del visitante
    con el mensaje ya escrito (mailto a contacto@gangaka.com). Sin
    backend y sin publicación automática: la propia página lo dice.
    Sin JS el formulario no aparece (hidden; initSubmitOffer lo
    muestra) y queda el enlace mailto de la página.
    """
    email = html.escape(site["contact_email"], quote=True)
    options = "".join(
        f'<option value="{value}">{label}</option>'
        for value, label in SUBMIT_STORES
    )
    return (
        '<div class="submit-box" data-submit-box '
        f'data-contact-email="{email}" hidden>'
        "<p class=\"eyebrow\">TU GANGA EN 30 SEGUNDOS</p>"
        "<p>Cuéntanos qué encontraste. Lo revisamos con cariño y, si es real, sale en Gangaka.</p>"
        "<p style=\"display:none\">"
        "reglas del sitio antes de publicar nada.</p>"
        '<label class="submit-field">Nombre del producto'
        '<input type="text" data-submit-name required '
        'placeholder="Ej.: Soundcore Space Q45"></label>'
        '<label class="submit-field">Enlace de la tienda'
        '<input type="url" data-submit-link required '
        'placeholder="https://..."></label>'
        '<label class="submit-field">Precio que viste'
        '<input type="text" data-submit-price required '
        'placeholder="Ej.: $1,299 MXN"></label>'
        '<label class="submit-field">Tienda'
        f'<select data-submit-store>{options}</select></label>'
        '<label class="submit-field">Comentario (opcional)'
        '<textarea data-submit-comment rows="2" '
        'placeholder="Ej.: solo queda 1 en stock"></textarea></label>'
        '<button type="button" class="button button--primary" '
        "data-submit-send>🚀 Mandar mi ganga</button>"
        '<p class="submit-hint" data-submit-hint hidden>'
        "Completa nombre, enlace, precio y tienda antes de enviar.</p>"
        '<p class="submit-note">Esto abre tu correo con el mensaje listo. '
        "No es un sistema de tickets ni una publicación automática: cada "
        "propuesta se revisa a mano y solo se publica si cumple las "
        "reglas del sitio.</p>"
        "</div>"
    )


def alive_check_html(product: dict, site: dict) -> str:
    """¿Sigue viva? (loop 20 dic): un toque local-first bajo Dónde
    comprar. Sin backend ni conteos inventados: el voto vive solo en
    este navegador; un «Ya no» deriva al reporte por correo ya
    existente para priorizar la reverificación. Solo precio verificado."""
    if product["price"].get("status") != "verified":
        return ""
    pid = html.escape(product["id"], quote=True)
    href = ("mailto:" + site["contact_email"] + "?subject="
            + urllib.parse.quote(f"Ya no está a ese precio: {product['id']}"))
    return (
        f'<p class="coupon-vote alive-check" data-alive-check="{pid}">'
        "<span>¿Sigue viva a este precio?</span> "
        '<button type="button" data-alive="si" aria-pressed="false">Sí</button> '
        '<button type="button" data-alive="no" aria-pressed="false">Ya no</button> '
        '<span class="coupon-vote-status" role="status"></span> '
        f'<a data-alive-report aria-label="Reportar cambio de precio por correo electrónico" '
        f'href="{html.escape(href, quote=True)}" hidden>'
        "Reportar cambio de precio</a>"
        '<span class="alive-help">Tu voto queda en este navegador; '
        "el correo evita datos personales y no garantiza respuesta.</span></p>"
    )


def report_form_html(product: dict, site: dict) -> str:
    """Reporte estructurado de problemas (G-REPORT, 3 dic 2026).

    Sustituye el mailto genérico por un formulario: tipo de problema,
    producto ya rellenado y comentario opcional. Al enviar, main.js
    (initReport) abre el correo del visitante con el mensaje ya
    escrito (mailto a contacto@gangaka.com). Sin backend y sin
    sistema de tickets: la propia ficha lo dice. Sin JS el formulario
    no aparece (hidden; initReport lo muestra) y queda el enlace
    mailto de siempre como respaldo.
    """
    pid = html.escape(product["id"], quote=True)
    name = html.escape(product["name"], quote=True)
    email = html.escape(site["contact_email"], quote=True)
    amount = current_amount(product)
    price = (
        format_money(amount, product["price"]["currency"])
        if amount is not None
        else "sin precio publicado"
    )
    radios = "".join(
        '<label class="report-type">'
        f'<input type="radio" name="report-type-{pid}" value="{value}"> '
        f"{label}</label>"
        for value, label in REPORT_TYPES
    )
    return (
        f'<div class="report-box" data-report-box data-product-id="{pid}" '
        f'data-product-name="{name}" data-product-price="{price}" '
        f'data-contact-email="{email}" hidden>'
        "<p class=\"eyebrow\">REPORTAR UN PROBLEMA</p>"
        "<p>¿La oferta ya no existe, cambió el precio o algo está mal? "
        "Elige qué pasó y se abre tu correo con el mensaje ya escrito.</p>"
        '<fieldset class="report-types"><legend>¿Qué pasó?</legend>'
        f"{radios}</fieldset>"
        '<label class="report-comment-label">Comentario (opcional)'
        '<textarea data-report-comment rows="2" '
        'placeholder="Ej.: en la tienda ya cuesta $2,499"></textarea></label>'
        '<button type="button" class="button button--primary" '
        "data-report-send>🚀 Mandar mi ganga</button>"
        '<p class="report-hint" data-report-hint hidden>'
        "Elige qué pasó antes de enviar.</p>"
        '<p class="report-note">Esto abre tu correo con el mensaje listo. '
        "No es un sistema de tickets: el aviso llega por correo a Gangaka "
        "y prioriza la re-verificación de la oferta.</p>"
        "</div>"
    )


def share_html(text: str, path: str, domain: str = "gangaka.com",
               card_html: str = "") -> str:
    """Bloque para compartir la página: WhatsApp/Telegram/Facebook/X/copiar (19 dic).

    Distribución medible: la URL compartida lleva UTM de origen y apunta
    a la ficha/post de Gangaka, nunca directo al enlace de afiliado.
    Es compartir por el lector, no un canal de alertas de Gangaka.
    """
    def target(source: str) -> str:
        sep = "&" if "?" in path else "?"
        return (f"https://{domain}{path}{sep}utm_source={source}"
                "&utm_medium=share&utm_campaign=compartir")
    wa = "https://wa.me/?text=" + urllib.parse.quote(
        f"{text} {target('whatsapp')}", safe="")
    tg = ("https://t.me/share/url?url="
          + urllib.parse.quote(target("telegram"), safe="")
          + "&text=" + urllib.parse.quote(text, safe=""))
    # 19 dic: Facebook (grupos de ofertas MX), X por web intent (no
    # depende de la cuenta propia) y copiar enlace (cero fricción).
    # Pinterest NO: la oferta caduca y el pin circularía vencido.
    fb = ("https://www.facebook.com/sharer/sharer.php?u="
          + urllib.parse.quote(target("facebook"), safe=""))
    x = ("https://twitter.com/intent/tweet?text="
         + urllib.parse.quote(text, safe="")
         + "&url=" + urllib.parse.quote(target("x"), safe=""))
    copy_url = target("copy_link")
    return ''  # compartir ahora son 2 iconos sobre la foto (21 dic)
    return (
        '<div class="follow-box">'
        '<p class="eyebrow">PÁSALE LA OFERTA A ALGUIEN</p>'
        "<p>Si conoces a alguien que ande buscando esto, mándale la "
        "ficha con el precio verificado y su fecha, no solo el precio "
        "de la tienda.</p>"
        f'<p class="share-links"><a href="{html.escape(wa, quote=True)}" target="_blank" '
        'rel="noopener">Compartir por WhatsApp</a> · '
        f'<a href="{html.escape(tg, quote=True)}" target="_blank" '
        'rel="noopener">Compartir por Telegram</a> · '
        f'<a href="{html.escape(fb, quote=True)}" target="_blank" '
        'rel="noopener" aria-label="Compartir esta oferta en Facebook">'
        "Facebook</a> · "
        f'<a href="{html.escape(x, quote=True)}" target="_blank" '
        'rel="noopener" aria-label="Compartir esta oferta en X">X</a> · '
        f'<button type="button" data-copy-link="{html.escape(copy_url, quote=True)}" '
        'aria-live="polite">Copiar enlace</button></p>'
        + card_html +
        "</div>"
    )


def share_card_html(product: dict, stores_by_id: dict,
                    today: str | None = None) -> str:
    """Tarjeta compartible canvas 9:16/1:1 (loop 20 dic 2026, Gemini
    Helio Alto + Astra 6.3 Light): imagen tipográfica generada en el
    navegador (sin foto ni logo de tienda: derechos y aval implícito)
    con precio MXN verificado, tienda, fecha de verificación y
    «Confirma vigencia en gangaka.com». Solo con verificación MXN de
    hace <=30 días; sin precio/tienda/fecha el botón no existe, para
    no circular un precio congelado viejo. Sin afiliado en la imagen."""
    price = product.get("price") or {}
    if price.get("status") != "verified" or price.get("currency") != "MXN":
        return ""
    amount = price.get("amount")
    desde = ""
    if amount is None:
        amount = price.get("min")
        desde = "desde "
    source_date = price.get("source_date") or ""
    store_id = first_linked_store(product)
    store_name = (stores_by_id.get(store_id) or {}).get("name", "")
    if amount is None or not store_name or not source_date:
        return ""
    try:
        verified = date.fromisoformat(source_date)
        ref = date.fromisoformat(today or hoy_mexico())
    except ValueError:
        return ""
    if not (0 <= (ref - verified).days <= 30):
        return ""
    price_label = f"{desde}MX${amount:,.2f}".removesuffix(".00")
    date_label = (f"{verified.day} {MESES_ES_CORTOS[verified.month - 1]} "
                  f"{verified.year}")
    return (
        '<div class="share-card" data-share-card '
        f'data-name="{html.escape(product["name"], quote=True)}" '
        f'data-price="{html.escape(price_label, quote=True)}" '
        f'data-store="{html.escape(store_name, quote=True)}" '
        f'data-date="{html.escape(date_label, quote=True)}" '
        f'data-path="/producto/{html.escape(product["id"], quote=True)}/">'
        '<button type="button" class="follow-button" data-share-card-btn '
        'aria-expanded="false">Compartir tarjeta</button> '
        '<span data-share-card-opts hidden>'
        '<button type="button" class="follow-button" '
        'data-share-format="9:16">Historia 9:16</button> '
        '<button type="button" class="follow-button" '
        'data-share-format="1:1">Cuadrada 1:1</button></span> '
        '<span class="follow-honest" data-share-card-status '
        'aria-live="polite"></span></div>'
    )


def follow_html(product: dict) -> str:
    """CTA de seguimiento local (P0-6 parcial): guarda el producto en el
    localStorage del navegador y lo muestra en /seguimientos/.

    El canal de Telegram (t.me/gangakaoficial, en vivo 22 dic) publica
    avisos generales; NUNCA se prometen alertas personalizadas por
    Telegram ni correo: el objetivo es local, ver docs/ALERTAS.md.
    """
    amount = current_amount(product)
    if amount is None:
        return ""
    # Precio objetivo local-first (19 dic 23:42, Gemini/Astra): precargado
    # ~10% abajo, editable; se guarda solo en el navegador y se compara
    # en /seguimientos/. Nunca "te avisaremos" a ti: Telegram es general.
    target_default = int(round(amount * 0.9))
    return (
        '<div class="follow-box" data-follow-box>'
        '<p class="eyebrow">AVÍSAME SI BAJA</p>'
        "<p>¿Esperas a que baje? Guarda tu precio ideal y revísalo en "
        '<a href="/seguimientos/">Mis seguimientos</a>.</p>'
        '<div class="calculator-field follow-target">'
        '<label for="follow-target">Precio objetivo (MXN)</label>'
        f'<input type="number" id="follow-target" data-follow-target '
        f'min="1" step="1" inputmode="numeric" value="{target_default}">'
        "</div>"

        '<button type="button" class="follow-button" data-follow-button '
        f'data-product-id="{html.escape(product["id"], quote=True)}" '
        f'data-product-price="{amount}">Guardar objetivo</button>'
        '<p class="follow-honest">¿Quieres los avisos generales del día? '
        'Únete a <a href="https://t.me/gangakaoficial" target="_blank" '
        'rel="noopener">Telegram</a>; tu precio objetivo sigue siendo '
        "local, solo en este navegador.</p>"
        "</div>"
    )


def parse_rating(note: str | None) -> tuple[float | None, int | None]:
    """Extrae (ratingValue, reviewCount) de la nota verificada.

    La nota trae el rating del listing verificado, p. ej. "4.9/5
    (3,980 opiniones" o "5.0/5 (solo 14 opiniones — base delgada)".
    Solo se devuelve el par cuando AMBOS datos están presentes y son
    válidos (1 ≤ rating ≤ 5, conteo > 0); si falta el conteo, se devuelve
    (None, None) y el JSON-LD no lleva aggregateRating. Nunca se inventa
    un conteo ni un rating.
    """
    if not note:
        return None, None
    value = re.search(r"(\d[.,]\d)\s*/\s*5", note)
    if not value:
        return None, None
    rating = float(value.group(1).replace(",", "."))
    if not 1 <= rating <= 5:
        return None, None
    count = re.search(
        r"(?:solo\s+)?([\d.,]+)\s*(?:reseñas|opiniones|valoraciones|reviews)",
        note[value.end():],
        re.IGNORECASE,
    )
    if not count:
        return None, None
    review_count = int(count.group(1).replace(",", "").replace(".", ""))
    if review_count <= 0:
        return None, None
    return rating, review_count


def note_return_days(note: str) -> int | None:
    """Días de devolución gratis documentados en la nota verificada
    (GSC 3 dic 2026): AliExpress no tiene devolución gratis de
    plataforma — es por listado («devoluciones gratis 90 días»,
    «devolución gratis 15 días»). Sin mención: None, no se afirma nada."""
    match = re.search(
        r"devoluci[óo]n(?:es)? gratis (\d+) d[ií]as",
        note or "", re.IGNORECASE)
    return int(match.group(1)) if match else None


def shipping_rate_mxn(note: str) -> float | None:
    """Tarifa de envío documentada en la nota verificada (GSC 3 dic 2026):
    «envío estándar MX$257.64» es el costo observado; «envío gratis» es 0.
    Sin mención: None, no se afirma envío en el schema."""
    paid = re.search(
        r"env[íi]o estándar MX\$([0-9]+(?:,[0-9]{3})*\.[0-9]{2})",
        note or "", re.IGNORECASE)
    if paid:
        return float(paid.group(1).replace(",", ""))
    if re.search(r"env[íi]o gratis", note or "", re.IGNORECASE):
        return 0
    return None


def merchant_return_policy(store: dict, note: str) -> dict | None:
    """MerchantReturnPolicy honesto (GSC 3 dic 2026): la política de la
    tienda (Mercado Libre: 30 días gratis, Compra Protegida) o, sin ella,
    los días documentados en la nota del listado (AliExpress: por listado).
    Sin ninguna de las dos: None. El esquema solo admite devolución gratis
    por correo, así que ambos caminos son gratis por correo."""
    policy = (store or {}).get("merchant_policy") or {}
    days = policy.get("return_days")
    if days is None:
        days = note_return_days(note)
    if days is None:
        return None
    return {
        "@type": "MerchantReturnPolicy",
        "applicableCountry": "MX",
        "returnPolicyCategory": (
            "https://schema.org/MerchantReturnFiniteReturnWindow"
        ),
        "merchantReturnDays": days,
        "returnMethod": "https://schema.org/ReturnByMail",
        "returnFees": "https://schema.org/FreeReturn",
    }


OFFER_PRICE_MAX_AGE_DAYS = 30


def offer_price_is_recent(source_date: str | None, today: str) -> bool:
    if not is_valid_date(source_date):
        return False
    age = (date.fromisoformat(today) - date.fromisoformat(source_date)).days
    return 0 <= age <= OFFER_PRICE_MAX_AGE_DAYS


def product_jsonld(product: dict, site: dict, rates: dict,
                   stores_by_id: dict | None = None,
                   today: str | None = None) -> str:
    """JSON-LD Product solo cuando el precio está verificado.

    Cortacircuitos de frescura (loop 20 dic 2026): la Offer solo se
    declara si la verificación tiene fecha válida y ≤30 días; pasado
    ese plazo el Product queda sin oferta. El catálogo verifica precios,
    sin registro estructurado de stock: availability solo con
    verificación ≤14 días, nunca stock viejo afirmado."""
    price = product["price"]
    if price["status"] != "verified" or price["amount"] is None:
        return ""
    usd = to_usd(price["amount"], price["currency"], rates)
    note = (price.get("note") or "").strip()
    offer = {
        "@type": "Offer",
        "priceCurrency": price["currency"],
        "price": price["amount"],
        "url": f"https://{site['domain']}/producto/{product['id']}/",
    }
    # GSC 3 dic 2026 (Fichas de comerciantes): devoluciones y envío
    # solo con datos documentados — nunca inventados.
    store = (stores_by_id or {}).get(first_linked_store(product) or "", {})
    policy = merchant_return_policy(store, note)
    if policy is not None:
        offer["hasMerchantReturnPolicy"] = policy
    rate = shipping_rate_mxn(note)
    if rate is not None:
        offer["shippingDetails"] = {
            "@type": "OfferShippingDetails",
            "shippingRate": {
                "@type": "MonetaryAmount",
                "value": rate,
                "currency": price["currency"],
            },
            "shippingDestination": {
                "@type": "DefinedRegion",
                "addressCountry": "MX",
            },
        }
    fresh = offer_price_is_recent(price.get("source_date"), today or hoy_mexico())
    # GSC 27 dic 2026: falta availability en offers. Solo se declara
    # InStock con verificacion de checkout de <=14 dias (se pudo
    # comprar entonces); con 15-30 dias la oferta va sin availability,
    # nunca se afirma stock viejo.
    if offer_price_is_recent(price.get("source_date"), today or hoy_mexico()) and \
            (date.fromisoformat(today or hoy_mexico())
             - date.fromisoformat(price["source_date"])).days <= 14:
        offer["availability"] = "https://schema.org/InStock"
    data = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": product["name"],
        "url": f"https://{site['domain']}/producto/{product['id']}/",
    }
    if fresh:
        data["offers"] = offer
    # GSC 3 dic 2026: brand con la marca normalizada (G07). Sin marca
    # documentada no se pone nada — nunca se inventa un GTIN.
    label = brand_label(brand_key(product["name"]))
    if label:
        data["brand"] = {"@type": "Brand", "name": label}
    if product.get("image"):
        # Foto real del producto (1200x900): la imagen grande es la que
        # usan Google Discover y las tarjetas sociales.
        data["image"] = f"https://{site['domain']}/productos/{product['image']}"
    if note:
        data["description"] = note[:300]
    rating_value, review_count = parse_rating(note)
    if rating_value is not None and review_count is not None:
        # P1-16: aggregateRating con datos reales de la nota verificada.
        data["aggregateRating"] = {
            "@type": "AggregateRating",
            "ratingValue": rating_value,
            "reviewCount": review_count,
            "bestRating": 5,
        }
    if usd and fresh:
        data["offers"]["priceCurrency"] = price["currency"]
    return (
        '<script type="application/ld+json">'
        + json_for_html(data)
        + "</script>"
    )


def build_breadcrumb_jsonld(items: list[tuple[str, str]], domain: str) -> str:
    """JSON-LD BreadcrumbList. items: (nombre, ruta relativa).

    SEO 2 dic 2026: las migas visibles ya existían en las plantillas,
    pero sin datos estructurados; Google no las usaba en los resultados.
    """
    elements = [
        {
            "@type": "ListItem",
            "position": i,
            "name": name,
            "item": f"https://{domain}{path}",
        }
        for i, (name, path) in enumerate(items, start=1)
    ]
    data = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": elements,
    }
    return (
        '<script type="application/ld+json">'
        + json_for_html(data)
        + "</script>"
    )


def build_hoy_itemlist_jsonld(picks: list[dict], domain: str,
                              today: str | None = None,
                              name: str = "Gangas de hoy verificadas",
                              path: str = "/hoy/") -> str:
    """ItemList de /hoy/ y colecciones/kits (loop 27-28 dic):
    Product/Offer MXN solo con verificacion <=30 dias y
    availability solo <=14 dias, misma ventana honesta que
    product_jsonld (GSC availability)."""
    today = today or hoy_mexico()
    elements = []
    for i, c in enumerate(picks, start=1):
        item = {
            "@type": "Product",
            "name": c["name"],
            "url": f"https://{domain}{c['detailUrl']}",
        }
        if c.get("image"):
            img = c["image"]
            item["image"] = img if img.startswith("http") else f"https://{domain}{img}"
        if offer_price_is_recent(c.get("verified"), today):
            offer = {
                "@type": "Offer",
                "priceCurrency": "MXN",
                "price": c["price"],
                "url": f"https://{domain}{c['detailUrl']}",
            }
            if (date.fromisoformat(today)
                    - date.fromisoformat(c["verified"])).days <= 14:
                offer["availability"] = "https://schema.org/InStock"
            item["offers"] = offer
        elements.append({"@type": "ListItem", "position": i, "item": item})
    data = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": name,
        "url": f"https://{domain}{path}",
        "numberOfItems": len(elements),
        "itemListElement": elements,
    }
    return ('<script type="application/ld+json">'
            + json_for_html(data) + "</script>")


def build_coupons_itemlist_jsonld(coupons: list, stores_by_id: dict,
                                  domain: str,
                                  path: str = "/cupones/",
                                  today: str | None = None) -> str:
    """ItemList de /cupones/ y hubs por tienda (loop 28 dic 2026,
    adaptado de PromoDescuentos: declara sus ofertas activas por
    tienda). Solo cupones activos según active_coupons (los sin
    vigencia se retiran solos a los 30 días), sin código en schema
    y sin «usado hace» inventado: título y tienda, nada más."""
    active = active_coupons(coupons, today)
    if not active:
        return ""
    elements = []
    for i, c in enumerate(active, start=1):
        store_name = stores_by_id.get(c["store"], {}).get(
            "name", c["store"])
        elements.append({
            "@type": "ListItem", "position": i,
            "name": f"{c['title']} — {store_name}",
            "url": f"https://{domain}{path}",
        })
    data = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": "Cupones y promos verificadas",
        "url": f"https://{domain}{path}",
        "numberOfItems": len(elements),
        "itemListElement": elements,
    }
    return ('<script type="application/ld+json">'
            + json_for_html(data) + "</script>")


def _coupons_faq_pairs(coupons: list) -> list:
    """Pares FAQ de /cupones/ (loop 28 dic 2026, competencia
    PromoDescuentos: FAQ por tienda). Conteo y revision salen de
    active_coupons; sin vigencia inventada ni «usado hace»."""
    active = active_coupons(coupons)
    if active:
        latest = max((c.get("source_date") or "") for c in active)
        a1 = (f"Hoy listamos {len(active)} promos vistas en vivo; la "
              f"revisión más reciente es del {latest}. Confirma el "
              "descuento en checkout antes de pagar, porque una promo "
              "puede vencer sin aviso.")
    else:
        a1 = ("Hoy no hay cupones verificados vigentes. Cuando se "
              "verifique uno en tienda aparecerá aquí con su fecha.")
    return [
        ("¿Cuántos cupones verificados hay hoy?", a1),
        ("¿Por qué algunos cupones no dicen hasta cuándo valen?",
         "Porque la tienda no publica su vigencia. No inventamos una "
         "fecha: la tarjeta dice cuándo se revisó y el descuento se "
         "confirma en checkout. Los cupones sin vigencia se retiran "
         "solos a los 30 días de su revisión."),
        ("¿El precio de la ficha ya incluye el cupón?",
         "No. Los precios de las fichas no incluyen cupón; usa la "
         "calculadora de esta página para estimar el precio efectivo "
         "si el cupón aplica a tu compra."),
    ]


def coupons_faq_html(coupons: list) -> str:
    pairs = _coupons_faq_pairs(coupons)
    return ('<section class="container section-block" '
            'aria-labelledby="titulo-faq-cupones">'
            '<h2 id="titulo-faq-cupones">Preguntas frecuentes</h2>'
            + "".join(
                '<details><summary>' + html.escape(q) + '</summary>'
                '<p>' + html.escape(a) + '</p></details>'
                for q, a in pairs)
            + '<p>¿Buscas precio ya verificado? Mira '
            '<a href="/hoy/?utm_source=cupones&amp;utm_medium=faq">'
            'las gangas de hoy</a>.</p></section>')


def build_coupons_faq_jsonld(coupons: list) -> str:
    """FAQPage con el mismo texto visible de coupons_faq_html."""
    data = {
        "@context": "https://schema.org", "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q,
             "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in _coupons_faq_pairs(coupons)],
    }
    return ('<script type="application/ld+json">'
            + json_for_html(data) + "</script>")

def _cazadores_faq_pairs() -> list:
    """Pares FAQ de /cazadores/ (comunidad 29 dic 2026, texto de
    Gemini Neon Alto adaptado de PromoDescuentos: discusiones y
    espacio seguro). Solo hechos ya publicados en la página: sin
    usuarios, votos, plazos ni actividad inventada."""
    return [
        ("¿Cómo pregunto antes de comprar y qué debo mandar?",
         "Manda un correo a contacto@gangaka.com con el modelo exacto "
         "y enlace, la tienda, el vendedor y el precio total que se "
         "ve al pagar (con envío, si aparece). Incluye tu presupuesto, "
         "para qué lo vas a usar y, si dudas entre dos opciones, los "
         "dos enlaces. Contestamos con criterio editorial sin plazo "
         "fijo de respuesta, y si la duda le sirve a más gente, la "
         "retomamos en el sitio."),
        ("¿Gangaka pide datos bancarios o contraseñas?",
         "No, Gangaka nunca pide contraseñas, códigos ni datos "
         "bancarios. Tampoco se permite spam, autopromoción ni "
         "compartir datos personales por privado. Aquí la regla es "
         "clara: se discute el producto, no a la persona."),
        ("¿Cómo envío una ganga o reporto un precio mal?",
         "Si viste una ganga, puedes enviarla directo en "
         "/enviar-oferta/. Si detectas un precio o dato mal, "
         "repórtalo con el enlace o una captura. En "
         "/como-verificamos/ puedes consultar cómo verificamos "
         "cada precio."),
        ("¿Qué se publica en Telegram y WhatsApp? ¿Mandan alertas personalizadas?",
         "En Telegram (t.me/gangakaoficial) y en el canal de "
         "WhatsApp (whatsapp.com/channel/0029Vb9jcg13AzNT0kwAMI0k) "
         "publicamos solo gangas verificadas y mínimos reales; si "
         "nada califica, no publicamos. No son alertas personalizadas "
         "para la lista de cada quien."),
    ]


def cazadores_faq_html() -> str:
    pairs = _cazadores_faq_pairs()
    return ('<section class="container section-block" '
            'aria-labelledby="titulo-faq-cazadores">'
            '<h2 id="titulo-faq-cazadores">Preguntas frecuentes</h2>'
            + "".join(
                '<details><summary>' + html.escape(q) + '</summary>'
                '<p>' + html.escape(a) + '</p></details>'
                for q, a in pairs)
            + '</section>')


def build_cazadores_faq_jsonld() -> str:
    """FAQPage con el mismo texto visible de cazadores_faq_html."""
    data = {
        "@context": "https://schema.org", "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q,
             "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in _cazadores_faq_pairs()],
    }
    return ('<script type="application/ld+json">'
            + json_for_html(data) + "</script>")


def build_website_jsonld(site: dict) -> str:
    """WebSite + SearchAction (loop 17 dic 2026): la home ya busca con
    ?q= enlazable; declararlo ayuda a buscadores y a compartir búsquedas
    concretas (p. ej. /?q=audifonos) sin inventar rutas nuevas."""
    data = {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": site["site_name"],
        "url": f"https://{site['domain']}/",
        "inLanguage": site.get("language", "es-MX"),
        "potentialAction": {
            "@type": "SearchAction",
            "target": {
                "@type": "EntryPoint",
                "urlTemplate": f"https://{site['domain']}/?q={{search_term_string}}",
            },
            "query-input": "required name=search_term_string",
        },
    }
    return ('<script type="application/ld+json">'
            + json_for_html(data) + "</script>")


# --- Blog (/blog/) ---


def parse_post_file(path: Path) -> tuple[dict, str]:
    """Devuelve (frontmatter, cuerpo Markdown) de un post de data/posts/.

    El frontmatter es YAML mínimo: una clave por línea (`clave: valor`),
    con valores entre comillas, `null` o listas JSON (`tags: ["a", "b"]`).
    Mismo formato que TrabajaIA.
    """
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise ValueError("el archivo no empieza con frontmatter '---'")
    end = text.find("\n---", 4)
    if end == -1:
        raise ValueError("frontmatter sin cierre '---'")
    raw = text[4:end]
    body = text[end + 4:].lstrip("\n")
    frontmatter: dict = {}
    for line in raw.splitlines():
        if not line.strip():
            continue
        if ":" not in line:
            raise ValueError(f"línea de frontmatter sin ':': {line!r}")
        key, value = line.split(":", 1)
        key = key.strip()
        value = value.strip()
        if key in frontmatter:
            raise ValueError(f"clave de frontmatter duplicada: {key}")
        if value in ("null", "~"):
            frontmatter[key] = None
        elif value.startswith("[") and value.endswith("]"):
            try:
                frontmatter[key] = json.loads(value)
            except json.JSONDecodeError as exc:
                raise ValueError(f"lista inválida en {key}: {value!r}") from exc
        elif len(value) >= 2 and value[0] == value[-1] and value[0] in ("\"", "'"):
            frontmatter[key] = value[1:-1]
        else:
            frontmatter[key] = value
    return frontmatter, body


def render_post_markdown(md_text: str) -> str:
    """Convierte Markdown a HTML y presenta las comparativas como listas."""
    try:
        import markdown
        from markdown.treeprocessors import Treeprocessor
    except ImportError as exc:
        raise ValueError(
            "falta el paquete 'markdown' (pip install markdown) para generar el blog"
        ) from exc

    class ComparisonLists(Treeprocessor):
        def run(self, root):
            for table in root.iter("table"):
                headers = [cell.text for cell in table.findall("./thead/tr/th")]
                rows = table.findall("./tbody/tr")
                table.clear()
                table.tag = "ul"
                table.set("class", "comparison-list")
                for row in rows:
                    item = ElementTree.SubElement(table, "li")
                    fields = ElementTree.Element("dl")
                    for index, (label, cell) in enumerate(zip(headers, row), start=1):
                        cell.attrib.clear()
                        if index == 1 and not label:
                            if cell.text:
                                cell.tag = "p"
                                cell.set("class", "comparison-title")
                                item.append(cell)
                            continue
                        ElementTree.SubElement(fields, "dt").text = label or f"Columna {index}"
                        cell.tag = "dd"
                        fields.append(cell)
                    if len(fields):
                        item.append(fields)

    parser = markdown.Markdown(extensions=["tables", "toc"])
    parser.treeprocessors.register(ComparisonLists(), "comparison_lists", 25)
    rendered = parser.convert(md_text)
    def size_inline_image(match: re.Match) -> str:
        directory, filename = match.group(1, 2)
        source_dir = BLOG_IMAGES_DIR if directory == "blog-img" else PRODUCT_IMAGES_DIR
        size = jpeg_dimensions(source_dir / html.unescape(filename))
        dimensions = f' width="{size[0]}" height="{size[1]}"' if size else ""
        return f'<img loading="lazy" decoding="async"{dimensions} {match[0][5:]}'

    rendered = re.sub(r'<img [^>]*?src="/(blog-img|productos)/([^/"?]+)[^>]*>',
                      size_inline_image, rendered)
    return rendered


def editorial_disclosure(body: str) -> tuple[str, str]:
    """Coloca al cierre la divulgación que ya trae la publicación."""
    for paragraph in re.finditer(r"<p(?:\s[^>]*)?>.*?</p>", body, flags=re.S):
        text = html.unescape(re.sub(r"<[^>]+>", "", paragraph[0]))
        if not re.search(
            r"comisión\b.*?\bsin (?:un )?(?:costo|coste) (?:extra|adicional)",
            text, flags=re.I | re.S,
        ):
            continue
        before, after = body[:paragraph.start()], body[paragraph.end():]
        if before.rstrip().endswith("<blockquote>") and after.lstrip().startswith("</blockquote>"):
            before = before.rstrip().removesuffix("<blockquote>")
            after = after.lstrip().removeprefix("</blockquote>")
        return before + after, paragraph[0]
    return body, (
        '<p>Divulgación: algunos enlaces son de afiliados (Amazon MX, Mercado Libre MX, '
        'AliExpress). Si compras a través de ellos, podemos recibir una comisión sin '
        'costo extra para ti.</p>'
    )


def editorial_body(body: str, has_verdict: bool) -> tuple[str, str, str, str]:
    """Promueve secciones escritas por el autor y conserva sus anclas."""
    parts = re.split(r'(?m)(^<h2 id="[^"]+">.*?</h2>)', body)
    lead, sections = parts[0], list(zip(parts[1::2], parts[2::2]))
    summary = verdict = ""
    development = []
    links = []
    summary_link = verdict_link = None
    for index, (heading, section) in enumerate(sections, start=1):
        anchor, label = re.fullmatch(r'<h2 id="([^"]+)">(.*?)</h2>', heading).groups()
        label_text = html.unescape(re.sub(r"<[^>]+>", "", label))
        key = slugify(label_text)
        heading = heading.replace("<h2 ", '<h2 tabindex="-1" ', 1)
        legacy = f'<span id="seccion-{index}"></span>' if len(sections) >= 3 else ""
        if not summary and key in {"en-corto", "lo-esencial", "resumen"}:
            # Tras una lista breve puede continuar el desarrollo sin un H2 nuevo.
            summary_end = re.match(r"\s*<(ul|ol)>.*?^</\1>", section, flags=re.S | re.M)
            if summary_end:
                development.append(section[summary_end.end():])
                section = summary_end[0]
            summary = (f'<section class="editorial-summary" aria-labelledby="{anchor}">'
                       f'{legacy}<h2 id="{anchor}" tabindex="-1">En corto</h2>{section}</section>')
            summary_link = (anchor, "En corto")
        elif not has_verdict and not verdict and (
            key == "veredicto" or key.startswith(("veredicto-", "mi-veredicto"))
            or key == "la-cuenta-honesta"
        ):
            verdict = f'<section class="blog-verdict">{legacy}{heading}{section}</section>'
            verdict_link = (anchor, label_text)
        else:
            development.append(legacy + heading + section)
            links.append((anchor, label_text))
    links = [link for link in (verdict_link, summary_link) if link] + links
    if not summary:
        first = re.match(r"^\s*(<p>.*?</p>)", lead, flags=re.S)
        if first and "<img " not in first[1]:
            summary = ('<section class="editorial-summary" aria-labelledby="en-corto-gangaka">'
                       '<h2 id="en-corto-gangaka">En corto</h2>'
                       f'{first[1]}</section>')
            lead = lead[first.end():]
    toc = ""
    if len(links) > 1:
        items = "".join(f'<li><a href="#{anchor}">{html.escape(label)}</a></li>'
                        for anchor, label in links)
        toc = ('<nav class="editorial-toc" aria-label="Índice de la nota">'
               f'<h2>En esta nota</h2><ul>{items}</ul></nav>')
    body = lead + "".join(development)
    return summary, verdict, toc, body


YOUTUBE_RE = re.compile(
    r"^https://(?:www\.youtube\.com/watch\?v=|youtu\.be/)"
    r"([A-Za-z0-9_-]{11})(?:[?&#].*)?$")

MESES_ES = ("enero", "febrero", "marzo", "abril", "mayo", "junio",
            "julio", "agosto", "septiembre", "octubre", "noviembre",
            "diciembre")


def format_date_long(value: str) -> str:
    """2026-12-03 -> "3 de diciembre de 2026" (fecha larga en español)."""
    try:
        year, month, day = (int(part) for part in value.split("-"))
        return f"{day} de {MESES_ES[month - 1]} de {year}"
    except (ValueError, IndexError):
        return value


def post_url(post: dict) -> str:
    """URL canónica de un post: las noticias viven en /noticias/<slug>/,
    el resto del blog en /blog/<slug>/ (sección permanente, 3 dic 2026)."""
    section = "noticias" if post["type"] == "news" else "blog"
    return f"/{section}/{post['slug']}/"


def post_image_location(post: dict) -> tuple[str, str] | None:
    """Dónde vive la imagen de un post: ("blog", nombre) o
    ("productos", nombre), una foto de producto 1200x900 ya verificada."""
    image = post.get("image")
    if not isinstance(image, str) or not image:
        return None
    if post["type"] == "product":
        return None
    if (BLOG_IMAGES_DIR / image).is_file():
        return ("blog", image)
    if (PRODUCT_IMAGES_DIR / image).is_file():
        return ("productos", image)
    return None


def video_embed_html(video_id: str) -> str:
    """Video oficial del fabricante incrustado (YouTube, sin cookies)."""
    return (
        '<div class="video-embed">'
        f'<iframe src="https://www.youtube-nocookie.com/embed/{video_id}" '
        'title="Video oficial del fabricante" loading="lazy" '
        'allow="accelerometer; autoplay; clipboard-write; encrypted-media; '
        'gyroscope; picture-in-picture" allowfullscreen></iframe></div>'
    )


def load_posts(posts_dir: Path, products_by_id: dict) -> tuple[list, list, int]:
    """Carga y valida los posts de data/posts/*.md.

    Devuelve (posts ordenados por fecha descendente, errores, borradores).
    Un post con `draft: true` en el frontmatter es un borrador: se excluye
    del build sin validarlo (sirve para escribir la siguiente tanda sin
    bloquear los despliegues). Un post con puntos por revisar
    (<!-- REVISAR: -->) es un error: no se publica contenido con
    preguntas abiertas.
    """
    errors: list[str] = []
    posts: list[dict] = []
    drafts = 0
    if not posts_dir.is_dir():
        return posts, errors, drafts
    seen_slugs: set[str] = set()
    for path in sorted(posts_dir.glob("*.md")):
        label = f"posts/{path.name}"
        try:
            frontmatter, body = parse_post_file(path)
        except (OSError, ValueError) as exc:
            errors.append(f"{label}: {exc}")
            continue
        if str(frontmatter.get("draft", "")).strip().lower() == "true":
            drafts += 1
            continue
        file_errors: list[str] = []
        slug = frontmatter.get("slug")
        if not isinstance(slug, str) or not SLUG_RE.match(slug):
            file_errors.append("slug inválido o ausente")
        elif slug != path.stem:
            file_errors.append(f"el slug '{slug}' no coincide con el nombre del archivo")
        elif slug in seen_slugs:
            file_errors.append(f"slug duplicado '{slug}'")
        else:
            seen_slugs.add(slug)
        invalid_date_fields = [
            field for field in ("date", "updated")
            if not is_valid_date(frontmatter.get(field))
        ]
        for field in invalid_date_fields:
            file_errors.append(f"campo '{field}' inválido o ausente (usa AAAA-MM-DD)")
        if not invalid_date_fields and frontmatter["updated"] < frontmatter["date"]:
            file_errors.append("la fecha 'updated' es anterior a la fecha de publicación 'date'")
        post_type = frontmatter.get("type")
        if post_type not in ("product", "listicle", "news"):
            file_errors.append(
                "campo 'type' inválido (product | listicle | news)")
        product = None
        offer_products: list[dict] = []

        def _check_offer_product(pid, errors):
            """Producto del catálogo válido para una caja «Dónde comprar»:
            existe, tiene precio verificado y link de referido."""
            if not isinstance(pid, str) or pid not in products_by_id:
                errors.append(f"producto de oferta desconocido: {pid!r}")
                return None
            prod = products_by_id[pid]
            if prod["price"]["status"] != "verified":
                errors.append(
                    f"el producto {pid} no tiene precio verificado")
                return None
            if not is_publishable(prod):
                errors.append(
                    f"el producto {pid} no tiene link de referido "
                    "(no se publica)")
                return None
            return prod

        if post_type == "product":
            pid = frontmatter.get("product_id")
            if not isinstance(pid, str) or pid not in products_by_id:
                file_errors.append(f"product_id desconocido: {pid!r}")
            else:
                product = products_by_id[pid]
                if product["price"]["status"] != "verified":
                    file_errors.append(f"el producto {pid} no tiene precio verificado")
                elif not is_publishable(product):
                    file_errors.append(
                        f"el producto {pid} no tiene link de referido (no se publica)")
        elif post_type in ("listicle", "news"):
            for field in ("title", "description"):
                value = frontmatter.get(field)
                if not isinstance(value, str) or not value.strip():
                    file_errors.append(f"campo '{field}' vacío o ausente")
            if (isinstance(frontmatter.get("description"), str)
                    and len(frontmatter["description"]) > 160):
                file_errors.append("description mayor de 160 caracteres")
            # Imagen opcional (og:image + schema): en src/assets/blog/
            # (ancho >= 1200 px, para Google Discover) o en
            # src/assets/productos/ (foto de producto
            # 1200x900 ya verificada, p. ej. la portada del RG DDS).
            image = frontmatter.get("image")
            if image is not None:
                if not isinstance(image, str) or not image.strip():
                    file_errors.append("campo 'image' vacío")
                elif (BLOG_IMAGES_DIR / image).is_file():
                    if (jpeg_dimensions(BLOG_IMAGES_DIR / image)
                            or (0, 0))[0] < 1200:
                        file_errors.append(
                            "image menor de 1200 px de ancho (Discover): "
                            f"{image!r}")
                elif (PRODUCT_IMAGES_DIR / image).is_file():
                    if jpeg_dimensions(PRODUCT_IMAGES_DIR / image) != (
                            PRODUCT_IMAGE_WIDTH, PRODUCT_IMAGE_HEIGHT):
                        file_errors.append(
                            "image en src/assets/productos/ debe medir "
                            f"1200x900: {image!r}")
                else:
                    file_errors.append(
                        "image no existe en src/assets/blog/ (ni en "
                        f"src/assets/productos/): {image!r}")
            for field in ("image_alt", "image_credit"):
                value = frontmatter.get(field)
                if value is not None and (not isinstance(value, str)
                                          or not value.strip()):
                    file_errors.append(f"campo '{field}' vacío")
            if post_type == "news":
                # Video oficial del fabricante (YouTube) para incrustar.
                video = frontmatter.get("video")
                if video is not None:
                    match = (YOUTUBE_RE.match(video)
                             if isinstance(video, str) else None)
                    if not match:
                        file_errors.append(
                            "campo 'video' inválido (URL de YouTube)")
                    else:
                        frontmatter["video_id"] = match.group(1)
                # Caja «Dónde comprar»: un producto del catálogo o una
                # oferta manual con cifras verificadas, nunca ambas.
                buy_product = frontmatter.get("buy_product")
                if buy_product is not None:
                    prod = _check_offer_product(buy_product, file_errors)
                    if prod is not None:
                        offer_products.append(prod)
                offer_keys = [k for k in frontmatter
                              if k.startswith("offer_")]
                if offer_keys and buy_product is not None:
                    file_errors.append(
                        "usa 'buy_product' o la oferta manual (offer_*), "
                        "no ambas")
                if offer_keys:
                    amount = frontmatter.get("offer_amount")
                    try:
                        amount_f = (float(amount)
                                    if amount is not None else None)
                    except (TypeError, ValueError):
                        amount_f = None
                    if amount_f is None or amount_f <= 0:
                        file_errors.append(
                            "campo 'offer_amount' inválido (número > 0)")
                    else:
                        frontmatter["offer_amount_f"] = amount_f
                    list_amount = frontmatter.get("offer_list_amount")
                    if list_amount is not None:
                        try:
                            list_f = float(list_amount)
                        except (TypeError, ValueError):
                            list_f = None
                        if list_f is None or list_f <= 0:
                            file_errors.append(
                                "campo 'offer_list_amount' inválido "
                                "(número > 0)")
                        else:
                            frontmatter["offer_list_amount_f"] = list_f
                    for field in ("offer_title", "offer_store",
                                  "offer_link"):
                        value = frontmatter.get(field)
                        if (not isinstance(value, str)
                                or not value.strip()):
                            file_errors.append(
                                f"campo '{field}' vacío o ausente")
                    if not is_valid_date(frontmatter.get("offer_verified")):
                        file_errors.append(
                            "campo 'offer_verified' inválido o ausente "
                            "(usa AAAA-MM-DD)")
                    link = frontmatter.get("offer_link")
                    if (isinstance(link, str)
                            and not link.startswith("https://")):
                        file_errors.append(
                            "campo 'offer_link' inválido (URL https)")
                    currency = frontmatter.get("offer_currency")
                    if currency is not None and (
                            not isinstance(currency, str)
                            or not currency.strip()):
                        file_errors.append("campo 'offer_currency' vacío")
                    for field in ("offer_price_label", "offer_list_text",
                                  "offer_coupon", "offer_note"):
                        value = frontmatter.get(field)
                        if value is not None and (
                                not isinstance(value, str)
                                or not value.strip()):
                            file_errors.append(f"campo '{field}' vacío")
            else:
                # Guías: una caja «Dónde comprar» por modelo del catálogo.
                buy_products = frontmatter.get("buy_products")
                if buy_products is not None:
                    if not isinstance(buy_products, list):
                        file_errors.append(
                            "campo 'buy_products' inválido (lista de ids)")
                    else:
                        for pid in buy_products:
                            prod = _check_offer_product(pid, file_errors)
                            if prod is not None:
                                offer_products.append(prod)
        if not body.strip():
            file_errors.append("cuerpo vacío")
        if "<!-- REVISAR:" in body:
            file_errors.append("tiene puntos por revisar (<!-- REVISAR: -->)")
        if file_errors:
            errors.extend(f"{label}: {msg}" for msg in file_errors)
            continue
        words = len(re.findall(r"\S+", body))
        posts.append({**frontmatter, "body_html": render_post_markdown(body),
                      "product": product, "offer_products": offer_products,
                      "reading_minutes": max(1, round(words / 200))})
    posts.sort(key=lambda p: (p["date"], p["slug"]), reverse=True)
    return posts, errors, drafts


def checkout_range(product: dict) -> tuple[float, float] | None:
    """Rango de checkout verificado (AliExpress) o None."""
    price = product["price"]
    lo, hi = price.get("checkout_min"), price.get("checkout_max")
    if lo is None or hi is None:
        return None
    return (lo, hi)


def format_range(lo: float, hi: float, currency: str) -> str:
    """MX$6,612.56–7,632.56 (rango de checkout en MXN). Un solo precio
    cuando los extremos coinciden: nunca "MX$223.98–223.98"."""
    if lo == hi:
        return format_money(lo, currency)
    if currency == "MXN":
        return f"MX${lo:,.2f}–{hi:,.2f}"
    return f"{format_money(lo, currency)}–{format_money(hi, currency)}"


FREE_SHIPPING_RE = re.compile(r"env[ií]o gratis", re.IGNORECASE)
EXPIRED_COUPON_RE = re.compile(r"MXBF\d*|PJ1B7FVZ044J", re.IGNORECASE)


def door_cost(product: dict, stores_by_id: dict | None = None) -> dict:
    """Desglose verificado del costo en puerta (Top 7 auditoría Gemini).

    Costo en puerta = lo que paga el comprador puesto en su casa: precio
    de ficha + envío + impuestos − descuentos verificados en checkout.
    Solo cifras verificadas en vivo o ya registradas en products.json;
    nunca se inventan envíos, impuestos ni cupones.

    - AliExpress con rango de checkout: el total verificado ya incluye
      envío + impuestos − descuentos. Los datos no separan envío de
      impuestos, así que van juntos en una sola línea
      (checkout_max − ficha). Los descuentos son
      (checkout_max − checkout_min).
    - Mercado Libre con «envío gratis» en la nota verificada: el precio
      de publicación es el total en puerta (en ML México el precio
      publicado ya incluye IVA).
    - Sin ninguno de los dos: total None con el motivo en «sin_dato».
      «cupones_vencidos» marca los productos cuyo mínimo se logró con
      los cupones MXBF / PJ1B7FVZ044J del Cyber Monday, vencidos el
      3 dic 2026.
    """
    price = product["price"]
    note = price.get("note") or ""
    store = first_linked_store(product)
    links = product.get("links") or {}
    buy_url = links.get(store) if store else None
    item = {
        "id": product["id"],
        "name": product["name"],
        "store": store,
        "store_name": ((stores_by_id or {}).get(store) or {}).get(
            "name", store or ""),
        "buy_url": buy_url,
        "ficha": price.get("amount"),
        "currency": price.get("currency") or "MXN",
        "envio_impuestos": None,
        "descuentos": None,
        "total_min": None,
        "total_max": None,
        "fecha": price.get("source_date"),
        "cupones_vencidos": False,
        "envio_gratis": False,
        "sin_dato": None,
    }
    if price.get("status") != "verified" or item["ficha"] is None:
        item["sin_dato"] = "Precio pendiente de verificación."
        return item
    rng = checkout_range(product)
    if rng is not None:
        item["envio_impuestos"] = round(rng[1] - item["ficha"], 2)
        item["descuentos"] = round(rng[1] - rng[0], 2)
        item["total_min"], item["total_max"] = rng
        item["cupones_vencidos"] = (
            item["descuentos"] > 0
            and EXPIRED_COUPON_RE.search(note) is not None)
        return item
    if store == "mercadolibre-mx" and FREE_SHIPPING_RE.search(note):
        item["envio_impuestos"] = 0.0
        item["descuentos"] = 0.0
        item["total_min"] = item["total_max"] = item["ficha"]
        item["envio_gratis"] = True
        return item
    if store == "mercadolibre-mx":
        item["sin_dato"] = ("Envío no verificado: la nota del producto no "
                            "confirma envío gratis.")
    else:
        item["sin_dato"] = ("Sin total de checkout verificado ni envío "
                            "verificado para esta tienda.")
    return item


def post_price_display(product: dict) -> str:
    """Precio a mostrar en el post: rango de checkout si existe, si no
    el precio de ficha (único o rango)."""
    rng = checkout_range(product)
    if rng:
        return format_range(rng[0], rng[1], product["price"]["currency"])
    price = product["price"]
    if price["amount"] is not None:
        return format_money(price["amount"], price["currency"])
    return (f"{format_money(price['min'], price['currency'])}–"
            f"{format_money(price['max'], price['currency'])}")


def offer_box_html(*, title, price, store_name, verified_date,
                   buttons_html, price_label=None, list_text=None,
                   coupon_text=None, note=None, ficha_url=None):
    """Caja «Dónde comprar» (RetroHandhelds, 3 dic 2026): mejor precio en
    MXN, tienda, fecha de verificación, cupón si aplica, botones con los
    links de referido existentes y enlace a la ficha completa."""
    parts = ['<aside class="offer-box">',
             '<p class="eyebrow">DÓNDE COMPRAR</p>',
             f'<p class="offer-title">{html.escape(title)}</p>']
    price_html = f'<p class="offer-price">{html.escape(price)}'
    if price_label:
        price_html += (
            f' <span class="offer-price-label">'
            f'{html.escape(price_label)}</span>')
    price_html += '</p>'
    parts.append(price_html)
    if list_text:
        parts.append(
            f'<p class="offer-list-text">{html.escape(list_text)}</p>')
    parts.append(
        f'<p class="offer-meta">En {html.escape(store_name)} · '
        f'Precio verificado el {html.escape(verified_date)}</p>')
    if coupon_text:
        parts.append(
            f'<p class="offer-coupon">{html.escape(coupon_text)}</p>')
    if buttons_html:
        parts.append(buttons_html)
    if ficha_url:
        parts.append(
            f'<p class="offer-ficha"><a href="'
            f'{html.escape(ficha_url, quote=True)}">'
            "Ver la ficha completa con historial de precios →</a></p>")
    if note:
        parts.append(f'<p class="offer-note">{html.escape(note)}</p>')
    parts.append(
        '<p class="offer-disclosure">Enlace de afiliado: si compras desde '
        'aquí, Gangaka puede recibir una comisión sin costo extra para ti.</p>')
    parts.append('</aside>')
    return "".join(parts)


def offer_box_from_product(product: dict, stores_by_id: dict,
                           coupons: list) -> str:
    """Caja «Dónde comprar» desde un producto del catálogo."""
    store_id = first_linked_store(product)
    store = stores_by_id.get(store_id or "", {})
    store_name = store.get("name", store_id or "")
    cur = product["price"]["currency"]
    rng = checkout_range(product)
    amount = product["price"].get("amount")
    list_text = None
    if rng is not None and amount is not None:
        list_text = f"Precio de ficha: {format_money(amount, cur)}"
    coupon_text = None
    for coupon in active_coupons(coupons):
        if product["id"] in (coupon.get("source_products") or []):
            text = coupon_discount_text(coupon)
            code = coupon.get("code")
            coupon_text = f"Cupón {code}: {text}" if code else text
            break
    return offer_box_html(
        title=product["name"],
        price=post_price_display(product),
        price_label="total en checkout" if rng is not None else None,
        list_text=list_text,
        store_name=store_name,
        verified_date=product["price"]["source_date"],
        buttons_html=buy_html(product, stores_by_id),
        coupon_text=coupon_text,
        ficha_url=f"/producto/{product['id']}/",
    )


def offer_box_from_manual(post: dict) -> str:
    """Caja «Dónde comprar» desde una oferta manual verificada (news):
    las cifras vienen del frontmatter, ya verificadas en vivo."""
    currency = post.get("offer_currency") or "MXN"
    price = format_money(post["offer_amount_f"], currency)
    store = post["offer_store"]
    store_id = ("aliexpress" if "aliexpress" in store.lower() else
                "mercadolibre-mx" if "mercado libre" in store.lower()
                else "")
    buttons = (
        '<ul class="buy-list"><li>'
        f'<a href="{html.escape(post["offer_link"], quote=True)}" '
        'rel="sponsored nofollow noopener noreferrer" target="_blank" '
        f'data-click-product="{html.escape(post["slug"], quote=True)}" '
        f'data-click-store="{html.escape(store_id, quote=True)}">'
        f'Comprar en {html.escape(store)}</a></li></ul>'
    )
    return offer_box_html(
        title=post["offer_title"],
        price=price,
        price_label=post.get("offer_price_label"),
        list_text=post.get("offer_list_text"),
        store_name=store,
        verified_date=post["offer_verified"],
        buttons_html=buttons,
        coupon_text=post.get("offer_coupon"),
        note=post.get("offer_note"),
    )


def offer_boxes_html(post: dict, stores_by_id: dict, coupons: list) -> str:
    """Cajas «Dónde comprar» de un post: la oferta manual de una noticia,
    el producto del catálogo de una noticia, o un modelo por guía."""
    if post.get("offer_amount_f") is not None:
        return offer_box_from_manual(post)
    return "".join(
        offer_box_from_product(p, stores_by_id, coupons)
        for p in post.get("offer_products") or []
    )


def editorial_purchase_html(post: dict, stores_by_id: dict) -> str:
    """Un enlace de tienda para una oferta, o acceso a las opciones de la guía."""
    products = [post["product"]] if post["type"] == "product" else post["offer_products"]
    if post.get("offer_link"):
        link = post["offer_link"]
        label = post["offer_store"]
    elif len(products) == 1:
        return ('<aside class="editorial-purchase" aria-label="Compra">'
                + buy_html(products[0], stores_by_id, first_only=True) + '</aside>')
    elif products:
        return ('<aside class="editorial-purchase" aria-label="Compra">'
                '<a href="#opciones-de-compra">Ver opciones de compra</a></aside>')
    else:
        return ""
    return (
        '<aside class="editorial-purchase" aria-label="Compra">'
        f'<a href="{html.escape(link, quote=True)}" target="_blank" '
        'rel="sponsored nofollow noopener noreferrer">'
        f'Comprar en {html.escape(label)}</a></aside>'
    )


def discover_verdict_bullets_html(post: dict) -> str:
    """Bajada-veredicto en 3 golpes desde el frontmatter `verdict_bullets`."""
    bullets = post.get("verdict_bullets")
    if not isinstance(bullets, list) or not bullets:
        return ""
    items = "".join(
        f"<li>{html.escape(str(b))}</li>" for b in bullets if str(b).strip()
    )
    if not items:
        return ""
    return (
        '<section class="discover-verdict" aria-label="Veredicto en corto">'
        '<p class="eyebrow">En 3 golpes</p>'
        f'<ul class="discover-verdict__list">{items}</ul>'
        '</section>'
    )


def discover_purchase_top_html(post: dict, stores_by_id: dict) -> str:
    """Tarjeta/botón de compra arriba (sobre el pliegue) con aviso de afiliación junto al enlace."""
    products = [post["product"]] if post.get("type") == "product" and post.get("product") else (post.get("offer_products") or [])
    if not products and not post.get("offer_link"):
        return ""
    template_name = post.get("template")
    has_discover = bool(
        template_name in ("xataka_oferta", "vanguardia_listicle", "avpasion_guia")
        or post.get("verdict_bullets")
        or post.get("pros")
        or post.get("contras")
        or post.get("specs")
        or post.get("faq")
    )
    if not has_discover:
        return ""
    disclosure_note = (
        '<p class="discover-affiliate-note">'
        'Enlace de afiliado: si compras desde aquí, Gangaka puede recibir una comisión sin costo extra para ti.'
        '</p>'
    )
    if post.get("offer_link"):
        link = post["offer_link"]
        label = post.get("offer_store") or "la tienda"
        return (
            '<div class="discover-cta-top" role="region" aria-label="Compra rápida">'
            f'<a class="discover-cta-top__btn" href="{html.escape(link, quote=True)}" target="_blank" '
            'rel="sponsored nofollow noopener noreferrer">'
            f'Ver oferta en {html.escape(str(label))} →</a>'
            f'{disclosure_note}</div>'
        )
    prod = products[0]
    price_text = html.escape(post_price_display(prod))
    name_text = html.escape(prod["name"])
    return (
        '<div class="discover-cta-top" role="region" aria-label="Compra rápida">'
        f'<div class="discover-cta-top__meta"><strong>{name_text}</strong> · '
        f'<span class="discover-cta-top__price">{price_text}</span></div>'
        + buy_html(prod, stores_by_id, first_only=True)
        + disclosure_note
        + '</div>'
    )


def discover_pros_contras_html(post: dict) -> str:
    """Bloque de pros y contras breves desde frontmatter `pros` y `contras`."""
    pros = post.get("pros") if isinstance(post.get("pros"), list) else []
    contras = post.get("contras") if isinstance(post.get("contras"), list) else []
    pros_items = "".join(f"<li>{html.escape(str(x))}</li>" for x in pros if str(x).strip())
    contras_items = "".join(f"<li>{html.escape(str(x))}</li>" for x in contras if str(x).strip())
    if not pros_items and not contras_items:
        return ""
    parts = ['<section class="discover-pros-contras" aria-label="Lo bueno y lo mejorable">']
    if pros_items:
        parts.append(f'<div class="discover-pros"><h2>Lo bueno</h2><ul>{pros_items}</ul></div>')
    if contras_items:
        parts.append(f'<div class="discover-contras"><h2>Lo mejorable</h2><ul>{contras_items}</ul></div>')
    parts.append('</section>')
    return "".join(parts)


def discover_specs_html(post: dict) -> str:
    """Lista de especificaciones clave en negritas desde frontmatter `specs`."""
    specs = post.get("specs")
    if not isinstance(specs, list) or not specs:
        return ""
    items = []
    for entry in specs:
        if isinstance(entry, dict) and entry.get("label") and entry.get("value"):
            items.append(
                f'<li><strong>{html.escape(str(entry["label"]))}:</strong> '
                f'{html.escape(str(entry["value"]))}</li>'
            )
        elif isinstance(entry, str) and ":" in entry:
            k, v = entry.split(":", 1)
            items.append(
                f'<li><strong>{html.escape(k.strip())}:</strong> '
                f'{html.escape(v.strip())}</li>'
            )
    if not items:
        return ""
    return (
        '<section class="discover-specs" aria-label="Especificaciones clave">'
        '<h2>Especificaciones clave</h2>'
        f'<ul class="discover-specs__list">{"".join(items)}</ul>'
        '</section>'
    )


def discover_faq_html(post: dict) -> str:
    """Sección de preguntas frecuentes (HTML) desde frontmatter `faq`."""
    faq = post.get("faq")
    if not isinstance(faq, list) or not faq:
        return ""
    items = []
    for entry in faq:
        if isinstance(entry, dict) and entry.get("q") and entry.get("a"):
            items.append(
                '<details class="discover-faq__item">'
                f'<summary>{html.escape(str(entry["q"]))}</summary>'
                f'<p>{html.escape(str(entry["a"]))}</p>'
                '</details>'
            )
    if not items:
        return ""
    return (
        '<section class="discover-faq" aria-label="Preguntas frecuentes">'
        '<h2>Preguntas frecuentes</h2>'
        f'{"".join(items)}'
        '</section>'
    )


def discover_faq_jsonld(post: dict) -> str:
    """JSON-LD FAQPage cuando el post incluye `faq` estructurado."""
    faq = post.get("faq")
    if not isinstance(faq, list) or not faq:
        return ""
    entities = []
    for entry in faq:
        if isinstance(entry, dict) and entry.get("q") and entry.get("a"):
            entities.append({
                "@type": "Question",
                "name": str(entry["q"]),
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": str(entry["a"]),
                },
            })
    if not entities:
        return ""
    payload = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": entities,
    }
    return (
        '<script type="application/ld+json">'
        + json.dumps(payload, ensure_ascii=False)
        + '</script>'
    )


def discover_comparison_html(post: dict, stores_by_id: dict | None = None) -> str:
    """Modelo 4 (Expansión): comparativo barato vs caro reutilizable.

    Solo se renderiza si `template == "expansion_comparativo"` o si el post
    incluye bloques estructurados de comparativa (`cheap_item`, `expensive_item`).
    Usa «probé» únicamente cuando `tested_real` es verdadero y existe `test_record`;
    en otro caso usa «comparé» de forma honesta.
    """
    cheap = post.get("cheap_item")
    expensive = post.get("expensive_item")
    if post.get("template") != "expansion_comparativo" and not (isinstance(cheap, dict) and isinstance(expensive, dict)):
        return ""

    stores_by_id = stores_by_id or {}
    has_real_test = bool(post.get("tested_real")) and bool(str(post.get("test_record") or "").strip())
    verb = "Probé" if has_real_test else "Comparé"
    parts: list[str] = []

    mc = post.get("market_context")
    if isinstance(mc, dict) and mc.get("text"):
        src = str(mc.get("source") or "").strip()
        src_url = str(mc.get("url") or "").strip()
        src_html = ""
        if src:
            if src_url:
                src_html = f' <span class="discover-cmp__source">Fuente: <a href="{html.escape(src_url, quote=True)}" rel="noopener nofollow">{html.escape(src)}</a></span>'
            else:
                src_html = f' <span class="discover-cmp__source">Fuente: {html.escape(src)}</span>'
        parts.append(
            '<section class="discover-cmp__context" aria-label="Contexto de mercado">'
            '<h2>Contexto de mercado</h2>'
            f'<p>{html.escape(str(mc["text"]))}{src_html}</p>'
            '</section>'
        )

    rows = post.get("comparison_table")
    if isinstance(rows, list) and rows:
        cheap_label = html.escape(str((cheap or {}).get("name") or "Opción barata"))
        exp_label = html.escape(str((expensive or {}).get("name") or "Opción cara"))
        body_rows = []
        for r in rows:
            if isinstance(r, dict):
                feat = html.escape(str(r.get("feature") or r.get("criterio") or ""))
                cv = html.escape(str(r.get("cheap") or ""))
                ev = html.escape(str(r.get("expensive") or ""))
                if feat:
                    body_rows.append(f"<tr><th scope=\"row\">{feat}</th><td>{cv}</td><td>{ev}</td></tr>")
        if body_rows:
            parts.append(
                '<section class="discover-cmp__table" aria-label="Tabla comparativa">'
                f'<h2>{verb} lado a lado</h2>'
                f'<table><thead><tr><th>Criterio</th><th>{cheap_label}</th><th>{exp_label}</th></tr></thead>'
                f'<tbody>{"".join(body_rows)}</tbody></table>'
                '</section>'
            )

    diff = post.get("big_difference")
    if isinstance(diff, str) and diff.strip():
        parts.append(
            '<section class="discover-cmp__diff" aria-label="La gran diferencia">'
            '<h2>La gran diferencia que justifica el precio</h2>'
            f'<p>{html.escape(diff.strip())}</p>'
            '</section>'
        )

    cards = []
    for role_label, item in (("Opción económica", cheap), ("Opción premium", expensive)):
        if not isinstance(item, dict):
            continue
        name = html.escape(str(item.get("name") or role_label))
        price = html.escape(str(item.get("price") or ""))
        checked = html.escape(str(item.get("price_checked") or post.get("price_checked") or ""))
        store_id = item.get("store_id") or ""
        store_name = item.get("store") or (stores_by_id.get(store_id, {}) or {}).get("name") or ""
        url = str(item.get("offer_link") or item.get("url") or "").strip()
        meta = f"{price} · verificado {checked}" if price and checked else (price or f"verificado {checked}" if checked else "")
        store_txt = f" en {html.escape(str(store_name))}" if store_name else ""
        btn = (
            f'<a class="discover-cmp__cta" href="{html.escape(url, quote=True)}" rel="sponsored nofollow noopener">Ver precio{store_txt}</a>'
            if url else ""
        )
        cards.append(
            '<div class="discover-cmp__card">'
            f'<span class="discover-cmp__role">{html.escape(role_label)}</span>'
            f'<h3>{name}</h3>'
            + (f'<p class="discover-cmp__price">{meta}</p>' if meta else "")
            + btn
            + '</div>'
        )
    if cards:
        parts.append(
            '<section class="discover-cmp__offers" aria-label="Precios verificados y enlaces">'
            f'<div class="discover-cmp__grid">{"".join(cards)}</div>'
            '<p class="discover-cmp__disclosure">Enlaces de afiliado: si compras desde aquí, Gangaka puede recibir una comisión sin costo extra para ti.</p>'
            '</section>'
        )

    profiles = post.get("verdict_profiles")
    if isinstance(profiles, list) and profiles:
        items = []
        for entry in profiles:
            if isinstance(entry, dict) and entry.get("profile") and (entry.get("pick") or entry.get("reason")):
                pick = html.escape(str(entry.get("pick") or ""))
                reason = html.escape(str(entry.get("reason") or ""))
                text = f"<strong>{pick}</strong> — {reason}" if pick and reason else (f"<strong>{pick}</strong>" if pick else reason)
                items.append(f'<li><strong>{html.escape(str(entry["profile"]))}:</strong> {text}</li>')
        if items:
            parts.append(
                '<section class="discover-cmp__verdict" aria-label="Veredicto por perfil">'
                '<h2>Veredicto por perfil (sin ganador único)</h2>'
                f'<ul>{"".join(items)}</ul>'
                '</section>'
            )

    return "".join(parts)


def blog_meta_description(product: dict, history: list, verdict_label: str) -> str:
    """Meta description del post de producto (plan §3.2): precio, mínimo,
    observaciones y fecha de verificación, en 160 caracteres.

    G03: el mínimo es el de la serie que muestra el precio — si el post
    muestra el rango de checkout (post_price_display), el mínimo es el
    de la serie "checkout", nunca el extremo superior del rango."""
    cur = product["price"]["currency"]
    co_stats = price_history_stats(product["id"], history, cur,
                                   series="checkout")
    if co_stats["min"]:
        stats = co_stats
    else:
        stats = price_history_stats(product["id"], history, cur)
    n = stats["count"]
    obs_word = "observación" if n == 1 else "observaciones"
    text = (
        f"{product['name']}: {post_price_display(product)} ({verdict_label}). "
        f"Mínimo {format_money(stats['min'], cur)} · {n} {obs_word} · "
        f"verificado el {product['price']['source_date']}."
    )
    return text[:160]


def observations_list_html(product: dict, history: list, stores_by_id: dict) -> str:
    """Observaciones del historial de precios verificadas."""
    obs = price_observations(product["id"], history, product["price"]["currency"])
    if not obs:
        return ""
    rows = []
    for o in obs:
        store = stores_by_id.get(o["store"], {})
        observation_date = html.escape(o["date"])
        rows.append(
            '<li><dl>'
            f'<dt>Fecha</dt><dd><time datetime="{observation_date}">{observation_date}</time></dd>'
            f"<dt>Tienda</dt><dd>{html.escape(store.get('name', o['store']))}</dd>"
            f"<dt>Precio</dt><dd>{format_money(o['amount'], o['currency'])}</dd>"
            f"<dt>Fuente</dt><dd>{html.escape(HISTORY_SOURCE_LABELS.get(o['source'], o['source']))}</dd>"
            "</dl></li>"
        )
    return '<ul class="comparison-list">' + "".join(rows) + "</ul>"


def verdict_text_html(verdict: str) -> str:
    text = html.escape(verdict)
    if verdict.startswith("Calidad-precio Gangaka: "):
        text += '<span class="sr-only"> sobre 10</span>'
    return text


def verdict_box_html(product: dict, history: list) -> str:
    """Veredicto arriba del post (plan §3.2): badge + diferencia vs. mínimo
    + confianza del mínimo + fecha de la última observación."""
    badge = price_badge(product, history)
    verdict, _tone = featured_verdict(product, history)
    stats = price_history_stats(product["id"], history, product["price"]["currency"])
    cur = product["price"]["currency"]
    n = stats["count"]
    obs_word = "observación" if n == 1 else "observaciones"
    if n >= MIN_OBSERVATIONS_HISTORICO:
        confidence = (f"Confianza del mínimo: alta — {n} {obs_word} "
                      f"desde {stats['first_date']}.")
    else:
        confidence = (f"Confianza del mínimo: baja — el historial tiene solo "
                      f"{n} {obs_word}; el sondeo diario irá confirmando el mínimo.")
    range_html = ""
    rng = checkout_range(product)
    if rng:
        range_html = (
            '<p class="blog-range">Precio final aproximado con envío: '
            f"<strong>{format_range(rng[0], rng[1], cur)}</strong> — en AliExpress "
            "el total varía según tu cuenta (cupones, Perks y bonificaciones).</p>"
        )
    return (
        '<div class="blog-verdict" role="note">'
        "<p class=\"eyebrow\">VEREDICTO · PRECIOS VERIFICADOS EL "
        f"{html.escape(product['price']['source_date'])}</p>"
        f"{badge}"
        f'<p class="blog-verdict-text">{verdict_text_html(verdict)}</p>'
        f"{range_html}"
        f'<p class="blog-confidence">{html.escape(confidence)}</p>'
        "</div>"
    )


def blog_post_jsonld(post: dict, site: dict, title: str, description: str,
                     image_url: str | None = None,
                     doc_type: str = "BlogPosting") -> str:
    """Datos estructurados de la nota con fechas del frontmatter."""
    data = {
        "@context": "https://schema.org",
        "@type": doc_type,
        "headline": title,
        "description": description,
        "datePublished": post["date"],
        "dateModified": post["updated"],
        "inLanguage": site.get("language", "es-MX"),
        "author": {
            "@type": "Person",
            "name": post.get("author") or site.get("editor_name", "Gangaka"),
            "url": f"https://{site['domain']}/como-verificamos/",
        },
        "publisher": {"@type": "Organization", "name": site["site_name"],
                      "url": f"https://{site['domain']}/"},
        "mainEntityOfPage": f"https://{site['domain']}{post_url(post)}",
    }
    if image_url:
        data["image"] = image_url
    return (
        '<script type="application/ld+json">'
        + json_for_html(data)
        + "</script>"
    )


def post_image(post: dict, site: dict) -> tuple[str, int, int] | None:
    """Imagen grande del post para og:image y el schema Article.

    Posts de producto: la foto del producto (1200x900, verificada por
    validate_product_images). Listicles: `image` opcional del frontmatter
    (archivo en src/assets/blog/). Sin foto no hay imagen: mejor no
    declarar og:image que declarar una que no existe.
    """
    if post["type"] == "product":
        image = post["product"].get("image")
        if image:
            return (f"https://{site['domain']}/productos/{image}",
                    PRODUCT_IMAGE_WIDTH, PRODUCT_IMAGE_HEIGHT)
        return None
    loc = post_image_location(post)
    if loc is None:
        return None
    kind, image = loc
    if kind == "productos":
        return (f"https://{site['domain']}/productos/{image}",
                PRODUCT_IMAGE_WIDTH, PRODUCT_IMAGE_HEIGHT)
    dims = jpeg_dimensions(BLOG_IMAGES_DIR / image)
    if dims is None:
        return None
    return (f"https://{site['domain']}/blog-img/{image}", dims[0], dims[1])


@lru_cache(maxsize=768)
def editorial_cover_bytes(source: Path, fingerprint: str, width: int) -> bytes:
    """Encuadra la foto completa en 16:9, sin recortar ni estirar el motivo."""
    try:
        from PIL import Image, ImageOps
    except ImportError as exc:
        raise ValueError("falta Pillow (pip install -r requirements.txt)") from exc
    with Image.open(source) as original:
        photo = ImageOps.exif_transpose(original).convert("RGB")
        size = (width, width * 9 // 16)
        fitted = ImageOps.contain(photo, size, Image.Resampling.LANCZOS)
        canvas = Image.new("RGB", size, "#24221f")
        canvas.paste(fitted, ((size[0] - fitted.width) // 2,
                              (size[1] - fitted.height) // 2))
        output = io.BytesIO()
        canvas.save(output, "JPEG", quality=86, optimize=True, progressive=True)
        return output.getvalue()


def first_product_og_image(products: list, site: dict) -> tuple[str, int, int] | None:
    """og:image de reserva para home e índices: la foto del primer
    producto con foto. La global /og-image.jpg, cuando exista, tiene
    prioridad en render_page."""
    for p in products:
        if p.get("image"):
            return (f"https://{site['domain']}/productos/{p['image']}",
                    PRODUCT_IMAGE_WIDTH, PRODUCT_IMAGE_HEIGHT)
    return None


def related_posts_html(post: dict, posts: list, limit: int = 3) -> str:
    """Enlaces internos entre posts: misma categoría, luego mismo nicho,
    luego los más recientes. Reutiliza la lista .recent-posts de la home."""
    out: list[dict] = []
    seen = {post["slug"]}

    def add(pool: list) -> None:
        for p in pool:
            if len(out) >= limit:
                return
            if p["slug"] not in seen:
                seen.add(p["slug"])
                out.append(p)

    if post["type"] == "news":
        add([p for p in posts if p["type"] == "news"])
    elif post["type"] == "product":
        product = post["product"]
        add([p for p in posts if p["type"] == "product"
             and p["product"]["category"] == product["category"]])
        add([p for p in posts if p["type"] == "product"
             and p["product"]["niche"] == product["niche"]])
    add(posts)
    if not out:
        return ""
    items = "".join(
        f'<li><a href="{post_url(p)}">{html.escape(p["display_title"])}</a> '
        f'<span class="recent-post-date">{html.escape(p["date"])}</span></li>'
        for p in out
    )
    return ('<h2>También te puede interesar</h2>'
            f'<ul class="recent-posts">{items}</ul>')


def _build_rss_xml(
    posts: list,
    site: dict,
    channel_title: str,
    channel_path: str,
    channel_description: str,
) -> str:
    """Construye un feed RSS 2.0 con los posts indicados (más recientes
    primero) y media:content cuando el post tiene foto."""
    from datetime import datetime, timedelta, timezone
    from email.utils import format_datetime
    cst = timezone(timedelta(hours=-6))  # America/Mexico_City en diciembre

    def pubdate(value: str) -> str:
        dt = datetime.strptime(value, "%Y-%m-%d").replace(hour=12, tzinfo=cst)
        return format_datetime(dt)

    ordered = sorted(posts, key=lambda p: p["date"], reverse=True)
    items = []
    for post in ordered:
        image = post_image(post, site)
        media = ""
        if image:
            url, width, height = image
            media = (f'<media:content url="{url}" type="image/jpeg" '
                     f'width="{width}" height="{height}" />')
        items.append(
            "<item>"
            f"<title>{html.escape(post['display_title'])}</title>"
            f"<link>https://{site['domain']}{post_url(post)}</link>"
            f"<guid isPermaLink=\"true\">https://{site['domain']}{post_url(post)}</guid>"
            f"<pubDate>{pubdate(post['date'])}</pubDate>"
            f"<description><![CDATA[{post['description']}]]></description>"
            + media +
            "</item>"
        )
    last_build = (pubdate(max(p["date"] for p in ordered)) if ordered
                  else pubdate(hoy_mexico()))
    items_xml = ("\n".join(items) + "\n") if items else ""
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/">\n'
        "<channel>\n"
        f"<title>{html.escape(channel_title)}</title>\n"
        f"<link>https://{site['domain']}{channel_path}</link>\n"
        f"<description>{html.escape(channel_description)}</description>\n"
        "<language>es-MX</language>\n"
        f"<lastBuildDate>{last_build}</lastBuildDate>\n"
        + items_xml +
        "</channel>\n</rss>\n"
    )


def render_llms_txt(site: dict, publishable: list, today: str) -> str:
    """Índice /llms.txt para modelos de lenguaje (loop 17 dic 2026).

    Solo productos publicables con precio verificado, ordenados por
    verificación más reciente; cada línea lleva precio, moneda y fecha
    para que ningún asistente cite una cifra sin su contexto. Los
    precios cambian: la ficha enlazada es la fuente vigente."""
    verified = [p for p in publishable
                if p["price"]["status"] == "verified"
                and p["price"].get("amount") is not None]
    verified.sort(key=lambda p: p["price"].get("source_date") or "",
                  reverse=True)
    domain = site["domain"]
    lines = [
        f"# {site['site_name']}",
        "",
        f"> {site['subtitle']}",
        "",
        f"Actualizado: {today}. {len(verified)} productos con precio "
        "verificado contra la tienda (fuente y fecha en cada ficha). "
        "Los precios cambian sin aviso: confirma siempre en la ficha "
        "antes de citar una cifra. Algunos enlaces de compra son de "
        "afiliados.",
        "",
        "## Páginas clave",
        "",
        f"- [Ofertas de hoy](https://{domain}/): productos verificados "
        "con precio e histórico.",
        f"- [Noticias de precios](https://{domain}/noticias/): altas, "
        "bajas y regresos verificados por día.",
        f"- [Cómo verificamos](https://{domain}/como-verificamos/): "
        "metodología de verificación de precios.",
        f"- [Datos abiertos](https://{domain}/datos/): dataset de "
        "precios descargable.",
        f"- [Sitemap](https://{domain}/sitemap.xml)",
        "",
        "## Productos verificados más recientes",
        "",
    ]
    for prod in verified[:30]:
        price = prod["price"]
        lines.append(
            f"- [{prod['name']}](https://{domain}/producto/{prod['id']}/)"
            f": {price['amount']} {price['currency']} "
            f"(verificado {price.get('source_date') or 'sin fecha'})")
    lines += ["", f"Contacto: {site.get('contact_email', '')}", ""]
    return "\n".join(lines)


def build_manifest(site: dict) -> str:
    """Manifest PWA instalable (loop 17 dic 2026): guardar Gangaka en
    pantalla de inicio para volver a las ofertas verificadas del día
    sin buscar el enlace. Icono SVG existente, sin backend."""
    manifest = {
        "name": f"{site['site_name']} — {site['tagline']}",
        "short_name": site["site_name"],
        "description": site["subtitle"],
        "lang": site.get("language", "es-MX"),
        "start_url": "/",
        "scope": "/",
        "display": "standalone",
        "background_color": "#0E1513",
        "theme_color": "#0E1513",
        "icons": [{"src": "/favicon.svg", "sizes": "any",
                   "type": "image/svg+xml", "purpose": "any"}],
    }
    return json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"


def rss_feed_xml(posts: list, site: dict) -> str:
    """Feed RSS 2.0 del blog (/feed.xml): todos los posts publicados,
    los más recientes primero, con la imagen grande en media:content
    cuando el post tiene foto (lectores y agregadores)."""
    return _build_rss_xml(
        posts,
        site,
        channel_title=f"{site['site_name']} — Blog",
        channel_path="/blog/",
        channel_description=site["subtitle"],
    )


def news_feed_xml(posts: list, site: dict) -> str:
    """Feed RSS 2.0 dedicado a noticias (/noticias/feed.xml): solo posts
    publicados con type == 'news', más recientes primero."""
    news = [p for p in posts if p["type"] == "news"]
    return _build_rss_xml(
        news,
        site,
        channel_title=f"{site['site_name']} — Noticias",
        channel_path="/noticias/",
        channel_description=(
            "Lanzamientos, preventas y bajadas de precio verificadas en vivo."
        ),
    )


def verificadas_feed_xml(publishable: list, site: dict) -> str:
    """RSS /verificadas.xml: 30 gangas verificadas más recientes.

    Distribución sin servidor (lectores, bots de Telegram, creadores):
    precio MXN + fecha de verificación en cada ítem y enlace a la
    ficha, nunca al afiliado directo. El precio puede cambiar: la
    ficha es la fuente vigente y el ítem lo dice.
    """
    from datetime import datetime, timedelta, timezone
    from email.utils import format_datetime
    cst = timezone(timedelta(hours=-6))
    verified = [p for p in publishable
                if p["price"]["status"] == "verified"
                and p["price"].get("amount") is not None
                and p["price"].get("currency") == "MXN"
                and is_valid_date(p["price"].get("source_date"))]
    verified.sort(key=lambda p: (p["price"]["source_date"], p["name"]),
                  reverse=True)
    items = []
    for prod in verified[:30]:
        price = prod["price"]
        fecha = price["source_date"]
        dt = datetime.strptime(fecha, "%Y-%m-%d").replace(hour=12, tzinfo=cst)
        url = f"https://{site['domain']}/producto/{prod['id']}/"
        desc = (f"MX${price['amount']:,.2f} verificado el {fecha}. "
                "El precio puede cambiar: confirma el vigente en la ficha "
                "antes de comprar. Enlaces de afiliado en la ficha, sin "
                "costo extra para ti.")
        items.append(
            "<item>"
            f"<title>{html.escape(prod['name'])} — MX${price['amount']:,.2f}</title>"
            f"<link>{url}?utm_source=rss&amp;utm_medium=verificadas</link>"
            f'<guid isPermaLink="false">{url}#verificado-{fecha}</guid>'
            f"<pubDate>{format_datetime(dt)}</pubDate>"
            f"<description><![CDATA[{desc}]]></description>"
            "</item>"
        )
    last = verified[0]["price"]["source_date"] if verified else hoy_mexico()
    last_dt = datetime.strptime(last, "%Y-%m-%d").replace(hour=12, tzinfo=cst)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0">\n<channel>\n'
        f"<title>{html.escape(site['site_name'])} — Gangas verificadas</title>\n"
        f"<link>https://{site['domain']}/hoy/</link>\n"
        "<description>Las gangas verificadas más recientes: precio en "
        "MXN y fecha de verificación en cada ítem. Confirma el precio "
        "vigente en la ficha.</description>\n"
        "<language>es-MX</language>\n"
        f"<lastBuildDate>{format_datetime(last_dt)}</lastBuildDate>\n"
        + ("\n".join(items) + "\n" if items else "")
        + "</channel>\n</rss>\n"
    )


def blog_index_html(posts: list, site: dict) -> str:
    """Lista de posts publicados en /blog/, o un estado honesto si aún no
    hay ninguno publicado (los borradores no se listan).

    /blog/ es guías y comparativas: las noticias viven en /noticias/."""
    posts = [p for p in posts if p["type"] != "news"]
    if not posts:
        return (
            '<div class="empty-state"><p><strong>Próximamente.</strong> '
            "Los primeros posts del blog están en revisión: cada análisis "
            "se publica solo cuando su texto y sus precios están verificados. "
            "Mientras tanto, las ofertas verificadas están en la "
            '<a href="/">página principal</a>.</p></div>'
        )
    items = []
    for index, post in enumerate(posts):
        title = html.escape(post["display_title"])
        image = post_image(post, site)
        media = ""
        if image:
            url, width, height = image
            path = url.removeprefix(f"https://{site['domain']}")
            alt = html.escape(post.get("image_alt") or (
                post["product"]["name"] if post["type"] == "product" else ""
            ), quote=True)
            loading = 'fetchpriority="high"' if index == 0 else 'loading="lazy"'
            media = (
                f'<div class="editorial-media"><img src="{html.escape(path)}" '
                f'alt="{alt}" width="{width}" height="{height}" {loading} '
                'decoding="async"></div>'
            )
        kind = "Oferta analizada" if post["type"] == "product" else "Guía de compra"
        date = html.escape(post["date"])
        day, month, year = date[8:10], date[5:7], date[:4]
        items.append(
            '<article class="editorial-card">'
            f'{media}<div class="editorial-copy">'
            f'<p class="editorial-meta">{kind} <span aria-hidden="true">·</span> '
            f'<time datetime="{date}">{day}/{month}/{year}</time></p>'
            f'<h3><a href="{post_url(post)}">{title}</a></h3>'
            f'<p class="editorial-desc">{html.escape(post["description"])}</p>'
            '<span class="editorial-arrow out-arrow" aria-hidden="true"></span>'
            '</div></article>'
        )
    return '<div class="editorial-grid">' + "".join(items) + "</div>"


def blog_page_url(page: int) -> str:
    return "/blog/" if page == 1 else f"/blog/pagina/{page}/"


def blog_pagination_html(page: int, total: int) -> str:
    if total <= 1:
        return ""
    def direction(target: int, arrow: str, label: str) -> str:
        content = f'<span aria-hidden="true">{arrow}</span>'
        attrs = f'class="page-btn page-btn--direction" aria-label="{label}"'
        if 1 <= target <= total:
            return f'<a {attrs} href="{blog_page_url(target)}">{content}</a>'
        return f'<button {attrs} type="button" disabled>{content}</button>'

    items = [
        '<nav class="pagination" aria-label="Paginación del blog">',
        direction(page - 1, "‹", "Página anterior"),
    ]
    numbers = range(1, total + 1) if total <= 5 else (1, min(max(page, 2), total - 1), total)
    previous = 0
    for number in numbers:
        if number - previous > 1:
            items.append('<span class="page-gap" aria-hidden="true">…</span>')
        current = ' aria-current="page"' if number == page else ""
        items.append(
            f'<a class="page-btn" aria-label="Página {number}"{current} '
            f'href="{blog_page_url(number)}">{number}</a>'
        )
        previous = number
    items.append(direction(page + 1, "›", "Página siguiente"))
    return "".join(items) + "</nav>"


def news_index_html(posts: list, site: dict) -> str:
    """Lista de noticias publicadas en /noticias/, de la más reciente a
    la más antigua, o un estado honesto si aún no hay ninguna."""
    news = [p for p in posts if p["type"] == "news"]
    if not news:
        return (
            '<div class="empty-state"><p><strong>Próximamente.</strong> '
            "Las primeras noticias están en verificación: cada cifra se "
            "publica solo cuando está verificada en vivo contra la tienda. "
            "Mientras tanto, las ofertas verificadas están en la "
            '<a href="/">página principal</a>.</p></div>'
        )
    items = []
    first_image = True
    for post in news:
        title = html.escape(post["display_title"], quote=True)
        url = html.escape(post_url(post), quote=True)
        date = html.escape(post["date"])
        image = post_image(post, site)
        media = ""
        if image:
            image_url, width, height = image
            path = html.escape(urllib.parse.urlsplit(image_url).path, quote=True)
            alt = html.escape(post.get("image_alt") or "", quote=True)
            loading = 'fetchpriority="high"' if first_image else 'loading="lazy"'
            media = (
                f'<a class="blog-card-img" href="{url}" aria-label="{title}">'
                f'<img src="{path}" alt="{alt}" width="{width}" height="{height}" '
                f'{loading} decoding="async"></a>'
            )
            first_image = False
        items.append(
            f'<article class="blog-card">{media}'
            f'<p class="eyebrow">NOTICIA · <time datetime="{date}">{date}</time></p>'
            f'<h2><a href="{url}">{title}</a></h2>'
            f'<p class="blog-card-desc">{html.escape(post["description"])}</p>'
            "</article>"
        )
    return (
        '<div class="blog-list">' + "".join(items) + "</div>"
        '<p><a href="/noticias/feed.xml">'
        "Suscribirse al feed de noticias (RSS)</a></p>"
    )


def latest_news_html(posts: list) -> str:
    """Bloque «Últimas noticias» de la home: las 4 noticias más
    recientes con fecha. Sección permanente; sin noticias publicadas
    no se muestra nada (nunca un bloque vacío)."""
    news = [p for p in posts if p["type"] == "news"][:4]
    if not news:
        return ""
    items = "".join(
        f'<li><a href="{post_url(p)}">{html.escape(p["display_title"])}</a> '
        f'<span class="recent-post-date">{html.escape(p["date"])}</span></li>'
        for p in news
    )
    return (
        '<section class="section-block container" '
        'aria-labelledby="titulo-noticias">'
        '<div class="section-head"><div>'
        '<p class="eyebrow">NOTICIAS</p>'
        '<h2 id="titulo-noticias">Últimas noticias</h2>'
        '<p class="section-note">Lanzamientos, preventas y bajadas de '
        'precio verificadas en vivo.</p>'
        '</div></div>'
        f'<ul class="recent-posts">{items}</ul>'
        '<p><a href="/noticias/">Ver todas las noticias →</a></p>'
        '</section>'
    )


def recent_posts_html(posts: list) -> str:
    """Sección "Del blog" de la home: los 3 posts más recientes, o un
    enlace al blog si aún no hay ninguno publicado.

    Las noticias no van aquí: tienen su propio bloque
    («Últimas noticias»)."""
    posts = [p for p in posts if p["type"] != "news"]
    if not posts:
        return (
            '<p class="section-note">Los primeros análisis están en revisión. '
            '<a href="/blog/">Ver el blog →</a></p>'
        )
    items = "".join(
        f'<li><a href="/blog/{p["slug"]}/">{html.escape(p["display_title"])}</a> '
        f'<span class="recent-post-date">{html.escape(p["date"])}</span></li>'
        for p in posts[:3]
    )
    return (f'<ul class="recent-posts">{items}</ul>'
            '<p><a href="/blog/">Ver todo el blog →</a></p>')


INTERNAL_LINK_RE = re.compile(r'href="(/[^"#]*)')
TABLE_TAG_RE = re.compile(r"<table(?=[\s/>])", re.I)


def validate_no_tables(html_text: str, path: str) -> None:
    """Detecta tablas reales, incluidos bloques HTML crudos en Markdown."""
    if not TABLE_TAG_RE.search(html_text):
        return

    class TableCheck(HTMLParser):
        def handle_starttag(self, tag, attrs):
            if tag == "table":
                raise ValueError(
                    f"{path}: sustituye la tabla HTML por una lista o tarjetas"
                )

    parser = TableCheck()
    parser.feed(html_text)
    parser.close()


def validate_internal_links(pages: dict, html_text: str, label: str) -> None:
    """El build falla si un enlace interno apunta a una página que no
    existe (plan §3.5). Solo se revisan enlaces internos (href="/...")."""
    for m in INTERNAL_LINK_RE.finditer(html_text):
        target = m.group(1).split("?")[0]
        if target in pages or target in ("/main.css", "/main.js",
                                         "/favicon.svg", "/sitemap.xml",
                                         "/robots.txt", "/feed.xml",
                                         "/noticias/feed.xml", "/verificadas.xml",
                                         "/datos/precios.json",
                                         "/datos/precios.csv",
                                             "/manifest.webmanifest",
                                             "/llms.txt"):
            continue
        raise ValueError(f"{label}: enlace interno roto: {target}")


# --- Render ---


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:8]


def product_image_version(image: str) -> str:
    """Nombre de archivo de foto con ?v=<hash del contenido> (cache-buster):
    si la foto cambia (re-encuadre, nueva versión), la URL cambia y ningún
    caché —navegador o CDN— sirve la foto vieja. Sin archivo (datos
    ficticios en tests), el nombre va sin versión para no romper."""
    path = PRODUCT_IMAGES_DIR / image
    if path.is_file():
        return f"{image}?v={file_hash(path)}"
    return image


def product_image_url(image: str) -> str:
    """URL de la foto de producto con cache-buster (?v=<hash>)."""
    return f"/productos/{product_image_version(image)}"


def render_header_footer(site: dict, active: str) -> tuple[str, str]:
    header_tpl = (PARTIALS_DIR / "header.html").read_text(encoding="utf-8")
    ctx = {"site_name": site["site_name"]}
    # G12: las páginas de país activan el enlace "Países" del menú.
    nav_active = "paises" if active in COUNTRIES else active
    # G-USER: la clave del menú usa guion bajo (los tokens del
    # render no admiten guiones); la página pasa "enviar-oferta".
    if nav_active == "enviar-oferta":
        nav_active = "enviar_oferta"
    # Radar de mínimos: igual que enviar-oferta (guion -> guion bajo).
    if nav_active == "descuentos-reales":
        nav_active = "descuentos_reales"
    # Caídas sospechosas: igual que descuentos-reales.
    if nav_active == "caidas-sospechosas":
        nav_active = "caidas_sospechosas"
    # Setup remoto: igual que descuentos-reales.
    if nav_active == "setup-remoto":
        nav_active = "setup_remoto"
    # Simulador de costo en puerta: igual que descuentos-reales.
    if nav_active == "simulador-costo-en-puerta":
        nav_active = "simulador_costo_en_puerta"
    for key in ("tech", "fitness", "noticias", "blog",
                "cupones", "eventos", "descuentos_reales", "caidas_sospechosas", "setup_remoto",
                "simulador_costo_en_puerta", "datos",
                "enviar_oferta", "recomendador", "paises"):
        ctx[f"nav_{key}_class"] = "nav-active" if key == nav_active else ""
        ctx[f"{key}_current"] = ' aria-current="page"' if key == nav_active else ""
    # Menú de juegos digitales: solo existe cuando hay juegos publicables
    # (site["juegos_nav"] lo pone build_site); sin juegos, enlace vacío.
    if site.get("juegos_nav"):
        juegos_class = "nav-active" if active == "juegos" else ""
        juegos_current = ' aria-current="page"' if active == "juegos" else ""
        ctx["juegos_nav_html"] = (
            f'<a class="{juegos_class}"{juegos_current} '
            'href="/juegos-digitales/">Juegos digitales</a>'
        )
    else:
        ctx["juegos_nav_html"] = ""
    header_html = render_template(header_tpl, ctx)

    footer_tpl = (PARTIALS_DIR / "footer.html").read_text(encoding="utf-8")
    footer_ctx = {
        "site_name": site["site_name"],
        "monetization_note": (
            "Enlaces de afiliados: si compras por un enlace de Gangaka, el sitio "
            "puede recibir una comisión sin costo extra para ti."
        ),
        "contact_html": (
            f'<p class="footer-contact">Contacto: '
            f'<a href="mailto:{html.escape(site["contact_email"])}">'
            f"{html.escape(site['contact_email'])}</a></p>"
        ),
    }
    return header_html, render_template(footer_tpl, footer_ctx)


def render_page(site: dict, rates: dict, content_html: str, title: str,
                description: str, path: str, active: str,
                theme: str = "tech",
                og_image: tuple[str, int, int] | None = None,
                og_type: str = "website",
                og_extra: str = "",
                noindex: bool = False,
                hreflang: tuple[tuple[str, str], ...] | None = None,
                head_extra: str = "",
                og_image_alt: str = "") -> str:
    """theme: "tech" (El Radar lima, por defecto) o "fitness" (naranja).

    El tema se aplica con data-theme="fitness" en <html>; las páginas
    tech no llevan el atributo.

    og_image: (url absoluta, ancho, alto) para el og:image de la página;
    og_image_alt describe esa imagen. Las páginas no editoriales pueden
    usar la imagen global /og-image.jpg cuando existe.

    og_type: "website" por defecto; los posts del blog usan "article"
    con og_extra (article:published_time / article:modified_time).

    noindex: la página no debe indexarse (p. ej. la 404).

    hreflang: alternativas regionales (P1-19) como pares (lang, url);
    el conjunto debe ser recíproco entre todas las páginas que lo usan.
    """
    base = (TEMPLATES_DIR / "base.html").read_text(encoding="utf-8")
    header_html, footer_html = render_header_footer(site, active)
    favicon_html = (
        '<link rel="icon" type="image/svg+xml" href="/favicon.svg">'
        if FAVICON_FILE.exists() else ""
    )
    if og_image is None and og_type != "article" and OG_IMAGE_FILE.exists():
        og_image = (f"https://{site['domain']}/og-image.jpg", 1200, 630)
        og_image_alt = ""
    og_tags = ""
    if og_image is not None:
        og_url, og_w, og_h = og_image
        og_url = html.escape(og_url, quote=True)
        og_tags = (
            f'<meta property="og:image" content="{og_url}">\n  '
            f'<meta property="og:image:width" content="{og_w}">\n  '
            f'<meta property="og:image:height" content="{og_h}">\n  '
            f'<meta name="twitter:image" content="{og_url}">'
        )
        if og_image_alt:
            alt = html.escape(og_image_alt, quote=True)
            og_tags += (
                f'\n  <meta property="og:image:alt" content="{alt}">'
                f'\n  <meta name="twitter:image:alt" content="{alt}">'
            )
    ctx = {
        "theme_attr": ' data-theme="fitness"' if theme == "fitness" else "",
        "theme_color": "#14100B" if theme == "fitness" else "#0E1513",
        "language": site.get("language", "es-MX"),
        "page_title": title,
        "meta_description": description,
        "robots_meta": ("noindex, follow" if noindex
                        else "max-image-preview:large"),
        "canonical_url": f"https://{site['domain']}{path}",
        "hreflang_tags": ("\n  ".join(
            f'<link rel="alternate" hreflang="{lang}" href="{url}">'
            for lang, url in hreflang) if hreflang else ""),
        "favicon_html": favicon_html,
        "og_type": og_type,
        "og_extra": og_extra,
        "head_extra": head_extra,
        "og_tags": og_tags,
        "twitter_card": "summary_large_image" if og_tags else "summary",
        "viewport_extra": ", viewport-fit=cover" if og_type == "article" else "",
        "site_name": site["site_name"],
        "css_version": file_hash(STYLES_FILE),
        "js_version": file_hash(JS_FILE),
        "header_html": header_html,
        "content_html": content_html,
        "footer_html": footer_html,
        "rates_json": json_for_html(rates),
    }
    return render_template(base, ctx)


def value_chip_html(product: dict, history: list) -> str:
    """Chip de valor en la tarjeta: "Calidad-precio: 8.8" con el tono del medidor.

    Hace legible el orden por defecto (valor de mayor a menor): sin el
    chip, los 34 productos empatados a 88 se veían en orden alfabético
    dentro del empate y el orden parecía no funcionar. Vacío si el
    precio está pendiente.

    G05 etapa 1: la confianza va SEPARADA del score — con historial
    corto (<7 observaciones) el chip lleva la marca "historial corto":
    el 88 de un producto con 1 observación no pesa lo mismo que el 88
    de uno con 30. La fórmula del medidor no cambia (Cassiel)."""
    if product["price"]["status"] != "verified":
        return ""
    score = value_score(product, history)
    stats = price_history_stats(product["id"], history,
                                product["price"]["currency"])
    rating = f'{score["total"] / 10:.1f}'
    chip = (f'<span class="value-chip value-chip--{score["tone"]}" '
            f'title="Calidad-precio: {rating} sobre 10">'
            f'Calidad-precio: {rating}<span class="sr-only"> sobre 10</span></span>')
    if stats["count"] < MIN_OBSERVATIONS_HISTORICO:
        chip += ('<span class="value-confidence" title="El puntaje sale de '
                 f'{stats["count"]} '
                 f'{_observacion_word(stats["count"])}: el mínimo aún no '
                 'está confirmado.">historial corto</span>')
    return chip


def freshness_state(product: dict, today: str | None = None) -> str:
    """Estado de frescura de un producto (G06, auditoría ChatGPT 3 dic
    2026): "fresco" (verificado hace ≤2 días), "por-revisar" (3–7 días)
    o "desactualizado" (>7 días). Sin fecha: "sin-fecha". La ficha ya
    muestra la edad exacta ("Verificado hace N días"); el estado es la
    señal que usa la cola de mantenimiento, no otro texto en el sitio."""
    today = today or hoy_mexico()
    sd = product["price"].get("source_date")
    if not is_valid_date(sd):
        return "sin-fecha"
    age = (date.fromisoformat(today) - date.fromisoformat(sd)).days
    if age <= 2:
        return "fresco"
    if age <= 7:
        return "por-revisar"
    return "desactualizado"


# Cadencias de la rotación por importancia (G06, 3 dic 2026).
TAMANO_TOP = 30
CADENCIA_TOP_DIAS = 2
CADENCIA_RESTO_DIAS = 7


def maintenance_queue(products: list, coupons: list, history: list,
                      today: str | None = None, featured_id: str | None = None,
                      clicks: dict | None = None, tamano_top: int = TAMANO_TOP,
                      cadencia_top_dias: int = CADENCIA_TOP_DIAS,
                      cadencia_resto_dias: int = CADENCIA_RESTO_DIAS) -> list:
    """Cola de mantenimiento priorizada por importancia (G06).

    Segmentos, de mayor a menor prioridad:
    1. promo-por-vencer: productos de cupones vigentes que caducan
       en <= 2 días. Entran aunque se hayan verificado hoy.
    2. top (Tier A): los `tamano_top` productos más importantes
       (30 por defecto), si no se verificaron en los últimos
       `cadencia_top_dias` días (2 días por defecto).
    3. resto (Tier B): todos los demás, si no se verificaron en
       los últimos `cadencia_resto_dias` días (7 días por defecto).

    El top se ordena por importancia descendente: primero el
    destacado del día (`featured_id`, siempre en el top), luego
    más reseñas (`parse_rating` sobre la nota en `price["note"]`),
    luego más clics salientes (`clicks`, 0 si no se pasa), luego
    mejor valor (`value_score(product, history)["total"]`, 0 si no
    se puede calcular — nunca rompe la cola), luego mejor rating
    como desempate y por último nombre e id ascendentes, para que
    el orden sea determinista. Dentro de cada tier, la cola ordena
    por mayor antigüedad de verificación y, a igual antigüedad,
    por mayor importancia.

    La cadencia es inclusiva: un producto del top verificado hace
    exactamente 2 días entra, y uno del resto verificado hace
    exactamente 7 días entra. Sin fecha de verificación válida
    se considera vencido (edad 9999) y entra en su tier.

    Devuelve [(product_id, tier, motivo)] sin duplicados: cada
    producto sale una sola vez, en su segmento de mayor prioridad.
    El tier es "promo-por-vencer", "top" o "resto"; el motivo
    incluye la cadencia, p. ej. "verificado hace 3 días ·
    cadencia 2 días". `history` se conserva por compatibilidad
    con la firma anterior y alimenta `value_score`.
    """
    today = today or hoy_mexico()
    ref = date.fromisoformat(today)
    by_id = {p["id"]: p for p in products}
    queue: list = []
    seen: set = set()

    def add(pid, tier, reason):
        if pid in seen or pid not in by_id:
            return
        seen.add(pid)
        queue.append((pid, tier, reason))

    def age_days(p):
        sd = p["price"].get("source_date")
        if not is_valid_date(sd):
            return 9999
        return (ref - date.fromisoformat(sd)).days

    def _nota(producto):
        """Nota verificada: vive en price["note"] (los productos del
        repo no tienen nota en el nivel superior)."""
        price = producto.get("price") or {}
        return (price.get("note") or producto.get("note")
                or producto.get("nota") or "")

    def _valoracion_y_resenas(producto):
        """Devuelve (rating, reseñas) o (0.0, 0) si no hay nota válida."""
        try:
            valoracion, resenas = parse_rating(_nota(producto))
        except Exception:
            return 0.0, 0
        try:
            valoracion = float(valoracion) if valoracion is not None else 0.0
        except (TypeError, ValueError):
            valoracion = 0.0
        if isinstance(resenas, str):
            resenas = resenas.replace(",", "").replace(".", "").replace(" ", "")
        try:
            resenas = int(resenas) if resenas is not None else 0
        except (TypeError, ValueError):
            resenas = 0
        return valoracion, max(resenas, 0)

    def _clics(pid):
        if not clicks:
            return 0
        try:
            return max(int(clicks.get(pid) or 0), 0)
        except (TypeError, ValueError):
            return 0

    def _valor(producto):
        """Medidor de valor 0–100 (value_score total). Defensivo: si
        no se puede calcular (producto sintético sin precio real),
        vale 0 y nunca rompe la cola."""
        try:
            total = value_score(producto, history).get("total")
            return max(int(total), 0) if total is not None else 0
        except Exception:
            return 0

    # Orden de importancia y conjunto del top (Tier A).
    importancia = {}
    for p in products:
        valoracion, resenas = _valoracion_y_resenas(p)
        importancia[p["id"]] = (resenas, _clics(p["id"]), _valor(p),
                                valoracion)
    orden_importancia = sorted(
        products,
        key=lambda p: (0 if p["id"] == featured_id else 1,
                       -importancia[p["id"]][0],
                       -importancia[p["id"]][1],
                       -importancia[p["id"]][2],
                       -importancia[p["id"]][3],
                       p.get("name") or "",
                       p["id"]))
    posicion_importancia = {p["id"]: i for i, p in enumerate(orden_importancia)}
    top_ids = {p["id"] for p in orden_importancia[:max(tamano_top, 0)]}

    # 1. Promos por vencer: cupones vigentes que caducan en <= 2 días.
    for c in active_coupons(coupons, today):
        valid_until = c.get("valid_until")
        if not valid_until:
            continue
        if (date.fromisoformat(valid_until) - ref).days <= 2:
            for pid in c.get("source_products") or []:
                add(pid, "promo-por-vencer",
                    f"cupón {c.get('code') or c['id']} vence {valid_until}")

    # 2 y 3. Top y resto: solo entran si venció su cadencia.
    pendientes = []
    for p in products:
        if p["id"] in seen:
            continue
        es_top = p["id"] in top_ids
        cadencia = cadencia_top_dias if es_top else cadencia_resto_dias
        edad = age_days(p)
        if edad < cadencia:
            continue
        pendientes.append((p, es_top, cadencia, edad))
    pendientes.sort(key=lambda item: (0 if item[1] else 1,
                                      -item[3],
                                      posicion_importancia[item[0]["id"]],
                                      item[0].get("name") or ""))
    for p, es_top, cadencia, edad in pendientes:
        tier = "top" if es_top else "resto"
        if edad >= 9999:
            motivo = (f"sin fecha de verificación válida · "
                      f"cadencia {cadencia} días")
        else:
            motivo = (f"verificado hace {edad} {_dia_word(edad)} · "
                      f"cadencia {cadencia} días")
        add(p["id"], tier, motivo)
    return queue

def verified_freshness(product: dict, today: str | None = None) -> str:
    """Frescura visible: "Verificado hoy" / "Verificado hace N días".

    Solo hay fechas (source_date), no horas: con fecha no se pueden
    prometer horas. `today` existe para que los tests sean
    deterministas; en el build se usa la fecha real."""
    sd = product["price"].get("source_date")
    if not is_valid_date(sd):
        return ""
    ref = date.fromisoformat(today or hoy_mexico())
    delta = (ref - date.fromisoformat(sd)).days
    if delta <= 0:
        return "Verificado hoy"
    if delta == 1:
        return "Verificado hace 1 día"
    return f"Verificado hace {delta} días"


def card_discount_html(product: dict) -> str:
    """% OFF + precio de lista tachado (solo con descuento verificado)."""
    disc = list_discount(product)
    if disc is None:
        return ""
    lista, pct = disc
    return (
        '<p class="card-discount">'
        f'<span class="card-list-price">{format_money(lista, product["price"]["currency"])}</span> '
        f'<span class="card-off">{pct}% OFF</span> frente al precio de lista declarado. '
        'No mide ahorro frente al historial de precios.</p>'
    )


def card_image_html(product: dict) -> str:
    """Foto de la tarjeta: la misma foto real de la ficha
    (/productos/<image>). Sin <img> si la foto está pendiente."""
    image = product.get("image")
    if not image:
        return ""
    return (
        f'<img class="product-card-image" src="{html.escape(product_image_url(image), quote=True)}" '
        f'alt="{html.escape(product["name"], quote=True)}" '
        f'width="{PRODUCT_IMAGE_WIDTH}" height="{PRODUCT_IMAGE_HEIGHT}" '
        'loading="lazy" decoding="async">'
    )


def card_share_html(product: dict, today: str | None = None) -> str:
    """WhatsApp desde la tarjeta del feed (loop 19 dic): solo precio
    verificado y vigente (≤2 días, revisión Astra 6.3), enlace a la ficha de Gangaka con
    UTM (nunca afiliado directo), utm_content=<slug>_<tienda>."""
    price = product["price"]
    amount = current_amount(product)
    sd = price.get("source_date")
    if price["status"] != "verified" or amount is None or not is_valid_date(sd):
        return ""
    age = (date.fromisoformat(today or hoy_mexico())
           - date.fromisoformat(sd)).days
    if age < 0 or age > 2:
        return ""
    store = first_linked_store(product) or "gangaka"
    target = (f"https://gangaka.com/producto/{product['id']}/"
              "?utm_source=whatsapp&utm_medium=share&utm_campaign=tarjeta"
              f"&utm_content={product['id']}_{store}")
    text = (f"{product['name']} — {format_money(amount, price['currency'])} "
            f"en Gangaka (verificado el {sd}) {target}")
    wa = "https://wa.me/?text=" + urllib.parse.quote(text, safe="")
    return (f'<a class="card-share-wa" href="{html.escape(wa, quote=True)}" '
            'target="_blank" rel="noopener" '
            f'aria-label="Compartir {html.escape(product["name"], quote=True)} por WhatsApp">'
            "WhatsApp</a>")


def product_card(product: dict, rates: dict, history: list,
                 stores_by_id: dict | None = None) -> str:
    tpl = (PARTIALS_DIR / "product_card.html").read_text(encoding="utf-8")
    # Atributos de datos para búsqueda / ordenación / paginación (P0-7).
    cur = current_amount(product)
    stats = price_history_stats(product["id"], history,
                                product["price"]["currency"])
    ratio = ""
    if cur is not None and stats["min"]:
        ratio = f"{cur / stats['min']:.4f}"
    ctx = {
        "slug": product["id"],
        "name": product["name"],
        "niche_code": "TECH" if product["niche"] == "tech" else "FITNESS",
        "category": product["category"],
        "category_label": CATEGORY_LABELS[product["category"]],
        "price_status": product["price"]["status"],
        "data_name": normalize_search_text(product["name"]),
        "data_price": "" if cur is None else str(cur),
        "data_ratio": ratio,
        "data_date": product["price"].get("source_date") or "",
        "data_value": str(value_score(product, history)["total"]),
        # Filtros comerciales (P1): tienda, marca, descuento, estado
        # de verificación y costo por 100 g (solo suplementos).
        # G09: la tienda es la del precio/link real (first_linked_store),
        # nunca una tienda con link null (caso XM5: Amazon sin link).
        "data_store": first_linked_store(product) or "",
        "data_brand": brand_key(product["name"]),
        "data_brand_label": brand_label(brand_key(product["name"])),
        "data_discount": (
            "" if list_discount_raw(product) is None
            else f"{list_discount_raw(product)[1]:.4f}".rstrip("0").rstrip(".")
        ),
        "data_verified": (
            "1" if product["price"]["status"] == "verified" else "0"
        ),
        "data_unit": (
            "" if price_per_100g(product) is None
            else str(price_per_100g(product))
        ),
        # G-VOTO: neto de votos (up - down) para la ordenación "Más
        # votadas"; lo rellena main.js con GET /api/votes (en el build
        # todos parten de 0).
        "data_votes": "0",
        "vote_html": vote_html(product, "card"),
        "card_value": value_chip_html(product, history),
        "card_image": card_image_html(product),
        # La tienda del precio/link real (G09) como atributo de datos:
        # el JS arma las opciones del filtro de tienda desde aquí (la
        # píldora visible se quitó de la tarjeta simplificada).
        "data_store_label": (
            html.escape((stores_by_id or {}).get(
                first_linked_store(product) or "", {}).get(
                "name", first_linked_store(product) or ""))
            if product.get("stores") else ""
        ),
        "card_price": card_price_html(product),
        "card_provenance": card_provenance_html(product),
        "card_minimum": card_minimum_html(product, history),
        "card_share": card_share_html(product),
    }
    # Phase 3: "Nuevo en radar" pill only when existing real date logic qualifies (0 <= age <= 7 days).
    _src_date = product["price"].get("source_date") or ""
    _new_pill = ""
    if is_valid_date(_src_date):
        _age_days = (date.fromisoformat(hoy_mexico()) - date.fromisoformat(_src_date)).days
        if 0 <= _age_days <= 7:
            _new_pill = '<span class="card-new-pill">Nuevo en radar</span>'
    ctx["card_new_pill"] = _new_pill
    return render_template(tpl, ctx)


# Catálogo normalizado de marcas (G07, auditoría ChatGPT 3 dic 2026):
# token (minúsculas, sin acentos) -> (clave, etiqueta para mostrar).
# La primera palabra del nombre NO es la marca ("Banco de Ejercicio
# Bywell" no es marca "Banco", ni "Caminadora" es marca SIGNA): se
# busca un token conocido en cualquier posición del nombre. Sin token
# conocido: sin marca (""). Soundcore es marca de Anker; POCO es marca
# propia (no Xiaomi); Tapo es la línea de hogar de TP-Link; "Mario" es
# Nintendo; "HS Hero Sport" necesita los dos tokens.
BRAND_TOKENS = {
    "ugreen": ("ugreen", "UGREEN"),
    "anker": ("anker", "Anker"),
    "soundcore": ("anker", "Anker"),
    "xiaomi": ("xiaomi", "Xiaomi"),
    "poco": ("poco", "POCO"),
    "haylou": ("haylou", "HAYLOU"),
    "huawei": ("huawei", "Huawei"),
    "ninja": ("ninja", "Ninja"),
    "samsung": ("samsung", "Samsung"),
    "gamesir": ("gamesir", "GameSir"),
    "8bitdo": ("8bitdo", "8BitDo"),
    "baseus": ("baseus", "Baseus"),
    "soundpeats": ("soundpeats", "SoundPEATS"),
    "1more": ("1more", "1MORE"),
    "amazon": ("amazon", "Amazon"),
    "birdman": ("birdman", "Birdman"),
    "qcy": ("qcy", "QCY"),
    "colmi": ("colmi", "COLMI"),
    "realme": ("realme", "realme"),
    "ayn": ("ayn", "AYN"),
    "sony": ("sony", "Sony"),
    "optimum": ("optimum", "Optimum Nutrition"),
    "tp-link": ("tp-link", "TP-Link"),
    "tapo": ("tapo", "Tapo"),
    "magcubic": ("magcubic", "Magcubic"),
    "moondrop": ("moondrop", "MOONDROP"),
    "aiwa": ("aiwa", "AIWA"),
    "jbl": ("jbl", "JBL"),
    "dreame": ("dreame", "Dreame"),
    "redmi": ("redmi", "Redmi"),
    "thermalright": ("thermalright", "Thermalright"),
    "cubot": ("cubot", "Cubot"),
    "msi": ("msi", "MSI"),
    "rog": ("rog", "ROG"),
    "nintendo": ("nintendo", "Nintendo"),
    "mario": ("nintendo", "Nintendo"),
    "miyoo": ("miyoo", "Miyoo"),
    "xreal": ("xreal", "XREAL"),
    "mountup": ("mountup", "MOUNTUP"),
    "logitech": ("logitech", "Logitech"),
    "signa": ("signa", "SIGNA"),
    "cellucor": ("cellucor", "Cellucor"),
    "kz": ("kz", "KZ"),
    "garmin": ("garmin", "Garmin"),
    "honor": ("honor", "Honor"),
    "nothing": ("nothing", "Nothing"),
    "tangzu": ("tangzu", "TANGZU"),
    "anbernic": ("anbernic", "Anbernic"),
    "playstation": ("playstation", "PlayStation"),
    "marshall": ("marshall", "Marshall"),
    "roborock": ("roborock", "Roborock"),
    "amazfit": ("amazfit", "Amazfit"),
    "bose": ("bose", "Bose"),
    "vention": ("vention", "Vention"),
    "skullcandy": ("skullcandy", "Skullcandy"),
    "infinix": ("infinix", "Infinix"),
    "hisense": ("hisense", "Hisense"),
    "tcl": ("tcl", "TCL"),
    "ajazz": ("ajazz", "AJAZZ"),
    "hifiman": ("hifiman", "HIFIMAN"),
    "bluelander": ("bluelander", "Bluelander"),
    "altera": ("altera", "Altera"),
    "bywell": ("bywell", "Bywell"),
    "lincky": ("lincky", "Lincky"),
    "joyee": ("joyee", "Joyee"),
    "monzo": ("monzo", "MONZO"),
    "oneodio": ("oneodio", "OneOdio"),
    "fifine": ("fifine", "FIFINE"),
    "doogee": ("doogee", "DOOGEE"),
    "netac": ("netac", "Netac"),
    "trn": ("trn", "TRN"),
    "enchen": ("enchen", "ENCHEN"),
}
BRAND_LABELS = {key: label for key, label in BRAND_TOKENS.values()}
BRAND_LABELS["hs-hero-sport"] = "HS Hero Sport"


def _brand_tokens(name: str) -> list:
    """Tokens del nombre para buscar la marca: minúsculas, sin acentos,
    guiones internos conservados (tp-link, 8bitdo, 1more)."""
    text = normalize_search_text(name or "")
    return [t for t in re.split(r"[^a-z0-9-]+", text) if t]


def brand_key(name: str) -> str:
    """Marca canónica del nombre (G07): se busca un token conocido en
    cualquier posición, con prioridad para los casos con dos marcas en
    el nombre (POCO antes que Xiaomi, Tapo antes que TP-Link, Soundcore
    = Anker, Mario = Nintendo, "Hero Sport" = HS Hero Sport). Sin token
    conocido: "" (el producto no entra en el filtro de marcas)."""
    tokens = _brand_tokens(name)
    if not tokens:
        return ""
    if "hero" in tokens and "sport" in tokens:
        return "hs-hero-sport"
    for special in ("mario", "poco", "soundcore", "tapo"):
        if special in tokens:
            return BRAND_TOKENS[special][0]
    for tok in tokens:
        if tok in BRAND_TOKENS:
            return BRAND_TOKENS[tok][0]
    return ""


def brand_label(key: str) -> str:
    """Etiqueta para mostrar de una clave de marca (G07): "JBL", no
    "Jbl"; "TP-Link", no "Tp-link"."""
    return BRAND_LABELS.get(key or "", "")



def cheaper_alternatives_html(product: dict, publishable: list,
                              stores_by_id: dict | None = None) -> str:
    """Hasta tres opciones documentadas con precio de publicación menor,
    ordenadas por cercanía de precio. El llamador limita las candidatas
    a los modelos de la comparativa editorial."""
    cur = current_amount(product)
    if cur is None or (product.get("price") or {}).get("currency") != "MXN":
        return ""
    cands = []
    for p in publishable:
        if p["id"] == product["id"] or p["category"] != product["category"]:
            continue
        amt = current_amount(p)
        if amt is None or amt >= cur:
            continue
        if (p.get("price") or {}).get("currency") != "MXN":
            continue
        cands.append((amt, p))
    cands.sort(key=lambda x: x[0], reverse=True)
    cands = cands[:3]
    if not cands:
        return ""
    rows = ""
    for amt, p in cands:
        store_id = first_linked_store(p)
        store_name = ""
        if store_id and stores_by_id:
            store_name = stores_by_id.get(store_id, {}).get("name", "")
        meta = " · ".join(x for x in [
            store_name,
            f"verificado el {p['price'].get('source_date')}"
            if p["price"].get("source_date") else "",
        ] if x)
        rows += (
            '<li><a class="cta-more-row" '
            f'href="/producto/{html.escape(p["id"], quote=True)}/?utm_source=ficha&utm_medium=opciones-por-menos">'
            f'<span class="cta-more-main"><strong>{html.escape(p["name"])}</strong>'
            f'<span>{html.escape(meta)}</span></span>'
            f'<span class="cta-more-pay">{html.escape(format_money(amt, "MXN"))}'
            f'<span class="cta-more-save">{html.escape(format_money(cur - amt, "MXN"))} menos</span></span>'
            '<span class="cta-more-chevron" aria-hidden="true">›</span></a></li>'
        )
    return (
        '<section class="cta-more" aria-labelledby="titulo-por-menos">'
        '<h3 id="titulo-por-menos">Opciones por menos</h3>'
        f'<ul class="cta-more-list">{rows}</ul></section>'
    )


def step_up_html(product: dict, publishable: list,
                 stores_by_id: dict | None = None) -> str:
    """Opción documentada con precio de publicación superior más cercano,
    hasta +60 % del precio de esta ficha."""
    cur = current_amount(product)
    if cur is None or (product.get("price") or {}).get("currency") != "MXN":
        return ""
    cands = []
    for p in publishable:
        if p["id"] == product["id"] or p["category"] != product["category"]:
            continue
        amt = current_amount(p)
        if amt is None or amt <= cur or amt > cur * 1.6:
            continue
        if (p.get("price") or {}).get("currency") != "MXN":
            continue
        cands.append((amt, p))
    if not cands:
        return ""
    amt, p = min(cands, key=lambda x: x[0])
    store_id = first_linked_store(p)
    store_name = ""
    if store_id and stores_by_id:
        store_name = stores_by_id.get(store_id, {}).get("name", "")
    meta = " · ".join(x for x in [
        store_name,
        f"verificado el {p['price'].get('source_date')}"
        if p["price"].get("source_date") else "",
    ] if x)
    return (
        '<section class="cta-more" aria-labelledby="titulo-escalon">'
        '<h3 id="titulo-escalon">Opción de mayor precio</h3>'
        '<ul class="cta-more-list"><li><a class="cta-more-row" '
        f'href="/producto/{html.escape(p["id"], quote=True)}/?utm_source=ficha&utm_medium=escalon-arriba">'
        f'<span class="cta-more-main"><strong>{html.escape(p["name"])}</strong>'
        f'<span>{html.escape(meta)}</span></span>'
        f'<span class="cta-more-pay">{html.escape(format_money(amt, "MXN"))}'
        f'<span class="cta-more-save">{html.escape(format_money(amt - cur, "MXN"))} más</span></span>'
        '<span class="cta-more-chevron" aria-hidden="true">›</span></a></li></ul>'
        '</section>'
    )


def plus_100_html(product: dict, publishable: list,
                  stores_by_id: dict | None = None) -> str:
    """«Por hasta MX$100 más» (loop 20 dic 2026, Astra 6.3 Light):
    misma categoría, verificado MXN entre +1 y +100, máx. 3 por
    diferencia ascendente, tienda y fecha. Excluye el producto de «Un escalón arriba»
    (antiduplicación Gemini) y se oculta sin otros candidatos.
    Verificación <=30 días respecto a la más reciente del pool.
    Precio mayor no prueba mayor calidad: sin «mejor» ni «vale»."""
    cur = current_amount(product)
    if cur is None or (product.get("price") or {}).get("currency") != "MXN":
        return ""
    dates = [q["price"].get("source_date") for q in publishable
             if is_valid_date((q.get("price") or {}).get("source_date"))]
    ref = max(dates) if dates else None
    def fresh(q):
        d = (q.get("price") or {}).get("source_date")
        if not ref or not is_valid_date(d):
            return False
        return (date.fromisoformat(ref) - date.fromisoformat(d)).days <= 30
    if not fresh(product):
        return ""
    cands = []
    for q in publishable:
        if q["id"] == product["id"] or q["category"] != product["category"]:
            continue
        amt = current_amount(q)
        if amt is None or (q.get("price") or {}).get("currency") != "MXN":
            continue
        if amt > cur and not fresh(q):
            continue
        if amt > cur:
            cands.append((amt, q))
    if not cands:
        return ""
    # Antiduplicación (Gemini Helio Alto): el más cercano ya lo muestra
    # «Un escalón arriba»; aquí van los DEMÁS dentro de +MX$100.
    nearest_id = min(cands, key=lambda x: x[0])[1]["id"]
    in_range = sorted((c for c in cands
                       if 0 < c[0] - cur <= 100 and c[1]["id"] != nearest_id),
                      key=lambda x: x[0])[:3]
    if not in_range:
        return ""
    rows = ""
    for amt, q in in_range:
        store_id = first_linked_store(q)
        store_name = ""
        if store_id and stores_by_id:
            store_name = stores_by_id.get(store_id, {}).get("name", "")
        meta = " · ".join(x for x in [
            store_name,
            f"verificado el {q['price'].get('source_date')}",
        ] if x)
        rows += (
            '<li><a class="cta-more-row" '
            f'href="/producto/{html.escape(q["id"], quote=True)}/?utm_source=ficha&utm_medium=por-100-mas">'
            f'<span class="cta-more-main"><strong>{html.escape(q["name"])}</strong>'
            f'<span>{html.escape(meta)}</span></span>'
            f'<span class="cta-more-pay">{html.escape(format_money(amt, "MXN"))}'
            f'<span class="cta-more-save">+{html.escape(format_money(amt - cur, "MXN"))}</span></span>'
            '<span class="cta-more-chevron" aria-hidden="true">›</span></a></li>'
        )
    return (
        '<section class="cta-more" aria-labelledby="titulo-por-100">'
        '<h3 id="titulo-por-100">Por hasta MX$100 más</h3>'
        f'<ul class="cta-more-list">{rows}</ul></section>'
    )

def related_products_html(product: dict, publishable: list, rates: dict,
                          history: list, limit: int = 4,
                          stores_by_id: dict | None = None) -> str:
    """Productos relacionados en la ficha (P1-14 + G11): primero misma
    categoría con precio ±25% y marca distinta (alternativa real, no
    más de lo mismo); luego misma categoría. Mejor 3 pertinentes que
    4 con 1 irrelevante: el 4º solo entra si también es de la misma
    categoría; si la categoría da menos de 3, se completa hasta 3 con
    el mismo nicho y luego el resto. Siempre publicables y sin el
    propio producto."""
    out: list[dict] = []
    seen = {product["id"]}

    def add(pool: list) -> None:
        for p in pool:
            if p["id"] not in seen:
                seen.add(p["id"])
                out.append(p)

    by_name = sorted(publishable, key=lambda p: p["name"])
    cur = current_amount(product)
    brand = brand_key(product["name"])

    def in_range(p: dict) -> bool:
        pc = current_amount(p)
        return (cur is not None and pc is not None
                and abs(pc - cur) <= cur * 0.25)

    add([p for p in by_name
         if p["category"] == product["category"]
         and brand_key(p["name"]) != brand and in_range(p)])
    add([p for p in by_name if p["category"] == product["category"]])
    if len(out) >= limit:
        out = out[:limit]
    else:
        # Menos de 4 en la misma categoría: completar hasta 3 con el
        # mismo nicho y, en último caso, el resto del catálogo.
        add([p for p in by_name if p["niche"] == product["niche"]])
        add(by_name)
        out = out[:3]
    if not out:
        return ""
    cards = "".join(product_card(p, rates, history, stores_by_id)
                    for p in out)
    return (
        '<section class="related-products" aria-label="Productos relacionados">'
        "<h2>También te puede interesar</h2>"
        f'<div class="product-grid">{cards}</div>'
        "</section>"
    )


# Pares documentados en una comparativa publicada sobre el mismo uso.
PRODUCT_COMPARISONS = {
    "hub-usb-c-416-vs-487-ugreen-4k30-vs-uno-10gbps-mexico-2026": {
        "ugreen-hub-usb-c-6-en-1-4k30hz", "ugreen-uno-hub-6-en-1",
    },
    "iem-cable-571-vs-647-tangzu-waner-sg-ii-moondrop-chu-ii-mexico-2026": {
        "tangzu-waner-sg-ii", "moondrop-chu-ii",
    },
}


def product_price_comparison_html(product: dict, post: dict, candidates: list,
                                  stores_by_id: dict) -> str:
    options = (cheaper_alternatives_html(product, candidates, stores_by_id)
               + plus_100_html(product, candidates, stores_by_id)
               + step_up_html(product, candidates, stores_by_id))
    price_note = (
        '<p>Las opciones muestran precios de publicación. Consulta la '
        'comparativa para ver los totales observados al pagar.</p>'
        if options else ""
    )
    return (
        '<section class="product-comparison" aria-labelledby="product-comparison-title">'
        '<h2 id="product-comparison-title">Comparación de productos</h2>'
        f'<p><a href="/blog/{post["slug"]}/">Ver la comparación publicada '
        'de usos, condiciones y precios</a></p>'
        f'{price_note}{options}</section>'
    )


def radar_panel_html(featured: dict | None, history: list, rates: dict,
                     stores_by_id: dict | None = None) -> str:
    """Panel 'Radar del día': el destacado, o un estado honesto si no hay
    ningún producto publicable (hoy todos los links son null)."""
    if featured is None:
        return (
            '<aside class="radar-panel" aria-label="Radar del producto del día">'
            '<div class="radar-panel-head">'
            '<span class="eyebrow">RADAR DEL DÍA</span>'
            "</div>"
            '<h2 class="radar-title">Próximamente</h2>'
            '<p class="radar-verdict radar-verdict--good">'
            "El radar del día aparece cuando el primer producto tenga su "
            "link de referido verificado.</p>"
            "</aside>"
        )
    verdict, tone = featured_verdict(featured, history)
    niche_code = "TECH" if featured["niche"] == "tech" else "FITNESS"
    # Sin gráfica con <5 obs o <7 días (regla P0-4): en su lugar, la
    # línea honesta "En monitoreo desde…" de history_html.
    chart_svg = history_sparkline_html(featured, history, 320, 96, "hero")
    chart_html = (
        f'<div class="radar-chart">{chart_svg}</div>'
        if chart_svg else history_html(featured, history)
    )
    # UX Apple v2 (loop 19 dic): un solo «Ver oferta» afiliado en el hero,
    # a la tienda del precio real (first_linked_store); la ficha queda
    # como enlace secundario. Sin link efectivo no se promete oferta.
    store_id = first_linked_store(featured)
    offer_url = (featured.get("links") or {}).get(store_id or "")
    store_name = ((stores_by_id or {}).get(store_id or "") or {}).get(
        "name", store_id or "")
    offer_html = (
        f'<a class="radar-offer" href="{html.escape(offer_url, quote=True)}" '
        'rel="sponsored nofollow noopener noreferrer" target="_blank" '
        f'data-click-product="{html.escape(featured["id"], quote=True)}" '
        f'data-click-store="{html.escape(store_id or "", quote=True)}">'
        f"Ver oferta en {html.escape(store_name)} →</a>"
        if offer_url else ""
    )
    return (
        '<aside class="radar-panel" aria-label="Radar del producto del día">'
        '<div class="radar-panel-head">'
        '<span class="eyebrow">RADAR DEL DÍA</span>'
        f'<span class="radar-meta">{niche_code} · {featured["category"].upper()}</span>'
        "</div>"
        '<h2 class="radar-title">'
        f'<a href="/producto/{featured["id"]}/">{html.escape(featured["name"])}</a>'
        "</h2>"
        f"{price_html(featured, rates)}"
        f"{card_discount_html(featured)}"
        f"{chart_html}"
        f'<p class="radar-verdict radar-verdict--{tone}">{verdict_text_html(verdict)}</p>'
        f"{offer_html}"
        f'<a class="radar-link radar-link--btn" href="/producto/{featured["id"]}/">'
        "¿Vale la pena? Ver el producto →</a>"
        "</aside>"
    )


def hero_radar_deck_html(verified_sorted: list, history: list, rates: dict,
                         stores_by_id: dict | None = None) -> str:
    """Mini-deck del héroe con exactamente 3 ofertas reales de 'Radar del Día'.
    Reutiliza featured_order(verified, history), value_score, featured_verdict,
    product_image_url y history_sparkline_html sin inventar datos, precios ni puntos."""
    items = verified_sorted[:3]
    if not items:
        return ""
    total = len(items)
    cards = []
    for idx, prod in enumerate(items):
        vs = value_score(prod, history)
        score = vs["total"]
        score_pct = max(0, min(100, int(round(score))))
        verdict, tone = featured_verdict(prod, history)
        verdict_html = (
            f'<p class="hero-deck-verdict hero-deck-verdict--{html.escape(tone, quote=True)}">'
            f'{verdict_text_html(verdict)}</p>'
            if verdict else ""
        )
        niche_code = "TECH" if prod["niche"] == "tech" else "FITNESS"
        category_raw = str(prod.get("category") or "").replace("-", " ").strip().upper()
        eyebrow_text = (
            f"RADAR · {niche_code} · {category_raw}"
            if category_raw and category_raw != niche_code
            else f"RADAR · {niche_code}"
        )
        stats = price_history_stats(
            prod["id"], history, prod["price"]["currency"])
        status_label, status_cls = history_label(stats)
        status_html = (
            f'<span class="hero-deck-status {html.escape(status_cls, quote=True)}">'
            f'{html.escape(status_label)}</span>'
            if status_label else ""
        )
        store_id = first_linked_store(prod)
        offer_url = (prod.get("links") or {}).get(store_id or "")
        store_name = ((stores_by_id or {}).get(store_id or "") or {}).get(
            "name", store_id or "")
        source_date = (prod.get("price") or {}).get("source_date") or ""
        quality_note = ((vs.get("quality") or {}).get("note") or "").strip()
        meta_items = []
        if store_name:
            meta_items.append(
                f'<span class="hero-deck-meta-item">{html.escape(store_name)}</span>'
            )
        if is_valid_date(source_date):
            meta_items.append(
                '<span class="hero-deck-meta-item">'
                f'Verificado <time datetime="{html.escape(source_date, quote=True)}">'
                f'{html.escape(format_date_es(source_date))}</time></span>'
            )
        if quality_note:
            meta_items.append(
                f'<span class="hero-deck-meta-item">{html.escape(quality_note)}</span>'
            )
        meta_html = (
            f'<div class="hero-deck-meta">{"".join(meta_items)}</div>'
            if meta_items else ""
        )
        image = prod.get("image")
        if image:
            loading = "eager" if idx == 0 else "lazy"
            priority = ' fetchpriority="high"' if idx == 0 else ""
            media_html = (
                '<div class="hero-deck-media">'
                f'{status_html}'
                f'<img class="hero-deck-img" src="{html.escape(product_image_url(image), quote=True)}" '
                f'alt="{html.escape(prod["name"], quote=True)}" '
                f'width="{PRODUCT_IMAGE_WIDTH}" height="{PRODUCT_IMAGE_HEIGHT}" '
                f'loading="{loading}"{priority} decoding="async">'
                '</div>'
            )
        else:
            media_html = (
                '<div class="hero-deck-media hero-deck-media--fallback" aria-hidden="true">'
                f'{status_html}'
                f'<span class="hero-deck-fallback-kicker">{html.escape(eyebrow_text)}</span>'
                f'<span class="hero-deck-fallback-score">{score_pct}<small>/100</small></span>'
                '</div>'
            )
        chart_svg = history_sparkline_html(prod, history, 220, 48, "hero")
        chart_html = f'<div class="hero-deck-chart">{chart_svg}</div>' if chart_svg else ""
        offer_html = (
            f'<a class="hero-deck-cta" href="{html.escape(offer_url, quote=True)}" '
            'rel="sponsored nofollow noopener noreferrer" target="_blank" '
            f'data-click-product="{html.escape(prod["id"], quote=True)}" '
            f'data-click-store="{html.escape(store_id or "", quote=True)}">'
            f'Ver en {html.escape(store_name)} →</a>'
            if offer_url else ""
        )
        active_cls = " is-active" if idx == 0 else (" is-next" if idx == 1 else " is-back")
        aria_hidden = "false" if idx == 0 else "true"
        tabindex = "0" if idx == 0 else "-1"
        cards.append(
            f'<article class="hero-deck-card{active_cls}" data-deck-card="{idx}" '
            f'aria-hidden="{aria_hidden}">'
            '<div class="hero-deck-card-head">'
            f'<span class="eyebrow">{html.escape(eyebrow_text)}</span>'
            '<div class="hero-deck-score-wrap">'
            f'<span class="hero-deck-score">Score {score}/100</span>'
            '<span class="hero-deck-score-bar" aria-hidden="true">'
            f'<span class="hero-deck-score-fill" style="width:{score_pct}%"></span>'
            '</span>'
            '</div>'
            '</div>'
            f'{media_html}'
            '<h3 class="hero-deck-title">'
            f'<a href="/producto/{prod["id"]}/" tabindex="{tabindex}">'
            f'{html.escape(prod["name"])}</a></h3>'
            f'<div class="hero-deck-price">{price_html(prod, rates)}</div>'
            f'{meta_html}'
            f'{verdict_html}'
            f'{chart_html}'
            '<div class="hero-deck-actions">'
            f'{offer_html.replace("<a ", f"<a tabindex={chr(34)}{tabindex}{chr(34)} ", 1) if offer_html else ""}'
            f'<a class="hero-deck-detail" href="/producto/{prod["id"]}/" tabindex="{tabindex}">Ficha</a>'
            '</div>'
            '</article>'
        )
    tt_id = "hero-score-tooltip"
    return (
        '<aside class="hero-deck" data-hero-deck aria-label="Radar del Día: 3 ofertas destacadas">'
        '<div class="hero-deck-top">'
        '<span class="hero-deck-label">Radar del Día</span>'
        '<div class="hero-deck-info">'
        f'<button type="button" class="score-tooltip-trigger" data-score-tooltip-trigger '
        f'aria-describedby="{tt_id}" aria-expanded="false" '
        'aria-label="¿Cómo se calcula el score y la gráfica?">?</button>'
        f'<div id="{tt_id}" class="score-tooltip" role="tooltip" hidden>'
        'Score real de valor Gangaka (0–100) basado en precio verificado, '
        'historial real y especificaciones. La gráfica solo se dibuja con '
        'datos reales observados.</div>'
        '</div>'
        '</div>'
        f'<div class="hero-deck-stack" data-deck-stack>{"".join(cards)}</div>'
        '<div class="hero-deck-controls">'
        f'<span class="hero-deck-counter" data-deck-counter aria-live="polite">1 / {total}</span>'
        '<button type="button" class="hero-deck-next" data-deck-next '
        'aria-label="Siguiente oferta del Radar del Día">Siguiente →</button>'
        '</div>'
        '</aside>'
    )


def category_quick_html(cat_products: list) -> str:
    """Respuesta rapida fechada de categoria (loop 25 dic 2026, adaptado
    de PromoDescuentos vigencia visible): n productos, precio MXN mas
    bajo registrado y fecha de revision mas reciente. Solo precios MXN
    con monto; sin inventar vigencia ni ahorro."""
    mxn = [pr["price"]["amount"] for pr in cat_products
           if pr.get("price", {}).get("currency") == "MXN"
           and isinstance(pr["price"].get("amount"), (int, float))]
    dates = [pr["price"]["source_date"] for pr in cat_products
             if pr.get("price", {}).get("source_date")]
    if not cat_products or not mxn or not dates:
        return ""
    return (f'<p class="page-subtitle"><strong>En corto:</strong> '
            f'{len(cat_products)} productos seguidos, desde '
            f'MX${min(mxn):,.0f} segun nuestro ultimo registro; '
            f'revisión más reciente el {max(dates)}. '
            f'El precio de cada ficha manda.</p>')


def category_links_html(niche_id: str, publishable: list) -> str:
    """Chips de categorías del nicho (P1-15): enlazan a /categoria/<slug>/.
    Solo categorías con productos publicables en ese nicho.
    En móvil las chips viven detrás del botón «Categorías» (3 dic 2026,
    captura de Cassiel 15:41): el nav es el panel animado
    (id categorias-nicho) y el envoltorio interno es el que se pliega
    con grid-template-rows 0fr→1fr (misma técnica que el menú del
    header). Sin JS el panel queda visible como fila."""
    cats = sorted({p["category"] for p in publishable if p["niche"] == niche_id})
    if not cats:
        return ""
    links = "".join(
        f'<a class="meta-chip" href="/categoria/{c}/">'
        f"{html.escape(CATEGORY_LABELS[c])}</a>"
        for c in cats
    )
    return (
        '<nav class="category-chips categories-panel" id="categorias-nicho" '
        'aria-label="Categorías"><div class="categories-panel-inner">'
        f"{links}</div></nav>"
    )


# Bandas de presupuesto (auditoría Gemini Top 4, 3 dic 2026): las
# páginas «Alternativas por presupuesto y uso» agrupan el catálogo por
# categoría × banda. Las bandas son fijas y en MXN (todo el catálogo
# está en MXN). Solo se crea la página si la banda tiene al menos
# BUDGET_MIN_PRODUCTS productos en esa categoría: con 1 producto no
# hay alternativas que comparar.
BUDGET_BANDS = (
    (None, 500, "menos-de-500", "menos de MX$500"),
    (500, 1000, "500-a-1000", "de MX$500 a MX$1,000"),
    (1000, 2500, "1000-a-2500", "de MX$1,000 a MX$2,500"),
    (2500, 5000, "2500-a-5000", "de MX$2,500 a MX$5,000"),
    (5000, None, "mas-de-5000", "más de MX$5,000"),
)
BUDGET_MIN_PRODUCTS = 2


def budget_band(amount: float) -> tuple | None:
    """Banda de presupuesto de un precio de ficha (MXN) o None."""
    for band in BUDGET_BANDS:
        lo, hi, _slug, _label = band
        if (lo is None or amount >= lo) and (hi is None or amount < hi):
            return band
    return None


def budget_pages(publishable: list, history: list) -> list:
    """Páginas «Alternativas por presupuesto y uso»: una por
    categoría × banda con al menos BUDGET_MIN_PRODUCTS productos
    publicables con precio verificado. Orden: Valor desc, precio asc,
    id. Devuelve [{category, niche, band, slug, label, url,
    products}]. El nicho es el mayoritario de la categoría (igual
    que en las páginas por categoría)."""
    pages = []
    for cat_id in sorted({p["category"] for p in publishable}):
        cat_products = [p for p in publishable if p["category"] == cat_id]
        niche_counts = Counter(p["niche"] for p in cat_products)
        cat_niche = sorted(
            niche_counts, key=lambda n: (-niche_counts[n], n)
        )[0]
        for band in BUDGET_BANDS:
            lo, hi, slug, label = band
            members = []
            for p in cat_products:
                if p["price"]["status"] != "verified":
                    continue
                cur = current_amount(p)
                if cur is None:
                    continue
                if lo is not None and cur < lo:
                    continue
                if hi is not None and cur >= hi:
                    continue
                members.append(p)
            if len(members) < BUDGET_MIN_PRODUCTS:
                continue
            members.sort(key=lambda p: (
                -value_score(p, history)["total"],
                current_amount(p),
                p["id"],
            ))
            pages.append({
                "category": cat_id,
                "niche": cat_niche,
                "band": band,
                "slug": slug,
                "label": label,
                "url": f"/alternativas/{cat_id}/{slug}/",
                "products": members,
            })
    return pages


def budget_links_html(category_id: str, pages: list,
                      exclude_url: str | None = None) -> str:
    """Sección «Alternativas por presupuesto» de una página de
    categoría (o de una página de presupuesto, que excluye su propia
    banda): enlaces a las bandas de esa categoría que tienen página.
    Vacío si la categoría no tiene ninguna (consolas y localizadores,
    con 1 producto cada una, no tienen página de alternativas)."""
    links = "".join(
        f'<a class="meta-chip" href="{bp["url"]}">'
        f"{html.escape(bp['label'])}</a>"
        for bp in pages
        if bp["category"] == category_id and bp["url"] != exclude_url
    )
    if not links:
        return ""
    return (
        '<section class="container section-block" '
        'aria-label="Alternativas por presupuesto">'
        '<div class="section-head"><div>'
        '<p class="eyebrow">POR PRESUPUESTO</p>'
        "<h2>Alternativas por presupuesto</h2>"
        '<p class="section-note">Si tu presupuesto manda, empieza por '
        "la banda que te toca: los mismos productos de esta categoría, "
        "ordenados por Valor dentro de cada banda.</p>"
        "</div></div>"
        '<nav class="category-chips" aria-label="Por presupuesto">'
        f"{links}</nav></section>"
    )


# Setup remoto (auditoría Gemini Top 6, 3 dic 2026): categorías del
# catálogo que sirven para armar un espacio de trabajo en casa. Solo
# tecnología de escritorio: audio (audífonos para llamadas y roles de
# voz), PC y hardware, tablets, celulares y hogar inteligente. Fuera:
# wearables, equipo de entrenamiento, juegos, cocina, suplementos,
# handhelds, consolas, TV, robots y localizadores — no son escritorio.
SETUP_CATEGORIES = ("audio", "pc-hardware", "tablets", "celulares",
                    "hogar-inteligente")


def setup_groups(publishable: list, history: list) -> list:
    """Grupos de /setup-remoto/: un grupo por categoría de
    SETUP_CATEGORIES con al menos 1 producto publicable con precio
    verificado. Orden dentro de cada grupo: Valor desc, precio asc,
    id. Devuelve [{category, label, products}]."""
    groups = []
    for cat_id in SETUP_CATEGORIES:
        members = [p for p in publishable
                   if p["category"] == cat_id
                   and p["price"]["status"] == "verified"
                   and current_amount(p) is not None]
        if not members:
            continue
        members.sort(key=lambda p: (
            -value_score(p, history)["total"],
            current_amount(p),
            p["id"],
        ))
        groups.append({
            "category": cat_id,
            "label": CATEGORY_LABELS[cat_id],
            "products": members,
        })
    return groups


def setup_sections_html(groups: list, rates: dict, history: list,
                        stores_by_id: dict) -> str:
    """Secciones por categoría de /setup-remoto/: título + tarjetas del
    catálogo (precio actual, mínimo observado, chip de Valor)."""
    parts = []
    for group in groups:
        cards = "".join(
            product_card(p, rates, history, stores_by_id)
            for p in group["products"]
        )
        parts.append(
            '<section class="section-block" '
            f'aria-label="{html.escape(group["label"])}">'
            '<div class="section-head"><div>'
            f'<h2>{html.escape(group["label"])}</h2>'
            "<p class=\"section-note\">"
            f"{len(group['products'])} productos con precio verificado, "
            "ordenados por Valor de mayor a menor.</p>"
            "</div></div>"
            f'<div class="product-grid">{cards}</div>'
            "</section>"
        )
    return "\n".join(parts)


def country_links_html(current: str) -> str:
    """Navegación entre países (P1-19): enlaza a las 5 páginas por país."""
    links = ""
    for c in COUNTRIES:
        cls = "meta-chip meta-chip--accent" if c == current else "meta-chip"
        aria = ' aria-current="page"' if c == current else ""
        links += (f'<a class="{cls}" href="/{c}/"{aria}>'
                  f"{html.escape(COUNTRIES[c]['name'])}</a>")
    return f'<nav class="category-chips" aria-label="Países">{links}</nav>'


def hreflang_alternates(site: dict) -> tuple[tuple[str, str], ...]:
    """Alternativas recíprocas entre la portada y los mercados indexables."""
    domain = site["domain"]
    return (
        ("x-default", f"https://{domain}/"),
        *((meta["hreflang"], f"https://{domain}/{country}/")
          for country, meta in COUNTRIES.items()
          if country in COUNTRIES_WITH_LOCAL_PRICES),
    )


def country_products(country_id: str, publishable: list) -> list:
    """Productos que llegan a un país (P1-19): México recibe todo el
    catálogo; los demás solo los de AliExpress (ML MX y Amazon MX solo
    envían dentro de México)."""
    if country_id == "mexico":
        return list(publishable)
    return [p for p in publishable if (p.get("links") or {}).get("aliexpress")]


# --- Juegos digitales ---

GAMES_DIR = DATA_DIR / "games"
ITAD_CACHE_FILE = GAMES_DIR / "itad_cache.json"
GAME_KEY_REGIONS = ("global", "latam", "mx", "por-verificar")


def validate_games(games: list) -> None:
    """Valida data/games.json: ids únicos y válidos, steam_app_id entero,
    key_region conocido, eneba_url ausente o URL https, draft booleano."""
    seen = set()
    for g in games:
        gid = g.get("id")
        if not isinstance(gid, str) or not SLUG_RE.match(gid):
            raise ValueError(f"juego sin id válido: {gid!r}")
        if gid in seen:
            raise ValueError(f"id de juego duplicado: {gid!r}")
        seen.add(gid)
        if not isinstance(g.get("steam_app_id"), int):
            raise ValueError(f"juego {gid}: steam_app_id debe ser entero")
        if g.get("key_region") not in GAME_KEY_REGIONS:
            raise ValueError(
                f"juego {gid}: key_region inválido: {g.get('key_region')!r}")
        url = g.get("eneba_url")
        if url is not None and not (isinstance(url, str)
                                    and url.startswith("https://")):
            raise ValueError(f"juego {gid}: eneba_url debe ser https o null")
        if not isinstance(g.get("draft"), bool):
            raise ValueError(f"juego {gid}: draft debe ser true/false")


def load_itad_cache() -> dict:
    """Mínimos históricos ITAD (data/games/itad_cache.json) o {} si no
    existe. La caché se refresca con `scripts/itad.py cache` desde una
    red no bloqueada: la VM no alcanza api.isthereanydeal.com (403 de
    Cloudflare). Formato: {id-juego: {itad_id, low_mxn, low_shop,
    low_date}}."""
    if not ITAD_CACHE_FILE.is_file():
        return {}
    return load_json(ITAD_CACHE_FILE)


def is_game_publishable(game: dict) -> bool:
    """Puerta de publicación (regla durable): un juego se publica solo si
    no es borrador, su clave activa en México (global/latam/mx), tiene
    link de referido de Eneba y precio Steam de referencia. La EFECTIVIDAD
    del link (que abra la ficha correcta en Eneba) se verifica en el
    navegador antes de quitar el draft: este gate solo comprueba presencia
    y formato, no puede verificar el destino desde la VM."""
    if game.get("draft"):
        return False
    if game.get("key_region") not in ("global", "latam", "mx"):
        return False
    url = game.get("eneba_url")
    if not isinstance(url, str) or not url.startswith("https://"):
        return False
    return game.get("steam_price_mxn") is not None


def game_card_html(game: dict, itad_cache: dict) -> str:
    """Tarjeta de juego para la sección /juegos-digitales/."""
    low = itad_cache.get(game["id"]) or {}
    low_html = ""
    if low.get("low_mxn") is not None:
        low_html = (f'<p class="game-low">Mínimo histórico: '
                    f'{format_money(low["low_mxn"], low.get("low_currency") or "MXN")}</p>')
    return (
        '<article class="product-card game-card">'
        f'<h3><a href="/juegos-digitales/{html.escape(game["id"], quote=True)}/">'
        f'{html.escape(game["name"])}</a></h3>'
        f'<p class="game-meta">{html.escape(game.get("developer") or "")} · '
        f'{html.escape(", ".join(game.get("genres") or []))}</p>'
        f'<p class="game-price">Steam: '
        f'{format_money(game["steam_price_mxn"], "MXN")}</p>'
        f'{low_html}'
        f'<p class="game-reviews">{game["reviews_positive_pct"]}% positivas · '
        f'{game["reviews_total"]:,} opiniones en Steam</p>'
        "</article>"
    )


def game_ficha_html(game: dict, itad_cache: dict) -> str:
    """Cuerpo de la ficha de un juego publicable."""
    low = itad_cache.get(game["id"]) or {}
    low_html = ""
    if low.get("low_mxn") is not None:
        low_html = (
            f'<p>Mínimo histórico: <strong>'
            f'{format_money(low["low_mxn"], low.get("low_currency") or "MXN")}</strong>'
            + (f' en {html.escape(low["low_shop"])}' if low.get("low_shop") else "")
            + (f' ({html.escape(low["low_date"])})' if low.get("low_date") else "")
            + ' · Fuente: <a href="https://isthereanydeal.com/" rel="nofollow">'
              'IsThereAnyDeal</a>.</p>'
        )
    return (
        f'<p class="game-meta">{html.escape(game.get("developer") or "")} · '
        f'{html.escape(", ".join(game.get("genres") or []))}</p>'
        f'<p>Precio de referencia en Steam: <strong>'
        f'{format_money(game["steam_price_mxn"], "MXN")}</strong> '
        f'(verificado {html.escape(game.get("steam_price_date") or "—")}).</p>'
        f'{low_html}'
        f'<p>{game["reviews_positive_pct"]}% de reseñas positivas '
        f'({game["reviews_total"]:,} opiniones en Steam).</p>'
        f'<p>Clave digital para Steam. Región de la clave: '
        f'{html.escape(game["key_region"])} — activa en México.</p>'
        f'<p><a class="buy-button" href="{html.escape(game["eneba_url"], quote=True)}" '
        f'rel="sponsored nofollow noopener noreferrer" target="_blank">Comprar la clave en Eneba →</a></p>'
        f'<p class="follow-honest">Solo vendedores de Eneba con buena '
        f'reputación (500+ reseñas, 98%+). Revisa la reputación del '
        f'vendedor antes de pagar.</p>'
    )


def build_site(out_dir: Path) -> dict:
    """Genera el sitio completo en out_dir. Devuelve el resumen del build."""
    data = load_data()
    site, products, stores = data["site"], data["products"], data["stores"]
    history, rates = data["history"], data["rates"]
    coupons = data["coupons"]
    events = data["events"]
    games = data["games"]
    itad_cache = load_itad_cache()
    publishable_games = [g for g in games if is_game_publishable(g)]
    # El menú de juegos digitales solo existe con juegos publicables.
    site["juegos_nav"] = bool(publishable_games)
    stores_by_id = {s["id"]: s for s in stores}
    products_by_id = {p["id"]: p for p in products}
    posts, post_errors, drafts = load_posts(POSTS_DIR, products_by_id)
    if post_errors:
        raise ValueError("errores en data/posts/: " + "; ".join(post_errors))
    post_by_product = {p["product_id"]: p for p in posts if p["type"] == "product"}
    for _post in posts:
        for _prod in _post.get("offer_products") or []:
            post_by_product.setdefault(_prod["id"], _post)
    comparison_by_product = {}
    for post in posts:
        ids = PRODUCT_COMPARISONS.get(post["slug"])
        if ids:
            candidates = [p for p in post["offer_products"] if p["id"] in ids]
            if {p["id"] for p in candidates} == ids:
                for product_id in ids:
                    comparison_by_product.setdefault(product_id, (post, candidates))
    # Título y descripción de cada post (los de producto se generan desde
    # los datos: nombre + precio + veredicto). Se calculan aquí porque la
    # home y el índice los usan antes de generar las páginas de los posts.
    for post in posts:
        if post["type"] == "product":
            product = post["product"]
            _verdict, tone = featured_verdict(product, history)
            label = VERDICT_LABELS[tone]
            post["display_title"] = (
                f"{product['name']} hoy: {post_price_display(product)} ({label})"
            )
            post["description"] = blog_meta_description(product, history, label)
        else:
            post["display_title"] = post["title"]
            post["description"] = post["description"]
    # Regla del dueño (1 dic 2026): solo se publica lo que tiene link
    # de referido efectivo. Los productos sin link quedan en datos,
    # pendientes de que su link se recoja y se verifique.
    publishable = [p for p in products if is_publishable(p)]

    pages: dict[str, str] = {}

    # Home
    index_tpl = (TEMPLATES_DIR / "index.html").read_text(encoding="utf-8")
    verified = [p for p in publishable if p["price"]["status"] == "verified"]
    verified_sorted = featured_order(verified, history)
    featured = verified_sorted[0] if verified_sorted else None
    default_og = (None if OG_IMAGE_FILE.exists()
                  else first_product_og_image(verified_sorted, site))
    # Sorpresas intercaladas en el feed (loop 19 dic 22:57): cada 8
    # tarjetas una tarjeta de descubrimiento honesta (colección, hoy,
    # alerta, cupones) para alargar el scroll sin descuentos falsos.
    # No son .product-card: el JS las reubica tras ordenar/paginar y
    # las oculta cuando hay filtros activos.
    _surprises = [
        ("caprichos", "✦", "Caprichos", "Caprichos por menos de MX$300",
         "Precios verificados en MXN con fecha y mínimo observado.",
         "/colecciones/caprichos-menos-de-300/?utm_source=home&utm_medium=feed-sorpresa",
         "Ver caprichos"),
        ("presupuesto", "$", "Tu presupuesto", "¿Qué comprar con MX$500?",
         "Solo productos verificados que caben en tu presupuesto.",
         "/colecciones/que-comprar-con-500/?utm_source=home&utm_medium=feed-sorpresa",
         "Ver con MX$500"),
        ("alerta", "◉", "No te lo pierdas", "Alerta por palabra clave",
         "Escribe qué buscas y revisa coincidencias con precio verificado.",
         "/seguimientos/?utm_source=home&utm_medium=feed-sorpresa",
         "Crear mi alerta"),
        ("", "", "Sigue deslizando", "Gangas de hoy",
         "5 verificadas de hoy, una por categoría, sin urgencia falsa.",
         "/hoy/?utm_source=home&utm_medium=feed-sorpresa", "Ver las de hoy"),
        ("", "", "Antes de pagar", "Cupones del día",
         "Promos con vigencia visible; si no está reverificado, lo dice.",
         "/cupones/?utm_source=home&utm_medium=feed-sorpresa",
         "Ver cupones"),
    ]
    _cards = [product_card(p, rates, history, stores_by_id)
              for p in verified_sorted]
    # Joya escondida (loop 19 dic 23:12, ajuste Astra 6.3): UNA sola en el
    # feed, tras la tarjeta 12, de categoría distinta a las primeras 8 y
    # fuera del top del feed (escondida de verdad), solo si su precio MXN
    # se verificó hace <=7 días; si no hay candidata vigente, se omite.
    # CTA principal a la ficha; WhatsApp secundario a la ficha con UTM,
    # nunca afiliado directo ni descuento sin referencia comprobable.
    _joya_html = ""
    _top_cats = {p["category"] for p in verified_sorted[:8]}
    for _cand in verified_sorted[16:]:
        _pr = _cand["price"]
        _amt = current_amount(_cand)
        if (_cand["category"] in _top_cats or _amt is None
                or _pr.get("currency") != "MXN"
                or not is_valid_date(_pr.get("source_date"))):
            continue
        _age = (date.fromisoformat(hoy_mexico())
                - date.fromisoformat(_pr["source_date"])).days
        if _age < 0 or _age > 7:
            continue
        _ficha = (f"https://gangaka.com/producto/{_cand['id']}/"
                  "?utm_source=whatsapp&utm_medium=share"
                  "&utm_campaign=joya-escondida"
                  f"&utm_content={_cand['id']}")
        _wa_text = (f"Joya escondida en Gangaka: {_cand['name']} — "
                    f"{format_money(_amt, 'MXN')} (verificado el "
                    f"{_pr['source_date']}) {_ficha}")
        _wa = "https://wa.me/?text=" + urllib.parse.quote(_wa_text, safe="")
        _joya_html = (
            '<article class="feed-surprise feed-joya">'
            '<p class="eyebrow">Joya escondida</p>'
            f'<h3>{html.escape(_cand["name"])}</h3>'
            '<p>Quizá no venías por esto… '
            f'{html.escape(format_money(_amt, "MXN"))} · verificado el '
            f'{html.escape(_pr["source_date"])}</p>'
            '<a class="feed-surprise-cta" '
            f'href="/producto/{_cand["id"]}/?utm_source=home'
            '&amp;utm_medium=feed-joya">Ver oferta →</a>'
            f'<a class="feed-joya-wa" href="{html.escape(_wa, quote=True)}" '
            'target="_blank" rel="noopener">Compartir por WhatsApp</a>'
            '</article>')
        break
    _feed = []
    for _i, _card in enumerate(_cards):
        _feed.append(_card)
        if _i + 1 == 12 and _joya_html:
            _feed.append(_joya_html)
        if (_i + 1) % 8 == 0:
            variant, icon, eyebrow, title, description, url, cta = (
                _surprises[((_i + 1) // 8 - 1) % len(_surprises)])
            variant_class = f" feed-surprise--{variant}" if variant else ""
            icon_html = (f'<span class="feed-surprise-icon" aria-hidden="true">{icon}</span>'
                         if icon else "")
            _feed.append(
                f'<article class="feed-surprise{variant_class}">'
                f'{icon_html}<p class="eyebrow">{html.escape(eyebrow)}</p>'
                f'<h3>{html.escape(title)}</h3>'
                f'<p class="feed-surprise-description">{html.escape(description)}</p>'
                f'<a class="feed-surprise-cta" href="{html.escape(url, quote=True)}">'
                f'{html.escape(cta)} →</a></article>')
    verified_cards = "".join(_feed)
    if not verified_cards:
        verified_cards = (
            '<div class="empty-state"><p><strong>Aún no hay ofertas publicadas.</strong> '
            "Cada producto aparece aquí solo cuando su link de referido "
            "esté verificado y funcione. Nada se publica sin link de compra."
            "</p></div>"
        )
    index_ctx = {
        "h1": site["h1"],
        "subtitle": site["subtitle"],
        "products_verified": len(verified),
        "products_total": len(publishable),
        "stores_count": len(active_stores(publishable, stores)),
        "tech_count": sum(1 for p in publishable if p["niche"] == "tech"),
        "fitness_count": sum(1 for p in publishable if p["niche"] == "fitness"),
        "radar_panel_html": radar_panel_html(featured, history, rates, stores_by_id),
        "hero_radar_deck_html": hero_radar_deck_html(verified_sorted, history, rates, stores_by_id),
        "verified_cards": verified_cards,
        "flash_html": flash_teaser_html(flash_deals(publishable), rates, history,
                                      stores_by_id),
        "recent_posts_html": recent_posts_html(posts),
        "latest_news_html": latest_news_html(posts),
    }
    pages["/"] = render_page(
        site, rates, render_template(index_tpl, index_ctx),
        f"{site['tagline']} — {site['site_name']}", site["subtitle"], "/",
        "inicio",
        # Sin /og-image.jpg global, la home usa la foto del destacado:
        # una home sin og:image no se comparte ni aparece en Discover.
        og_image=default_og,
        # La home es la x-default del conjunto regional (P1-19).
        hreflang=hreflang_alternates(site),
        head_extra=build_website_jsonld(site),
    )

    # Páginas por nicho
    niche_tpl = (TEMPLATES_DIR / "niche.html").read_text(encoding="utf-8")
    for niche_id, meta in NICHES.items():
        niche_products = sorted(
            (p for p in publishable if p["niche"] == niche_id),
            key=lambda p: p["name"],
        )
        empty_state = ""
        if not niche_products:
            empty_state = (
                '<div class="empty-state"><p><strong>Próximamente.</strong> '
                "Este nicho se está armando: los productos aparecen aquí "
                "solo cuando tienen su link de referido verificado y su "
                "precio verificado. Nada se publica sin link de compra."
                "</p></div>"
            )
        niche_ctx = {
            "niche_title": meta["title"],
            "niche_description": meta["description"],
            "niche_count": len(niche_products),
            "empty_state": empty_state,
            "category_links_html": category_links_html(niche_id, publishable),
            "product_cards": "".join(
                product_card(p, rates, history, stores_by_id)
                for p in niche_products
            ),
        }
        pages[f"/{niche_id}/"] = render_page(
            site, rates, render_template(niche_tpl, niche_ctx)
            + build_breadcrumb_jsonld(
                [("Inicio", "/"), (meta["title"], f"/{niche_id}/")],
                site["domain"],
            ),
            f"{meta['title']} — {site['site_name']}", meta["description"],
            f"/{niche_id}/", niche_id, theme=niche_id,
            og_image=(None if OG_IMAGE_FILE.exists()
                      else first_product_og_image(niche_products, site)),
        )

    # Páginas «Alternativas por presupuesto y uso» (auditoría Gemini
    # Top 4): se calculan una vez y se usan en las páginas de
    # categoría (enlaces) y en la generación de las páginas.
    budget = budget_pages(publishable, history)

    # Páginas por categoría (P1-15): solo categorías con productos
    # publicables. URL propia /categoria/<slug>/; el nicho del
    # breadcrumb es el mayoritario de la categoría (wearables cruza
    # nichos: 16 fitness, 1 tech).
    category_tpl = (TEMPLATES_DIR / "category.html").read_text(encoding="utf-8")
    for cat_id in sorted({p["category"] for p in publishable}):
        cat_products = sorted(
            (p for p in publishable if p["category"] == cat_id),
            key=lambda p: p["name"],
        )
        niche_counts = Counter(p["niche"] for p in cat_products)
        cat_niche = sorted(
            niche_counts, key=lambda n: (-niche_counts[n], n)
        )[0]
        category_ctx = {
            "niche": cat_niche,
            "niche_label": NICHES[cat_niche]["title"],
            "category_label": CATEGORY_LABELS[cat_id],
            "category_description": CATEGORY_DESCRIPTIONS[cat_id],
            "category_count": len(cat_products),
            "category_quick_html": category_quick_html(cat_products),
            "empty_state": "",
            "product_cards": "".join(
                product_card(p, rates, history, stores_by_id)
                for p in cat_products
            ),
            "budget_links_html": budget_links_html(cat_id, budget),
        }
        pages[f"/categoria/{cat_id}/"] = render_page(
            site, rates, render_template(category_tpl, category_ctx)
            + build_breadcrumb_jsonld(
                [("Inicio", "/"),
                 (NICHES[cat_niche]["title"], f"/{cat_niche}/"),
                 (CATEGORY_LABELS[cat_id], f"/categoria/{cat_id}/")],
                site["domain"],
            ),
            f"{CATEGORY_LABELS[cat_id]} — {site['site_name']}",
            CATEGORY_DESCRIPTIONS[cat_id],
            f"/categoria/{cat_id}/", cat_niche, theme=cat_niche,
            og_image=(None if OG_IMAGE_FILE.exists()
                      else first_product_og_image(cat_products, site)),
        )

    # Páginas «Alternativas por presupuesto y uso» (auditoría Gemini
    # Top 4, 3 dic 2026): una por categoría × banda con al menos 2
    # productos. Solo bandas con productos reales; las vacías (o con
    # un solo producto) no se crean. Ordenadas por Valor dentro de
    # cada banda; la tarjeta muestra precio actual, mínimo observado
    # y chip de Valor, con enlace a la ficha.
    alternativas_tpl = (TEMPLATES_DIR / "alternativas.html").read_text(
        encoding="utf-8")
    for bp in budget:
        cat_id = bp["category"]
        desc = (f"{CATEGORY_LABELS[cat_id]} por {bp['label']}: "
                f"{len(bp['products'])} productos con precio verificado, "
                "mínimo observado y puntaje de valor.")
        pages[bp["url"]] = render_page(
            site, rates, render_template(alternativas_tpl, {
                "category": cat_id,
                "category_label": CATEGORY_LABELS[cat_id],
                "band_label": bp["label"],
                "page_description": desc,
                "budget_count": len(bp["products"]),
                "product_cards": "".join(
                    product_card(p, rates, history, stores_by_id)
                    for p in bp["products"]
                ),
                "budget_links_html": budget_links_html(
                    cat_id, budget, exclude_url=bp["url"]),
            }) + build_breadcrumb_jsonld(
                [("Inicio", "/"),
                 (CATEGORY_LABELS[cat_id], f"/categoria/{cat_id}/"),
                 (f"{CATEGORY_LABELS[cat_id]} por {bp['label']}",
                  bp["url"])],
                site["domain"],
            ),
            f"{CATEGORY_LABELS[cat_id]} por {bp['label']} — {site['site_name']}",
            desc,
            bp["url"], bp["niche"], theme=bp["niche"],
            og_image=(None if OG_IMAGE_FILE.exists()
                      else first_product_og_image(bp["products"], site)),
        )

    # Páginas por país (P1-19) + índice /paises/.
    country_tpl = (TEMPLATES_DIR / "country.html").read_text(encoding="utf-8")
    alternates = hreflang_alternates(site)
    noindex_country_paths = {
        f"/{country_id}/" for country_id in COUNTRIES
        if country_id not in COUNTRIES_WITH_LOCAL_PRICES
    }
    for country_id, meta in COUNTRIES.items():
        country_path = f"/{country_id}/"
        country_list = sorted(
            country_products(country_id, publishable),
            key=lambda p: p["name"],
        )
        country_ctx = {
            "country_name": meta["name"],
            "country_description": COUNTRY_DESCRIPTIONS[country_id],
            "country_currency": meta["currency"],
            # G12: las tarjetas muestran MXN aunque la página sea de
            # otro país — el chip no debe prometer "moneda local".
            "country_currency_note": (
                "MONEDA LOCAL · MXN" if country_id == "mexico"
                else "PRECIOS EN MXN · SIN CONVERSIÓN"
            ),
            "country_count": len(country_list),
            "country_links_html": country_links_html(country_id),
            "empty_state": "",
            "product_cards": "".join(
                product_card(p, rates, history, stores_by_id)
                for p in country_list
            ),
        }
        pages[country_path] = render_page(
            site, rates, render_template(country_tpl, country_ctx)
            + build_breadcrumb_jsonld(
                [("Inicio", "/"), ("Países", "/paises/"),
                 (meta["name"], f"/{country_id}/")],
                site["domain"],
            ),
            f"Ofertas para {meta['name']} — {site['site_name']}",
            COUNTRY_DESCRIPTIONS[country_id],
            country_path, country_id, theme="tech",
            og_image=(None if OG_IMAGE_FILE.exists()
                      else first_product_og_image(country_list, site)),
            hreflang=alternates if country_path not in noindex_country_paths else None,
            noindex=country_path in noindex_country_paths,
        )
    paises_tpl = (TEMPLATES_DIR / "paises.html").read_text(encoding="utf-8")
    paises_items = "".join(
        f'<li><a href="/{c}/">{html.escape(COUNTRIES[c]["name"])}</a> '
        f'<span class="recent-post-date">'
        f"{len(country_products(c, publishable))} productos que llegan</span></li>"
        for c in COUNTRIES
    )
    pages["/paises/"] = render_page(
        site, rates, render_template(paises_tpl, {
            "country_items_html": paises_items,
        }) + build_breadcrumb_jsonld(
            [("Inicio", "/"), ("Países", "/paises/")], site["domain"]
        ),
        f"Ofertas por país — {site['site_name']}",
        "Ofertas verificadas por país para Latinoamérica: México, Colombia, "
        "Argentina, Chile y Perú. Solo aparecen los productos que realmente "
        "llegan a cada país.",
        "/paises/", "paises",
        og_image=default_og,
    )

    # Errores de precio / ofertas relámpago (P1-17).
    deals = flash_deals(publishable)
    errores_tpl = (TEMPLATES_DIR / "errores.html").read_text(encoding="utf-8")
    ref_date = max((p["price"].get("source_date") for p in publishable
                    if is_valid_date(p["price"].get("source_date"))),
                   default=hoy_mexico())
    empty_state = ""
    if not deals:
        empty_state = (
            '<div class="empty-state"><p><strong>No hay ofertas que cumplan '
            'el umbral frente al precio de lista declarado.</strong>'
            '</p></div>'
        )
    errores_ctx = {
        "flash_count": len(deals),
        "flash_ref_date": ref_date,
        "empty_state": empty_state,
        # Distribución 19 dic: la selección es compartible con UTM,
        # enlaza a esta página, nunca directo al afiliado.
        "share_html": share_html(
            "Grandes descuentos verificados en Gangaka",
            "/errores-de-precio/", site["domain"],
        ),
        "product_cards": "".join(
            product_card(p, rates, history, stores_by_id) for p, _, _ in deals
        ),
    }
    pages["/errores-de-precio/"] = render_page(
        site, rates, render_template(errores_tpl, errores_ctx)
        + build_breadcrumb_jsonld(
            [("Inicio", "/"), ("Grandes descuentos", "/errores-de-precio/")],
            site["domain"],
        ),
        f"Grandes descuentos y ofertas relámpago — {site['site_name']}",
        "Ofertas verificadas con 40% o más frente al precio de lista declarado. "
        "El porcentaje no mide ahorro histórico.",
        "/errores-de-precio/", "errores",
        og_image=default_og,
    )

    # Radar de mínimos (auditoría Gemini Top 3, 3 dic 2026): el
    # descuento de verdad, contra el mínimo observado, no contra la
    # lista. Solo entran productos con índice "ok" (mínimo corroborado
    # en >= 2 observaciones en >= 2 días); el resto no aparece y el
    # conteo lo dice. Sin ranking no hay página vacía sin explicación:
    # el estado vacío explica el método y cuántos faltan.
    ranking = real_discount_ranking(publishable, history)
    short_count = len([p for p in publishable
                       if p["price"]["status"] == "verified"
                       and real_discount(p, history)["status"]
                       != "ok"])
    descuentos_tpl = (TEMPLATES_DIR / "descuentos-reales.html"
                      ).read_text(encoding="utf-8")
    descuentos_empty = ""
    if not ranking:
        descuentos_empty = (
            '<div class="empty-state"><p><strong>Todavía ningún producto '
            "tiene historial suficiente para contrastar su precio de "
            "lista.</strong> El ranking se llena solo a medida que el "
            "historial crece: cada producto entra cuando su mínimo se "
            "corrobora en 2 observaciones en 2 días distintos. Nada se "
            "inventa: esta página nunca muestra un descuento sin datos."
            "</p></div>"
        )
    pages["/descuentos-reales/"] = render_page(
        site, rates, render_template(descuentos_tpl, {
            "ranking_count": len(ranking),
            "short_count": short_count,
            "ranking_table": minimum_radar_html(ranking) if ranking else "",
            "empty_state": descuentos_empty,
            "share_html": share_html(
                "Radar de mínimos contra el mínimo observado en Gangaka",
                "/descuentos-reales/", site["domain"],
            ),
        }) + build_breadcrumb_jsonld(
            [("Inicio", "/"), ("Radar de mínimos", "/descuentos-reales/")],
            site["domain"]
        ),
        f"Radar de mínimos — {site['site_name']}",
        "El descuento de verdad: precio actual contra el mínimo "
        "observado en la tienda, no contra el precio de lista. Solo "
        "productos con historial suficiente para contrastar.",
        "/descuentos-reales/", "descuentos-reales",
        og_image=default_og,
    )

    # Detector de caídas sospechosas (auditoría Gemini, idea restante,
    # 3 dic 2026): una bajada de la ficha no siempre es un ahorro. La
    # página contrasta cada caída >= 5% con el total de checkout en la
    # misma ventana y la clasifica: no corroborada, rebotó, otro
    # listado, corroborada o sin forma de corroborar. El historial no
    # guarda variante ni listing, así que la causa nunca se afirma.
    analisis_caidas = caidas_analisis(publishable, history)
    caidas_tpl = (TEMPLATES_DIR / "caidas-sospechosas.html"
                  ).read_text(encoding="utf-8")
    caidas_marcadas = (len(analisis_caidas["no_corrobora"])
                       + len(analisis_caidas["rebote"])
                       + len(analisis_caidas["cambio_tienda"]))
    pages["/caidas-sospechosas/"] = render_page(
        site, rates, render_template(caidas_tpl, {
            "flag_count": caidas_marcadas,
            "corrobora_count": len(analisis_caidas["corrobora"]),
            "sin_checkout_count": len(analisis_caidas["sin_checkout"]),
            "caidas_secciones": caidas_secciones_html(analisis_caidas),
        }) + build_breadcrumb_jsonld(
            [("Inicio", "/"),
             ("Caídas sospechosas", "/caidas-sospechosas/")],
            site["domain"]
        ),
        f"Caídas de precio sospechosas — {site['site_name']}",
        "¿Bajada real o solo en la ficha? Cada caída de precio "
        "contrastada con el total de checkout: si la ficha bajó pero "
        "lo que se paga no, no es un ahorro.",
        "/caidas-sospechosas/", "caidas-sospechosas",
        og_image=default_og,
    )

    # Setup remoto (auditoría Gemini Top 6, 3 dic 2026): colección
    # conjunta con la guía de TrabajaIA. Solo productos publicables
    # con precio verificado de SETUP_CATEGORIES, ordenados por Valor.
    setup = setup_groups(publishable, history)
    setup_tpl = (TEMPLATES_DIR / "setup-remoto.html").read_text(
        encoding="utf-8")
    setup_total = sum(len(g["products"]) for g in setup)
    pages["/setup-remoto/"] = render_page(
        site, rates, render_template(setup_tpl, {
            "setup_count": setup_total,
            "setup_sections_html": setup_sections_html(
                setup, rates, history, stores_by_id),
        }) + build_breadcrumb_jsonld(
            [("Inicio", "/"), ("Setup remoto", "/setup-remoto/")],
            site["domain"],
        ),
        f"Setup remoto — {site['site_name']}",
        "Arma tu espacio de trabajo en casa: audífonos, computadoras, "
        "tablets y accesorios con precio verificado en México, ordenados "
        "por Valor.",
        "/setup-remoto/", "tech",
        og_image=default_og,
    )

    # Simulador de costo en puerta (auditoría Gemini Top 7, 3 dic 2026):
    # desglose verificado por producto: ficha + envío + impuestos −
    # descuentos = total puesto en casa. Solo cifras verificadas.
    door_items = [door_cost(p, stores_by_id) for p in publishable]
    door_tpl = (TEMPLATES_DIR / "simulador-costo-en-puerta.html"
                ).read_text(encoding="utf-8")
    pages["/simulador-costo-en-puerta/"] = render_page(
        site, rates, render_template(door_tpl, {
            "door_data_json": json_for_html(door_items),
        }) + build_breadcrumb_jsonld(
            [("Inicio", "/"),
             ("Simulador de costo en puerta", "/simulador-costo-en-puerta/")],
            site["domain"],
        ),
        f"Simulador de costo en puerta — {site['site_name']}",
        "Cuánto pagas de verdad por un producto puesto en tu casa: "
        "precio + envío + impuestos − descuentos verificados. Solo "
        "cifras verificadas, sin estimaciones.",
        "/simulador-costo-en-puerta/", "simulador-costo-en-puerta",
        og_image=default_og,
    )

    # Dataset público «Deriva de Precios» (auditoría Gemini, idea 9,
    # 3 dic 2026): los precios verificados como datos abiertos. La
    # página explica la metodología y enlaza los archivos descargables
    # (JSON + CSV), generados aquí desde los mismos datos del sitio;
    # las cifras de la página son las del dataset, comprobables contra
    # los archivos. Ningún promedio ni tendencia se presenta como
    # predicción.
    dataset_json_text, dataset_stats = dataset_json(publishable, history)
    dataset_csv_text = dataset_csv(publishable, history)
    datos_tpl = (TEMPLATES_DIR / "datos.html").read_text(encoding="utf-8")
    pages["/datos/"] = render_page(
        site, rates, render_template(datos_tpl, {
            "dataset_generated": dataset_stats["generated"],
            "dataset_products": dataset_stats["products"],
            "dataset_observations": dataset_stats["observations"],
            "dataset_excluded": dataset_stats["observations_excluded"],
            "dataset_listing": dataset_stats["listing_observations"],
            "dataset_checkout": dataset_stats["checkout_observations"],
            "dataset_with_history": dataset_stats["products_with_history"],
            "dataset_with_2_or_more": dataset_stats["products_with_2_or_more"],
            "dataset_with_checkout": dataset_stats["products_with_checkout"],
            "dataset_with_range": dataset_stats["products_with_checkout_range"],
            "dataset_corrobora": dataset_stats["corroborated_drops"],
            "dataset_no_corrobora": dataset_stats["uncorroborated_drops"],
            "dataset_first": dataset_stats["date_first"],
            "dataset_last": dataset_stats["date_last"],
            "dataset_days": dataset_stats["days"],
            "dataset_tech": dataset_stats["tech_products"],
            "dataset_fitness": dataset_stats["fitness_products"],
            "dataset_json_kb": format_kb(len(
                dataset_json_text.encode("utf-8"))),
            "dataset_csv_kb": format_kb(len(
                dataset_csv_text.encode("utf-8"))),
        }) + build_breadcrumb_jsonld(
            [("Inicio", "/"), ("Datos abiertos", "/datos/")],
            site["domain"],
        ),
        f"Datos abiertos: deriva de precios — {site['site_name']}",
        f"Los precios verificados de Gangaka como datos abiertos: "
        f"{dataset_stats['observations']} observaciones reales de "
        f"{dataset_stats['products']} productos tech y fitness, "
        "descargables en JSON y CSV, con metodología y licencia CC BY 4.0.",
        "/datos/", "datos",
        og_image=default_og,
    )

    # Mis seguimientos (P0-6 parcial): seguimiento local en el navegador,
    # sin backend y sin promesa de avisos. La lista se renderiza en el
    # cliente desde /buscar.json (main.js: initSeguimientos).
    seguimientos_tpl = (TEMPLATES_DIR / "seguimientos.html").read_text(
        encoding="utf-8")
    pages["/seguimientos/"] = render_page(
        site, rates, render_template(seguimientos_tpl, {})
        + build_breadcrumb_jsonld(
            [("Inicio", "/"), ("Mis seguimientos", "/seguimientos/")],
            site["domain"],
        ),
        f"Mis seguimientos — {site['site_name']}",
        "Los precios que guardaste en este navegador, con el precio actual "
        "verificado al lado. Sin cuenta, sin correo y sin avisos.",
        "/seguimientos/", "seguimientos",
        og_image=default_og,
    )

    # Páginas institucionales (P0-19, auditorías 2 dic 2026): solo
    # hechos verdaderos — verificación manual en vivo, sin APIs —,
    # sin autores inventados ni pruebas físicas inventadas.
    # G08: el aviso legal distingue plataforma, vendedor y programa de
    # afiliados, con la lista de tiendas activas generada desde los
    # datos (no escrita a mano).
    for slug, title, description in (
        ("como-verificamos", "Cómo verificamos los precios",
         "Cada precio se comprobó en vivo, en la tienda, antes de "
         "publicarse: qué se verifica, cómo y con qué limitaciones."),
        ("metodologia-radar", "Metodología del Radar",
         "Cómo se calcula el puntaje de valor de cada ficha y qué "
         "significa el mínimo que ves en las tarjetas."),
        ("metodologia", "Metodología",
         "Estándares E-E-A-T de verificación de precios reales, política de "
         "expiración SEO y cadencia editorial de Gangaka."),
        ("aviso-legal", "Aviso legal",
         "Enlaces de afiliados, que Gangaka no vende, precios y "
         "PROFECO."),
    ):
        static_tpl = (TEMPLATES_DIR / f"{slug}.html").read_text(
            encoding="utf-8")
        ctx = {}
        if slug == "aviso-legal":
            ctx = {"active_stores_html":
                   active_stores_sentence(publishable, stores)}
        elif slug == "metodologia":
            met_schema = json.dumps(
                {
                    "@context": "https://schema.org",
                    "@type": "AboutPage",
                    "name": f"Metodología — {site['site_name']}",
                    "url": f"https://{site['domain']}/metodologia/",
                    "mainEntity": {
                        "@type": "Organization",
                        "name": site["site_name"],
                        "url": f"https://{site['domain']}/",
                        "publishingPrinciples": f"https://{site['domain']}/metodologia/",
                    },
                },
                ensure_ascii=False,
            ).replace("</", r"<\/")
            ctx = {"jsonld_html": f'<script type="application/ld+json">{met_schema}</script>'}
        pages[f"/{slug}/"] = render_page(
            site, rates, render_template(static_tpl, ctx)
            + build_breadcrumb_jsonld(
                [("Inicio", "/"), (title, f"/{slug}/")],
                site["domain"],
            ),
            f"{title} — {site['site_name']}", description,
            f"/{slug}/", slug,
            og_image=default_og,
        )

    # Juegos digitales: sección + fichas SOLO si hay juegos publicables
    # (puerta is_game_publishable). Sin juegos publicables no se construye
    # nada: ni página, ni menú, ni entradas en el sitemap.
    if publishable_games:
        juegos_tpl = (TEMPLATES_DIR / "juegos.html").read_text(encoding="utf-8")
        pages["/juegos-digitales/"] = render_page(
            site, rates, render_template(juegos_tpl, {
                "games_count": len(publishable_games),
                "game_cards": "".join(
                    game_card_html(g, itad_cache) for g in publishable_games
                ),
            }),
            f"Juegos digitales — {site['site_name']}",
            "Claves digitales de juegos famosos para Steam, con precio de "
            "referencia, mínimo histórico y vendedores de Eneba con buena "
            "reputación.",
            "/juegos-digitales/", "juegos",
        )
        game_tpl = (TEMPLATES_DIR / "game.html").read_text(encoding="utf-8")
        for g in sorted(publishable_games, key=lambda g: g["id"]):
            pages[f"/juegos-digitales/{g['id']}/"] = render_page(
                site, rates, render_template(game_tpl, {
                    "name": g["name"],
                    "game_body_html": game_ficha_html(g, itad_cache),
                    "steam_url": (
                        "https://store.steampowered.com/app/"
                        f"{g['steam_app_id']}/"
                    ),
                }),
                f"{g['name']} — clave digital — {site['site_name']}",
                f"Clave digital de {g['name']} para Steam: precio de "
                "referencia y mínimo histórico verificados.",
                f"/juegos-digitales/{g['id']}/", "juegos",
            )

    # Fichas de producto (solo publicables: con link de referido)
    product_tpl = (TEMPLATES_DIR / "product.html").read_text(encoding="utf-8")
    product_today = hoy_mexico()
    for p in sorted(publishable, key=lambda p: p["id"]):
        price = p["price"]
        analysis_post = post_by_product.get(p["id"])
        comparison_post, candidates = comparison_by_product.get(p["id"], (None, []))
        if price["status"] == "verified":
            note = price.get("note") or "Precio verificado."
            source = price.get("source") or "Sin fuente registrada"
            price_observation = (
                f"Precio observado el {format_date_es(price['source_date'])}."
            )
        else:
            note = ("Precio por verificar contra la API del marketplace. "
                    "Esta ficha existe para seguir el producto; el precio "
                    "aparece cuando se verifique.")
            source = "Pendiente de verificación"
            price_observation = "Precio pendiente de verificación."
        ctx = {
            "niche": p["niche"],
            "niche_label": NICHES[p["niche"]]["title"],
            "name": p["name"],
            "category": p["category"],
            "category_label": CATEGORY_LABELS[p["category"]],
            "price_html": ficha_price_html(p, rates),
            "checkout_html": checkout_html(p),
            "list_discount_html": card_discount_html(p),
            "door_cost_link_html": (
                f'<p class="product-blog-link"><a href="/blog/{analysis_post["slug"]}/">'
                "¿Vale la pena? Lee el análisis completo →</a></p>"
            ) if analysis_post else "",
            "warning_html": warning_html(p),
            "price_per_unit_html": price_per_unit_html(p),
            "price_stats_90d_html": price_stats_90d_html(p, history),
            "cost_per_use_html": cost_per_use_html(p, candidates),
            "history_html": history_html(p, history),
            "value_meter_html": value_meter_html(p, history),
            "real_discount_html": real_discount_html(p, history),
            "product_badge": product_price_signal(p, history),
            "product_sparkline": history_sparkline_html(
                p, history, 360, 110, "detail"),
            "buy_html": buy_html(p, stores_by_id),
            "sticky_buy_html": sticky_buy_html(p, stores_by_id),
            "coupon_seal_html": product_coupon_seal_html(p, coupons),
            "comparator_html": comparator_html(p, stores_by_id),
            "follow_html": follow_html(p),
            "share_html": share_html(
                f"{p['name']} — precio verificado en Gangaka",
                f"/producto/{p['id']}/", site["domain"],
                card_html=share_card_html(p, stores_by_id)),
            "vote_html": vote_html(p),
            "alive_html": alive_check_html(p, site),
            "report_form_html": report_form_html(p, site),
            "report_href": (
                "mailto:" + site["contact_email"] + "?subject="
                + urllib.parse.quote(
                    f"Problema con la oferta: {p['id']}")
            ),
            "blog_post_link_html": (
                f'<p class="product-blog-link"><a href="/blog/{analysis_post["slug"]}/">'
                "Leer el análisis completo en el blog →</a></p>"
            ) if analysis_post else "",
            "price_note": note,
            "price_source": source,
            "price_observation": price_observation,
            "analysis_status": ("Análisis editorial publicado" if analysis_post
                                else "Evaluación editorial pendiente"),
            "product_image_html": product_image_html(p),
            "price_comparison_html": product_price_comparison_html(
                p, comparison_post, candidates, stores_by_id) if comparison_post else "",
            "related_html": related_products_html(
                p, publishable, rates, history, stores_by_id=stores_by_id),
        }
        content = (
            render_template(product_tpl, ctx)
            + product_jsonld(p, site, rates, stores_by_id, today=product_today)
            + build_breadcrumb_jsonld(
                [("Inicio", "/"),
                 (NICHES[p["niche"]]["title"], f"/{p['niche']}/"),
                 (p["name"], f"/producto/{p['id']}/")],
                site["domain"],
            )
        )
        product_og = None
        if p.get("image"):
            product_og = (
                f"https://{site['domain']}/productos/{p['image']}",
                PRODUCT_IMAGE_WIDTH, PRODUCT_IMAGE_HEIGHT,
            )
        product_extra = ""
        if (price["status"] == "verified" and price["amount"] is not None
                and offer_price_is_recent(price.get("source_date"), product_today)):
            product_extra = (
                f'<meta property="product:price:amount" content="{price["amount"]}">\n  '
                f'<meta property="product:price:currency" content="{price["currency"]}">'
            )
        pages[f"/producto/{p['id']}/"] = render_page(
            site, rates, content,
            f"{p['name']}: precio y ofertas en México — {site['site_name']}",
            f"Precio de {p['name']} verificado y seguido a diario. "
            f"{note}"[:160],
            f"/producto/{p['id']}/", p["niche"], theme=p["niche"],
            og_image=product_og,
            og_image_alt=p["name"],
            og_type="product",
            og_extra=product_extra,
        )

    # Blog: índice + un post por publicación (los borradores no se generan).
    blog_index_tpl = (TEMPLATES_DIR / "blog_index.html").read_text(encoding="utf-8")
    blog_og = None
    if not OG_IMAGE_FILE.exists():
        for post in posts:
            if post["type"] == "news":
                continue
            blog_og = post_image(post, site)
            if blog_og:
                break
    editorial_posts = [post for post in posts if post["type"] != "news"]
    per_page = 7
    total_blog_pages = max(1, (len(editorial_posts) + per_page - 1) // per_page)
    archive_lastmod = {}
    for page in range(1, total_blog_pages + 1):
        path = blog_page_url(page)
        start = (page - 1) * per_page
        page_posts = editorial_posts[start:start + per_page]
        if page_posts:
            archive_lastmod[path] = max(post["updated"] for post in page_posts)
        title = f"Blog — {site['site_name']}"
        if page > 1:
            title = f"Blog, página {page} — {site['site_name']}"
        # Loop 27 dic 2026: las 64 páginas del blog compartían la misma
        # meta description; cada página nombra su rango real de posts.
        if page_posts:
            blog_desc = (
                f"Página {page} de {total_blog_pages} del blog de Gangaka: "
                f"de «{page_posts[0]['display_title'][:60]}» a "
                f"«{page_posts[-1]['display_title'][:60]}». Precio de hoy, "
                "mínimo observado y veredicto."
            )[:170]
        else:
            blog_desc = ("Análisis de ofertas verificadas de Gangaka: "
                         "precio de hoy, mínimo observado y veredicto.")
        pages[path] = render_page(
            site, rates, render_template(blog_index_tpl, {
                "blog_description": (
                    "Precios verificados, comparativas y un veredicto claro "
                    "para saber cuándo conviene comprar."
                ),
                "blog_list_html": blog_index_html(page_posts, site),
                "blog_pagination": blog_pagination_html(page, total_blog_pages),
            }) + build_breadcrumb_jsonld(
                [("Inicio", "/"), ("Blog", path)], site["domain"]
            ),
            title,
            blog_desc,
            path, "blog",
            og_image=blog_og,
        )
    # Noticias: índice propio /noticias/ (sección permanente, 3 dic 2026).
    news_tpl = (TEMPLATES_DIR / "news_index.html").read_text(encoding="utf-8")
    news_og = None
    if not OG_IMAGE_FILE.exists():
        for post in posts:
            if post["type"] != "news":
                continue
            news_og = post_image(post, site)
            if news_og:
                break
    pages["/noticias/"] = render_page(
        site, rates, render_template(news_tpl, {
            "news_description": (
                "Lanzamientos, preventas, bajadas de precio verificadas y "
                "cupones nuevos: primero handhelds, controles y audio; "
                "después tecnología en general y fitness."
            ),
            "news_list_html": news_index_html(posts, site),
        }) + build_breadcrumb_jsonld(
            [("Inicio", "/"), ("Noticias", "/noticias/")], site["domain"]
        ),
        f"Noticias — {site['site_name']}",
        "Noticias de tecnología y fitness verificadas en vivo por Gangaka: "
        "lanzamientos, preventas y ofertas.",
        "/noticias/", "noticias",
        og_image=news_og,
        head_extra=(
            '<link rel="alternate" type="application/rss+xml" '
            f'title="{html.escape(site["site_name"])} — Noticias" '
            f'href="https://{site["domain"]}/noticias/feed.xml">'
        ),
    )
    # Página de cupones y promos bancarias (P0-8).
    cupones_tpl = (TEMPLATES_DIR / "cupones.html").read_text(encoding="utf-8")
    pages["/cupones/"] = render_page(
        site, rates, render_template(cupones_tpl, {
            "coupons_quick_html": coupons_quick_html(coupons),
            "coupon_store_nav_html": coupon_store_nav_html(coupons, stores_by_id),
            "coupons_html": coupons_list_html(coupons, stores_by_id, products_by_id),
            "expired_coupons_html": expired_coupons_html(coupons, stores_by_id),
            "coupons_faq_html": coupons_faq_html(coupons),
            "calculator_json": json_for_html(calculator_coupons(coupons)),
            "calculator_options": calculator_options_html(coupons),
        }) + build_breadcrumb_jsonld(
            [("Inicio", "/"), ("Cupones", "/cupones/")], site["domain"]
        ) + build_coupons_itemlist_jsonld(
            coupons, stores_by_id, site["domain"])
        + build_coupons_faq_jsonld(coupons),
        f"Cupones y promos bancarias — {site['site_name']}",
        "Cupones verificados en vivo de AliExpress y Mercado Libre, con "
        "calculadora de precio efectivo. Nada inventado.",
        "/cupones/", "cupones",
        og_image=default_og,
    )
    # Hubs de cupones por tienda (19 dic 2026, competencia PromoDescuentos):
    # solo tiendas con cupones activos verificados; productos que ya cubren
    # el mínimo más bajo, con precio y fecha de su ficha. Sin tienda con
    # cupones no hay hub (nada de páginas vacías para SEO).
    for store_id, store_slug in (("mercadolibre-mx", "mercadolibre"),
                                 ("aliexpress", "aliexpress")):
        store_coupons = [c for c in active_coupons(coupons)
                         if c["store"] == store_id]
        if not store_coupons:
            continue
        store_name = stores_by_id.get(store_id, {}).get("name", store_id)
        mins = [c["min_purchase"] for c in store_coupons
                if c.get("min_purchase")]
        cover_html = ""
        if mins:
            floor = min(mins)
            cover = sorted(
                (p for p in publishable
                 if store_id in (p.get("stores") or [])
                 and p["price"].get("currency") == "MXN"
                 and isinstance(p["price"].get("amount"), (int, float))
                 and p["price"]["amount"] >= floor),
                key=lambda p: p["price"]["amount"])[:12]
            if cover:
                items = "".join(
                    f'<li><a href="/producto/{p["id"]}/">'
                    f'{html.escape(p["name"])}</a> — '
                    f'MX${p["price"]["amount"]:,.0f} '
                    f'(verificado el {html.escape(str(p["price"].get("source_date", "")))})</li>'
                    for p in cover)
                cover_html = (
                    '<section class="container section-block">'
                    f'<h2>Productos que ya cubren el mínimo de MX${floor:,.0f}</h2>'
                    '<p>Precios verificados de cada ficha; el cupón se '
                    'confirma en checkout antes de pagar.</p>'
                    f'<ul>{items}</ul></section>')
        hub_content = (
            '<section class="cupones"><div class="container">'
            '<nav class="breadcrumb" aria-label="Migas de pan">'
            '<a href="/">Inicio</a> / <a href="/cupones/">Cupones</a> / '
            f'{html.escape(store_name)}</nav>'
            '<p class="eyebrow">CUPONES POR TIENDA</p>'
            f'<h1>Cupones de {html.escape(store_name)} verificados</h1>'
            '<p class="page-subtitle">Solo promos vistas en vivo, con fecha '
            'de verificación. Si una lleva más de 14 días sin reverificar, '
            'la tarjeta lo dice: confirma en checkout antes de pagar.</p>'
            + coupon_store_quick_html(store_name, store_coupons)
            + '</div></section>'
            '<section class="container section-block">'
            + coupons_list_html(store_coupons, stores_by_id, products_by_id)
            + '</section>' + cover_html
            + build_breadcrumb_jsonld(
                [("Inicio", "/"), ("Cupones", "/cupones/"),
                 (store_name, f"/cupones/{store_slug}/")], site["domain"])
            + build_coupons_itemlist_jsonld(
                store_coupons, stores_by_id, site["domain"],
                path=f"/cupones/{store_slug}/"))
        pages[f"/cupones/{store_slug}/"] = render_page(
            site, rates, hub_content,
            f"Cupones de {store_name} verificados — {site['site_name']}",
            f"Promos y cupones de {store_name} verificados en vivo, con "
            "fecha, mínimo de compra y productos que ya lo cubren.",
            f"/cupones/{store_slug}/", "cupones",
            og_image=default_og,
        )
    # Calendario de eventos y MSI por banco (G-EVENT, 3 dic 2026).
    eventos_tpl = (TEMPLATES_DIR / "eventos.html").read_text(encoding="utf-8")
    pages["/eventos/"] = render_page(
        site, rates, render_template(eventos_tpl, {
            "events_html": events_list_html(events["events"], stores_by_id),
            "msi_html": msi_list_html(events["msi"]),
        }) + build_breadcrumb_jsonld(
            [("Inicio", "/"), ("Eventos", "/eventos/")], site["domain"]
        ),
        f"Eventos y meses sin intereses — {site['site_name']}",
        "Calendario de eventos de AliExpress y Mercado Libre en diciembre "
        "de 2026 y meses sin intereses por banco. Solo fechas documentadas.",
        "/eventos/", "eventos",
        og_image=default_og,
    )
    # Envío de ofertas por usuarios (G-USER, 3 dic 2026).
    enviar_tpl = (TEMPLATES_DIR / "enviar-oferta.html").read_text(
        encoding="utf-8")
    pages["/enviar-oferta/"] = render_page(
        site, rates, render_template(enviar_tpl, {
            "submit_form_html": submit_offer_form_html(site),
            "contact_email": site["contact_email"],
        }) + build_breadcrumb_jsonld(
            [("Inicio", "/"), ("Enviar una oferta", "/enviar-oferta/")],
            site["domain"]
        ),
        f"Enviar una oferta — {site['site_name']}",
        "Propón una oferta de AliExpress o Mercado Libre. Cada propuesta "
        "se revisa a mano y solo se publica si cumple las reglas del sitio.",
        "/enviar-oferta/", "enviar-oferta",
        og_image=default_og,
    )
    # Recomendador (P1-23): quiz estático con datos reales del catálogo.
    recommender_tpl = (TEMPLATES_DIR / "recommender.html").read_text(encoding="utf-8")
    pages["/recomendador/"] = render_page(
        site, rates, render_template(recommender_tpl, {
            "recommender_json": json_for_html(recommender_data(publishable, history)),
        }) + build_breadcrumb_jsonld(
            [("Inicio", "/"), ("Recomendador", "/recomendador/")],
            site["domain"],
        ),
        f"Recomendador — {site['site_name']}",
        "¿Qué handheld o qué suplemento te conviene? Responde unas "
        "preguntas y te recomendamos desde el catálogo verificado de Gangaka.",
        "/recomendador/", "recomendador",
        og_image=default_og,
    )
    # Descubre (/descubre/): mazo swipe insignia con precios verificados
    # (fecha visible), foto grande, mínimo observado honesto y afiliado.
    descubre_tpl = (TEMPLATES_DIR / "descubre.html").read_text(encoding="utf-8")
    swipe_cards = []
    for prod in publishable:
        price = prod["price"]
        offer = next((u for u in (prod.get("links") or {}).values() if u), None)
        cur = current_amount(prod)
        if price["status"] != "verified" or not prod.get("image") or not offer or cur is None:
            continue
        stats = price_history_stats(prod["id"], history, price["currency"])
        obs = [o["amount"] for o in history
               if o["product_id"] == prod["id"] and o["currency"] == price["currency"]
               and o.get("series", "listing") == "listing"]
        enough = stats["count"] >= REAL_DISCOUNT_MIN_OBS and stats["days"] >= REAL_DISCOUNT_MIN_DAYS
        swipe_cards.append({
            "id": prod["id"], "name": prod["name"],
            "category": prod["category"],
            "categoryLabel": CATEGORY_LABELS[prod["category"]],
            "image": product_image_url(prod["image"]),
            "value": value_score(prod, history)["total"],
            "price": cur, "verified": price.get("source_date") or "",
            "storeLabel": price.get("source") or "",
            "minObserved": stats["min"] if enough else None,
            "atMin": bool(enough and stats["min"] and cur <= stats["min"]),
            "savingVsMax": round(max(obs) - cur, 2) if (stats["count"] >= 5 and stats["days"] >= 7 and obs and max(obs) > cur) else 0,
            "offerUrl": offer, "detailUrl": f"/producto/{prod['id']}/",
            "store": (stores_by_id.get((prod.get("stores") or [""])[0], {})
                      .get("name") or ""),
        })
    swipe_cards.sort(key=lambda c: (c["atMin"], c["verified"]), reverse=True)
    swipe_cards = swipe_cards[:60]
    pages["/descubre/"] = render_page(
        site, rates, render_template(descubre_tpl, {
            "cards_json": json_for_html(swipe_cards),
            "noscript_html": "".join(
                f'<li><a href="{html.escape(c["detailUrl"])}">{html.escape(c["name"])}</a>'
                f' — MX${c["price"]:,.2f} (verificado {html.escape(c["verified"])})</li>'
                for c in swipe_cards[:20]
            ),
        }) + build_breadcrumb_jsonld(
            [("Inicio", "/"), ("Descubre", "/descubre/")], site["domain"],
        ) + build_hoy_itemlist_jsonld(
            # Loop 28 dic 13:53: ItemList solo tarjetas verificadas
            # <=14 dias (misma ventana honesta que availability).
            [c for c in swipe_cards[:20] if c.get("verified") and
             0 <= (date.fromisoformat(hoy_mexico())
                   - date.fromisoformat(c["verified"])).days <= 14],
            site["domain"], name="Gangas para deslizar verificadas",
            path="/descubre/",
        ),
        f"Encuentra tu próxima ganga — {site['site_name']}",
        "Desliza ofertas con precio verificado, fecha y mínimo observado. "
        "Guarda tus favoritas y compra solo si el precio real te conviene.",
        "/descubre/", "descubre",
        og_image=default_og,
    )
    cazadores_tpl = (TEMPLATES_DIR / "cazadores.html").read_text(encoding="utf-8")
    pages["/cazadores/"] = render_page(
        site, rates, render_template(cazadores_tpl, {})
        + cazadores_faq_html() + build_cazadores_faq_jsonld()
        + build_breadcrumb_jsonld(
            [("Inicio", "/"), ("Cazadores", "/cazadores/")], site["domain"],
        ),
        f"Cazadores de gangas — {site['site_name']}",
        "Tu perfil de cazador en Gangaka: pregunta antes de comprar, envía gangas y únete a nuestro Telegram. Consulta las reglas para participar con seguridad.",
        "/cazadores/", "cazadores",
        og_image=default_og,
    )
    # Colecciones por impulso (/colecciones/...): feed de descubrimiento
    # indexable, generado del catálogo verificado (foto + afiliado + fecha).
    # Ahorro solo contra historial observado suficiente; nunca inventado.
    colecciones_tpl = (TEMPLATES_DIR / "colecciones.html").read_text(encoding="utf-8")
    col_items = []
    for prod in publishable:
        price = prod["price"]
        offer = next((u for u in (prod.get("links") or {}).values() if u), None)
        cur = current_amount(prod)
        if price["status"] != "verified" or price.get("currency") != "MXN" \
                or not prod.get("image") or not offer or cur is None:
            continue
        stats = price_history_stats(prod["id"], history, price["currency"])
        obs = [o["amount"] for o in history
               if o["product_id"] == prod["id"] and o["currency"] == price["currency"]
               and o.get("series", "listing") == "listing"]
        enough = stats["count"] >= REAL_DISCOUNT_MIN_OBS and stats["days"] >= REAL_DISCOUNT_MIN_DAYS
        col_items.append({
            "id": prod["id"], "name": prod["name"], "category": prod["category"],
            "categoryLabel": CATEGORY_LABELS[prod["category"]],
            "image": product_image_url(prod["image"]), "price": cur,
            "verified": price.get("source_date") or "",
            "minObserved": stats["min"] if enough else None,
            "atMin": bool(enough and stats["min"] and cur <= stats["min"]),
            "savingVsMax": round(max(obs) - cur, 2) if (stats["count"] >= 5 and stats["days"] >= 7 and obs and max(obs) > cur) else 0,
            "offerUrl": offer, "detailUrl": f"/producto/{prod['id']}/",
            "store": (stores_by_id.get((prod.get("stores") or [""])[0], {})
                      .get("name") or ""),
        })

    def _col_sort(items):
        return sorted(items, key=lambda c: (c["atMin"], c["savingVsMax"], c["verified"]), reverse=True)

    collections_def = [
        ("caprichos-menos-de-300", "Caprichos por menos de MX$300",
         "Gustos pequeños con precio verificado: todo cuesta MX$300 o menos según la última verificación con fecha en cada tarjeta.",
         [c for c in col_items if c["price"] <= 300]),
        ("que-comprar-con-500", "Qué comprar con MX$500",
         "Si hoy tienes MX$500 para un gusto, estas son las opciones verificadas que no se pasan de ese presupuesto.",
         [c for c in col_items if c["price"] <= 500]),
        ("que-comprar-con-1000", "Qué comprar con MX$1,000",
         "Presupuesto de MX$1,000 y precio verificado con fecha: audio, setup y caprichos que sí caben.",
         [c for c in col_items if c["price"] <= 1000]),
        ("para-tu-setup", "Para tu setup",
         "PC, audio y hogar inteligente con precio verificado para mejorar tu escritorio sin pagar de más.",
         [c for c in col_items if c["category"] in ("pc-hardware", "audio", "hogar-inteligente")]),
        ("para-regalar", "Para regalar",
         "Ideas de regalo hasta MX$2,000 con precio verificado: audio, wearables, juegos y cocina.",
         [c for c in col_items if c["price"] <= 2000
          and c["category"] in ("audio", "wearables", "juegos", "cocina", "hogar")]),
    ]
    collections_def = [(s, t, i, _col_sort(items)[:48]) for s, t, i, items in collections_def if items]

    def _col_nav(current: str) -> str:
        links = [f'<a href="/colecciones/"{" aria-current=\"page\"" if current == "" else ""}>Todas</a>']
        for slug, title, _intro, items in collections_def:
            cur_attr = ' aria-current="page"' if slug == current else ""
            links.append(f'<a href="/colecciones/{slug}/"{cur_attr}>{html.escape(title)} ({len(items)})</a>')
        links.append('<a href="/kits/">Kits por presupuesto</a>')
        links.append('<a href="/sin-sorpresas/">Vitrina vs. checkout</a>')
        links.append('<a href="/relleno-envio/">Relleno de envío</a>')
        return "".join(links)

    def _col_card(c: dict) -> str:
        chips = [f'<span>Verificado {html.escape(c["verified"])}'
                 + (f' · {html.escape(c["store"])}' if c.get("store") else "")
                 + "</span>"]
        if c["atMin"]:
            chips.append('<span class="min">En su mínimo observado</span>')
        elif c["minObserved"]:
            chips.append(f'<span>Mínimo observado MX${c["minObserved"]:,.2f}</span>')
        if c["savingVsMax"]:
            chips.append(f'<span>MX${c["savingVsMax"]:,.0f} bajo su máximo observado</span>')
        return (
            '<article class="col-card">'
            f'<img src="{html.escape(c["image"], quote=True)}" alt="{html.escape(c["name"], quote=True)}" loading="lazy">'
            '<div class="col-body">'
            f'<div class="col-cat">{html.escape(c["categoryLabel"])}</div>'
            f'<h2><a href="{html.escape(c["detailUrl"], quote=True)}">{html.escape(c["name"])}</a></h2>'
            f'<div class="col-price">MX${c["price"]:,.2f}</div>'
            f'<div class="col-chips">{"".join(chips)}</div>'
            f'<a class="col-offer" href="{html.escape(c["offerUrl"], quote=True)}" rel="sponsored noopener">Ver oferta →</a>'
            "</div></article>"
        )

    # «¿Qué puedo comprar con MX$500?» por categoría (loop 20 dic 2026,
    # Gemini Helio Alto + Astra 6.3 Light): subpáginas compartibles solo
    # con >=3 productos verificados MXN <=30 días respecto a la revisión
    # más reciente del catálogo; el precio no siempre incluye envío.
    _c500_ref = max((c["verified"] for c in col_items if c["verified"]), default="")
    def _c500_fresh(fecha):
        try:
            return 0 <= (date.fromisoformat(_c500_ref) - date.fromisoformat(fecha)).days <= 30
        except ValueError:
            return False
    con500_by_cat: dict[str, list] = {}
    for c in col_items:
        if c["price"] <= 500 and _c500_fresh(c["verified"]):
            con500_by_cat.setdefault(c["category"], []).append(c)
    con500_cats = [(cat, _col_sort(items)[:48]) for cat, items in
                   sorted(con500_by_cat.items(), key=lambda kv: -len(kv[1]))
                   if len(items) >= 3]
    con500_chips = "".join(
        f'<a href="/colecciones/que-comprar-con-500/{cat}/">'
        f'Con MX$500 en {html.escape(CATEGORY_LABELS[cat])} ({len(items)})</a>'
        for cat, items in con500_cats
    )

    pages["/colecciones/"] = render_page(
        site, rates, render_template(colecciones_tpl, {
            "title": "Colecciones para darte un gusto sin pagar de más",
            "intro": "Caprichos por presupuesto, setup y regalos: tarjetas grandes con precio verificado, fecha y mínimo observado cuando hay historial. Desliza, compara y compra solo si el precio real te conviene.",
            "nav_html": _col_nav(""),
            "cards_html": "".join(_col_card(c) for c in _col_sort(col_items)[:48]),
        }) + build_breadcrumb_jsonld(
            [("Inicio", "/"), ("Colecciones", "/colecciones/")], site["domain"],
        ) + build_hoy_itemlist_jsonld(
            _col_sort(col_items)[:48], site["domain"],
            name="Colecciones Gangaka con precio verificado",
            path="/colecciones/"),
        f"Colecciones por presupuesto — {site['site_name']}",
        "Caprichos <MX$300, qué comprar con MX$500 o MX$1,000, setup y regalos con precio verificado y fecha.",
        "/colecciones/", "colecciones",
        og_image=default_og,
    )
    for slug, title, intro, items in collections_def:
        pages[f"/colecciones/{slug}/"] = render_page(
            site, rates, render_template(colecciones_tpl, {
                "title": title,
                "intro": f"{intro} {len(items)} opciones hoy.",
                "nav_html": _col_nav(slug) + (con500_chips if slug == "que-comprar-con-500" else ""),
                "cards_html": "".join(_col_card(c) for c in items),
            }) + build_breadcrumb_jsonld(
                [("Inicio", "/"), ("Colecciones", "/colecciones/"), (title, f"/colecciones/{slug}/")],
                site["domain"],
            ) + build_hoy_itemlist_jsonld(
                items, site["domain"], name=title,
                path=f"/colecciones/{slug}/"),
            f"{title} — {site['site_name']}",
            f"{title}: {len(items)} productos con precio verificado en MXN, fecha de verificación y mínimo observado.",
            f"/colecciones/{slug}/", "colecciones",
            og_image=default_og,
        )
    for cat, items in con500_cats:
        label = CATEGORY_LABELS[cat]
        wa_text = urllib.parse.quote(f"¿Qué puedes comprar con MX$500 en {label}? Mira los precios verificados en Gangaka: "
                        f"https://{site['domain']}/colecciones/que-comprar-con-500/{cat}/?utm_source=whatsapp&utm_medium=compartir")
        pages[f"/colecciones/que-comprar-con-500/{cat}/"] = render_page(
            site, rates, render_template(colecciones_tpl, {
                "title": f"¿Qué puedo comprar con MX$500 en {label}?",
                "intro": (f"{len(items)} productos de {label} hasta MX$500 con precio verificado "
                          "en MXN en los últimos 30 días, con tienda y fecha en cada tarjeta. "
                          "El precio puede cambiar y no siempre incluye envío: confirma el total en caja."),
                "nav_html": _col_nav("que-comprar-con-500") + con500_chips
                            + f'<a href="https://wa.me/?text={wa_text}" target="_blank" rel="noopener">Compartir por WhatsApp</a>',
                "cards_html": "".join(_col_card(c) for c in items),
            }) + build_breadcrumb_jsonld(
                [("Inicio", "/"), ("Colecciones", "/colecciones/"),
                 ("Qué comprar con MX$500", "/colecciones/que-comprar-con-500/"),
                 (label, f"/colecciones/que-comprar-con-500/{cat}/")],
                site["domain"],
            ) + build_hoy_itemlist_jsonld(
                items, site["domain"],
                name=f"Qué comprar con MX$500 en {label}",
                path=f"/colecciones/que-comprar-con-500/{cat}/"),
            f"Qué comprar con MX$500 en {label} — {site['site_name']}",
            f"{len(items)} productos de {label} hasta MX$500 con precio verificado en MXN, tienda y fecha.",
            f"/colecciones/que-comprar-con-500/{cat}/", "colecciones",
            og_image=default_og,
        )
    # Vitrina vs. checkout real (/sin-sorpresas/, loop 20 dic 2026,
    # Gemini Helio Alto + Astra 6.3 Light): solo productos verificados
    # MXN con rango de checkout real observado y verificación de <=14
    # días respecto a la más reciente del catálogo. Se muestran
    # diferencias positivas Y negativas (nunca solo caídas), sin
    # prometer el total exacto: varía por CP, cuenta, cupón y envío.
    _ss_ref = max((c["verified"] for c in col_items if c["verified"]), default="")
    def _ss_fresh(fecha):
        try:
            return (date.fromisoformat(_ss_ref) - date.fromisoformat(fecha)).days <= 14
        except ValueError:
            return False
    ss_items = []
    for prod in publishable:
        price = prod["price"]
        rng = checkout_range(prod)
        offer = next((u for u in (prod.get("links") or {}).values() if u), None)
        if (rng is None or price["status"] != "verified"
                or price.get("currency") != "MXN" or price.get("amount") is None
                or not prod.get("image") or not offer
                or not _ss_fresh(price.get("source_date") or "")):
            continue
        ss_items.append({
            "id": prod["id"], "name": prod["name"],
            "categoryLabel": CATEGORY_LABELS[prod["category"]],
            "image": product_image_url(prod["image"]),
            "vitrina": price["amount"], "checkout_min": rng[0],
            "checkout_max": rng[1],
            "diff": round(rng[1] - price["amount"], 2),
            "verified": price.get("source_date") or "",
            "offerUrl": offer, "detailUrl": f"/producto/{prod['id']}/",
        })
    ss_items.sort(key=lambda c: (c["verified"], abs(c["diff"])), reverse=True)
    ss_items = ss_items[:48]
    def _ss_card(c):
        if c["diff"] > 0.01:
            diff_chip = f'<span>Checkout hasta MX${c["diff"]:,.2f} arriba de vitrina</span>'
        elif c["diff"] < -0.01:
            diff_chip = f'<span class="min">Checkout MX${abs(c["diff"]):,.2f} bajo vitrina</span>'
        else:
            diff_chip = '<span class="min">Checkout igual a vitrina</span>'
        checkout_label = format_range(c["checkout_min"], c["checkout_max"], "MXN")
        return (
            '<article class="col-card">'
            f'<img src="{html.escape(c["image"], quote=True)}" alt="{html.escape(c["name"], quote=True)}" loading="lazy">'
            '<div class="col-body">'
            f'<div class="col-cat">{html.escape(c["categoryLabel"])}</div>'
            f'<h2><a href="{html.escape(c["detailUrl"], quote=True)}">{html.escape(c["name"])}</a></h2>'
            f'<div class="col-price">{html.escape(checkout_label)}</div>'
            '<div class="col-chips">'
            f'<span>Vitrina MX${c["vitrina"]:,.2f}</span>'
            f'<span>Checkout {html.escape(checkout_label)}</span>'
            f"{diff_chip}"
            f'<span>Revisado el {html.escape(c["verified"])}</span>'
            "</div>"
            f'<a class="col-offer" href="{html.escape(c["offerUrl"], quote=True)}" rel="sponsored noopener">Ver en tienda ↗</a>'
            "</div></article>"
        )
    if ss_items:
        pages["/sin-sorpresas/"] = render_page(
            site, rates, render_template(colecciones_tpl, {
                "title": "Vitrina vs. checkout real",
                "intro": (
                    f"{len(ss_items)} productos donde comparamos el precio de vitrina "
                    "con el total que vimos en checkout, en MXN y con fecha. "
                    "Tu total puede variar según tu código postal, cuenta, "
                    "cupones y envío: esto es lo que observamos, no un precio garantizado."
                ),
                "nav_html": _col_nav("sin-sorpresas"),
                "cards_html": "".join(_ss_card(c) for c in ss_items),
            }) + build_breadcrumb_jsonld(
                [("Inicio", "/"), ("Colecciones", "/colecciones/"),
                 ("Vitrina vs. checkout", "/sin-sorpresas/")], site["domain"],
            ),
            f"Vitrina vs. checkout real — {site['site_name']}",
            "Precio de vitrina contra total observado en checkout en MXN, "
            "con fecha de revisión y diferencia real. Sin precios garantizados.",
            "/sin-sorpresas/", "colecciones",
            og_image=default_og,
        )


    # Relleno de envío (/relleno-envio/, loop 20 dic 2026, Gemini Helio
    # Alto + Astra 6.3 Light): complementos baratos verificados MXN por
    # tramo para quien ya tiene un carrito abierto. Nunca promete envío
    # gratis ni acumulación entre tiendas/vendedores: cada tarjeta lleva
    # tienda y fecha; solo verificación <=30 días respecto a la más
    # reciente del catálogo, orden por precio ascendente dentro del tramo.
    _re_ref = max((c["verified"] for c in col_items if c["verified"]), default="")
    def _re_fresh(c):
        try:
            return (date.fromisoformat(_re_ref) - date.fromisoformat(c["verified"])).days <= 30
        except ValueError:
            return False
    _re_tramos = [
        ("menos-de-100", "Menos de MX$100", 0, 100),
        ("100-a-199", "MX$100 a 199.99", 100, 200),
        ("200-a-299", "MX$200 a 299.99", 200, 300),
    ]
    _re_sections = ""
    _re_total = 0
    for _slug, _label, _lo, _hi in _re_tramos:
        _items = sorted(
            [c for c in col_items if _lo <= c["price"] < _hi and _re_fresh(c)],
            key=lambda c: (c["price"], c["verified"]))[:24]
        _re_total += len(_items)
        if _items:
            _cards = "".join(
                _col_card(c).replace(
                    '<article class="col-card">',
                    f'<article class="col-card" data-falta-price="{c["price"]:.2f}" '
                    f'data-falta-store="{html.escape(c["store"] or "Tienda en ficha", quote=True)}">', 1).replace(
                    '<div class="col-chips">',
                    f'<div class="col-chips"><span>{html.escape(c["store"] or "Tienda en ficha")}</span>', 1)
                for c in _items)
        else:
            _cards = '<p class="col-note">Sin productos verificados en este tramo hoy.</p>'
        _re_sections += (
            f'<h2 id="{_slug}" style="grid-column:1/-1;margin:28px 0 0">{_label} · {len(_items)} opciones</h2>'
            f'<div class="col-grid" style="grid-column:1/-1">{_cards}</div>'
        )

    _re_form = (
        '<form class="falta-form" id="me-faltan" style="grid-column:1/-1">'
        '<label for="me-faltan-input">Me faltan MX$</label>'
        '<input id="me-faltan-input" type="number" inputmode="decimal" min="1" step="any" '
        'placeholder="80" aria-describedby="me-faltan-ayuda">'
        '<button type="submit">Ordenar por menor excedente</button>'
        '<p id="me-faltan-ayuda">Sin asumir ningún umbral de envío: solo '
        'comparamos el precio verificado contra lo que te falta. Revisa que '
        'sea la misma tienda y vendedor de tu carrito: vendedores o modalidades '
        'distintos no siempre combinan, y el total puede variar en checkout.</p>'
        '<p id="me-faltan-resultado" aria-live="polite"></p></form>'
    )
    if _re_total:
        pages["/relleno-envio/"] = render_page(
            site, rates, render_template(colecciones_tpl, {
                "title": "¿Te falta poco para completar tu pedido?",
                "intro": (
                    f"{_re_total} complementos con precio verificado en MXN por tramo. "
                    "Referencia verificada: no promete envío gratis ni acumulación "
                    "entre tiendas o vendedores. El mínimo y el total varían según "
                    "campaña, código postal y nivel de cuenta; revisa la fecha de "
                    "verificación en cada tarjeta y compra solo lo que necesites."
                ),
                "nav_html": _col_nav("relleno-envio") + "".join(
                    f'<a href="#{_slug}">{_label}</a>' for _slug, _label, _lo, _hi in _re_tramos),
                "cards_html": _re_form + _re_sections,
            }) + build_breadcrumb_jsonld(
                [("Inicio", "/"), ("Colecciones", "/colecciones/"),
                 ("Relleno de envío", "/relleno-envio/")], site["domain"],
            ),
            f"Complementos por tramo en MXN — {site['site_name']}",
            "Productos baratos verificados en MXN por tramo (menos de 100, "
            "100-199 y 200-299) para completar un pedido, con tienda y fecha. "
            "Sin prometer envío gratis.",
            "/relleno-envio/", "colecciones",
            og_image=default_og,
        )

    # Kits por presupuesto (/kits/...): paquete autoarmado en build con
    # 3-4 verificados cuyo TOTAL real cabe en el presupuesto (no una lista
    # de productos sueltos). Solo col_items (verified MXN + foto + afiliado)
    # con verificación de <=30 días respecto a la más reciente del catálogo,
    # categorías distintas primero; si no junta 3, el kit no se publica.
    _kit_ref = max((c["verified"] for c in col_items if c["verified"]), default="")
    def _kit_fresh(c):
        try:
            return (date.fromisoformat(_kit_ref) - date.fromisoformat(c["verified"])).days <= 30
        except ValueError:
            return False
    def _build_kit(cats, kit_budget):
        cands = _col_sort([c for c in col_items
                           if c["category"] in cats and c["price"] <= kit_budget * 0.6
                           and _kit_fresh(c)])
        kit_picks, kit_total, used_cats = [], 0.0, set()
        for c in cands:  # primera pasada: una por categoría
            if c["category"] in used_cats or kit_total + c["price"] > kit_budget:
                continue
            kit_picks.append(c); kit_total += c["price"]; used_cats.add(c["category"])
            if len(kit_picks) == 4:
                break
        if len(kit_picks) < 3:
            # Respaldo: lo más barato por categoría, para que el kit
            # siempre junte 3 si el catálogo lo permite bajo presupuesto.
            kit_picks, kit_total, used_cats = [], 0.0, set()
            for c in sorted(cands, key=lambda c: c["price"]):
                if c["category"] in used_cats or kit_total + c["price"] > kit_budget:
                    continue
                kit_picks.append(c); kit_total += c["price"]; used_cats.add(c["category"])
                if len(kit_picks) == 4:
                    break
        return kit_picks, round(kit_total, 2)
    kits_def = []
    for slug, title, cats, kit_budget, desc in [
        ("home-office-menos-de-1500", "Kit home office por menos de MX$1,500",
         ("pc-hardware", "audio", "hogar-inteligente", "conectividad"), 1500,
         "Escritorio funcional sin gastar de más: hardware, audio y hogar inteligente con precio verificado."),
        ("fitness-en-casa-menos-de-2000", "Kit fitness en casa por menos de MX$2,000",
         ("equipo", "suplementos", "wearables"), 2000,
         "Entrena en casa con equipo, suplementos y wearable con precio verificado."),
    ]:
        kit_picks, kit_total = _build_kit(cats, kit_budget)
        if len(kit_picks) >= 3 and kit_total <= kit_budget:
            kits_def.append((slug, title, desc, kit_budget, kit_picks, kit_total))
    if kits_def:
        def _kit_nav(current):
            links = ['<a href="/kits/"' + (' aria-current="page"' if current == "" else "") + '>Todos los kits</a>',
                     '<a href="/colecciones/">Colecciones</a>']
            for slug, title, _d, _b, _p, _t in kits_def:
                cur = ' aria-current="page"' if slug == current else ""
                links.append(f'<a href="/kits/{slug}/"{cur}>{html.escape(title)}</a>')
            return "".join(links)
        kit_cards = "".join(
            '<article class="col-card"><div class="col-body">'
            f'<div class="col-cat">Kit · {len(kit_picks)} productos</div>'
            f'<h2><a href="/kits/{slug}/">{html.escape(title)}</a></h2>'
            f'<p>{html.escape(desc)}</p>'
            f'<div class="col-price">MX${kit_total:,.2f}</div>'
            f'<div class="col-chips"><span>Total real del kit</span><span>Presupuesto MX${kit_budget:,}</span></div>'
            f'<a class="col-offer" href="/kits/{slug}/">Ver el kit →</a>'
            "</div></article>"
            for slug, title, desc, kit_budget, kit_picks, kit_total in kits_def
        )
        pages["/kits/"] = render_page(
            site, rates, render_template(colecciones_tpl, {
                "title": "Kits completos por presupuesto",
                "intro": "Paquetes autoarmados en cada actualización: 3-4 productos con precio verificado cuyo total real cabe en el presupuesto. Cada tarjeta lleva su fecha; si un precio cambia en tienda, el total puede variar.",
                "nav_html": _kit_nav(""),
                "cards_html": kit_cards,
            }) + build_breadcrumb_jsonld(
                [("Inicio", "/"), ("Kits", "/kits/")], site["domain"],
            ) + build_hoy_itemlist_jsonld(
                list({c["id"]: c for _s, _t, _d, _b, _p, _tot in kits_def
                      for c in _p}.values()),
                site["domain"], name="Kits Gangaka por presupuesto",
                path="/kits/"),
            f"Kits por presupuesto — {site['site_name']}",
            "Kits home office y fitness en casa con total real bajo presupuesto y precios verificados en MXN.",
            "/kits/", "colecciones",
            og_image=default_og,
        )
        for slug, title, desc, kit_budget, kit_picks, kit_total in kits_def:
            wa = ("https://wa.me/?text=" + urllib.parse.quote(
                f"{title}: total MX${kit_total:,.2f} con precios verificados "
                f"https://gangaka.com/kits/{slug}/?utm_source=whatsapp&utm_medium=share&utm_campaign=kit"))
            pages[f"/kits/{slug}/"] = render_page(
                site, rates, render_template(colecciones_tpl, {
                    "title": title,
                    "intro": (f"{desc} Total real hoy: MX${kit_total:,.2f} de un presupuesto de "
                              f"MX${kit_budget:,} — te sobran MX${kit_budget - kit_total:,.2f} "
                              f"({len(kit_picks)} productos en "
                              f"{len({c['store'] for c in kit_picks if c.get('store')}) or 1} tienda(s), "
                              f"verificación más antigua: {min(c['verified'] for c in kit_picks)}; "
                              f"el envío no está incluido y varía por tienda). "
                              f"Compra solo lo que necesites."),
                    "nav_html": _kit_nav(slug) + f'<a href="{wa}" target="_blank" rel="noopener">Compartir por WhatsApp</a>', 
                    "cards_html": "".join(_col_card(c) for c in kit_picks),
                }) + build_breadcrumb_jsonld(
                    [("Inicio", "/"), ("Kits", "/kits/"), (title, f"/kits/{slug}/")],
                    site["domain"],
                ) + build_hoy_itemlist_jsonld(
                    kit_picks, site["domain"], name=title,
                    path=f"/kits/{slug}/"),
                f"{title} — {site['site_name']}",
                f"{title}: {len(kit_picks)} productos verificados, total real MX${kit_total:,.2f} bajo MX${kit_budget:,}.",
                f"/kits/{slug}/", "colecciones",
                og_image=default_og,
            )
    # Selección del día (/hoy/): 5 gangas verificadas para compartir
    # (WhatsApp con UTM). Automática en cada build: mínimo observado y
    # ahorro real primero, una por categoría para variar; nunca precios
    # sin verificar (col_items ya exige verified MXN + foto + afiliado).
    hoy_tpl = (TEMPLATES_DIR / "hoy.html").read_text(encoding="utf-8")
    hoy_sorted = _col_sort(col_items)
    hoy_picks, hoy_cats = [], set()
    for c in hoy_sorted:
        if c["category"] not in hoy_cats:
            hoy_picks.append(c); hoy_cats.add(c["category"])
        if len(hoy_picks) == 5:
            break
    if len(hoy_picks) < 5:
        for c in hoy_sorted:
            if c not in hoy_picks:
                hoy_picks.append(c)
            if len(hoy_picks) == 5:
                break

    def _hoy_card(rank: int, c: dict) -> str:
        chips = [f'<span>Verificado {html.escape(c["verified"])}</span>']
        if c["atMin"]:
            chips.append('<span class="min">En su mínimo observado</span>')
        elif c["minObserved"]:
            chips.append(f'<span>Mínimo observado MX${c["minObserved"]:,.2f}</span>')
        if c["savingVsMax"]:
            chips.append(f'<span>MX${c["savingVsMax"]:,.0f} bajo su máximo observado</span>')
        return (
            '<article class="hoy-card">'
            f'<span class="hoy-rank">#{rank} de hoy</span>'
            f'<img src="{html.escape(c["image"], quote=True)}" alt="{html.escape(c["name"], quote=True)}" loading="lazy">'
            '<div class="hoy-body">'
            f'<div class="hoy-cat">{html.escape(c["categoryLabel"])}</div>'
            f'<h2><a href="{html.escape(c["detailUrl"], quote=True)}">{html.escape(c["name"])}</a></h2>'
            f'<div class="hoy-price">MX${c["price"]:,.2f}</div>'
            f'<div class="hoy-chips">{"".join(chips)}</div>'
            f'<a class="hoy-offer" href="{html.escape(c["offerUrl"], quote=True)}" rel="sponsored noopener">Ver oferta →</a>'
            "</div></article>"
        )

    if hoy_picks:
        hoy_share = hoy_share_text(hoy_picks, site["domain"], hoy_mexico())
        pages["/hoy/"] = render_page(
            site, rates, render_template(hoy_tpl, {
                # Loop 27 dic ronda 23:53: PromoDescuentos muestra
                # «actualizado hace X»; aqui conteo honesto de
                # verificadas en 7 dias, sin presumir que todo es de hoy.
                "intro": hoy_intro_text(hoy_picks, col_items, hoy_mexico()),
                "share_url": "https://wa.me/?text=" + urllib.parse.quote(hoy_share),
                "cards_html": "".join(_hoy_card(i + 1, c) for i, c in enumerate(hoy_picks)),
            }) + build_breadcrumb_jsonld(
                [("Inicio", "/"), ("Hoy", "/hoy/")], site["domain"],
            ) + build_hoy_itemlist_jsonld(hoy_picks, site["domain"]),
            f"Gangas de hoy verificadas — {site['site_name']}",
            "Selección diaria de 5 gangas con precio verificado en MXN, fecha y mínimo observado. Para compartir por WhatsApp.",
            "/hoy/", "hoy",
            og_image=default_og,
        )
    editorial_covers = {}
    editorial_images = {}
    blog_post_tpl = (TEMPLATES_DIR / "blog_post.html").read_text(encoding="utf-8")
    for post in posts:
        eyebrow = "BLOG · GANGAKA"
        author_name = post.get("author") or site.get("editor_name", "Gangaka")
        byline_html = (
            f'<p class="blog-deck">{html.escape(post["description"])}</p>'
            f'<p class="blog-byline">Por {html.escape(author_name)} · '
            f'<time datetime="{post["date"]}">{format_date_long(post["date"])}</time> · Lectura de '
            f"{post['reading_minutes']} min</p>")
        author_bio_html = (
            '<aside class="author-bio" aria-label="Sobre el autor">'
            '<p class="author-bio-title">'
            f'<strong>{html.escape(author_name)}</strong> · Editor de Gangaka'
            '</p>'
            '<p class="author-bio-text">'
            'Reviso precios reales, historial y especificaciones en México para '
            'explicar si una oferta vale la pena o conviene esperar. '
            '<a href="/como-verificamos/">Cómo verificamos los precios →</a>'
            '</p>'
            '</aside>'
        )
        video_html = ""
        offer_html = ""
        price_checked_html = ""
        doc_type = "BlogPosting"
        breadcrumb_html = (
            '<nav class="breadcrumb" aria-label="Migas de pan"><a href="/">Inicio</a> / '
            '<a href="/blog/">Blog</a></nav>')
        back_html = (
            '<p class="product-back">'
            '<a class="back-link" href="/blog/">← Volver al blog</a></p>')
        if post["type"] == "product":
            product = post["product"]
            display_title = post["display_title"]
            description = post["description"]
            intro = (
                '<div class="blog-price-block">'
                + price_html(product, rates)
                + '<div class="product-detail-sparkline">'
                + history_sparkline_html(product, history, 360, 110, "detail")
                + "</div>"
                + history_html(product, history)
                + "</div>"
                + '<div class="blog-buy"><p class="eyebrow">COMPRA</p>'
                + buy_html(product, stores_by_id)
                + "</div>"
                + observations_list_html(product, history, stores_by_id)
                # Enlace interno post -> ficha del producto (la ficha ya
                # enlaza al post; el enlace inverso faltaba).
                + f'<p class="product-blog-link"><a href="/producto/{product["id"]}/">'
                "Ver la ficha del producto con historial de precios →</a></p>"
            )
            source_date = product["price"]["source_date"]
            price_checked_html = (
                f'Precios verificados el <time datetime="{html.escape(source_date)}">'
                f'{html.escape(format_date_long(source_date))}</time> · '
            )
        else:
            display_title = post["display_title"]
            description = post["description"]
            intro = ""
            if post["type"] == "news":
                eyebrow = "NOTICIAS · GANGAKA"
                breadcrumb_html = (
                    '<nav class="breadcrumb" aria-label="Migas de pan"><a href="/">Inicio</a> / '
                    '<a href="/noticias/">Noticias</a></nav>')
                back_html = (
                    '<p class="product-back">'
                    '<a class="back-link" href="/noticias/">'
                    "← Volver a las noticias</a></p>")
                doc_type = "NewsArticle"
            video_html = (video_embed_html(post["video_id"])
                          if post.get("video_id") else "")
            offer_html = offer_boxes_html(post, stores_by_id, coupons)
        image_url = post_image(post, site)
        image_html = ""
        image_alt = post.get("image_alt") or (
            post["product"]["name"] if post["type"] == "product" else display_title)
        if image_url:
            rel = urllib.parse.urlsplit(image_url[0]).path
            source_dir = PRODUCT_IMAGES_DIR if rel.startswith("/productos/") else BLOG_IMAGES_DIR
            source = source_dir / Path(rel).name
            srcset = ""
            if source.is_file():
                fingerprint = file_hash(source)
                stem = f"{source_dir.name}-{source.stem}-{fingerprint}"
                if image_url[1:] != (1600, 900):
                    name = f"{stem}.jpg"
                    editorial_covers[name] = (source, fingerprint, 1600)
                    rel = f"/portadas/{name}"
                    image_url = (f"https://{site['domain']}{rel}", 1600, 900)
                small_name = f"{stem}-800.jpg"
                editorial_covers[small_name] = (source, fingerprint, 800)
                image_candidates = html.escape(f"/portadas/{small_name} 800w, {rel} 1600w")
                srcset = f' srcset="{image_candidates}" sizes="(max-width: 772px) calc(100vw - 32px), 740px"'
            editorial_images[post_url(post)] = image_url[0]
            caption = (
                '<figcaption class="product-media-caption">'
                f'{html.escape(post["image_credit"])}</figcaption>'
                if post.get("image_credit") else "")
            image_html = (
                '<figure class="editorial-cover">'
                f'<img src="{html.escape(rel, quote=True)}"{srcset} '
                f'alt="{html.escape(image_alt, quote=True)}" '
                f'width="{image_url[1]}" height="{image_url[2]}" '
                f'loading="eager" fetchpriority="high" decoding="async">'
                f"{caption}</figure>"
            )
        body, disclosure = editorial_disclosure(post["body_html"])
        summary, verdict, toc, body = editorial_body(body, post["type"] == "product")
        if post["type"] == "product":
            verdict = verdict_box_html(post["product"], history)
        purchase = editorial_purchase_html(post, stores_by_id)
        content = render_template(blog_post_tpl, {
            "eyebrow": eyebrow,
            "breadcrumb_html": breadcrumb_html,
            "display_title": display_title,
            "byline_html": byline_html,
            "image_html": image_html,
            "video_html": video_html,
            "intro_html": intro,
            "summary_html": summary,
            "verdict_html": verdict,
            "verdict_bullets_html": discover_verdict_bullets_html(post),
            "purchase_top_html": discover_purchase_top_html(post, stores_by_id),
            "toc_html": toc,
            "body_html": body,
            "pros_contras_html": discover_pros_contras_html(post),
            "specs_html": discover_specs_html(post),
            "faq_html": discover_faq_html(post),
            "purchase_html": purchase,
            "purchase_class": " editorial-layout--purchase" if purchase else "",
            "offer_html": (f'<div id="opciones-de-compra">{offer_html}</div>'
                           if offer_html else ""),
            "price_checked_html": price_checked_html,
            "updated_date": post["updated"],
            "updated_date_text": format_date_long(post["updated"]),
            "author_bio_html": author_bio_html,
            "disclosure_html": disclosure,
            "share_html": share_html(
                f"{display_title} — Gangaka", post_url(post),
                site["domain"]),
            "related_html": related_posts_html(post, posts),
            "back_html": back_html,
        }) + blog_post_jsonld(
            post, site, display_title, description,
            image_url[0] if image_url else None,
            doc_type=doc_type,
        ) + discover_faq_jsonld(post) + build_breadcrumb_jsonld(
            ([("Inicio", "/"), ("Noticias", "/noticias/")]
             if post["type"] == "news" else
             [("Inicio", "/"), ("Blog", "/blog/")])
            + [(display_title, post_url(post))],
            site["domain"],
        )
        pages[post_url(post)] = render_page(
            site, rates, content,
            f"{display_title} | {site['site_name']}",
            description,
            post_url(post),
            "noticias" if post["type"] == "news" else "blog",
            og_image=image_url,
            og_image_alt=image_alt,
            og_type="article",
            og_extra=(
                f'<meta property="article:published_time" content="{post["date"]}">\n  '
                f'<meta property="article:modified_time" content="{post["updated"]}">'
            ),
        )

    # Semana 1 poda e higiene SEO: mantener en sitemap <250–300 URLs
    # fuertes (home, categorías >=5, guías evergreen y productos estrella
    # con historial activo >=2). El resto queda vivo con noindex, follow.
    today = hoy_mexico()
    from collections import Counter as _Counter
    _cat_counts = _Counter(p.get("category") for p in publishable)
    _live_cats = {f"/categoria/{cat}/" for cat, n in _cat_counts.items() if cat and n >= 5}
    _hist_counts = _Counter(
        e.get("product_id") for e in history if isinstance(e, dict) and e.get("product_id")
    )
    _star_products = {
        f"/producto/{p['id']}/"
        for p in publishable
        if _hist_counts.get(p["id"], 0) >= 2 and offer_price_is_recent(p.get("price", {}).get("source_date"), today)
    }
    _evergreen_guides = {
        post_url(post)
        for post in sorted(
            (p for p in posts if p.get("type") == "listicle"),
            key=lambda p: (str(p.get("updated") or ""), str(p.get("date") or "")),
            reverse=True,
        )[:80]
    }
    _core_mx_paths = {
        "/", "/tech/", "/fitness/", "/mexico/", "/blog/", "/hoy/",
        "/descuentos-reales/", "/errores-de-precio/", "/como-verificamos/",
        "/metodologia/",
        "/aviso-legal/", "/colecciones/", "/kits/", "/datos/", "/cupones/",
        "/metodologia-radar/", "/paises/", "/sin-sorpresas/", "/setup-remoto/",
        "/descubre/", "/cazadores/",
    }
    # Editoriales con precio verificado reciente (<=30 dias) si entran:
    # son las piezas del tope semanal y sin indexar no traen visitas.
    _recent_editorial = set()
    for post in posts:
        pc = str(post.get("price_checked") or "")
        try:
            pc_date = date.fromisoformat(pc)
        except ValueError:
            continue
        if 0 <= (date.fromisoformat(today) - pc_date).days <= 30:
            _recent_editorial.add(post_url(post))
    _indexable_allow = (_core_mx_paths | _live_cats | _star_products
                        | _evergreen_guides | _recent_editorial)
    sitemap_paths = sorted(
        path for path in (pages.keys() - noindex_country_paths)
        if path in _indexable_allow
    )
    for _path in sorted(pages.keys() - set(sitemap_paths)):
        _html = pages[_path]
        if isinstance(_html, str):
            pages[_path] = re.sub(
                r'<meta\s+name="robots"\s+content="[^"]*">',
                '<meta name="robots" content="noindex, follow">',
                _html,
                count=1,
                flags=re.I,
            )

    # Enlaces internos: el build falla si alguno apunta a una página
    # que no existe (plan §3.5).
    for path, html_text in pages.items():
        validate_no_tables(html_text, path)
        validate_internal_links(pages, html_text, path)

    # Escritura atómica: se construye en temporal y se mueve a out_dir.
    tmp = Path(tempfile.mkdtemp(prefix="gangaka-build-", dir=ROOT_DIR))
    try:
        for path, html_text in pages.items():
            dest = tmp / path.lstrip("/") / "index.html"
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(html_text, encoding="utf-8")

        # sitemap.xml + robots.txt + feed.xml
        # lastmod solo cuando el contenido tiene una fecha verificable.
        today = hoy_mexico()
        lastmod = dict(archive_lastmod)
        news_updates = [post["updated"] for post in posts if post["type"] == "news"]
        if news_updates:
            lastmod["/noticias/"] = max(news_updates)
        for niche_id in NICHES:
            dates = [p["price"].get("source_date") for p in publishable
                     if p["niche"] == niche_id
                     and is_valid_date(p["price"].get("source_date"))]
            if dates:
                lastmod[f"/{niche_id}/"] = max(dates)
        for cat_id in {p["category"] for p in publishable}:
            dates = [p["price"].get("source_date") for p in publishable
                     if p["category"] == cat_id
                     and is_valid_date(p["price"].get("source_date"))]
            if dates:
                lastmod[f"/categoria/{cat_id}/"] = max(dates)
        # Alternativas por presupuesto (Top 4): la fecha más reciente
        # de los productos de la banda.
        for bp in budget:
            dates = [p["price"].get("source_date") for p in bp["products"]
                     if is_valid_date(p["price"].get("source_date"))]
            if dates:
                lastmod[bp["url"]] = max(dates)
        # Países (P1-19): la fecha más reciente de los productos que llegan.
        for country_id in COUNTRIES:
            dates = [p["price"].get("source_date")
                     for p in country_products(country_id, publishable)
                     if is_valid_date(p["price"].get("source_date"))]
            if dates:
                lastmod[f"/{country_id}/"] = max(dates)
        catalog_dates = [
            p["price"]["source_date"] for p in publishable
            if is_valid_date(p["price"].get("source_date"))
        ]
        if catalog_dates:
            for path in ("/", "/hoy/", "/descubre/", "/cupones/", "/colecciones/",
                         "/descuentos-reales/", "/caidas-sospechosas/",
                         "/simulador-costo-en-puerta/", "/errores-de-precio/"):
                lastmod[path] = max(catalog_dates)
        setup_dates = [
            p["price"]["source_date"] for group in setup for p in group["products"]
            if is_valid_date(p["price"].get("source_date"))
        ]
        if setup_dates:
            lastmod["/setup-remoto/"] = max(setup_dates)
        # El propio dataset muestra la fecha en que se genera.
        lastmod["/datos/"] = today
        for p in publishable:
            source_date = p["price"].get("source_date")
            if is_valid_date(source_date):
                lastmod[f"/producto/{p['id']}/"] = source_date
        for post in posts:
            lastmod[post_url(post)] = post["updated"]
        image_loc: dict[str, str] = {}
        for p in publishable:
            if p.get("image"):
                image_loc[f"/producto/{p['id']}/"] = (
                    f"https://{site['domain']}/productos/{p['image']}")
        image_loc.update(editorial_images)
        urls = ""
        for path in sitemap_paths:
            entry = f"  <url><loc>https://{site['domain']}{path}</loc>"
            if path in lastmod:
                entry += f"<lastmod>{lastmod[path]}</lastmod>"
            if path in image_loc:
                entry += ("<image:image><image:loc>"
                          f"{image_loc[path]}</image:loc></image:image>")
            urls += entry + "</url>\n"
        (tmp / "sitemap.xml").write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n'
            + urls + "</urlset>\n",
            encoding="utf-8",
        )
        # Sitemap temporal de purga: URLs noindex fuera de sitemap.xml (no se
        # referencia en robots.txt ni en sitemap.xml).
        _purge_paths = [
            p for p in sorted(pages.keys() - set(sitemap_paths))
            if p != "/404.html"
        ]
        _purge_urls = "".join(
            f"  <url><loc>https://{site['domain']}{p}</loc>"
            + (f"<lastmod>{lastmod[p]}</lastmod>" if p in lastmod else "")
            + "</url>\n"
            for p in _purge_paths
        )
        (tmp / "sitemap-purga.xml").write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + _purge_urls + "</urlset>\n",
            encoding="utf-8",
        )
        # Lista de URLs 410 Gone (política de expiración: flash deals
        # irrelevantes al expirar) consumida por src/worker/_worker.js.
        _gone_file = DATA_DIR / "gone_urls.json"
        _gone_urls: list[str] = []
        if _gone_file.is_file():
            try:
                _loaded = json.loads(_gone_file.read_text(encoding="utf-8"))
                if isinstance(_loaded, list):
                    _gone_urls.extend(str(u) for u in _loaded if isinstance(u, str))
            except ValueError:
                pass
        for _p in publishable:
            if _p.get("expiration_policy") == "flash_410" and _p.get("expired"):
                _gone_urls.append(f"/producto/{_p['id']}/")
        (tmp / "gone-urls.json").write_text(
            json.dumps(sorted(set(_gone_urls)), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        (tmp / "robots.txt").write_text(
            "User-agent: *\nAllow: /\n\n"
            f"Sitemap: https://{site['domain']}/sitemap.xml\n",
            encoding="utf-8",
        )
        (tmp / "feed.xml").write_text(
            rss_feed_xml(posts, site), encoding="utf-8")
        (tmp / "verificadas.xml").write_text(
            verificadas_feed_xml(publishable, site), encoding="utf-8")
        (tmp / "llms.txt").write_text(
            render_llms_txt(site, publishable, today), encoding="utf-8")
        (tmp / "manifest.webmanifest").write_text(
            build_manifest(site), encoding="utf-8")
        # Feed dedicado de noticias: archivo, no página (no entra al
        # sitemap ni al conteo de páginas).
        (tmp / "noticias").mkdir(parents=True, exist_ok=True)
        (tmp / "noticias" / "feed.xml").write_text(
            news_feed_xml(posts, site), encoding="utf-8")

        # Dataset público (idea 9): los archivos descargables de
        # /datos/, generados desde los mismos datos del sitio. No van
        # al sitemap (son datos, no páginas); la página /datos/ sí.
        dataset_dir = tmp / "datos"
        dataset_dir.mkdir(parents=True, exist_ok=True)
        (dataset_dir / "precios.json").write_text(
            dataset_json_text, encoding="utf-8")
        (dataset_dir / "precios.csv").write_text(
            dataset_csv_text, encoding="utf-8")

        # Índice de búsqueda estático (P0-7): catálogo publicable en JSON
        # (id, nombre, nicho, categoría, precio, mínimo, fecha, URL) para
        # la búsqueda del cliente y herramientas externas. Sin backend.
        search_index = []
        for p in publishable:
            stats = price_history_stats(p["id"], history,
                                        p["price"]["currency"])
            search_index.append({
                "id": p["id"],
                "name": p["name"],
                "niche": p["niche"],
                "category": p["category"],
                "category_label": CATEGORY_LABELS[p["category"]],
                "price": {
                    "amount": p["price"].get("amount"),
                    "min": p["price"].get("min"),
                    "max": p["price"].get("max"),
                    "currency": p["price"]["currency"],
                },
                "min": stats["min"],
                "source_date": p["price"].get("source_date"),
                "url": f"/producto/{p['id']}/",
            })
        (tmp / "buscar.json").write_text(
            json.dumps(search_index, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")

        # 404.html real (P0-4): Cloudflare Pages la sirve para cualquier
        # URL inexistente. No va a `pages` (ni sitemap, ni conteo de
        # páginas) y lleva noindex; sus enlaces internos sí se validan.
        not_found_tpl = (TEMPLATES_DIR / "404.html").read_text(encoding="utf-8")
        not_found_html = render_page(
            site, rates, not_found_tpl,
            f"Página no encontrada — {site['site_name']}",
            "La página que buscaste no existe en Gangaka.",
            "/404.html", "inicio",
            noindex=True,
        )
        validate_no_tables(not_found_html, "/404.html")
        validate_internal_links(pages, not_found_html, "/404.html")
        (tmp / "404.html").write_text(not_found_html, encoding="utf-8")

        # Activos estáticos
        shutil.copyfile(STYLES_FILE, tmp / "main.css")
        shutil.copyfile(JS_FILE, tmp / "main.js")
        # Pages Advanced Mode (P0-3): _worker.js autocontenido en la
        # raíz de la salida; atiende POST /api/clicks y pasa el resto
        # a los activos estáticos (env.ASSETS.fetch).
        if WORKER_FILE.is_file():
            shutil.copyfile(WORKER_FILE, tmp / "_worker.js")
        if FAVICON_FILE.exists():
            shutil.copyfile(FAVICON_FILE, tmp / "favicon.svg")
        if OG_IMAGE_FILE.exists():
            shutil.copyfile(OG_IMAGE_FILE, tmp / "og-image.jpg")
        if PRODUCT_IMAGES_DIR.is_dir():
            dest_dir = tmp / "productos"
            dest_dir.mkdir(exist_ok=True)
            for img in sorted(PRODUCT_IMAGES_DIR.glob("*.jpg")):
                shutil.copyfile(img, dest_dir / img.name)
        # Portadas (frontmatter) + imágenes de sección referenciadas en el
        # cuerpo markdown (/blog-img/...): copiar todo el directorio para
        # que ninguna imagen interna quede rota.
        blog_images = {img.name for img in BLOG_IMAGES_DIR.glob("*.jpg")}
        if blog_images:
            dest_dir = tmp / "blog-img"
            dest_dir.mkdir(exist_ok=True)
            for name in sorted(blog_images):
                shutil.copyfile(BLOG_IMAGES_DIR / name, dest_dir / name)

        if editorial_covers:
            dest_dir = tmp / "portadas"
            dest_dir.mkdir()
            for name, (source, fingerprint, width) in editorial_covers.items():
                (dest_dir / name).write_bytes(editorial_cover_bytes(source, fingerprint, width))

        if out_dir.exists():
            shutil.rmtree(out_dir)
        shutil.move(str(tmp), str(out_dir))
    finally:
        if tmp.exists():
            shutil.rmtree(tmp, ignore_errors=True)

    return {
        "pages": len(pages),
        "products": len(publishable),
        "verified": len([p for p in publishable if p["price"]["status"] == "verified"]),
        "pending": len([p for p in publishable if p["price"]["status"] == "pending"]),
        "posts": len(posts),
        "drafts": drafts,
        "games": len(publishable_games),
        "game_drafts": len([g for g in games if g.get("draft")]),
        "stores": len(stores),
        "dataset_observations": dataset_stats["observations"],
        "dataset_products": dataset_stats["products"],
        "out_dir": str(out_dir),
    }


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generador estático de Gangaka")
    parser.add_argument("--check", action="store_true",
                        help="solo valida datos y plantillas, no escribe nada")
    parser.add_argument("--out", default="site",
                        help="directorio de salida (por defecto: site)")
    args = parser.parse_args(argv)

    if args.check:
        data = load_data()
        posts, post_errors, drafts = load_posts(
            POSTS_DIR, {p["id"]: p for p in data["products"]})
        if post_errors:
            raise ValueError("errores en data/posts/: " + "; ".join(post_errors))
        n = len(data["products"])
        v = sum(1 for p in data["products"] if p["price"]["status"] == "verified")
        print(f"Validación correcta: {n} productos ({v} con precio verificado), "
              f"{len(data['stores'])} tiendas, "
              f"tasas del {data['rates']['date']} "
              f"({len(data['rates']['rates'])} monedas), "
              f"{len(data['history'])} observaciones de precio, "
              f"{len(posts)} posts publicados ({drafts} borradores).")
        return 0

    summary = build_site(ROOT_DIR / args.out)
    print(f"Sitio generado en {summary['out_dir']} "
          f"({summary['pages']} páginas, {summary['products']} productos: "
          f"{summary['verified']} verificados, {summary['pending']} pendientes, "
          f"{summary['posts']} posts publicados ({summary['drafts']} borradores), "
          f"{summary['stores']} tiendas).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
