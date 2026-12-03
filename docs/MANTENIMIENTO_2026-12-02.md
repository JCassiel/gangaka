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

## Lote 3 — Audio AE (12 productos), 2 dic ~19:15–19:20

Verificación en vivo en AliExpress (nube, Env 1, sesión firmada; checkouts hasta «Please Confirm Your Order», sin comprar nada). Los 12 links de referido funcionan y las 12 publicaciones existen.

- **Verificados:** 12
- **Sin cambio:** 7 (rango ya coincidía con lo verificado hoy)
- **Bajaron (checkout):** 5
- **Subieron (checkout):** 4 — 3 de ellos solo por Tax (ficha sin cambio)
- **Rotos:** 0

| Producto | Ficha cargada | Ficha viva | Checkout nuevo | Veredicto |
|---|---|---|---|---|
| Baseus Bowie MH1 | $1,263.75 | $1,263.75 | **$511.37** (antes $545.92) | Bajó (checkout) |
| Baseus EP10 Pro ANC | $455.92 | $455.92 | $355.92 | Sin cambio |
| HAYLOU Flowbuds N55 | $480.91 | $480.91 | **$356.80** (antes $380.91) | Bajó (checkout, con monedas) |
| HAYLOU S40 ANC | $782.84 | $782.84 | **$605.67** (antes $644.84) | Bajó (checkout, con monedas) |
| MOONDROP Space Travel 2 | $526.90 | $526.90 | $569.93 | Sin cambio |
| QCY MeloBuds Pro | $559.10 | $559.10 | $459.10 | Sin cambio |
| KZ ZSN Pro X | $218.90 | **$288.90** | **$359.06** | Subió (ficha + Tax) |
| MOONDROP CHU II | $403.90 | $403.90 | $405.75 | Sin cambio |
| Nothing Ear | $2,790.90 | $2,790.90 | $1,738.25 | Sin cambio |
| SoundPEATS Clip1 | $897.94 | $897.94 | $641.53 | Sin cambio |
| UGREEN Max5c | $701.90 | $701.90 | **$503.64** (antes $527.45) | Bajó (checkout) |
| realme Buds Air8 | $1,245.90 | $1,245.90 | $1,409.65 | Sin cambio |

### Actualizaciones aplicadas (commit a1b82f7)

- **Baseus Bowie MH1 — rango $545.92–1,053.75 → $511.37–1,263.75.** Checkout verificado $511.37 (cupón de tienda −$542.38 + cupones AE −$190 + Perks −$20). Se retira la advertencia vieja de que el total de $511.37 «no está garantizado»: quedó verificado por la vía del cupón de tienda (el código ALIMX13 sí dio error en una verificación anterior y no es el que genera este total).
- **HAYLOU Flowbuds N55 — checkout_min $380.91 → $356.80.** Mínimo verificado con MXBF15 (−$80) + Perks (−$20) + monedas.
- **HAYLOU S40 ANC — checkout_min $644.84 → $605.67.** Mínimo verificado con cupones (−$118) + Perks (−$20) + monedas.
- **KZ ZSN Pro X — ficha $218.90 → $288.90; rango $265.67–285.67 → $288.90–359.06.** Checkout $359.06 (Perks −$20; Tax +$90.16). Lista $437.80: ahora 34% OFF (antes 50%). El cupón MX$50 en MX$250 NO se verificó en esta revisión (una unidad ya supera el mínimo, $288.90 > $250); el post y la nota ya no afirman que no aplica. price_history +1 (189 → 190): es el único producto del lote con cambio de ficha.
- **UGREEN Max5c — checkout_min $527.45 → $503.64.** Ahorro total −$198.26 con cupones; el desglose exacto por código no quedó registrado en esta verificación, así que post y nota ya no atribuyen montos por código (el 8876CU se cita solo como el cupón de la verificación anterior).
- **MOONDROP Space Travel 2 y CHU II — sin cambio de precio** (sus rangos ya eran checkout con cupón → checkout sin cupón: $569.93–669.93 y $405.75–505.75). Solo se añadió a la nota la caducidad de los cupones.
- **Sin cambio:** EP10 Pro ANC, MeloBuds Pro, Nothing Ear, Clip1, realme Buds Air8 — sus rangos ya coincidían con la verificación de hoy.
- **Referencia cruzada:** el post de Tangzu Waner SG II citaba al KZ a $218.90 / $265.67 — actualizado a $288.90 / $359.06.
- **Borradores sociales:** docs/CONTENIDO_SOCIAL_2026-12-03.md tenía las cifras viejas de Bowie MH1, Flowbuds N55, S40 ANC y Max5c — actualizadas a los valores verificados hoy (mismo commit de docs).
- price_history.json: +1 observación solo para KZ (189 → 190). Los otros 4 productos con cambio solo movieron el checkout, y price_history registra amount = ficha (sin cambio), así que no se añaden duplicados del mismo día. Tests: 119 en verde.

### Matices registrados (NO despublicar)

- **(a) Cyber Monday:** todos los checkouts de este lote dependen de cupones que **vencen el 3 dic 19:59 CT**; tras esa fecha los totales de checkout pueden subir. El matiz quedó en la nota de cada uno de los 12 productos (los 5 que ya lo decían — EP10, MeloBuds, Nothing Ear, Clip1, Air8 — no se tocaron).
- **(b) Nothing Ear:** el vendedor es «Nothing Online Store» (Trader, 98.3% positivas) — es la tienda de la marca en la ficha, la misma ya cargada; no es un despublicar. Registrado en la nota.
- **(c) Tax en AE:** en Space Travel 2, CHU II, KZ y Buds Air8 el Tax empuja el checkout por encima de la ficha; el rango se guarda ficha → checkout (convención 1MORE/ColMi), salvo ST2/CHU II, que ya usaban checkout-con-cupón → checkout-sin-cupón ($569.93–669.93 y $405.75–505.75) y se dejaron así porque coinciden con lo verificado hoy.
