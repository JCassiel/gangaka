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
