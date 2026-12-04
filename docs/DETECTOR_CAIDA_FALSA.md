# Detector de caídas sospechosas

Idea restante de la auditoría Gemini (3 dic 2026): una bajada de la ficha
no siempre es un ahorro. La ficha puede bajar porque cambió la variante
seleccionada en la verificación, porque el listado anterior se agotó y el
nuevo es distinto, o porque el "descuento" es solo de fachada. El detector
contrasta cada caída con lo que se paga de verdad y la clasifica — nunca
afirma una causa que los datos no registran.

## Lo que los datos pueden probar (y lo que no)

`data/price_history.json` tiene 299 observaciones con estos campos:
`amount`, `currency`, `date`, `product_id`, `source`
(`verificacion-manual` | `checkout`), `store`, y `series` opcional
(`checkout` en 81 observaciones). Hay dos series por producto: la de
ficha y la de checkout.

**Lo que NO registra: variante ni listing por observación.** Por eso el
detector nunca dice "esta caída fue un cambio de variante": marca el
patrón y muestra la evidencia. Cuando el historial crezca y registre la
variante, el veredicto podrá ser más preciso; hoy no se inventa.

**Mercado Libre no verifica checkout** (0 observaciones de checkout en
ML). Sus caídas nunca se llaman falsas: van a "Sin forma de corroborar".

## Método

- Solo entran caídas de **≥ 5%** entre dos observaciones consecutivas de
  la misma ficha (mismo producto, misma serie "listing"). Menos del 5%
  es ruido. Umbral igual al de la guía "¿Vale la pena o espera?".
- **Checkout alrededor de la ventana**: último total de checkout con
  fecha ≤ fecha inicial de la caída y primero con fecha ≥ fecha final.
  Si falta alguno, no se puede corroborar.
- **Corrobora**: el checkout bajó ≥ 1% en la misma ventana.
- **No corrobora**: el checkout bajó < 1% o subió.
- **Rebote**: la siguiente observación de ficha vuelve al 95% del precio
  previo a la caída.
- **Cambio de tienda**: la observación barata es de otra tienda (no es
  el mismo listado bajando, es otra oferta).
- Precedencia del veredicto: cambio de tienda > rebote > checkout.

## Estado al lanzar (3 dic 2026, datos vivos)

| Tipo | Casos |
| --- | --- |
| No corroborada | 1 — UGREEN Nexode 65W CD244: ficha $580.53 → $551.40 (−5.0%), checkout $451.40 → $451.40 (0.0%). La ficha bajó pero lo que se paga no se movió. |
| Rebotó | 0 |
| Otro listado | 0 |
| Corroborada | 1 — GameSir G7 SE: ficha −10.5%, checkout −12.6%. Bajada real. |
| Sin forma de corroborar | 8 — todas de Mercado Libre (Skullcandy $559 → $279, JBL Flip 7, Q45, Birdman creatina, Echo Dot 5, Mario Kart World, Mancuerna Lincky, Robot Vacuum E5). Precios verificados en la publicación; sin checkout que contrastar. |

## Dónde vive

- Página `/caidas-sospechosas/` (menú, pie, sitemap): las cinco
  secciones con su tabla (producto, caída en ficha, total en checkout).
  Las secciones sin casos hoy dicen "Hoy ningún caso" en vez de
  esconderse.
- Nota en la ficha: el bloque "Descuento real" añade "Esta ficha tuvo
  una caída de precio que no se corroboró en checkout" con enlace al
  detector, solo para los tipos que señalan un problema (no_corrobora,
  rebote, cambio_tienda). La bajada corroborada y la sin checkout no
  manchan la ficha.
- Funciones en `scripts/build.py`: `caidas_de_ficha`,
  `caida_veredicto`, `caidas_analisis`, `caidas_sospechosas_producto`,
  `caidas_secciones_html`. Constantes: `CAIDA_MIN_PCT = 5.0`,
  `CAIDA_CHECKOUT_MIN_PCT = 1.0`, `CAIDA_REBOTE_TOLERANCIA = 0.05`.
- Tests en `tests/test_build.py`: umbral, los cinco veredictos, datos
  vivos y página completa (406 páginas).
