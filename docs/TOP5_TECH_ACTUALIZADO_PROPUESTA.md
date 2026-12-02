# Propuesta: actualizar el top 5 tech publicado

**Post afectado:** `top-5-mayor-descuento-diciembre-2026.md` (publicado el 1 dic 2026).
**Estado:** solo propuesta — el post publicado NO se toca hasta que Cassiel la apruebe.
**Fecha de la propuesta:** 1 dic 2026.

## Por qué quedó desactualizado

El top 5 publicado se escribió con el catálogo de la tanda inicial.
Desde entonces entraron productos de las rondas 1–3 con descuentos
mucho más profundos (sobre todo Cyber Monday en AliExpress). Con los
datos actuales, **ninguno de los 5 puestos publicados se mantiene**:
los 5 salen y entran 5 productos nuevos.

## Ranking nuevo (top 5 por descuento sobre precio de lista)

Cifras de `data/products.json` (precio verificado 1 dic 2026, descuento
calculado como 1 − precio/lista; el % entre paréntesis es el que publica
la nota de cada producto). Solo entran productos con link de compra
activo.

| # | Producto | Precio | Lista | Descuento |
|---|---|---|---|---|
| 1 | 8BitDo Ultimate 2C | MX$418.09 | MX$1,405.97 | **70% OFF** |
| 2 | UGREEN cargador 65W GaN | MX$567.89 | MX$1,310.15 | **57% OFF** |
| 3 | UGREEN dock Steam Deck 6-en-1 | MX$905.91 | MX$1,651.85 | **45% OFF** |
| 4 | UGREEN dock Steam Deck 9-en-1 | MX$1,134.38 | MX$2,064.87 | **45% OFF** |
| 5 | SIGNA hervidor eléctrico 1.8L | $169 MXN | $298 MXN | **43% OFF** |

Desempate del 45%: el dock 6-en-1 tiene 45.16% calculado y el 9-en-1
45.06%; ambos publican 45% en su nota, así que el 6-en-1 va tercero
por el valor calculado.

## Qué cambia respecto al publicado

| Puesto publicado | Producto | Descuento | Puesto nuevo |
|---|---|---|---|
| 1 | Huawei FreeClip 2 | 42% OFF | 6º (fuera del top 5) |
| 2 | Huawei FreeClip (1ª gen) | 35% OFF | 8º |
| 3 | Mario Kart World (Switch 2) | 29% OFF | 12º |
| 4 | Nintendo Switch 2 | 21% OFF | 13º |
| 5 | AYN Thor Max | 5% OFF | 16º |

- La **mención** del publicado (AYN Thor Base, 5% OFF) también cae:
  queda 17º por su menor ahorro absoluto frente al Max.
- La nueva **mención** sería el Huawei FreeClip 2 (42% OFF), primer
  producto fuera del top 5.
- Justo detrás del top 5: FreeClip 2 (42%), UGREEN caja SSD M.2
  (42%), FreeClip 1ª gen (35%), Echo Dot 5 (31%), Ninja Crispi
  (30%), Mountup (29%), Mario Kart World (29%), Switch 2 (21%),
  Logitech MK250 (17%), TV Box S (15%), Thor Max (5%), Thor Base (5%).
- Siguen sin entrar por no publicar precio de lista (descuento no
  calculable): Sony WH-1000XM5 ($4,699 MXN), MSI Claw 8 AI+ nueva
  ($18,904 MXN), ROG Xbox Ally X20 ($26,999 MXN), XREAL
  ($4,870.39 MXN), Echo Pop ($949 MXN), Fire TV Stick 4K Select
  ($517 MXN), Tapo C200 ($499 MXN) y Miyoo Mini Plus (pendiente,
  sin link).

## Qué implicaría publicar la actualización

- Se edita **solo** el post `top-5-mayor-descuento-diciembre-2026.md`:
  nuevo ranking, nuevas 5 secciones en estilo review, nueva mención
  (FreeClip 2) y criterio actualizado. El título no cambia.
- La fecha (`date` y `updated`) debe ponerse en la fecha real de
  publicación (regla de Cassiel: la fecha del post es la fecha en
  que se publica).
- Los links a fichas ya existen para los 5 nuevos (`/producto/8bitdo-ultimate-2c/`,
  `/producto/ugreen-cargador-65w-gan/`,
  `/producto/ugreen-steam-deck-dock-6-en-1/`,
  `/producto/ugreen-steam-deck-dock-9-en-1/`,
  `/producto/signa-hervidor-electrico-18l/`).
  El 8BitDo tiene post propio en borrador (`8bitdo-ultimate-2c.md`);
  el cargador, el dock 6-en-1 y el SIGNA ya tienen post publicado; el
  dock 9-en-1 solo tiene ficha (sin post individual).

## Advertencia: los descuentos nuevos dependen de Cyber Monday

Los 4 primeros puestos son precios de ficha de Cyber Monday en
AliExpress (8BitDo 70%, cargador 57%, docks 45%) y el 5º es de
Mercado Libre. Cyber Monday termina el **3 dic 19:59 CT** y los
códigos MXBF vencen entonces. Antes de publicar la actualización
hay que **re-verificar los precios en vivo**: después del 3 dic el
ranking puede cambiar (el 8BitDo y el cargador podrían perder su
puesto si su precio de ficha sube).
