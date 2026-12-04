# Ideas proactivas de Manolo para Gangaka — 2 dic 2026

Base: análisis de competencia (docs/ANALISIS_COMPETENCIA_2026-12-02.md),
estado del sitio a 2 dic ~23:15 (163 productos, 357 págs, medidor de valor
vivo, orden por defecto por valor, sin filtro de estado) y auditorías
externas en curso (ChatGPT task 5976c94f, Gemini task 5ef9a3cd, Mac C,
esfuerzo máximo). Cuando lleguen los informes, conciliar aquí: lo que
coincida sube de prioridad; lo nuevo se añade con su impacto × esfuerzo.

## Ya hecho desde el análisis de competencia (no repetir)

- Búsqueda + orden + paginación 24/pág (P0-7) ✓; 404 real ✓; medición de
  clics KV ✓; comparador multi-tienda en 4 fichas (parcial); aggregateRating
  ✓; quiz recomendador ✓; páginas por país + hreflang ✓; /cupones/ ✓;
  /errores-de-precio/ ✓ (56 ofertas tras el fix del parser); medidor de
  valor ✓; relacionados en ficha ✓; precio por gramo ✓.

## Ideas propias (ordenadas por impacto × esfuerzo, criterio Manolo)

1. **"Verificado hace X horas" en tarjeta y ficha.** La frescura visible
   es lo que JoDi vende como confianza; Gangaka ya tiene source_date por
   producto, solo falta mostrarlo ("verificado hace 6 h"). Esfuerzo bajo,
   impacto alto en confianza. (A, <1 d)
2. **Prueba social con los clics que ya medimos.** KV "gangaka-clics"
   cuenta clics reales por producto; mostrar en la ficha "X personas ya
   vieron esta oferta" (solo si X ≥ 10, para no exhibir ceros). Esfuerzo
   bajo (el Worker ya expone GET /api/clicks?product=), impacto medio en
   conversión. (M, 1 d)
3. **"Oferta del día" en la portada.** Una ficha destacada rotativa (el
   mayor valor del día), con su medidor y su fecha de verificación. Da
   motivo para volver cada día y material diario para redes. (M, 1 d)
4. **Comparador multi-tienda sistemático.** Hoy solo 4 fichas lo tienen;
   JoDi lo hace en cada ficha. Proceso: en cada ronda, verificar el mismo
   producto en la segunda tienda (ML ↔ AE) cuando exista. Es trabajo de
   verificación, no solo código. (A, proceso continuo)
5. **Alertas de bajada con canal propio.** El WhatsApp ya está aprobado
   por Cassiel (pasos entregados 2 dic, falta crearlo en su teléfono);
   el CTA "avísame cuando baje" hoy es solo seguimiento local sin avisos.
   Cuando el canal exista, publicar ahí cada nuevo mínimo. (A, 2–3 d +
   paso de Cassiel)
6. **Páginas de categoría con SEO long-tail.** /categoria/audio/ existe
   pero es un listado; convertir las 5–8 categorías grandes en páginas
   con texto propio ("mejores audífonos baratos México 2026", top 5 por
   valor, guía corta). (M, 1 d c/u)
7. **Tabla de promos bancarias por evento.** /cupones/ ya existe; añadir
   la tabla sistemática por tienda × banco (código, %, mínimo, tope, MSI)
   que UltraOfertas explota en cada evento (12/12, Navidad). (M, 2 d)
8. **Guías evergreen publicadas.** Los 6 borradores P1-18/P1-21 (ANC,
   controles, power banks, 3 comparativas) se publican 3–10 dic con
   re-verificación; después, "cómo saber si un descuento es real" y
   "cupones bancarios explicados". (M, 1 d c/u)
9. **"Publicar oferta" con moderación (P2).** La única vía realista de
   escalar de 163 a miles sin multiplicar el trabajo manual: formulario
   con la puerta de verificación de Gangaka (precio verificado + tienda
   oficial o se rechaza). Solo con tracción. (A, 5–8 d + moderación)
10. **Sondeo diario automático real.** Sigue bloqueado (ML API 403 desde
    la VM; falta API key AE Portals de Cassiel). Sin esto el historial
    crece solo con el mantenimiento manual (12/día). Alternativa: correr
    el sondeo desde la Mac de Cassiel. (A, 3–5 d + trámites)

## Auditoría Gemini (Neon, esfuerzo máximo) — llegó 2 dic ~23:18

Informe completo en el chat de Gemini "Auditoría técnica Gangaka".
Puntajes: UX 3.5, Confianza 3.0, SEO 3.5, Monetización 4.0, Contenido 5.0/10.
Veredicto: prototipo técnico que expone costuras; joyas reales = total
verificado en checkout con impuestos + precio por 100 g, hoy enterradas.

VERIFICADO POR MANOLO (cierto): /fitness/ dice "El nicho que mejor paga
en comisiones" (build.py:73); botones "AliExpress Portals" (stores.json);
AEGLMH11 sin valor registrado (coupons.json); tarjetas SIN foto (la foto
solo vive en la ficha); CTA de compra debajo de la gráfica en la ficha
(product.html:27, tras sparkline+historial); sin aviso de comisión en
fichas (sí en el pie de la home); quiz "3 preguntas" con 2 en handhelds;
QCY MeloBuds Pro mínimo $559.10 vs checkout $459.10; rango degenerado
"223.98–223.98"; "Consolas" (1 prod, PS5) vs "Handhelds y consolas" (7);
"+750,000 vendidos (catálogo)" en la nota de Birdman (ventas del catálogo,
no del SKU).

GEMINI SE EQUIVOCÓ / EXAGERÓ: "BBVA (0 cupones)" y "HSBC (0 cupones)" NO
existen en /cupones/ (la sección de promos bancarias dice honestamente que
no hay códigos verificados); el aviso de comisión SÍ existe en el pie de
la home (falta en fichas, eso sí).

DECISIÓN GRANDE PENDIENTE (Cassiel): Gemini propone 301 de los ~161 posts
/blog/[producto]/ a sus fichas por canibalización y riesgo de "contenido
escalado". Choca con la regla durable "blog por producto" (2 dic 09:24).
Riesgo real (títulos de fórmula, contenido muy parecido a la ficha) pero
los posts tienen veredicto + FAQ propios; borrar 161 URLs es drástico.
Opciones: mantener y diferenciar más / migrar con 301 / esperar a
ChatGPT. NO tocar el blog hasta que decida.

QUICK WINS (sin tocar el blog, listos para ejecutar): fitness subtitle;
"AliExpress Portals" → "AliExpress" en frontend; quitar AEGLMH11; foto +
% OFF + tienda en tarjetas; CTA al hero de la ficha; aviso de comisión en
fichas; contador de /fitness/ y de preguntas del quiz; ocultar gráficas y
badges de mínimo con <7 días/5 obs; badge duplicado en /errores-de-precio/;
arreglar relacionados (misma categoría + precio ±25% + marca distinta);
"Verificado hace X h" en tarjetas; noindex a países sin precios locales.

## Cola fusionada Gemini + ChatGPT + Manolo — 2 dic ~23:20

ChatGPT llegó 2 dic ~23:20 (GPT-6.2, esfuerzo High máximo, 4:50 min;
conversación https://chatgpt.com/c/6b10fa46-caec-83e8-b44f-74443c313cd7).
Puntaje: 5.3/10 madurez (concepto 8.5, UX 4.5, SEO 4.0, monetización 4.0,
confianza 3.5, retención 2.0). Veredicto: no ser otro Promodescuentos ni
comunidad; la vía es "comparador especializado con datos propios" (9/10).
CORRECCIÓN DE NOMBRE: en ChatGPT no existe un modelo "Astra 6.2"; el
equivalente es GPT-6.2 (así se llamaba en nuestras notas).

CONVERGENCIAS (ambos coinciden = máxima prioridad): tarjetas sin foto;
"Mínimo de 1 día" engañoso con 1 obs (reglas por antigüedad); lenguaje
interno (fitness subtitle, "AliExpress Portals", "Mercado Libre Afiliados
(México)"); blog/ficha duplicación SEO; sin alertas funcionales;
recomendador débil + "3 preguntas" con 2; AEGLMH11; newsletter inactivo;
relacionados de la misma marca; países sin precios locales.

SOLO CHATGPT (nuevo): precio de ficha < total de checkout (S21 $647.84
vs $713.97 observado — mostrar el total como precio principal con
desglose); banner ámbar Switch 2 región japonesa (nota: "Caveat: la ficha
indica región de comercialización japonesa", precio efectivo $10,984 con
$15 Meli Dólar); /paises/ 69 idénticos = catálogo AE sin verificar local
(verificado: 69 productos AE); hero genérico; filtros comerciales
(presupuesto, tienda, marca, descuento mín); páginas institucionales
(/como-verificamos/, /metodologia-radar/, /afiliados/, /privacidad/);
"Reportar un problema" por ficha; analítica de embudo; comparador de
productos; compartir oferta; no ampliar catálogo en diciembre.

SOLO GEMINI (nuevo): contador /fitness/ ("38 de 38 · Pág 1 de 2" con 24
visibles); badge duplicado en /errores-de-precio/; botón Copiar + mínimos
en /cupones/; precio por 100 g en tarjetas; voto binario "¿Sirvió?";
reporte 1 clic; sitemap_index; taxonomía (Consolas/Handhelds, Cocina,
Equipo); noindex países; E-E-A-T Discover (autor, /metodologia/).

ERRORES DE LAS AUDITORÍAS (no ejecutar sobre esto): Gemini — bancos "0
cupones" no existen; aviso de comisión sí existe en home. ChatGPT — "14
cupones" (son 9); "WSLECO2 verificado en /cupones/" FALSO (el código es
WSLEC02 con cero, solo citado en la nota del S21 como rechazado, no está
en coupons.json); su desglose de checkout SÍ está en nuestra nota (cupón
$100 + monedas $13.06 + impuestos $179.19, lista $1,448.16, 55% OFF —
ChatGPT puso −51%, mal); "paginación de 20" (son 24); queja de orden
alfabético YA RESUELTA (orden por valor + chip, deploy 23:13–23:17,
verificado en vivo).

DECISIÓN DEL BLOG SIGUE PENDIENTE (Cassiel): Gemini propone 301 de ~161
posts a fichas; ChatGPT propone evaluar uno por uno y conservar solo los
con valor original (noindex/eliminar resto). Ambos coinciden en que el
blog de plantilla es el mayor riesgo SEO. Widget con las 3 opciones
pendiente de su tap (msg 23:18).

## Qué NO hacer (del análisis, vigente)

- No publicar precios sin verificar para igualar volumen.
- No copiar UGC sin moderación. No pagar herramientas hasta tener ingresos.
- No prometer avisos que no existen (el seguimiento local lo dice honesto).
- No añadir tiendas sin programa de afiliados activo y verificado.
