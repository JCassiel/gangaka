#!/usr/bin/env python3
# scripts/update_rates.py
"""Actualiza data/rates.json desde ExchangeRate-API (open.er-api.com).

Uso: python3 scripts/update_rates.py
Si la descarga falla, conserva el archivo de ayer y avisa con un warning
(el build nunca se rompe por falta de tasas nuevas). Solo stdlib.
"""

from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import hoy_mexico  # noqa: E402 - fecha del build en hora de México

ROOT_DIR = Path(__file__).resolve().parent.parent
RATES_FILE = ROOT_DIR / "data" / "rates.json"

# Monedas que el sitio necesita (las 18 de rates.json).
CURRENCIES = (
    "ARS", "BOB", "BRL", "CAD", "CLP", "COP", "CRC", "DOP", "EUR", "GBP",
    "GTQ", "HNL", "INR", "MXN", "NIO", "PEN", "PYG", "UYU",
)
API_URL = "https://open.er-api.com/v6/latest/USD"


def main() -> int:
    try:
        with urllib.request.urlopen(API_URL, timeout=20) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except Exception as exc:  # noqa: BLE001 - cualquier fallo de red conserva ayer
        print(f"aviso: no se pudieron actualizar las tasas ({exc}); "
              f"se conserva {RATES_FILE.name} de ayer.")
        return 0
    if payload.get("result") != "success":
        print("aviso: la API no devolvió success; se conserva el archivo de ayer.")
        return 0
    api_rates = payload.get("rates") or {}
    missing = [c for c in CURRENCIES if c not in api_rates]
    if missing:
        print(f"aviso: la API no trae {', '.join(missing)}; se conserva el archivo de ayer.")
        return 0
    new_rates = {
        "base": "USD",
        "date": hoy_mexico(),
        "rates": {c: api_rates[c] for c in CURRENCIES},
        "source": "ExchangeRate-API (open.er-api.com)",
    }
    RATES_FILE.write_text(
        json.dumps(new_rates, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"Tasas actualizadas: {new_rates['date']} "
          f"(MXN {new_rates['rates']['MXN']}, {len(CURRENCIES)} monedas).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
