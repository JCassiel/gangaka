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

## Lote 4 — Wearables ML (11 productos), 2 dic ~19:50–19:53

Verificación en vivo en Mercado Libre (Mac C). Los 11 links de referido funcionan y las 11 publicaciones existen.

- **Verificados:** 11
- **Sin cambio:** 8
- **Bajó:** 1 (Huawei Watch Fit 4)
- **Subió:** 1 (Garmin Vivoactive 6, +$0.20 — redondeo del cargado)
- **Rotos:** 0

| Producto | Precio cargado | Precio vivo | Veredicto |
|---|---|---|---|
| Huawei Watch Fit 4 | $1,997.95 | **$1,979** | Bajó $18.95 |
| Garmin Vivoactive 6 | $5,039 | **$5,039.20** | Subió $0.20 (precio exacto) |
| Huawei Watch GT 5 | $3,699 | $3,699 | Sin cambio |
| Huawei Watch Fit 5 | $2,271.29 | $2,271.29 | Sin cambio |
| Huawei Band 10 | $641 | $641 | Sin cambio |
| Xiaomi Smart Band 9 Active | $599 | $599 | Sin cambio |
| Xiaomi Redmi Watch 6 | $1,512 | $1,512 | Sin cambio |
| Amazfit Bip 6 | $1,619 | $1,619 | Sin cambio |
| Infinix Xwatch H4 | $370.89 | $370.89 | Sin cambio |
| Samsung Galaxy Watch9 | $6,129.70 | $6,129.70 | Sin cambio |
| Xiaomi Smart Band 10 Pro | $1,260.03 | $1,260.03 | Sin cambio (cupón $1,197.03) |

### Actualizaciones aplicadas (commit c319f76)

- **Huawei Watch Fit 4 — $1,997.95 → $1,979.** Vendedor: Huawei Tienda oficial, variante Gris/Morado, publicación #2336547359, sin cupón. Lista $3,499 (43% OFF). Título del post: «Huawei Watch Fit 4 hoy: $1,979 MXN (buen precio)» (2 observaciones, aún no «mínimo histórico»). El post y la nota se reescribieron para contar la corrección: en el lote 1 se había registrado $1,979 como falsa alarma (pista con un cupón de $150 que no aparecía); ahora la publicación oficial misma está en $1,979 sin cupón — cambio real, no la misma situación.
- **Garmin Vivoactive 6 — $5,039 → $5,039.20.** El precio exacto en la publicación es $5,039.20; el cargado estaba redondeado. Título del post: «Garmin Vivoactive 6 hoy: $5,039.20 MXN (buen precio)».
- **Xiaomi Smart Band 10 Pro — $1,260.03 sin cambio.** La ficha ofrece un cupón opcional que lo dejaría en **$1,197.03** — mencionado en la nota del producto y en el post (se corrigieron las 3 menciones viejas de que el cupón de $150 «no existe»). Precio y tests de precio sin cambio.
- price_history.json: +2 observaciones (190 → 192). Tests: 119 en verde.

### Matices registrados (NO despublicar)

- **(a) Huawei Watch GT 5:** vendedor CompuDeal Tienda oficial — ya registrado en la nota.
- **(b) Huawei Watch Fit 5:** vendedor Kritech Tienda oficial; Huawei directo aparece en «Otras opciones» a $2,495.17 — no es la oferta registrada.
- **(c) Samsung Galaxy Watch9:** Tienda oficial Samsung, variante Verde, pub #6083668710; hay opciones desde $6,089.16 de otros vendedores — no son la oferta registrada.

## Lote 5 — Wearables AE (11 productos), 2 dic ~19:57–19:59

Verificación en vivo en AliExpress (nube Env 1, sesión firmada). Los 11 links de referido funcionan y resuelven a la publicación correcta; en los 11 el vendedor sigue siendo la tienda oficial de la marca. Ninguna compra: en cada producto se llegó solo hasta «Please Confirm Your Order». Envío gratis en los 11.

- **Verificados:** 11
- **Sin cambio:** 7
- **Bajó:** 4 (HAYLOU Solar Lite 2, HAYLOU Watch 3, HAYLOU Watch Faro, COLMI R12)
- **Subió:** 0
- **Rotos:** 0

| Producto | Ficha cargada → viva | Checkout verificado | Veredicto |
|---|---|---|---|
| HAYLOU Solar Lite 2 | MX$484.31 → **MX$481.83** | **MX$503.34** (antes MX$506.60) | Bajó |
| HAYLOU Watch 3 | MX$560.83 → **MX$557.95** | **MX$604.11** (antes MX$607.74) | Bajó |
| HAYLOU Watch Faro | MX$374.67 → **MX$374.51** | **MX$401.72** (antes MX$401.88) | Bajó |
| COLMI R12 Smart Ring | MX$657.27 → **MX$657.12** | **MX$708.45** (antes MX$708.60) | Bajó |
| HONOR Watch X5i | MX$795.90 | MX$657.90 | Sin cambio |
| COLMI R09 Smart Ring | MX$505.69 | MX$420.63 | Sin cambio (stock bajo: 3) |
| HAYLOU Watch 4S GPS | MX$808.32 | MX$629.94 | Sin cambio |
| HAYLOU Solar Ultra GPS | MX$1,266.97 | MX$1,000.32 | Sin cambio |
| HAYLOU Watch Hyper | MX$1,402.76 | MX$1,126.11 | Sin cambio |
| HAYLOU Solar Neo 2 | MX$604.33 | MX$454.20 | Sin cambio |
| COLMI R02 Smart Ring | MX$431.65 | MX$463.90 | Sin cambio |

### Actualizaciones aplicadas (commit 32ad8fd)

- **HAYLOU Solar Lite 2 — ficha MX$484.31 → MX$481.83; checkout MX$506.60 → MX$503.34.** Rango nuevo MX$481.83–503.34.
- **HAYLOU Watch 3 — ficha MX$560.83 → MX$557.95; checkout MX$607.74 → MX$604.11.** Rango nuevo MX$557.95–604.11. Stock bajo: quedan 2 unidades de la variante Black.
- **HAYLOU Watch Faro — ficha MX$374.67 → MX$374.51; checkout MX$401.88 → MX$401.72.** Rango nuevo MX$374.51–401.72. El desglose de cupones se mantiene exacto (374.51 − 50 − 3.74 − 20 + Tax 100.95 = 401.72); el total sin descuentos pasa a MX$475.46. Referencia cruzada actualizada en el post del Watch Hyper.
- **COLMI R12 — ficha MX$657.27 → MX$657.12; checkout MX$708.60 → MX$708.45.** Rango nuevo MX$657.12–708.45. Stock bajo: queda 1 unidad de la variante Rose Gold talla 9 (sin cambio).
- **COLMI R09 — sin cambio** (ficha MX$505.69, checkout MX$420.63). Stock bajo añadido a la nota: quedan 3 unidades de la variante verificada (negra, talla 8).
- price_history.json: +4 observaciones (192 → 196; solo los 4 con cambio de ficha). Tests: 119 en verde.

### Matices registrados (NO despublicar)

- **(a) Corrección de convención de rango:** Lite 2 y Watch 3 tenían el rango guardado como checkout-con-cupón → checkout-sin-cupón (MX$506.60–611.45 y MX$607.74–713.35). Se corrigió a la convención ficha → checkout (la misma de Bowie MH1, KZ, Max5c, Tangzu, Faro y R12) y se reescribieron nota y post sin el total sin descuentos, porque con la ficha nueva ese total ya no es verificable (el desglose de Tax/monedas de la verificación anterior no cuadra con el checkout nuevo: 503.34 y 604.11). En Faro el desglose sí cuadra exacto y se conservó.
- **(b) Cyber Monday:** los checkouts de este lote dependen de cupones que **vencen el 3 dic 19:59 CT**; tras esa fecha los totales de checkout pueden subir. El matiz quedó en la nota de los 4 productos que bajaron y del R12 (los demás ya lo decían).
- **(c) Stock bajo:** Watch 3 (2 unidades, Black), R09 (3, negra talla 8), R12 (1, Rose Gold talla 9) — registrado en nota/post, no es motivo de despublicar.

## Lote 6 — PC-hardware AE (12 productos), 2 dic ~20:06–20:08

Verificación en vivo en AliExpress (nube Env 1, sesión firmada). Los 12 links de referido funcionan; en los 12 el vendedor sigue siendo la tienda oficial de la marca. Ninguna compra: en cada producto se llegó solo hasta «Please Confirm Your Order». Envío gratis en los 12.

- **Verificados:** 12
- **Sin cambio:** 12
- **Bajaron:** 0
- **Subieron:** 0
- **Rotos:** 0

| Producto | Ficha cargada → viva | Checkout verificado | Veredicto |
|---|---|---|---|
| UGREEN Steam Deck Dock 6-en-1 | MX$905.91 | MX$695.73 | Sin cambio |
| UGREEN Steam Deck Dock 9-en-1 | MX$1,134.38 | MX$884.20 | Sin cambio |
| UGREEN Cargador 65W GaN | MX$567.89 | MX$467.89 | Sin cambio |
| UGREEN Caja SSD M.2 20Gbps | MX$623.90 | **MX$483.81** (registrado por 1ª vez) | Sin cambio (checkout nuevo) |
| Baseus Cargador de Coche 160W | MX$362.17 | **MX$292.17** (registrado por 1ª vez) | Sin cambio (checkout nuevo) |
| UGREEN Cargador 30W GaN | MX$281.04 | MX$278.14 | Sin cambio |
| UGREEN MagFlow Qi2.2 25W | MX$561.90 | MX$441.81 | Sin cambio |
| UGREEN Uno USB C Hub 6-en-1 | MX$463.17 | MX$343.08 | Sin cambio |
| UGREEN 13-in-1 Hub Triple Monitor | MX$1,406.90 | MX$1,166.72 | Sin cambio |
| UGREEN 200W GaN Travel Charger | MX$1,323.81 | MX$1,063.63 | Sin cambio |
| UGREEN Adaptador WiFi 6 AX900 | MX$223.98 | MX$223.98 | Sin cambio |
| UGREEN Micrófono USB con RGB | MX$798.71 | MX$680.71 | Sin cambio |

### Actualizaciones aplicadas

- **UGREEN Caja SSD M.2 20Gbps — ficha MX$623.90 sin cambio; checkout verificado MX$483.81** (subtotal MX$623.90, ahorro −MX$140.09, envío gratis), registrado por primera vez. Rango nuevo MX$483.81–623.90. La estimación del cupón MXBF2 de la ficha (MX$523.90) quedó superada por el checkout verificado — nota y post actualizados (ya no dicen «no verificado en checkout»). Título del post: «UGREEN Caja SSD M.2 20Gbps hoy: MX$483.81–623.90 (buen precio)».
- **Baseus Cargador de Coche 160W — ficha MX$362.17 sin cambio; checkout verificado MX$292.17** (subtotal MX$362.17, ahorro −MX$70.00, envío gratis), registrado por primera vez. Rango nuevo MX$292.17–362.17. La estimación del cupón MXBF1 de la ficha (MX$312.17) quedó superada por el checkout verificado — nota y post actualizados. Título del post: «Baseus Cargador de Coche 160W hoy: MX$292.17–362.17 (buen precio)».
- price_history.json: sin cambios (ninguna ficha cambió; el historial registra la ficha). Tests: 119 en verde (ningún assert cubría estos 2 rangos; no se inventaron asserts nuevos).

### Matices registrados (NO despublicar)

- **(a) Cyber Monday:** los checkouts de este lote dependen de cupones que **vencen el 3 dic 19:59 CT**; tras esa fecha los totales de checkout pueden subir. El matiz quedó en la nota de ambos productos.
- **(b) Los 10 restantes** no se tocaron: ficha y checkout idénticos a lo cargado.

## Lote 7 — Cocina / equipo / suplementos ML (12 productos), 2 dic ~20:12–20:14

Verificación en vivo en Mercado Libre México (Mac C, sesión firmada). Los 12 links de referido funcionan y las 12 publicaciones existen con stock. Ninguna compra.

- **Verificados:** 12
- **Sin cambio:** 10
- **Bajaron:** 1
- **Subieron:** 1
- **Rotos:** 0

| Producto | Precio cargado → vivo | Veredicto |
|---|---|---|
| Ninja Crispi 4-en-1 | $3,146 | Sin cambio |
| SIGNA Hervidor Eléctrico 1.8L | $169 | Sin cambio |
| Hero Sport Creapure Creatina 300 g | $349 | Sin cambio |
| Walking Pad Bluelander | $2,599 | Sin cambio |
| Kettlebell 12 kg Hierro | $839 | Sin cambio |
| Tapete MONZO | $249 | Sin cambio |
| ON Whey Gold Standard 5 lb | $1,842.99 | Sin cambio |
| Cellucor C4 Original | $799 | Sin cambio |
| Banco de Ejercicio Bywell | $987 | Sin cambio |
| Shaker Joyee Acero 720 ml | $334.95 | Sin cambio |
| Birdman Falcon Performance 1.14 kg | $969 → **$979** | **Subió $10** |
| Mancuerna Ajustable Lincky 2.5–24 kg | $2,140.38 → **$2,098** | **Bajó $42.38** |

### Actualizaciones aplicadas

- **Birdman Falcon Performance — $969 → $979 MXN** (subió $10; Tienda oficial Birdman). Lista sigue en $1,129: 13% OFF (antes 14%). Efectivo con $30 Meli Dólar: $949 (antes $939). Nota, post y tests actualizados; price_history +1 observación. Precio por gramo: ≈ $85.88 MXN por cada 100 g (antes ≈ $85). Título del post: «Birdman Falcon Performance 1.14 kg hoy: $979 MXN (buen precio)» — $10 sobre su mínimo ($969, 2 observaciones) está dentro del 5%, así que el veredicto se mantiene en «buen precio», no pasa a «espera».
- **Mancuerna Ajustable Lincky — $2,140.38 → $2,098 MXN** (bajó $42.38; Lincky Tienda oficial, vendido por Mercado Libre). Lista sigue en $2,799: 25% OFF (antes 23%). Nota, post y tests actualizados; price_history +1 observación. Título del post: «Mancuerna Ajustable Lincky 2.5–24 kg hoy: $2,098 MXN (buen precio)» — nuevo mínimo de 4 observaciones.
- price_history.json: 196 → 198 observaciones. Tests: 119 en verde.

### Matices registrados (NO despublicar)

- **(a) Kettlebell 12 kg:** el vendedor actual es TRANSFORMADORADEMETALESGLEZ, Mercado Líder Gold (+1,000 ventas), NO Tienda oficial — esto YA estaba registrado en la ficha desde su carga (producto genérico, vendedor anotado con su historial). Sin acción.
- **(b) Banco Bywell:** el $912 que se muestra en la ficha es con cupón, no es el precio base ($987). Precio sin cambio; no se tocó.

## Lote 8 — Cocina / hogar-inteligente / suplementos ML (12 productos), 2 dic ~20:25–20:27

Verificación en vivo en Mercado Libre México (Mac C, sesión firmada). Los 12 links de referido funcionan y las 12 publicaciones existen con stock. Ninguna compra.

- **Verificados:** 12
- **Sin cambio:** 10
- **Bajaron:** 1
- **Subieron:** 1
- **Rotos:** 0

| Producto | Precio cargado → vivo | Veredicto |
|---|---|---|
| Tapo C200 | $558.16 | Sin cambio |
| Xiaomi TV Box S 3rd Gen | $1,689 | Sin cambio |
| Ninja Pro 4-en-1 | $2,077.96 | Sin cambio |
| Magcubic HY320PRO | $1,390.96 | Sin cambio |
| Ninja BN300 | $1,178.78 | Sin cambio |
| Xiaomi Robot Vacuum E5 | $1,899 | Sin cambio |
| Birdman Creatine For Women | $479 | Sin cambio |
| Ninja Creami NC301LAA | $3,857.72 | Sin cambio |
| Tapo C210 | $593.42 | Sin cambio |
| Ninja Crispi Pro 6-en-1 | $4,403.56 | Sin cambio |
| Ninja Professional Plus BN701LAA | $1,573.72 → **$1,585.52** | **Subió $11.80** |
| Birdman Creatina Monohidratada 450 g | $519 → **$441** | **Bajó $78** |

### Actualizaciones aplicadas

- **Ninja Professional Plus BN701LAA — $1,573.72 → $1,585.52 MXN** (subió $11.80; Tienda oficial Ninja). Lista $2,499 (antes $2,499.99): 36% OFF (antes 37%). Nota, post y tests actualizados; price_history +1 observación. El $1,546.38 de la ficha sigue siendo precio mayorista por 2 o más unidades, no un cupón. Título del post: «Ninja Professional Plus BN701LAA hoy: $1,585.52 MXN (buen precio)» — $11.80 sobre su mínimo ($1,573.72) está dentro del 5%.
- **Birdman Creatina Monohidratada 450 g — $519 → $441 MXN** (bajó $78; Tienda oficial Birdman). Lista sigue en $559: 21% OFF (antes 7%). Nota, post y tests actualizados; price_history +1 observación. Título del post: «Birdman Creatina Monohidratada 450 g hoy: $441 MXN (buen precio)» — volvió a su mínimo histórico registrado, pero con solo 3 observaciones está por debajo del umbral de 7 para la etiqueta «mínimo histórico» en el título; la narrativa del post sí dice que volvió a su mínimo. Precio por porción: $4.90 (antes $5.77); precio por gramo: ≈ $98 MXN por cada 100 g (antes ≈ $115.33).
- **Referencias cruzadas:** el post de ON Creatine 300 g comparaba por porción con Birdman a $5.77 y «~33% más cara» — actualizado a $4.90 por porción y «~56% más cara» (4 menciones).
- price_history.json: 198 → 200 observaciones. Tests: 119 en verde.

### Matices registrados

- Ninguno: los 10 sin cambio no mostraron matices nuevos.

## Lote 9 — PC-hardware AE (6 productos), 2 dic ~20:32–20:35

Verificación en vivo en AliExpress (nube Env 1, sesión firmada como Jesus Cassiel). Los 6 links de referido funcionan; ningún enlace roto. Sin compras: «Comprar ahora» solo hasta la página de confirmación, sin pulsar «Place order».

- **Verificados:** 6
- **Sin cambio:** 4
- **Cambiaron:** 2
- **Rotos:** 0

| Producto | Ficha cargada → viva | Checkout cargado → vivo | Veredicto |
|---|---|---|---|
| UGREEN 100W GaN 6 en 1 | MX$727.82 | MX$569.73 | Sin cambio |
| UGREEN Nexode 100W GaN de pared | MX$773.57 | MX$615.48 | Sin cambio |
| UGREEN Nexode 65W CD244 | MX$580.53 → **MX$551.40** | MX$480.53 → **MX$451.40** | **Cambió (bajó)** |
| UGREEN Nexode 165W 25000mAh | MX$1,497.64 | MX$1,237.46 | Sin cambio |
| UGREEN Nexode 130W 20000mAh | MX$1,355.15 | MX$1,114.97 → **MX$1,094.97** | **Cambió (solo checkout, bajó $20)** |
| Vention Power Bank 100W 20000mAh | MX$1,126.14 | MX$893.64 | Sin cambio |

### Actualizaciones aplicadas

- **UGREEN Nexode 65W CD244 — ficha $580.53 → $551.40 MXN, checkout $480.53 → $451.40 MXN** (bajó $29.13 en ficha). Checkout con cupón MXBF15 (−MX$80 sobre MX$400) + Perks −MX$20. Nota, post y tests actualizados; price_history +1 observación. El descuento en ficha pasa de 56% a 58% OFF (lista MX$1,310.15). Título del post lo genera build.py desde el mínimo histórico.
- **UGREEN Nexode 130W 20000mAh — ficha sin cambio $1,355.15; checkout $1,114.97 → $1,094.97 MXN** (bajó $20). Checkout con descuento vendedor −MX$40.18 + cupón AliExpress −MX$200 + Perks −MX$20. Nota, post y tests actualizados; price_history +1 observación. La comparativa Nexode 130W vs Vention 100W (borrador P1-21) también actualizada: diferencia en checkout MX$221.33 → MX$201.33 (3 menciones de MX$1,114.97).
- price_history.json: 200 → 202 observaciones. Tests: 119 en verde.

### Matices registrados

- **Advertencia Cyber Monday:** todos los checkouts verificados dependen de cupones de Cyber Monday que vencen mañana 3 dic 19:59 CT (los paneles muestran 17:59:59 PT). Sin esos cupones, los totales subirían a: 100W GaN 6 en 1 MX$687.73; Nexode 100W pared MX$733.48; CD244 MX$531.40; Nexode 165W MX$1,437.46; Nexode 130W MX$1,294.97; Vention 100W MX$1,083.64 (cálculo derivado del verificador, no observado en vivo). Las notas de los 6 productos ya dicen «Precio Cyber Monday (termina 3 dic 19:59 CT)».
- **Vendedor CD244:** «UGREEN Flagship Store» (Trader, 98.3%, insignias Brand+ y Top Brand) — no se llama «Ugreen Official Store» como los demás UGREEN, aunque es tienda insignia de la marca. La valoración pasó de 98.8% (carga) a 98.3% (vivo hoy): actualizada en nota y post. No es motivo de baja.
