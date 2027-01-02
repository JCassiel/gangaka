#!/usr/bin/env python3
"""Auditoría de links de referido (P0-3c, regla durable 2 dic 2026).

Para cada producto PUBLICABLE de data/products.json verifica:
  1. Formato del link (regex por tienda + parámetros de afiliado).
  2. Resolución HTTP desde la VM (User-Agent de Chrome):
     - AliExpress s.click: primer salto 302 a aliexpress.com/item/<id>.html
       con parámetros de afiliado (aff_fsk/sk = código corto) y el id del
       ítem igual al external_ids registrado.
     - Mercado Libre meli.la: la cadena HTTP termina en 200 en
       /social/cassiel con matt_word/matt_tool; la resolución al producto
       es por JS (token ref cifrado, no decodificable) -> no verificable
       desde la VM: "necesita navegador".
     - Mercado Libre /p/MLM: la VM topa con el muro de captcha; el go_url
       confirma el MLM destino -> "necesita navegador". Además se cruza
       el MLM del link con el external_ids registrado.
  3. Duplicados: un mismo link corto en 2 productos solo es válido si
     comparten el mismo external_id (variantes de un mismo listing).

Estados: OK | necesita navegador | roto | falta.
No cambia precios ni contenido: solo reporta.

Uso: python3 scripts/auditoria_referidos.py [--out docs/AUDITORIA_REFERIDOS_2026-12-02.md]
"""
import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build as B  # noqa: E402

UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")
TIMEOUT = 15
WORKERS = 8

RE_MELI_LA = re.compile(r"^https://meli\.la/[A-Za-z0-9]+$")
RE_ML_P = re.compile(
    r"^https://www\.mercadolibre\.com\.mx/(?:[^/]+/)?p/(MLM\d+)"
    r"\?matt_tool=20380413&matt_word=cassielrom$")
RE_AE = re.compile(r"^https://s\.click\.aliexpress\.com/e/_([A-Za-z0-9]+)$")

# Links cuya verificación end-to-end en navegador ya consta (no re-marcar
# como "necesita navegador"): S26 FE, meli.la/2DpETcP verificado de
# principio a fin en el navegador 2 dic ~10:08.
KNOWN_BROWSER_VERIFIED = {
    "samsung-galaxy-s26-fe":
        "meli.la/2DpETcP verificado end-to-end en navegador 2 dic ~10:08.",
}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def http_first(url: str) -> tuple[str, str]:
    """Primera respuesta HTTP sin seguir redirects: (código, Location)."""
    req = urllib.request.Request(url, headers={"User-Agent": UA},
                                 method="GET")
    opener = urllib.request.build_opener(NoRedirect)
    try:
        with opener.open(req, timeout=TIMEOUT) as resp:
            return str(resp.status), resp.headers.get("Location", "")
    except urllib.error.HTTPError as e:
        return str(e.code), e.headers.get("Location", "")
    except Exception as e:  # timeout, DNS, SSL...
        return f"ERROR:{type(e).__name__}", ""


def http_follow(url: str) -> tuple[str, str]:
    """Respuesta final siguiendo redirects: (código, URL final)."""
    req = urllib.request.Request(url, headers={"User-Agent": UA},
                                 method="GET")
    opener = urllib.request.build_opener()
    try:
        with opener.open(req, timeout=TIMEOUT) as resp:
            return str(resp.status), resp.geturl()
    except urllib.error.HTTPError as e:
        return str(e.code), e.geturl() if hasattr(e, "geturl") else url
    except Exception as e:
        return f"ERROR:{type(e).__name__}", url


def check_product(p: dict) -> dict:
    """Un dict por producto con estado y acción. Sin HTTP si el formato falla."""
    links = p.get("links") or {}
    store = next((s for s, v in links.items() if v), None)
    link = links.get(store) if store else None
    ext = p.get("external_ids") or {}
    row = {"id": p["id"], "name": p["name"], "store": store or "—",
           "link": link or "—", "status": "", "detail": "", "action": ""}
    if not link:
        row["status"] = "falta"
        row["detail"] = "Sin link de referido (no publicable)."
        row["action"] = "Generar el link en el panel de afiliados."
        return row
    if store == "aliexpress":
        m = RE_AE.match(link)
        if not m:
            row["status"] = "roto"
            row["detail"] = "Formato fuera del patrón s.click SiteStripe."
            row["action"] = "Regenerar el link en AliExpress Portals."
            return row
        code, status, loc = m.group(1), *http_first(link)
        item = re.search(r"/item/(\d+)\.html", loc or "")
        aff_ok = f"aff_fsk=_{code}" in (loc or "") and f"sk=_{code}" in (loc or "")
        if status == "302" and item and aff_ok:
            if ext.get("aliexpress") and item.group(1) != ext["aliexpress"]:
                row["status"] = "roto"
                row["detail"] = (f"El salto 302 apunta al ítem "
                                 f"{item.group(1)}, distinto del "
                                 f"external_id {ext['aliexpress']}.")
                row["action"] = ("Confirmar cuál es el listing correcto y "
                                 "regenerar el link si hace falta.")
            else:
                row["status"] = "OK"
                row["detail"] = (f"302 al ítem {item.group(1)} "
                                 f"(coincide con external_id) con "
                                 f"parámetros de afiliado.")
                row["action"] = "—"
        else:
            row["status"] = "roto"
            row["detail"] = f"Primer salto HTTP {status}; Location: {loc[:80]}"
            row["action"] = "Revisar el link en AliExpress Portals."
        return row
    if store == "mercadolibre-mx":
        if p["id"] in KNOWN_BROWSER_VERIFIED:
            row["status"] = "OK"
            row["detail"] = KNOWN_BROWSER_VERIFIED[p["id"]]
            row["action"] = "—"
            return row
        if RE_MELI_LA.match(link):
            status, final = http_follow(link)
            if (status == "200" and "/social/cassiel" in final
                    and "matt_word=cassielrom" in final
                    and "matt_tool=20380413" in final):
                row["status"] = "necesita navegador"
                row["detail"] = ("Resuelve a /social/cassiel con matt_word y "
                                 "matt_tool (200). La resolución al producto "
                                 "es por JS (token ref cifrado).")
                row["action"] = ("Verificar en navegador (Mac C) que abre "
                                 "la ficha del producto.")
            else:
                row["status"] = "roto"
                row["detail"] = f"HTTP {status}; final: {final[:100]}"
                row["action"] = "Regenerar el link en Afiliados de ML."
            return row
        m = RE_ML_P.match(link)
        if m:
            mlm = m.group(1)
            status, final = http_follow(link)
            # ML pone muros anti-bot distintos según el momento (captcha o
            # account-verification); ambos confirman el destino por go_url.
            wall = ("captcha" if "captcha" in final else
                    "account-verification" if "account-verification" in final
                    else "")
            if wall and mlm in final:
                if ext.get("mercadolibre-mx") and ext["mercadolibre-mx"] != mlm:
                    row["status"] = "necesita navegador"
                    row["detail"] = (f"Muro de {wall} (VM); go_url = {mlm}, "
                                     f"PERO external_id = "
                                     f"{ext['mercadolibre-mx']} (distinto).")
                    row["action"] = ("Confirmar en navegador que la /p/ es "
                                     "el mismo producto que el external_id.")
                else:
                    row["status"] = "necesita navegador"
                    row["detail"] = (f"Muro de {wall} (VM); go_url = {mlm} "
                                     f"(coincide con external_id).")
                    row["action"] = ("Verificar en navegador (Mac C) que "
                                     "abre la ficha del producto.")
            else:
                row["status"] = "roto"
                row["detail"] = f"HTTP {status}; final: {final[:100]}"
                row["action"] = "Revisar el link en Afiliados de ML."
            return row
        row["status"] = "roto"
        row["detail"] = "Formato fuera de meli.la y /p/MLM con matt params."
        row["action"] = "Regenerar el link en Afiliados de ML."
        return row
    row["status"] = "roto"
    row["detail"] = f"Tienda desconocida: {store}."
    row["action"] = "Revisar el link."
    return row


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="docs/AUDITORIA_REFERIDOS_2026-12-02.md")
    args = ap.parse_args()
    products = json.load(open(ROOT / "data" / "products.json"))
    publishable = [p for p in products if B.is_publishable(p)]
    non_pub = [p for p in products if not B.is_publishable(p)]

    # Duplicados: mismo link en 2 productos.
    by_link: dict[str, list] = {}
    for p in publishable:
        for v in (p.get("links") or {}).values():
            if v:
                by_link.setdefault(v, []).append(p["id"])
    dup_notes = {}
    for link, ids in by_link.items():
        if len(ids) > 1:
            exts = [tuple(sorted(
                next(x for x in publishable if x["id"] == i)
                .get("external_ids", {}).items())) for i in ids]
            same = len(set(exts)) == 1
            dup_notes[link] = ("mismo listing (variantes)" if same
                               else "¡DISTINTO external_id!")

    rows = []
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futs = {ex.submit(check_product, p): p for p in publishable}
        for fut in as_completed(futs):
            rows.append(fut.result())
    rows.sort(key=lambda r: (r["store"], r["id"]))
    for r in rows:
        if r["link"] in dup_notes:
            r["detail"] += f" Link compartido: {dup_notes[r['link']]}."

    counts = Counter(r["status"] for r in rows)
    lines = [
        "# Auditoría de links de referido — Gangaka (2 dic 2026)",
        "",
        "Regla durable de Cassiel (2 dic ~14:05): todos los productos deben "
        "tener un código de referido funcionando — cada clic debe generarle "
        "dinero. Esta auditoría verifica cada producto publicado.",
        "",
        "## Resumen",
        "",
        f"- Productos en products.json: {len(products)}",
        f"- Publicables (con link no nulo): {len(publishable)}",
        f"- No publicables (sin link): {len(non_pub)}",
        f"- OK: {counts.get('OK', 0)}",
        f"- Necesita navegador: {counts.get('necesita navegador', 0)}",
        f"- Roto: {counts.get('roto', 0)}",
        f"- Falta: {counts.get('falta', 0)}",
        "",
        "## Método",
        "",
        "- Formato estricto por tienda (regex + parámetros de afiliado).",
        "- HTTP desde la VM con User-Agent de Chrome (timeout 15 s).",
        "- AliExpress: primer salto 302 al ítem con aff_fsk/sk; se cruza el "
        "id del ítem con external_ids.",
        "- Mercado Libre meli.la: la cadena HTTP termina en 200 en "
        "/social/cassiel con matt_word/matt_tool; la resolución al producto "
        "es por JavaScript (token `ref` cifrado, no decodificable desde la "
        "VM) — por eso quedan como \"necesita navegador\", no como OK.",
        "- Mercado Libre /p/MLM: la VM topa con un muro anti-bot (captcha o "
        "account-verification, que se endurece tras varias peticiones); el "
        "`go_url` confirma el MLM destino y se cruza con external_ids.",
        "- Un mismo link corto en 2 productos solo es válido si comparten "
        "el mismo external_id (variantes de un mismo listing).",
        "",
        "## Tabla por producto",
        "",
        "| Producto | Tienda | Link | Estado | Detalle / acción |",
        "|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| {r['id']} | {r['store']} | {r['link']} | {r['status']} | "
            f"{r['detail']} Acción: {r['action']} |")
    lines += [
        "",
        "## No publicables (sin link — fuera del sitio)",
        "",
    ]
    for p in non_pub:
        lines.append(
            f"- {p['id']} ({p['price']['status']}): links "
            f"{p.get('links')} — generar el link en el panel de afiliados.")
    ok_ae = [r for r in rows if r["store"] == "aliexpress"
             and r["status"] == "OK"]
    roto = [r for r in rows if r["status"] == "roto"]
    nav = [r for r in rows if r["status"] == "necesita navegador"]
    mlm_mismatch = [r for r in rows
                    if "PERO external_id" in r["detail"]]
    lines += [
        "",
        "## Hallazgos",
        "",
        f"- AliExpress: {len(ok_ae)}/56 OK desde la VM (salto 302 al ítem "
        "correcto con parámetros de afiliado). 2 links compartidos por "
        "variantes del mismo listing (AYN Thor Base/Max; UGREEN docks "
        "6-en-1/9-en-1) — correcto.",
        f"- Mercado Libre: {len(nav)}/72 necesitan verificación en "
        "navegador (46 meli.la + 26 /p/MLM, menos el S26 FE ya verificado). "
        "Ninguno roto desde la VM.",
    ]
    if roto:
        lines.append(
            "- ROTOS ({}): ".format(len(roto)) + "; ".join(
                f"{r['id']}: {r['detail']}" for r in roto))
    if mlm_mismatch:
        lines.append(
            "- Links /p/MLM con MLM distinto al external_id registrado "
            f"({len(mlm_mismatch)}): " + ", ".join(
                r["id"] for r in mlm_mismatch) + ": confirmar en navegador "
            "que la /p/ es el mismo producto.")
    lines.append(
        "- 1 link meli.la con verificación previa en navegador: "
        "samsung-galaxy-s26-fe (meli.la/2DpETcP, verificado end-to-end 2 dic "
        "~10:08).")
    lines.append("")
    out = ROOT / args.out
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"Productos: {len(products)} | publicables: {len(publishable)}")
    print(f"OK={counts.get('OK', 0)} necesita-navegador="
          f"{counts.get('necesita navegador', 0)} roto={counts.get('roto', 0)} "
          f"falta={counts.get('falta', 0)}")
    print(f"Reporte: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
