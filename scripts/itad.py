#!/usr/bin/env python3
"""Cliente IsThereAnyDeal (ITAD) para la sección de juegos digitales.

La clave vive en `.env` (ITAD_API_KEY) o en el entorno; NUNCA se
commitea, NUNCA se imprime ni se escribe en docs/ ni en el plan.
Ver docs/JUEGOS_DIGITALES_2026-12-02.md para el diseño de la sección.

Límite de esta clave: 100 requests por ventana de 5 minutos
(ver la página de la app en ITAD). El cliente lleva un limitador
deslizante y duerme si hace falta; un 429 también se respeta
(encabezado Retry-After).

Endpoints (API v2, docs.isthereanydeal.com):
- GET  /games/search/v1?title=...&results=5
- POST /games/overview/v2?country=MX  body: ["<uuid>"]  (mejor precio
  actual + mínimo histórico en una sola llamada)
- POST /games/prices/v3?country=MX  body: ["<uuid>"]  (precios por tienda)
La clave va por encabezado ITAD-API-Key, nunca en la URL.

BLOQUEO DESDE LA VM (2 dic 2026): api.isthereanydeal.com (y
docs.isthereanydeal.com) devuelven 403 "Your request was blocked"
(Cloudflare) desde esta VM, con y sin clave — el bloqueo es de red,
no de autenticación, así que la validez de la clave NO se pudo
comprobar desde aquí. Ejecutar este script desde una red no
bloqueada o usar la caché data/games/itad_cache.json que el build
lee cuando existe. La API de Steam (gratis, sin clave) SÍ responde
desde la VM y cubre precio base + reseñas de los pilotos.

Uso:
    python3 scripts/itad.py search "Stardew Valley"
    python3 scripts/itad.py overview <uuid-del-juego>
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://api.isthereanydeal.com"
COUNTRY = "MX"
RATE_LIMIT = 100          # requests por ventana (clave Gangaka)
RATE_WINDOW = 300         # segundos

_calls: deque = deque()


def load_key() -> str:
    """Clave ITAD desde el entorno o desde .env (nunca se imprime)."""
    key = os.environ.get("ITAD_API_KEY")
    if key:
        return key.strip()
    env_file = ROOT / ".env"
    if env_file.is_file():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("ITAD_API_KEY="):
                return line.split("=", 1)[1].strip()
    raise RuntimeError("Falta ITAD_API_KEY (entorno o .env)")


def _throttle() -> None:
    now = time.monotonic()
    while _calls and _calls[0] <= now - RATE_WINDOW:
        _calls.popleft()
    if len(_calls) >= RATE_LIMIT:
        wait = _calls[0] + RATE_WINDOW - now + 0.5
        time.sleep(max(wait, 0))
        _throttle()
    _calls.append(time.monotonic())


def _request(method: str, path: str, params: dict | None = None,
             body: object = None) -> object:
    _throttle()
    url = BASE + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        "ITAD-API-Key": load_key(),
        "Content-Type": "application/json",
        "User-Agent": "Gangaka/1.0 (+https://gangaka.com)",
    })
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code == 429:
            retry = int(e.headers.get("Retry-After", "60"))
            time.sleep(min(retry, 300))
            return _request(method, path, params, body)
        raise RuntimeError(f"ITAD {method} {path} -> HTTP {e.code}") from e


def search(title: str, results: int = 5) -> list:
    """Busca un juego por título; devuelve [{id, slug, title, ...}]."""
    return _request("GET", "/games/search/v1",
                    {"title": title, "results": results})


def overview(game_ids: list, country: str = COUNTRY) -> list:
    """Mejor precio actual + mínimo histórico por juego (country MX)."""
    return _request("POST", "/games/overview/v2",
                    {"country": country}, game_ids)


def prices(game_ids: list, country: str = COUNTRY) -> list:
    """Precios actuales por tienda (country MX)."""
    return _request("POST", "/games/prices/v3",
                    {"country": country}, game_ids)


def historical_low(game_id: str, country: str = COUNTRY) -> dict | None:
    """Mínimo histórico (dict crudo de ITAD) o None si no hay datos."""
    res = overview([game_id], country)
    if not res or not isinstance(res, list):
        return None
    return res[0].get("lowest")


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[1] not in ("search", "overview", "prices"):
        print(__doc__.split("Uso:")[0].strip())
        print("Uso: itad.py search <título> | overview <uuid> | prices <uuid>")
        return 2
    if argv[1] == "search":
        out = search(" ".join(argv[2:]))
    elif argv[1] == "overview":
        out = overview(argv[2:])
    else:
        out = prices(argv[2:])
    print(json.dumps(out, indent=2, ensure_ascii=False)[:4000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
