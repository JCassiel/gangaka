# Mantenimiento de precios — 2026-12-02

Re-verificación periódica de precios en vivo en Mercado Libre (Mac C, navegador firmado).
Regla: solo se actualiza lo que cambió en vivo; lo sin cambio no se toca.

## Lote 1 — Audio (12 productos), 2 dic ~19:04

- **Verificados:** 12
- **Sin cambio:** 10
- **Bajaron:** 2
- **Subieron:** 0
- **Rotos:** 0

| Producto | Precio cargado | Precio vivo | Veredicto |
|---|---|---|---|
| Huawei FreeClip 2 | $2,451.34 | $2,451.34 | Sin cambio |
| Anker Soundcore Space One | $969.04 | $969.04 | Sin cambio |
| Aiwa AWS10BT | $856.35 | $856.35 | Sin cambio |
| Samsung Galaxy Buds FE | $1,879 | $1,879 | Sin cambio |
| Anker Soundcore Boom Go 3i | $949 | $949 | Sin cambio |
| Anker Soundcore Life Q30 | $899.01 | $899.01 | Sin cambio |
| Aiwa AWTWSGPROB | $418 | $418 | Sin cambio |
| Anker Soundcore Space Q45 | $1,557.69 | $1,557.69 | Sin cambio |
| JBL Charge 6 | $3,519.20 | $3,519.20 | Sin cambio |
| Anker Soundcore Select 4 Go | $359.79 | $359.79 | Sin cambio |
| Amazon Echo Dot 5 | $1,079 | **$949** | Bajó $130 (−12%) |
| Amazon Echo Pop | $949 | **$929** | Bajó $20 (−2.1%) |

### Actualizaciones aplicadas (commit 6f64203, deploy 17148eab)

- **Echo Dot 5 — $1,079 → $949.** Link genérico https://meli.la/1y4cwLp (sin verificar vendedor, por decisión de Cassiel). En la ficha se anuncia además un cupón que lo dejaría en **$901.55 MXN** — mencionado en la nota del producto y en el post. Título del post: «…hoy: $949 MXN (buen precio)».
- **Echo Pop — $949 → $929.** Link genérico https://meli.la/2BKupQy (sin verificar vendedor, por decisión de Cassiel). Cupón anunciado en la ficha que lo dejaría en **$882.55 MXN** — mencionado en la nota y en el post. Título del post: «…hoy: $929 MXN (buen precio)».
- price_history.json: +2 observaciones (186 → 188). Tests: 119 en verde.

### Matices registrados (NO despublicar)

- **(a) Galaxy Buds FE:** el vendedor principal es Tienda oficial **COMPUFAX**, no la tienda Samsung directamente («Vendido por Mercado Libre»). Matiz a revisar; el producto sigue publicado a $1,879.
- **(b) JBL Charge 6:** la ficha muestra el aviso «Últimas 4 unidades».

## Lote 2 — Audio (12 productos), 2 dic ~19:10

- **Verificados:** 12
- **Sin cambio:** 11
- **Bajaron:** 1
- **Subieron:** 0
- **Rotos:** 0

| Producto | Precio cargado | Precio vivo | Veredicto |
|---|---|---|---|
| Marshall Emberton III | $3,749 | $3,749 | Sin cambio |
| realme TechLife Buds | $289.06 | $289.06 | Sin cambio |
| Soundcore Q20i | $599.01 | $599.01 | Sin cambio |
| Soundcore Space One Pro | $1,999.01 | $1,999.01 | Sin cambio |
| Soundcore P30i | $519 | $519 | Sin cambio |
| Soundcore P31i | $599.01 | $599.01 | Sin cambio |
| Soundcore Q11i | $426 | $426 | Sin cambio |
| Soundcore C50i | $649.01 | $649.01 | Sin cambio |
| Redmi Buds 6 Play | $279 | $279 | Sin cambio |
| Soundcore Space 2 | $1,999 | $1,999 | Sin cambio |
| Sony WH-CH520 | $699 | $699 | Sin cambio (cupón $664.05) |
| JBL Flip 7 | $2,639.20 | **$2,144.35** | Bajó $494.85 (−18.7%) |

### Actualizaciones aplicadas (commit a5dc8e3, deploy 7e59a746)

- **JBL Flip 7 — $2,639.20 → $2,144.35.** Vendedor: JBL Tienda oficial, vendido por Mercado Libre. Link https://meli.la/1HQqug5 sin cambio. Lista $3,299 (35% OFF). Título del post: «JBL Flip 7 hoy: $2,144.35 MXN (buen precio)». El Flip 7 es la pieza social G2 programada para el 16 dic 18:00 (cron social-tanda2-g2-jbl-flip7-16dic) — ese cron re-verifica el precio el día de la publicación, no se tocó.
- **Sony WH-CH520 — $699 sin cambio.** La ficha muestra un cupón opcional que lo dejaría en **$664.05** — mencionado en la nota del producto (precio y tests sin cambio).
- price_history.json: +1 observación (188 → 189). Tests: 119 en verde.

### Matices registrados (NO despublicar)

- **(a) Redmi Buds 6 Play:** la oferta oficial Xiaomi sigue en $279 en «Otras opciones de compra»; la principal a $269 es de ARIFY (no oficial) — el precio registrado NO cambia.
- **(b) Sony WH-CH520:** el cupón a $664.05 es opcional (no aplicado por defecto); el precio de la ficha sigue siendo $699.
