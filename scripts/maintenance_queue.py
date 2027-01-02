#!/usr/bin/env python3
"""Cola de mantenimiento priorizada por importancia (G06, auditoría ChatGPT 3 dic 2026).

Uso:
    python3 scripts/maintenance_queue.py [--limit 12] [--clicks] [--tier A|B]

Sin --clicks la cola sale solo de los datos del repo (reseñas y
destacado del día). Con --clicks lee los clics salientes de la API
en vivo (GET /api/clicks?product=<id>) y entran en la definición
del top. Los fallos de red no rompen la cola: los clics quedan en 0.

Tiers y cadencias:
    A (top):   los ~30 productos más importantes, cada 2 días.
    B (resto): el resto del catálogo, cada 7 días.
Las promos por vencer (cupones que caducan en <= 2 días) van
siempre primero, por encima de los tiers, y se muestran aunque
se filtre con --tier.
"""
import argparse
import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build as B

CLICKS_API = "https://gangaka.com/api/clicks?product="

# Mapeo de la letra del CLI al tier que devuelve maintenance_queue().
TIER_POR_LETRA = {"A": "top", "B": "resto"}
CADENCIA_POR_TIER = {
    "promo-por-vencer": "urgente · vence en ≤2 días",
    "top": "cada 2 días",
    "resto": "cada 7 días",
}


def fetch_clicks(product_ids, timeout=5, max_workers=8):
    clicks = {}

    def _one(pid):
        try:
            with urllib.request.urlopen(CLICKS_API + pid, timeout=timeout) as r:
                return pid, json.loads(r.read()).get("total", 0)
        except Exception:
            return pid, None

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        for pid, total in pool.map(_one, product_ids):
            if total is not None:
                clicks[pid] = total
    return clicks


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--limit", type=int, default=12,
                    help="productos a mostrar (lote diario: 12)")
    ap.add_argument("--clicks", action="store_true",
                    help="leer clics de la API en vivo")
    ap.add_argument("--tier", choices=["A", "B"], default=None,
                    help="filtrar por tier: A (top, cada 2 días) o "
                         "B (resto, cada 7 días); por defecto, ambos. "
                         "Las promos por vencer se muestran siempre.")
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
    if args.tier:
        tier_pedido = TIER_POR_LETRA[args.tier]
        queue = [item for item in queue
                 if item[1] == tier_pedido or item[1] == "promo-por-vencer"]
    by_id = {p["id"]: p for p in products}
    print(f"Cola de mantenimiento ({len(queue)} productos, "
          f"destacado: {featured or '—'}, "
          f"tier: {args.tier or 'A y B'})")
    for pid, tier, reason in queue[:args.limit]:
        p = by_id[pid]
        print(f"{tier:16} {pid:40} {reason} · "
              f"cadencia: {CADENCIA_POR_TIER.get(tier, '—')} · "
              f"{B.freshness_state(p)} "
              f"({p['price'].get('source_date') or 'sin fecha'})")
    if len(queue) > args.limit:
        print(f"... y {len(queue) - args.limit} más (usa --limit N)")


if __name__ == "__main__":
    main()
