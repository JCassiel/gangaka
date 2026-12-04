# Datos estructurados de fichas de comerciante (Merchant Listing)

Search Console reportó el 3 dic 2026 tres problemas NO críticos en las fichas de
`gangaka.com` (no impiden aparecer en Google): falta `brand`, falta
`hasMerchantReturnPolicy` y falta `shippingDetails` en el JSON-LD de Producto.
Corregidos el 3 dic 2026 (commits `c4f168e` + `27bbccf` + tests + este doc).
Regla de todo el fix: **solo datos documentados — nunca inventados**.

## 1. `brand`: la marca normalizada (G07)

- `brand` = `{"@type": "Brand", "name": <etiqueta>}` con `brand_label(brand_key(nombre))`.
- Se añadieron dos marcas reales que G07 no tenía: `oneodio` → OneOdio,
  `fifine` → FIFINE.
- Sin marca documentada no se pone nada: la kettlebell genérica
  (`kettlebell-12kg-hierro`, vendedor TRANSFORMADORADEMETALESGLEZ, sin marca)
  no lleva `brand` — el test `test_brand_key` ya lo fijaba.
- **Nunca se inventa un GTIN**: no tenemos códigos de barras; la marca es el
  identificador que sí podemos dar. Ninguna ficha lleva `gtin` (fijado por test).
- Cobertura: 169 de 170 fichas.

## 2. `hasMerchantReturnPolicy`: por tienda, solo lo documentado

- **Mercado Libre (94 fichas):** política de la tienda en
  `data/stores.json` → `merchant_policy`: Compra Protegida, devolución gratis
  dentro de los 30 días posteriores a la entrega para productos nuevos
  (`MerchantReturnFiniteReturnWindow`, 30 días, `FreeReturn`, `ReturnByMail`,
  país MX). Fuente en el propio campo: verificado en vivo en la ficha Skullcandy
  Smokin' Buds XT (`docs/AUDITORIA_REFERIDOS_2026-12-02.md`, 2 dic 2026) y
  corroborado por la ayuda de Mercado Libre (30 días productos nuevos, 5 días
  usados). Todos los productos ML del catálogo son nuevos, así que aplica a los 94.
- **AliExpress (76 fichas): NO tiene política de plataforma.** Sus devoluciones
  gratis son por listado (badge «Free Returns»), no universales: las fuentes
  consultadas coinciden en que solo aplican a los artículos etiquetados y que la
  disponibilidad depende del país. Por eso AliExpress no lleva `merchant_policy`
  en `stores.json` y el schema lo deja documentado.
- **AliExpress por listado (3 fichas):** la nota verificada documenta la ventana
  y `build.py` la lee (`note_return_days`): Baseus Bowie MH1 → 90 días,
  Cubot C28 → 90 días, Cubot GT 5 (Local+) → 15 días. Sin mención en la nota,
  no se afirma devolución.
- Cobertura: 97 de 170 fichas (94 ML + 3 AE).

## 3. `shippingDetails`: tarifa documentada en la nota

- `shippingRate` sale de la nota verificada (`shipping_rate_mxn`):
  «envío gratis» → 0 MXN; «envío estándar MX$257.64» → 257.64 MXN.
  `shippingDestination` siempre MX (regla de carga: entrega a México).
- Sin mención de envío en la nota no se afirma nada: la kettlebell no lleva
  `shippingDetails`.
- **No se incluye `deliveryTime`**: los rangos de entrega viven en texto libre
  de las notas («entrega 18–29 dic») sin estructura; parsear fechas en español
  sería inventar precisión. Es opcional en schema.org.
- Cobertura: 169 de 170 fichas (167 gratis + 2 Thor a 257.64).

## Verificación

- Test `test_jsonld_merchant_listing` (en `tests/test_build.py`): casos por
  campo + conteos en build completo (brand 169, returnPolicy 97, shipping 169,
  cero `gtin`).
- Verificación en vivo 4 dic 2026 (curl + `?v=merchant1`, deploy
  7988566c): Skullcandy Smokin' Buds XT (ML) con los 3 campos (brand
  Skullcandy, devolución 30 días gratis, envío 0 MXN); AYN Thor Max
  (AE) con brand + envío MX$257.64 y SIN returnPolicy (honesto: AE no
  documenta devolución en ese listado); Baseus Bowie MH1 (AE) con
  devolución de 90 días. Cero `gtin` en las 3. Títulos de `gangaka.com`
  y `trabajaia.com` correctos.
