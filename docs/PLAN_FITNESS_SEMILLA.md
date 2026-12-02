# Gangaka — Lista semilla fitness (BORRADOR, 1 dic 2026)

Preparación para el nicho fitness (segundo nicho, piloto en enero 2027
según `docs/PLAN_PROYECCION.md` mes 2). Nada publicado, nada comprado.

**Regla de verificación:** un precio solo aparece aquí si se observó en
una tienda real (Amazon MX, Mercado Libre MX, AliExpress) o en un
observatorio de precios con fecha de observación reciente (nov–dic
2026). Las fichas de Amazon consultadas por buscador tienen copias
rastreadas hace 200+ días: esos precios NO se dan como verificados,
se anotan como referencia antigua y el producto queda "por verificar".
Al cargar el dato en `data/products.json`, el precio se re-verifica
contra la API del marketplace (ver `docs/PLAN_POLLING_PRECIOS.md`).

**Categorías nuevas propuestas** (a agregar a `docs/DATA_SCHEMA.md`
cuando arranque el nicho): `suplementos`, `equipo`, `wearables`.

**Comisiones (según lista semilla tech, por confirmar en tabla
oficial):** Amazon MX deportes ~8%, Mercado Libre ~10% en fitness.
Suplementos = compra recurrente (reposición cada 4–6 semanas);
equipo = ticket alto, compra única.

## Suplementos (compra recurrente, el motor del nicho)

| Producto | Precio verificado | Dónde se consigue |
|---|---|---|
| Birdman Falcon Performance 1.14 kg (Choco Bronze) | **$887 MXN** — Amazon MX, observación del 27 nov 2026 (Promodescuentos, con referencia Keepa: mínimo del año; la ficha de Amazon rastreada en ene 2026 mostraba $855) | Amazon MX, ML MX |
| Birdman Falcon Protein orgánica 1.17 kg (39 servicios) | **$1,099 MXN** — Amazon MX, última observación 30 nov 2026 (LadyOferta, 64 obs., mínimo $1,070) | Amazon MX, ML MX |
| Creatina monohidratada HS Hero Sport Creapure 330 g | **$290 MXN** — Amazon MX, última observación 1 dic 2026 (LadyOferta, 13 obs.); Mercado Libre $349 | Amazon MX, ML MX |
| Optimum Nutrition Gold Standard 100% Whey 5 lb | por verificar — última referencia Amazon MX $1,749 (copia rastreada ~may 2026, no fiable como precio actual) | Amazon MX, ML MX |
| Cellucor C4 Original 455 g (50 servicios) | por verificar — última referencia Amazon MX $759 (comparativa RemoteCanteen, ago 2026) | Amazon MX, ML MX |

**Nota de credibilidad:** Cassiel usa a diario la proteína Birdman
Falcon Performance (dieta ovo-lacto-vegetariana, ~160 g de proteína
al día) y creatina. Son los dos productos ancla del nicho: los conoce,
los consume y puede hablar de ellos con autoridad. La Falcon
Performance ya incluye 3 g de creatina por porción, por eso la
creatina suelta va como producto aparte (para quien ya tiene su
proteína y solo quiere monohidrato).

## Equipo (ticket alto, compra única)

| Producto | Precio verificado | Dónde se consigue |
|---|---|---|
| Walking pad Bluelander con asa (plegable, para escritorio) | **$2,350 MXN** — Amazon MX, precio comprobado hace ~16 h el 1 dic 2026 (UltraOfertas; precio de lista $4,349) | Amazon MX, ML MX |
| Mancuerna ajustable Bluelander 2–24 kg (una unidad) | por verificar — última referencia Amazon MX $2,198 (copia rastreada ~may 2026); alternativa: set FEIERDUN 5 en 1 de 20 kg a $2,599 en Amazon MX (28 oct 2026) | Amazon MX, ML MX |
| Kettlebell 12 kg de hierro negro | **$830 MXN** — verificado hace 11 días (~20 nov 2026, JoDi Promos, compara Mercado Libre y Amazon) | Amazon MX, ML MX |
| Bandas de resistencia Raganet, juego de 5 ligas de látex | por verificar — última referencia Amazon MX $99 (copia rastreada ~mar 2026) | Amazon MX, AliExpress |
| Tapete de yoga MONZO NBR antideslizante 185×65 cm, 10 mm | **$329 MXN** — Amazon MX, vía guía LadyOferta (~26 nov 2026; precio de lista $399) | Amazon MX, ML MX |
| Banco de ejercicio ajustable y plegable (con ligas) | por verificar — referencia de rango $2,250–$2,650 (guía FamilySouvenirs, nov 2026; sin precio de un anuncio concreto) | Amazon MX, ML MX |
| Shaker / termo deportivo con compartimento | por verificar — sin referencia aún; buscar en Amazon MX y ML MX | Amazon MX, ML MX |

**Nota de credibilidad:** Cassiel camina 15,000–20,000 pasos al día
en un walking pad con 6° de inclinación bajo su escritorio de pie.
El walking pad es el producto de equipo con más autoridad personal
del catálogo, igual que las handhelds en tech.

## Wearables (deporte + audio abierto)

| Producto | Precio verificado | Dónde se consigue |
|---|---|---|
| Huawei Watch GT 5 41 mm (negro) | **$3,075 MXN** — Mercado Libre MX, registro del 30 nov 2026 (RadarDeProductos; precio normal 30 días $3,239) | ML MX, Amazon MX |
| Huawei Watch Fit 5 | **$2,271 MXN** — Mercado Libre MX, registro del 30 nov 2026 (RadarDeProductos) | ML MX, Amazon MX |
| Shokz OpenRun (conducción ósea, negro) | **$2,065.69 MXN** — Amazon MX, 26 nov 2026 (Promodescuentos, con referencia Keepa: normalmente $2,400–$3,100, lista $3,299) | Amazon MX |
| Huawei Band 10 | por verificar — última referencia Amazon MX $665 (artículo de mar 2026, no fiable como precio actual) | Amazon MX, ML MX |

**Nota:** los audífonos open-ear ya tienen presencia en tech
(Huawei FreeClip, por verificar). Los Shokz OpenRun son la versión
deportiva de la misma idea (oído libre al correr) y no duplican la
ficha: categoría distinta (`wearables` frente a `audio`) y uso
distinto (deporte frente a uso diario).

## Resumen

- **16 productos** (5 suplementos, 7 equipo, 4 wearables).
- **9 con precio verificado** (nov–dic 2026, con fecha y fuente).
- **7 por verificar** al cargar el dato: ON Whey 5 lb, C4 Original,
  mancuerna Bluelander, bandas Raganet, banco de ejercicio, shaker,
  Huawei Band 10.
- **Tiendas:** Amazon MX (15 de 16), Mercado Libre MX (13 de 16),
  AliExpress (1 de 16: bandas de resistencia, donde los sets genéricos
  son mucho más baratos que en MX). Amazon US queda fuera del arranque
  fitness: los suplementos y el equipo pesado no se compran en
  amazon.com desde LATAM con la misma lógica que la tech, y la cuenta
  US sigue pendiente (ver `docs/PLAN_LINKS_POR_PRODUCTO.md`).
- **Siguiente paso:** al arrancar el nicho (ene 2027), cada producto
  entra en `data/products.json` con `niche: fitness`,
  `category: suplementos | equipo | wearables`, `price.status:
  verified` solo con su fuente y fecha de este documento, o `pending`
  si sigue por verificar. Los links se recogen según
  `docs/PLAN_LINKS_POR_PRODUCTO.md` y los precios se sondean a diario
  según `docs/PLAN_POLLING_PRECIOS.md`.
