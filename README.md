# Gangaka

Hub de ofertas de **tecnología** y **deporte y fitness** para **toda Latinoamérica**, monetizado con links de referidos de Amazon (MX + US), AliExpress (global) y Mercado Libre (MX).

Modelo gemelo de [TrabajaIA](https://trabajaia.com): repo en Git, datos en JSON, sitio estático generado con Python y desplegado en Cloudflare Pages. Sin scraping: el seguimiento de precios se hace por APIs oficiales con sondeo diario.

## Estado (1 dic 2026)

- **Nombre:** Gangaka. **Dominio:** gangaka.com — compra en curso, NO desplegado todavía.
- **Repo:** solo local por ahora. No hay repo en GitHub, no hay deploy.
- **Nichos:** tecnología (piloto, 18 productos seguidos) y deporte y fitness (en armado, 0 productos todavía).
- **Precios:** 11 productos con precio verificado (de la lista semilla), 7 pendientes de verificar. Nada inventado: lo no verificado es `null` + `status: "pending"`.
- **Links de referido:** todos en `null`. Se recogen del navegador de Cassiel cuando las cuentas estén listas (Amazon MX, Amazon US, ML MX, AliExpress Portals).

## Estructura

```
gangaka/
├── data/                  # la verdad del sitio (JSON, indent=2, sort_keys, trailing newline)
│   ├── site.json          # nombre, dominio, textos de la home
│   ├── products.json      # 18 productos del piloto tech (lista semilla)
│   ├── stores.json        # 4 programas de afiliados (links pendientes)
│   ├── price_history.json # observaciones de precio (una por precio verificado)
│   ├── rates.json         # tasas USD (18 monedas, ExchangeRate-API)
│   └── schemas/           # JSON Schema de products y stores
├── scripts/
│   ├── build.py           # generador estático (stdlib): home + /tech/ + /fitness/ + fichas + sitemap
│   └── update_rates.py    # actualiza rates.json desde open.er-api.com
├── src/
│   ├── templates/         # base, index, niche, product, main.js, partials/
│   ├── styles/main.css
│   └── assets/            # favicon.svg (og-image.jpg pendiente)
├── tests/                 # pytest: funciones puras + reglas de datos + build completo
└── docs/                  # ARCHITECTURE, DATA_SCHEMA, PLAN_PROYECCION, REFERIDOS, RUNBOOK, AUDITORIA
```

## Uso

```bash
python3 -m pip install -r requirements.txt  # dependencias del generador
python3 -m pytest -q            # tests (sin pipe a tail: el exit code manda)
python3 scripts/build.py --check  # solo valida datos y plantillas
python3 scripts/build.py          # genera site/
python3 scripts/update_rates.py   # actualiza data/rates.json (diaria, por cron)
```

## Reglas de datos (no negociables)

1. Un precio solo existe si fue verificado contra la tienda o una compra/venta real. Lo demás es `null` + `status: "pending"`.
2. Un link de referido solo existe si se copió de la cuenta de Cassiel. Nunca inventar un link.
3. Una comisión solo se publica si está verificada en la fuente oficial del programa.
4. Sin scraping: precios solo por API oficial (ML API pública, AliExpress Portals API, Amazon PA-API) o verificación manual documentada.
5. El sitio muestra el precio en su moneda original + equivalente USD (build) + equivalente en moneda local del visitante (JS, por zona horaria + idioma, sin IP ni backend).
6. Español neutro en todo el sitio (nada de modismos mexicanos).

## Control de versiones

Un cambio por commit, mensajes en español con prefijo (`datos:` / `sitio:` / `scripts:` / `docs:` / `fix:` / `chore:`), push inmediato cuando el repo exista en GitHub. Nunca incluir `.github/workflows/` en un `git add` hasta resolver el scope `workflow` del token (misma lección que TrabajaIA: GitHub rechaza el push entero).
