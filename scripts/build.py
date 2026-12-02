#!/usr/bin/env python3
# scripts/build.py
"""Generador estático mínimo para Gangaka.

Lee los JSON de data/, valida el esquema documentado en docs/DATA_SCHEMA.md
y las reglas de calidad de datos (nunca inventar precios, links ni
comisiones), renderiza las plantillas de src/templates/ y escribe el sitio
en site/ de forma atómica.

Usa únicamente la biblioteca estándar de Python 3.11+.
Uso:
  python3 scripts/build.py            # genera site/
  python3 scripts/build.py --check    # solo valida, no escribe nada
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import shutil
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
SCHEMAS_DIR = DATA_DIR / "schemas"
SRC_DIR = ROOT_DIR / "src"
TEMPLATES_DIR = SRC_DIR / "templates"
PARTIALS_DIR = TEMPLATES_DIR / "partials"
ASSETS_DIR = SRC_DIR / "assets"
STYLES_FILE = SRC_DIR / "styles" / "main.css"
JS_FILE = TEMPLATES_DIR / "main.js"
FAVICON_FILE = ASSETS_DIR / "favicon.svg"
OG_IMAGE_FILE = ASSETS_DIR / "og-image.jpg"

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
        "description": "Suplementos, equipo de entrenamiento y wearables. El nicho que mejor paga en comisiones y se compra cada mes.",
    },
}
CATEGORY_LABELS = {
    "handhelds": "Handhelds y consolas",
    "juegos": "Juegos",
    "audio": "Audio",
    "pc-hardware": "PC y hardware",
}
VALID_CATEGORIES = tuple(CATEGORY_LABELS)
# Monedas que rates.json debe traer siempre (además de la base USD).
REQUIRED_CURRENCIES = ("MXN", "BRL", "COP", "ARS", "CLP", "PEN", "EUR")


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
)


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
    validate_with_schema(products, SCHEMAS_DIR / "products.schema.json", "products.json")
    validate_with_schema(stores, SCHEMAS_DIR / "stores.schema.json", "stores.json")
    validate_products(products)
    validate_stores(stores)
    validate_price_history(history, {p["id"] for p in products})
    validate_rates(rates)
    return {"site": site, "products": products, "stores": stores,
            "history": history, "rates": rates}


# --- Precios e historial ---


def price_history_stats(product_id: str, history: list, currency: str) -> dict:
    """Mínimo histórico y conteo de observaciones en la moneda del producto."""
    obs = [o for o in history
           if o["product_id"] == product_id and o["currency"] == currency]
    if not obs:
        return {"min": None, "count": 0, "first_date": None}
    return {"min": min(o["amount"] for o in obs),
            "count": len(obs),
            "first_date": min(o["date"] for o in obs)}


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


def history_html(product: dict, history: list) -> str:
    stats = price_history_stats(product["id"], history, product["price"]["currency"])
    if not stats["min"]:
        return ""
    cur = product["price"]["currency"]
    return (
        f'<p class="product-history">Mínimo histórico: '
        f'<span class="badge-min">{format_money(stats["min"], cur)}</span> · '
        f'{stats["count"]} observación(es) desde {stats["first_date"]}</p>'
    )


def price_observations(product_id: str, history: list, currency: str) -> list:
    """Observaciones de un producto en su moneda, ordenadas por fecha."""
    obs = [o for o in history
           if o["product_id"] == product_id and o["currency"] == currency]
    return sorted(obs, key=lambda o: o["date"])


def current_amount(product: dict) -> float | None:
    """Precio actual para comparar con el mínimo: monto único o min del rango."""
    price = product["price"]
    if price["status"] != "verified":
        return None
    amount = price.get("amount")
    return amount if amount is not None else price.get("min")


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


def price_badge(product: dict, history: list) -> str:
    """Badge de radar: Mínimo histórico | Buen precio | '' (sin historial)."""
    cur = current_amount(product)
    if cur is None:
        return ""
    stats = price_history_stats(product["id"], history, product["price"]["currency"])
    if not stats["min"]:
        return ""
    lo = stats["min"]
    if cur <= lo:
        return '<span class="radar-badge radar-badge--min">Mínimo histórico</span>'
    if cur <= lo * 1.05:
        return '<span class="radar-badge radar-badge--good">Buen precio</span>'
    return ""


def _date_num(value: str | None) -> int:
    try:
        return int((value or "0000-00-00").replace("-", ""))
    except ValueError:
        return 0


def featured_order(verified: list, history: list) -> list:
    """Verificados ordenados por mejor oferta: ratio precio/mínimo ascendente.

    Sin historial van al final. Desempate: fecha de verificación más
    reciente, luego nombre.
    """
    def key(p):
        cur = current_amount(p)
        stats = price_history_stats(p["id"], history, p["price"]["currency"])
        if stats["min"] and cur is not None:
            return (0, cur / stats["min"],
                    -_date_num(p["price"].get("source_date")), p["name"])
        return (1, 0.0, -_date_num(p["price"].get("source_date")), p["name"])

    return sorted(verified, key=key)


def featured_verdict(product: dict, history: list) -> tuple[str, str]:
    """(veredicto, tono) para el producto del día. Tono: min | good | wait."""
    cur = current_amount(product)
    stats = price_history_stats(product["id"], history, product["price"]["currency"])
    if cur is None or not stats["min"]:
        source_date = product["price"].get("source_date") or "—"
        return f"Precio verificado el {source_date}", "good"
    lo = stats["min"]
    cur_money = product["price"]["currency"]
    if cur <= lo:
        if cur < lo:
            diff = format_money(lo - cur, cur_money)
            days = (date.today() - date.fromisoformat(stats["first_date"])).days
            if days <= 0:
                return f"Hoy está {diff} bajo su mínimo histórico", "min"
            if days == 1:
                return f"Hoy está {diff} bajo su mínimo de 1 día", "min"
            return f"Hoy está {diff} bajo su mínimo de {days} días", "min"
        return "Está en su mínimo histórico", "min"
    diff = format_money(cur - lo, cur_money)
    if cur <= lo * 1.05:
        return f"Está {diff} sobre su mínimo: buen precio", "good"
    return f"Está {diff} sobre su mínimo: espera", "wait"


def is_publishable(product: dict) -> bool:
    """Solo se publica un producto con link de referido efectivo.

    Regla del dueño (1 dic 2026): un producto sin al menos un link
    no-null en links{} no aparece en el sitio (home, nichos, fichas
    ni sitemap). Si el link no se puede generar o no funciona para
    un producto, el producto se omite y se busca otro similar.
    """
    return any((product.get("links") or {}).values())


def buy_html(product: dict, stores_by_id: dict) -> str:
    """Botones de compra solo con links reales.

    Solo se llama con productos publicables (con al menos un link),
    así que siempre hay al menos un botón; sin botones devuelve "".
    """
    buttons = []
    for store_id in product.get("stores") or []:
        url = (product.get("links") or {}).get(store_id)
        if url:
            store = stores_by_id.get(store_id, {})
            buttons.append(
                f'<li><a href="{html.escape(url, quote=True)}" rel="sponsored nofollow">'
                f'Comprar en {html.escape(store.get("name", store_id))}</a></li>'
            )
    if not buttons:
        return ""
    return '<ul class="buy-list">' + "".join(buttons) + "</ul>"


def product_jsonld(product: dict, site: dict, rates: dict) -> str:
    """JSON-LD Product solo cuando el precio está verificado."""
    price = product["price"]
    if price["status"] != "verified" or price["amount"] is None:
        return ""
    usd = to_usd(price["amount"], price["currency"], rates)
    offer = {
        "@type": "Offer",
        "priceCurrency": price["currency"],
        "price": price["amount"],
        "availability": "https://schema.org/InStock",
        "url": f"https://{site['domain']}/producto/{product['id']}/",
    }
    data = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": product["name"],
        "url": f"https://{site['domain']}/producto/{product['id']}/",
        "offers": offer,
    }
    if usd:
        data["offers"]["priceCurrency"] = price["currency"]
    return (
        '<script type="application/ld+json">'
        + json.dumps(data, ensure_ascii=False)
        + "</script>"
    )


# --- Render ---


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:8]


def render_header_footer(site: dict, active: str) -> tuple[str, str]:
    header_tpl = (PARTIALS_DIR / "header.html").read_text(encoding="utf-8")
    ctx = {"site_name": site["site_name"]}
    for key in ("inicio", "tech", "fitness"):
        ctx[f"nav_{key}_class"] = "nav-active" if key == active else ""
        ctx[f"{key}_current"] = ' aria-current="page"' if key == active else ""
    header_html = render_template(header_tpl, ctx)

    footer_tpl = (PARTIALS_DIR / "footer.html").read_text(encoding="utf-8")
    footer_ctx = {
        "site_name": site["site_name"],
        "updated_note_html": f"<p>{html.escape(site['updated_note'])}</p>",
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
                description: str, path: str, active: str) -> str:
    base = (TEMPLATES_DIR / "base.html").read_text(encoding="utf-8")
    header_html, footer_html = render_header_footer(site, active)
    favicon_html = (
        '<link rel="icon" type="image/svg+xml" href="/favicon.svg">'
        if FAVICON_FILE.exists() else ""
    )
    og_tags = ""
    if OG_IMAGE_FILE.exists():
        og_url = f"https://{site['domain']}/og-image.jpg"
        og_tags = (
            f'<meta property="og:image" content="{og_url}">\n  '
            f'<meta property="og:image:width" content="1200">\n  '
            f'<meta property="og:image:height" content="630">\n  '
            f'<meta name="twitter:image" content="{og_url}">'
        )
    ctx = {
        "language": site.get("language", "es-MX"),
        "page_title": title,
        "meta_description": description,
        "canonical_url": f"https://{site['domain']}{path}",
        "favicon_html": favicon_html,
        "og_tags": og_tags,
        "site_name": site["site_name"],
        "css_version": file_hash(STYLES_FILE),
        "js_version": file_hash(JS_FILE),
        "header_html": header_html,
        "content_html": content_html,
        "footer_html": footer_html,
        "rates_json": json.dumps(rates, ensure_ascii=False),
    }
    return render_template(base, ctx)


def product_card(product: dict, rates: dict, history: list) -> str:
    tpl = (PARTIALS_DIR / "product_card.html").read_text(encoding="utf-8")
    ctx = {
        "slug": product["id"],
        "name": product["name"],
        "niche_code": "TECH" if product["niche"] == "tech" else "FITNESS",
        "category": product["category"],
        "category_label": CATEGORY_LABELS[product["category"]],
        "price_status": product["price"]["status"],
        "card_badge": price_badge(product, history),
        "card_sparkline": sparkline_svg(
            price_observations(product["id"], history, product["price"]["currency"]),
            220, 48, "card",
        ),
        "price_html": price_html(product, rates),
        "history_html": history_html(product, history),
    }
    return render_template(tpl, ctx)


def radar_panel_html(featured: dict | None, history: list, rates: dict) -> str:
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
        '<div class="radar-chart">'
        + sparkline_svg(
            price_observations(
                featured["id"], history, featured["price"]["currency"]),
            320, 96, "hero",
        )
        + "</div>"
        f'<p class="radar-verdict radar-verdict--{tone}">{html.escape(verdict)}</p>'
        f'<a class="radar-link" href="/producto/{featured["id"]}/">'
        "Ver historial y ficha completa →</a>"
        "</aside>"
    )


def build_site(out_dir: Path) -> dict:
    """Genera el sitio completo en out_dir. Devuelve el resumen del build."""
    data = load_data()
    site, products, stores = data["site"], data["products"], data["stores"]
    history, rates = data["history"], data["rates"]
    stores_by_id = {s["id"]: s for s in stores}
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
    verified_cards = "".join(
        product_card(p, rates, history) for p in verified_sorted
    )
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
        "stores_count": len(stores),
        "tech_count": sum(1 for p in publishable if p["niche"] == "tech"),
        "fitness_count": sum(1 for p in publishable if p["niche"] == "fitness"),
        "radar_panel_html": radar_panel_html(featured, history, rates),
        "verified_cards": verified_cards,
    }
    pages["/"] = render_page(
        site, rates, render_template(index_tpl, index_ctx),
        f"{site['tagline']} — {site['site_name']}", site["subtitle"], "/",
        "inicio",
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
            "product_cards": "".join(
                product_card(p, rates, history) for p in niche_products
            ),
        }
        pages[f"/{niche_id}/"] = render_page(
            site, rates, render_template(niche_tpl, niche_ctx),
            f"{meta['title']} — {site['site_name']}", meta["description"],
            f"/{niche_id}/", niche_id,
        )

    # Fichas de producto (solo publicables: con link de referido)
    product_tpl = (TEMPLATES_DIR / "product.html").read_text(encoding="utf-8")
    for p in sorted(publishable, key=lambda p: p["id"]):
        price = p["price"]
        if price["status"] == "verified":
            note = price.get("note") or "Precio verificado."
            source = price.get("source") or "Sin fuente registrada"
            source_date = price.get("source_date") or "—"
        else:
            note = ("Precio por verificar contra la API del marketplace. "
                    "Esta ficha existe para seguir el producto; el precio "
                    "aparece cuando se verifique.")
            source, source_date = "Pendiente de verificación", "—"
        ctx = {
            "niche": p["niche"],
            "niche_label": NICHES[p["niche"]]["title"],
            "name": p["name"],
            "category_label": CATEGORY_LABELS[p["category"]],
            "price_html": price_html(p, rates),
            "history_html": history_html(p, history),
            "product_badge": price_badge(p, history),
            "product_sparkline": sparkline_svg(
                price_observations(p["id"], history, p["price"]["currency"]),
                360, 110, "detail",
            ),
            "buy_html": buy_html(p, stores_by_id),
            "price_note": note,
            "price_source": source,
            "price_source_date": source_date,
        }
        content = render_template(product_tpl, ctx) + product_jsonld(p, site, rates)
        pages[f"/producto/{p['id']}/"] = render_page(
            site, rates, content,
            f"{p['name']} — precio y ofertas — {site['site_name']}",
            f"Precio de {p['name']} verificado y seguido a diario. "
            f"{note}"[:160],
            f"/producto/{p['id']}/", p["niche"],
        )

    # Escritura atómica: se construye en temporal y se mueve a out_dir.
    tmp = Path(tempfile.mkdtemp(prefix="gangaka-build-", dir=ROOT_DIR))
    try:
        for path, html_text in pages.items():
            dest = tmp / path.lstrip("/") / "index.html"
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(html_text, encoding="utf-8")

        # sitemap.xml + robots.txt
        today = date.today().isoformat()
        urls = "".join(
            f"  <url><loc>https://{site['domain']}{path}</loc>"
            f"<lastmod>{today}</lastmod></url>\n"
            for path in sorted(pages)
        )
        (tmp / "sitemap.xml").write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + urls + "</urlset>\n",
            encoding="utf-8",
        )
        (tmp / "robots.txt").write_text(
            "User-agent: *\nAllow: /\n\n"
            f"Sitemap: https://{site['domain']}/sitemap.xml\n",
            encoding="utf-8",
        )

        # Activos estáticos
        shutil.copyfile(STYLES_FILE, tmp / "main.css")
        shutil.copyfile(JS_FILE, tmp / "main.js")
        if FAVICON_FILE.exists():
            shutil.copyfile(FAVICON_FILE, tmp / "favicon.svg")
        if OG_IMAGE_FILE.exists():
            shutil.copyfile(OG_IMAGE_FILE, tmp / "og-image.jpg")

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
        "stores": len(stores),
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
        n = len(data["products"])
        v = sum(1 for p in data["products"] if p["price"]["status"] == "verified")
        print(f"Validación correcta: {n} productos ({v} con precio verificado), "
              f"{len(data['stores'])} tiendas, "
              f"tasas del {data['rates']['date']} "
              f"({len(data['rates']['rates'])} monedas), "
              f"{len(data['history'])} observaciones de precio.")
        return 0

    summary = build_site(ROOT_DIR / args.out)
    print(f"Sitio generado en {summary['out_dir']} "
          f"({summary['pages']} páginas, {summary['products']} productos: "
          f"{summary['verified']} verificados, {summary['pending']} pendientes, "
          f"{summary['stores']} tiendas).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
