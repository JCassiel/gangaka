#!/usr/bin/env python3
"""Digest de ofertas listo para Telegram/WhatsApp (distribución).

Formato adaptado de los canales MX de ofertas (escaneo 19 dic 2026):
"De $X a $Y" + enlace. Diferencia Gangaka: solo caídas REALES contra
el historial propio (precio actual = mínimo observado con >=2
observaciones y por debajo del máximo observado), precio con fecha de
verificación, y enlace a la ficha con UTM — nunca afiliado directo en
Telegram/WhatsApp (regla de la casa).

Uso: python3 scripts/digest_telegram.py [--canal telegram|whatsapp]
Solo mínimos verificados HOY (regla de canal 29 dic: silencio si nada
califica); sin mínimos de hoy no imprime nada y sale con código 3.
"""
import argparse
import json
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

REPO = Path(__file__).resolve().parent.parent
BASE = "https://gangaka.com"


def hoy_mexico():
    """Hoy en America/Mexico_City, no en UTC de la VM: sin esto, desde
    las 18:00 CST el digest ya cree que es manana y silencia minimos
    verificados hoy (mismo fallo visto en TrabajaIA 31 dic 2026)."""
    return datetime.now(ZoneInfo("America/Mexico_City")).date()


def money(amount, currency="MXN"):
    return f"${amount:,.0f} {currency}" if float(amount) == int(amount) \
        else f"${amount:,.2f} {currency}"


def real_drops(products, history, top_n=5, today=None, max_age_days=0):
    today = today or hoy_mexico()
    cutoff = (today - timedelta(days=max_age_days)).isoformat()
    obs = defaultdict(list)
    for o in history:
        if o.get("series", "listing") == "listing":
            obs[o["product_id"]].append(o)
    drops = []
    for p in products:
        price = p.get("price") or {}
        if price.get("status") != "verified" or price.get("amount") is None:
            continue
        # Frescura de canal: solo precios verificados hoy.
        if (price.get("source_date") or "") < cutoff:
            continue
        cur = price.get("currency", "MXN")
        series = [o for o in obs.get(p["id"], []) if o.get("currency", cur) == cur]
        if len(series) < 2:
            continue
        amounts = [float(o["amount"]) for o in series]
        current = float(price["amount"])
        if current > min(amounts) or current >= max(amounts):
            continue
        drops.append((round((1 - current / max(amounts)) * 100), p, max(amounts)))
    drops.sort(key=lambda d: (-d[0], d[1]["id"]))
    return drops[:top_n]


def minimos_revisados_7d(products, history, today=None):
    """Cuantos productos en su minimo observado tienen precio
    revisado en los ultimos 7 dias (loop 31 dic 2026 15:53
    v3.6.11, idea ronda 11:53). Contexto honesto del digest:
    se listan solo los verificados HOY, pero el aviso dice
    cuantos minimos recientes hay en total, solo si son >=2."""
    return len(real_drops(products, history, top_n=10_000, today=today,
                          max_age_days=6))


def build_digest(products, history, canal="telegram", top_n=5, today=None):
    utm = f"utm_source={canal}&utm_medium=digest&utm_campaign=minimos"
    drops = real_drops(products, history, top_n, today=today)
    if not drops:
        return None
    en7 = minimos_revisados_7d(products, history, today=today)
    lines = ["Gangaka — precios en su mínimo observado (verificado hoy)"]
    if len(drops) >= 2:
        # Cifra clave en las primeras 2 lineas (formato canal 29 dic):
        # la mas barata de hoy, solo precio verificado de hoy.
        barata = min(drops, key=lambda d: float(d[1]["price"]["amount"]))[1]
        bp = barata["price"]
        lines.append(f"Desde {money(bp['amount'], bp.get('currency','MXN'))}: "
                     f"{barata['name']}")
        # Mayor caida real de hoy junto a la mas barata (loop
        # 1 ene 2027 03:53 v3.6.16, idea 31 dic 17:53): drops ya
        # viene ordenado por % desc, solo minimos verificados hoy.
        pct_max, p_max, _ = drops[0]
        # Tienda de la mayor caida de hoy (loop 1 ene 2027 13:53
        # CST v3.6.22, idea ronda 09:53): solo si stores trae una
        # sola tienda conocida, igual que la mas barata; con
        # varias no se sabe cual dio el precio y se omite honesto.
        tiendas_max = {"aliexpress": "AliExpress",
                       "mercadolibre-mx": "Mercado Libre",
                       "amazon-mx": "Amazon México"}
        stores_max = p_max.get("stores") or []
        tienda_max = (tiendas_max[stores_max[0]]
                      if len(stores_max) == 1
                      and stores_max[0] in tiendas_max else "")
        lines.append(f"Mayor caída de hoy: -{pct_max}% en {p_max['name']}"
                     + (f" en {tienda_max}" if tienda_max else ""))
        # Categoria de la mas barata de hoy (loop 1 ene 2027 05:53
        # v3.6.17, idea 31 dic 23:53): solo si viene registrada,
        # para decidir sin abrir la ficha si es de tu interes.
        cat = (barata.get("category") or "").replace("-", " ").strip()
        # Tienda de la mas barata de hoy (loop 1 ene 2027 07:53 CST
        # v3.6.18, idea ronda 05:53): solo si stores trae una sola
        # tienda conocida; con varias no se sabe cual dio el precio
        # y se omite honesto, sin enlace afiliado directo en canal.
        # Categoria+tienda en una sola linea (loop 1 ene 2027
        # 09:53 CST v3.6.19, idea ronda 07:53): solo si ambas
        # estan registradas, para escanear sin abrir la ficha;
        # si solo hay una, se nombra esa sola.
        tiendas = {"aliexpress": "AliExpress",
                   "mercadolibre-mx": "Mercado Libre",
                   "amazon-mx": "Amazon México"}
        stores = barata.get("stores") or []
        tienda = tiendas[stores[0]] if len(stores) == 1 and stores[0] in tiendas else ""
        if cat and tienda:
            lines.append(f"La más barata de hoy es de {cat} y está en {tienda}.")
        elif cat:
            lines.append(f"La más barata de hoy es de {cat}.")
        elif tienda:
            lines.append(f"La más barata de hoy está en {tienda}.")
    lines.append("")
    for pct, p, high in drops:
        price = p["price"]
        lines.append(
            f"• {p['name']}\n"
            f"  De {money(high, price.get('currency','MXN'))} a "
            f"{money(price['amount'], price.get('currency','MXN'))} "
            f"(-{pct}% vs. máximo observado) · verificado {price.get('source_date') or 'sin fecha'}\n"
            f"  {BASE}/producto/{p['id']}/?{utm}")
    if len(drops) >= 2:
        # Ahorro conjunto real de lo listado (loop 31 dic 23:53
        # v3.6.15): suma maximo observado - precio de hoy, solo
        # minimos verificados hoy ya listados; nunca estimado.
        ahorro = sum(high - float(p["price"]["amount"])
                     for _, p, high in drops)
        if ahorro > 0:
            lines += ["", f"Entre los {len(drops)} de arriba suman "
                          f"{money(ahorro)} bajo el máximo observado "
                          "de su historial."]
    if en7 >= 2:
        lines += ["", f"{en7} productos en su mínimo observado con precio "
                      "revisado en 7 días; arriba, los verificados hoy."]
    lines += ["", f"Radar de mínimos completos: {BASE}/descuentos-reales/?{utm}",
              "Precios en pesos; pueden cambiar en tienda. Revisa la ficha antes de comprar."]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--canal", default="telegram", choices=["telegram", "whatsapp"])
    args = ap.parse_args()
    products = json.loads((REPO / "data/products.json").read_text(encoding="utf-8"))
    history = json.loads((REPO / "data/price_history.json").read_text(encoding="utf-8"))
    digest = build_digest(products, history, canal=args.canal)
    if digest is None:
        raise SystemExit(3)
    print(digest)


if __name__ == "__main__":
    main()
