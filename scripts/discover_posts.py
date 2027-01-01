#!/usr/bin/env python3
"""Auditoría, generación de borradores y linter Discover para Gangaka.

Subcomandos:
  audit
  generate --template <xataka_oferta|vanguardia_listicle|avpasion_guia> [--slug ...] [--publish]
  lint <archivo.md> [--today YYYY-MM-DD] [--max-weekly 2]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path
from zoneinfo import ZoneInfo


def hoy_mexico() -> dt.date:
    """Hoy en America/Mexico_City, no UTC de la VM (de noche UTC ya es manana
    y el linter rechazaba/aceptaba posts con la fecha equivocada)."""
    return dt.datetime.now(ZoneInfo("America/Mexico_City")).date()

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
POSTS_DIR = DATA_DIR / "posts"
DRAFTS_DIR = DATA_DIR / "drafts"
BLOG_IMG_DIR = ROOT / "src" / "assets" / "blog"
PROD_IMG_DIR = ROOT / "src" / "assets" / "productos"

TEMPLATES = ("xataka_oferta", "vanguardia_listicle", "avpasion_guia", "expansion_comparativo")
AFFILIATE_NOTE_RE = re.compile(r"afiliad|comisi[oó]n.*sin (?:un )?costo extra", re.I)
TESTED_CLAIM_RE = re.compile(r"\b(prob[eé]|probamos|he probado|lo prob[eé]|las prob[eé])\b", re.I)
MAX_WEEKLY_COMBINED = 5


def parse_frontmatter(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise ValueError("sin frontmatter '---'")
    end = text.find("\n---", 4)
    if end == -1:
        raise ValueError("frontmatter sin cierre '---'")
    raw = text[4:end]
    body = text[end + 4:].lstrip("\n")
    fm: dict = {}
    for line in raw.splitlines():
        if not line.strip():
            continue
        if ":" not in line:
            continue
        key, val = line.split(":", 1)
        key, val = key.strip(), val.strip()
        if val in ("null", "~"):
            fm[key] = None
        elif (val.startswith("[") and val.endswith("]")) or (val.startswith("{") and val.endswith("}")):
            try:
                fm[key] = json.loads(val)
            except json.JSONDecodeError:
                fm[key] = val
        elif len(val) >= 2 and val[0] == val[-1] and val[0] in ('"', "'"):
            fm[key] = val[1:-1]
        else:
            fm[key] = val
    return fm, body


def image_width(name: str | None) -> int:
    if not name or not isinstance(name, str):
        return 0
    for base in (BLOG_IMG_DIR, PROD_IMG_DIR):
        p = base / name
        if p.is_file():
            try:
                from PIL import Image
                with Image.open(p) as im:
                    return im.size[0]
            except Exception:
                return 0
    return 0


def word_count(text: str) -> int:
    clean = re.sub(r"[#*_`>\[\]()]+", " ", text)
    return len(re.findall(r"\w+", clean))


def count_weekly_new_posts(today: dt.date, posts_dir: Path = POSTS_DIR) -> int:
    iso_year, iso_week, _ = today.isocalendar()
    count = 0
    for p in posts_dir.glob("*.md"):
        try:
            fm, _ = parse_frontmatter(p)
        except Exception:
            continue
        if str(fm.get("draft", "")).lower() == "true":
            continue
        d_str = fm.get("date")
        if not isinstance(d_str, str):
            continue
        try:
            d = dt.date.fromisoformat(d_str)
        except ValueError:
            continue
        if d.isocalendar()[:2] == (iso_year, iso_week):
            count += 1
    return count


def audit_posts() -> dict:
    total = 0
    metrics = {
        "image_1200plus": 0,
        "price_checked": 0,
        "verdict_bullets_or_verdict": 0,
        "pros_contras": 0,
        "specs_bold": 0,
        "faq": 0,
        "internal_product_link": 0,
        "affiliate_disclosure": 0,
        "updated_date": 0,
    }
    for p in sorted(POSTS_DIR.glob("*.md")):
        try:
            fm, body = parse_frontmatter(p)
        except Exception:
            continue
        total += 1
        if image_width(fm.get("image")) >= 1200:
            metrics["image_1200plus"] += 1
        if fm.get("price_checked"):
            metrics["price_checked"] += 1
        if fm.get("verdict_bullets") or fm.get("verdict") or re.search(r"veredicto", body, re.I):
            metrics["verdict_bullets_or_verdict"] += 1
        if (fm.get("pros") and fm.get("contras")) or re.search(r"lo bueno|pros|ventajas", body, re.I):
            metrics["pros_contras"] += 1
        if fm.get("specs") or re.search(r"\*\*[^*]+:\*\*", body):
            metrics["specs_bold"] += 1
        if fm.get("faq") or re.search(r"preguntas frecuentes|\bfaq\b", body, re.I):
            metrics["faq"] += 1
        if fm.get("product_id") or fm.get("products") or "/productos/" in body or "/producto/" in body:
            metrics["internal_product_link"] += 1
        if AFFILIATE_NOTE_RE.search(body):
            metrics["affiliate_disclosure"] += 1
        if fm.get("updated"):
            metrics["updated_date"] += 1
    return {"total": total, "metrics": metrics}


def lint_post(path: Path, today: str | None = None, max_weekly: int = 2, check_weekly: bool = False) -> list[str]:
    today_str = today or hoy_mexico().isoformat()
    today_date = dt.date.fromisoformat(today_str)
    errors: list[str] = []
    fm, body = parse_frontmatter(path)

    # 1. Precio verificado hoy
    price_checked = fm.get("price_checked")
    if price_checked != today_str:
        errors.append(f"price_checked ({price_checked!r}) no es de hoy ({today_str})")

    # 2. Imagen grande >= 1200px
    w = image_width(fm.get("image"))
    if w < 1200:
        errors.append(f"imagen grande ausente o menor a 1200px (ancho actual: {w}px)")

    # 3. Enlace afiliado / ficha interna verificada
    has_link = bool(fm.get("product_id") or fm.get("offer_link") or fm.get("products") or re.search(r"https?://", body))
    if not has_link:
        errors.append("falta enlace afiliado o ficha de producto verificada")

    # 4. Aviso de afiliación junto al enlace
    if not AFFILIATE_NOTE_RE.search(body):
        errors.append("falta aviso de afiliación junto al enlace en el cuerpo")

    # 5. Estructura Discover mínima
    bullets = fm.get("verdict_bullets")
    if not isinstance(bullets, list) or len(bullets) < 3:
        errors.append("faltan verdict_bullets (mínimo 3 golpes)")
    if not (isinstance(fm.get("pros"), list) and fm.get("pros")) or not (isinstance(fm.get("contras"), list) and fm.get("contras")):
        errors.append("faltan listas breves de pros y contras")
    if not (isinstance(fm.get("faq"), list) and fm.get("faq")):
        errors.append("falta sección FAQ estructurada")

    # 6. Longitud para xataka_oferta (250-350 palabras)
    if fm.get("template") == "xataka_oferta":
        wc = word_count(body)
        if wc < 220 or wc > 420:
            errors.append(f"xataka_oferta fuera de rango objetivo (~250-350 palabras; actual: {wc})")

    # 6b. Reglas bloqueantes Modelo 4 (Expansión: comparativo barato vs caro)
    has_real_test = bool(fm.get("tested_real")) and bool(str(fm.get("test_record") or "").strip())
    title_and_body = f"{fm.get('title') or ''}\n{body}"
    if TESTED_CLAIM_RE.search(title_and_body) and not has_real_test:
        errors.append("no se puede afirmar «probé» sin prueba real registrada (tested_real + test_record); usa «comparé»")

    if fm.get("template") == "expansion_comparativo":
        for key, label in (("cheap_item", "barato"), ("expensive_item", "caro")):
            item = fm.get(key)
            if not isinstance(item, dict):
                errors.append(f"falta {key} (producto {label}) en comparativo")
                continue
            if item.get("price_checked") != today_str:
                errors.append(f"{key}.price_checked ({item.get('price_checked')!r}) no es de hoy ({today_str})")
            if not item.get("price"):
                errors.append(f"falta {key}.price (precio de checkout verificado)")
            if not (item.get("offer_link") or item.get("url") or item.get("product_id")):
                errors.append(f"falta enlace afiliado en {key}")
        mc = fm.get("market_context")
        if not (isinstance(mc, dict) and mc.get("text") and mc.get("source")):
            errors.append("falta market_context con texto y fuente citada")
        if not (isinstance(fm.get("big_difference"), str) and fm.get("big_difference", "").strip()):
            errors.append("falta big_difference (la gran diferencia que justifica el precio)")
        vp = fm.get("verdict_profiles")
        if not (isinstance(vp, list) and len(vp) >= 2):
            errors.append("faltan verdict_profiles (mínimo 2 perfiles sin ganador único)")
        ct = fm.get("comparison_table")
        if not (isinstance(ct, list) and ct):
            errors.append("falta comparison_table (tabla breve)")

    # 7. Tope semanal (máx 5 posts editoriales/semana entre ambos sitios)
    if check_weekly:
        weekly = count_weekly_new_posts(today_date)
        if weekly >= max_weekly:
            errors.append(f"tope semanal Gangaka alcanzado ({weekly}/{max_weekly}; máximo {MAX_WEEKLY_COMBINED} entre ambos sitios)")

    return errors


def _load_verified_products() -> list[dict]:
    products = json.loads((DATA_DIR / "products.json").read_text(encoding="utf-8"))
    history = json.loads((DATA_DIR / "price_history.json").read_text(encoding="utf-8"))
    hist_counts: dict[str, int] = {}
    for row in history:
        pid = row.get("product_id")
        if pid:
            hist_counts[pid] = hist_counts.get(pid, 0) + 1
    out = []
    for p in products:
        price = p.get("price") or {}
        if price.get("status") != "verified":
            continue
        has_aff = any(o.get("url") for o in (p.get("offers") or [])) or bool(p.get("url"))
        if not has_aff:
            continue
        p = dict(p)
        p["_hist_count"] = hist_counts.get(p.get("id", ""), 0)
        out.append(p)
    out.sort(key=lambda x: x["_hist_count"], reverse=True)
    return out


def generate_draft(template: str, slug: str | None = None, today: str | None = None, publish: bool = False, max_weekly: int = 2) -> tuple[Path, list[str]]:
    if template not in TEMPLATES:
        raise ValueError(f"template inválido: {template}")
    today_str = today or hoy_mexico().isoformat()
    products = _load_verified_products()
    if not products:
        raise RuntimeError("no hay productos verificados con enlace de afiliado")
    prod = products[0]
    if not slug:
        slug = f"borrador-{template}-{prod['id']}"
    price_info = prod.get("price") or {}
    amount = price_info.get("amount", "")
    currency = price_info.get("currency", "MXN")
    price_checked = price_info.get("source_date") or ""

    img_candidate = None
    prod_img = prod.get("image")
    if isinstance(prod_img, str) and image_width(prod_img) >= 1200:
        img_candidate = prod_img

    fm = {
        "slug": slug,
        "type": "product" if template == "xataka_oferta" else ("listicle" if template == "vanguardia_listicle" else "news"),
        "template": template,
        "title": f"{prod['name']} baja a {amount} {currency}: precio verificado y cuándo sí conviene",
        "description": f"{prod['name']} en {amount} {currency} verificado. Historial real, pros, contras y dónde comprar sin sobreprecio.",
        "date": today_str,
        "updated": today_str,
        "price_checked": price_checked,
        "product_id": prod["id"],
        "image": img_candidate,
        "draft": "true",
        "verdict_bullets": [
            f"Precio verificado: {amount} {currency} (fuente: {price_info.get('source_date', 'por confirmar')}).",
            f"Historial en Gangaka: {prod['_hist_count']} observaciones registradas.",
            "Recomendación honesta: compra solo si este rango encaja con tu uso real.",
        ],
        "pros": ["Precio contrastado contra historial en Gangaka", "Enlace verificado a ficha y tienda"],
        "contras": ["La disponibilidad y el precio pueden cambiar el mismo día"],
        "specs": [
            {"label": "Producto", "value": prod["name"]},
            {"label": "Precio verificado", "value": f"{amount} {currency}"},
            {"label": "Fecha de verificación", "value": price_checked or "Pendiente"},
        ],
        "faq": [
            {
                "q": f"¿El precio de {prod['name']} está verificado hoy?",
                "a": f"La última verificación registrada es del {price_checked or 'pendiente'}; el linter bloquea publicar hasta confirmar hoy.",
            }
        ],
    }

    lines = ["---"]
    for k, v in fm.items():
        if isinstance(v, (list, dict)):
            lines.append(f"{k}: {json.dumps(v, ensure_ascii=False)}")
        elif v is None:
            lines.append(f"{k}: null")
        elif k in ("title", "description"):
            lines.append(f'{k}: "{str(v).replace(chr(34), chr(39))}"')
        else:
            lines.append(f"{k}: {v}")
    lines.append("---\n")
    body = (
        f"El **{prod['name']}** registra un precio verificado de **{amount} {currency}** "
        f"(revisado el {price_checked or 'pendiente'}). Antes de comprar, conviene comparar contra su "
        f"historial en Gangaka ({prod['_hist_count']} observaciones).\n\n"
        "Aviso de afiliado: si compras desde los enlaces de esta página, Gangaka puede recibir una "
        "comisión sin costo extra para ti.\n"
    )
    DRAFTS_DIR.mkdir(parents=True, exist_ok=True)
    draft_path = DRAFTS_DIR / f"{slug}.md"
    draft_path.write_text("\n".join(lines) + body, encoding="utf-8")

    errors = lint_post(draft_path, today=today_str, max_weekly=max_weekly, check_weekly=publish)
    if publish and not errors:
        POSTS_DIR.mkdir(parents=True, exist_ok=True)
        published_text = draft_path.read_text(encoding="utf-8").replace("draft: true\n", "")
        out_path = POSTS_DIR / f"{slug}.md"
        out_path.write_text(published_text, encoding="utf-8")
        draft_path.unlink()
        return out_path, []
    return draft_path, errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Auditoría, generación y linter Discover para Gangaka")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("audit")

    p_gen = sub.add_parser("generate")
    p_gen.add_argument("--template", choices=TEMPLATES, default="xataka_oferta")
    p_gen.add_argument("--slug", default=None)
    p_gen.add_argument("--today", default=None)
    p_gen.add_argument("--publish", action="store_true")
    p_gen.add_argument("--max-weekly", type=int, default=2)

    p_lint = sub.add_parser("lint")
    p_lint.add_argument("path")
    p_lint.add_argument("--today", default=None)
    p_lint.add_argument("--max-weekly", type=int, default=2)
    p_lint.add_argument("--check-weekly", action="store_true")

    args = parser.parse_args()
    if args.cmd == "audit":
        print(json.dumps(audit_posts(), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "generate":
        path, errors = generate_draft(
            args.template, slug=args.slug, today=args.today,
            publish=args.publish, max_weekly=args.max_weekly,
        )
        print(json.dumps({"path": str(path), "errors": errors, "published": bool(args.publish and not errors)}, ensure_ascii=False, indent=2))
        return 0 if not errors else 1
    if args.cmd == "lint":
        errors = lint_post(Path(args.path), today=args.today, max_weekly=args.max_weekly, check_weekly=args.check_weekly)
        print(json.dumps({"path": args.path, "errors": errors, "ok": not errors}, ensure_ascii=False, indent=2))
        return 0 if not errors else 1
    return 1


if __name__ == "__main__":
    sys.exit(main())
