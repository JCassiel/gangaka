# Gangaka — Plan de proyección

Diciembre 2026 – mayo 2027. Semana a semana; si una semana se mueve, se
mueve el plan y se escribe el motivo aquí. Las dependencias de Cassiel
van marcadas con (C).

## Mes 1 — Diciembre 2026: piloto tech en pie

- **Semana 1 (1–7 dic): andamiaje.** Repo local, datos semilla, build
  mínimo funcional, tests verdes. Dominio gangaka.com en compra (C:
  confirmar la compra). Links de referido: recoger los 3 de Cassiel de
  su navegador — Amazon MX, ML MX, AliExpress Portals — y abrir Amazon
  US Associates (C: su aprobación para crear la cuenta + W-8BEN).
- **Semana 2 (8–14 dic): repo + deploy.** Crear el repo en GitHub,
  primer push, deploy en Cloudflare Pages con el dominio, verificación
  en vivo (home, /tech/, /fitness/, fichas, sitemap). Cargar los links
  recogidos y verificar que cada botón de compra apunta al referido.
  `og-image.jpg` + favicon definitivos.
- **Semana 3 (15–21 dic): sondeo diario.** Cron de actualización de
  precios por API (ML pública primero; AliExpress con su clave API;
  Amazon PA-API cuando la cuenta esté activa). Primer historial real:
  mínimo histórico con más de una observación por producto.
- **Semana 4 (22–28 dic): contenido + medición.** Primeras 2 guías del
  nicho tech (cómo elegir handheld, cómo leer el mínimo histórico),
  Search Console + Web Analytics, reporte mensual #1.

**Metas del mes:** sitio en vivo, 18 productos tech con precio seguido a
diario, 3–4 links de referido activos, primeras 2 guías.

## Mes 2 — Enero 2027: fitness + tracción

- Nicho fitness con sus primeros 10 productos (suplementos que Cassiel
  usa: proteína, creatina + equipo de ticket alto). Categorías nuevas en
  el esquema (`suplementos`, `equipo`, `wearables`).
- Detección de país por Cloudflare (cabecera) como refuerzo del JS
  (zona horaria + idioma sigue siendo la base).
- Páginas por país cuando haya datos (MX primero, luego CO/AR/CL/PE).
- Blog a 2 guías/semana; primeros backlinks (comunidades de handhelds
  y fitness, sin spam).
- Reporte mensual #2 + primera revisión de ingresos por referidos.

**Metas:** 30 productos, 10 guías, primeras visitas orgánicas.

## Mes 3 — Febrero 2027: comunidad y alertas

- Canal de WhatsApp (alertas de bajadas de precio) + Telegram espejo.
- Alertas de "mínimo histórico" en las fichas y en el canal.
- Newsletter semanal con las mejores ofertas (con sus links).
- Regla de catálogo: solo se publican productos con link de referido
  activo (los pendientes quedan fuera de las listas hasta tenerlo;
  los datos no se borran).

**Metas:** 50 productos, 100 suscriptores de alertas, primer ingreso
por referidos > $0.

## Mes 4 — Marzo 2027: escala del catálogo

- Feed de novedades (ofertas nuevas de la semana) + RSS.
- Comparativas por categoría (mejor handheld por precio, mejor
  proteína por gramo, etc.).
- Evaluación de DuckDB + Prefect si el catálogo pasa de ~200 productos
  (mismo camino Fase B de TrabajaIA).

**Metas:** 80 productos, 20 guías, comunidad de 500.

## Mes 5 — Abril 2027: segundo nicho maduro

- Fitness al mismo nivel que tech (historial, comparativas, guías).
- Tercer nicho solo si tech y fitness ya venden: cocina/hogar es el
  candidato (8–10% de comisión, ofertas frecuentes).
- Recomendador simple ("¿qué handheld te conviene?").

## Mes 6 — Mayo 2027: revisión de 6 meses

- Revisión completa: ingresos, tráfico, qué nicho rinde, qué se corta.
- Plan v2 para el segundo semestre.
- El proyecto como portafolio de Data Engineer (mismo enfoque que
  TrabajaIA: pipeline, calidad de datos, orquestación, observabilidad).

## Metas globales (mayo 2027)

Productos 18 → 100+ · guías 0 → 25+ · páginas indexadas 0 → 100+ ·
suscriptores de alertas 0 → 500 · ingresos por referidos $0 → >$0.
