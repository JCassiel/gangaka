#!/usr/bin/env python3
"""Cola de mantenimiento priorizada (G06, auditoría ChatGPT 3 dic 2026).

Uso:
    python3 scripts/maintenance_queue.py [--limit 12] [--clicks]

Sin --clicks la cola sale solo de los datos del repo (cupones por
vencer, Radar del día, antigüedad). Con --clicks lee los clics
salientes de la API en vivo (GET /api/clicks?product=<id>) y mete el
segmento con-clics en su sitio (24–48 h). Los fallos de red no rompen
la cola: ese segmento queda vacío.
"""
import argparse
import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build as B

CLICKS_API = "https://gangaka.com/api/clicks?product="


def fetch_clicks(product_ids, timeout=5):
    clicks = {}
    for pid in product_ids:
        try:
            with urllib.request.urlopen(CLICKS_API + pid, timeout=timeout) as r:
                clicks[pid] = json.loads(r.read()).get("total", 0)
        except Exception:
            pass
    return clicks


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--limit", type=int, default=12,
                    help="productos a mostrar (lote diario: 12)")
    ap.add_argument("--clicks", action="store_true",
                    help="leer clics de la API en vivo")
    args = ap.parse_args()
    data = B.load_data()
    products = data["products"]
    publishable = [p for p in products if B.is_publishable(p)]
    verified = [p for p in publishable if p["price"]["status"] == "verified"]
    ordered = B.featured_order(verified, data["history"])
    featured = ordered[0]["id"] if ordered else None
    clicks = (fetch_clicks([p["id"] for p in publishable])
              if args.clicks else None)
    queue = B.maintenance_queue(products, data["coupons"], data["history"],
                                featured_id=featured, clicks=clicks)
    by_id = {p["id"]: p for p in products}
    print(f"Cola de mantenimiento ({len(queue)} productos, "
          f"destacado: {featured or '—'})")
    for pid, tier, reason in queue[:args.limit]:
        p = by_id[pid]
        print(f"{tier:16} {pid:40} {reason} · "
              f"{B.freshness_state(p)} "
              f"({p['price'].get('source_date') or 'sin fecha'})")
    if len(queue) > args.limit:
        print(f"... y {len(queue) - args.limit} más (usa --limit N)")


if __name__ == "__main__":
    main()
