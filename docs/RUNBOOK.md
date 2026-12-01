# Gangaka — Runbook

## Comandos

```bash
python3 -m pytest -q              # tests (nunca con "| tail": el exit code manda)
python3 scripts/build.py --check  # valida datos y plantillas, no escribe
python3 scripts/build.py          # genera site/ (21 páginas)
python3 scripts/update_rates.py   # actualiza data/rates.json (diaria)
```

## Publicar (cuando existan repo y dominio)

1. `python3 -m pytest -q` — todo verde o no se publica nada.
2. `python3 scripts/build.py --check && python3 scripts/build.py`.
3. Deploy en Cloudflare Pages (proyecto por crear) con el dominio
   `gangaka.com` (compra en curso, 1 dic 2026).
4. Verificar en vivo: home 200, `/tech/`, `/fitness/`, una ficha y
   `sitemap.xml`. Revisar que cada botón de compra apunte al referido.
5. Commit + push (un cambio por commit, prefijos `datos:` / `sitio:` /
   `scripts:` / `docs:` / `fix:` / `chore:`).

## Reglas de versionado (mismas que TrabajaIA)

- Un cambio por commit, mensajes en español con prefijo.
- **Nunca** incluir `.github/workflows/` en un `git add` hasta que el
  token tenga scope `workflow` (GitHub rechaza el push entero).
- `site/` nunca se commitea (está en `.gitignore`): se regenera con el build.
- `data/*.json`: indent=2, `sort_keys=True`, salto de línea final.

## Cron (por crear cuando el piloto esté en vivo)

- Diario ~09:00: `update_rates.py` + sondeo de precios por API
  (ML → AliExpress → Amazon) + rebuild + deploy.
- Semanal: revisión de links de referido (que sigan vivos) y de
  productos pendientes de verificar.

## Si algo falla

- `pytest` en rojo: leer el primer fallo, no el último; no commitear.
- Build que falla en validación: el mensaje dice el producto y la regla;
  corregir el dato, no relajar la regla.
- Tasas desactualizadas: `update_rates.py` conserva el archivo de ayer
  si la API falla; el build sigue con esas tasas.
