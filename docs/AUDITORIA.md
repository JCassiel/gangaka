# Gangaka — Auditoría

Registro de cambios, verificaciones y decisiones. Solo hechos con fecha.

- 1 dic 2026 — Andamiaje inicial (repo local, sin GitHub ni deploy).
  Estructura creada: README, data/ (site, products 18, stores 4,
  price_history 12 observaciones, rates 18 monedas, schemas),
  src/ (templates base/index/niche/product + partials, main.js con
  detección de moneda por zona horaria + idioma, main.css, favicon.svg),
  scripts/ (build.py mínimo funcional + update_rates.py), tests/
  (pytest), docs/ (ARCHITECTURE, DATA_SCHEMA, PLAN_PROYECCION,
  REFERIDOS, RUNBOOK). Dominio gangaka.com en compra (no desplegado).
  Links de referido: los 4 en null, pendientes de recoger del navegador
  de Cassiel.

- 1 dic 2026 — Dominio gangaka.com COMPRADO por Cassiel en Cloudflare
  Registrar ($11.17, 1 año, expira 1 dic 2027; auto-renovación y WHOIS
  ON). La compra por navegador de Manolo falló antes por interferencia
  de otra extensión en su Chrome (sin cobro; carrito $11.17 verificado);
  Cassiel lo compró él mismo.
- 1 dic 2026 — Repo publicado en GitHub: https://github.com/JCassiel/gangaka
  (público, master, commit 7c2bb62 verificado con git ls-remote).
  CI sigue sin trackear (misma regla del scope workflow que TrabajaIA).
- 1 dic 2026 — Brief Gemini v2 listo: docs/BRIEF_GEMINI_GANGAKA_V2.md
  (408 líneas). Brief para que Gemini Neon en Alto produzca la v2
  visual/UX (templates + CSS) sobre el andamiaje v1; el resultado vuelve
  a Manolo para verificación antes de aplicarse. Sin cambios de diseño
  aplicados.
- 1 dic 2026 — Verificación: pytest 16 en verde, build --check + build
  OK (21 páginas, 18 productos: 11 verificados, 7 pendientes, 4 tiendas).
- 1 dic 2026 — Links de referidos CARGADOS (3 de 4) desde el navegador
  de Cassiel: Amazon MX (tag recomendalia-20, verificado con el
  comprobador de Amazon), AliExpress
  (s.click.aliexpress.com/e/_c3Z6j9mH), Mercado Libre MX (perfil social
  cassielrom; ML no tiene link general de home, los links son por
  producto). Amazon US sin verificar (la página bloqueó al agente; lo
  revisa Cassiel). Test de links actualizado a los valores verificados;
  pytest 16 en verde, build OK. ⚠️ Amazon MX tiene la información
  fiscal incompleta y los pagos bloqueados; ML pide documentos fiscales
  en el Facturador.
- 1 dic 2026 — Tag Amazon MX cambiado a gangaka-20 (creado en Associates
  y verificado con el comprobador de Amazon; gangaka.com registrado como
  sitio web en la cuenta). El tag recomendalia-20 queda sin uso.
- 1 dic 2026 — V2 visual ENTREGADA por Gemini Neon (chat
  https://gemini.google.com/app/9d256ad90a2d75ad): 4 archivos (main.css,
  index.html, niche.html, product.html); build.py intacto, sin precios ni
  links inventados. Las descargas NO llegaron al VM (captura fallida dos
  veces; el PDF del chat tiene líneas cortadas y no es recuperable).
  Pendiente: Cassiel envía los 4 archivos desde Descargas de su Mac.
- 1 dic 2026 — V2 APLICADA (commit ffefcac; archivos enviados por
  Cassiel desde su Mac): CSS + 3 plantillas verificadas token por token
  contra build.py — todos los tokens existen en v1; sin buscador,
  ordenar, paginación ni galería (el resumen del navegador los inventó,
  los archivos reales no los traen). 2 correcciones quirúrgicas: banner
  de confianza con texto honesto (sin afirmar revisión diaria por API,
  que aún no existe) + reglas .brand-name/.hero-copy que faltaban en el
  CSS. Test actualizado a la copia v2 ("11 con precio verificado").
  16 tests en verde, build 21 páginas, sin tokens sin resolver.
- 1 dic 2026 — DESPLEGADO (deploy 59904324): Cloudflare Pages proyecto
  gangaka, 21 páginas; dominio gangaka.com asociado en Pages + CNAME
  ápice → gangaka.pages.dev (proxied) en la zona. Verificado en vivo:
  https://gangaka.com/ 200 con diseño v2 (hero, nichos, 11 ofertas
  verificadas) y sitemap 200. Nota: las primeras cargas del despliegue
  fallaron con ERR_SSL_VERSION_OR_CIPHER_MISMATCH y luego cargaron al
  recargar (transitorio). www pendiente (CNAME + regla 301 en curso).
- 1 dic 2026 — www LISTO: CNAME www → gangaka.pages.dev (proxied) +
  regla "www a dominio principal" (301, conserva ruta y query).
  Verificado: www.gangaka.com/ → 301 a https://gangaka.com/ y
  www.gangaka.com/tech/ → 301 a https://gangaka.com/tech/. Primera
  comprobación dio error 522 por propagación; dos minutos después ya
  redirigía bien.
- 1 dic 2026 — V3 "El Radar" ENTREGADA por Gemini Neon (chat
  https://gemini.google.com/app/b90693929fda0941; 10 archivos: base,
  index, niche, product, header, footer, product_card, main.js,
  main.css, favicon; sin tocar build.py/data/tests). Decisiones:
  umbral "Buen precio" 5% sobre el mínimo; orden destacados por mayor
  caída %; filtros sí (niche + main.js, hidden sin JS). Tokens nuevos
  a implementar en build.py: card_badge, card_sparkline (220x48),
  featured_* (slug, name, meta, price_html, sparkline 320x96, verdict,
  verdict_tone), product_badge, product_sparkline (360x110).
  Pendiente: archivos en Descargas del Mac (descarga en curso);
  Cassiel los envía cuando esté en su Mac. Revisar antes de aplicar:
  contraste lima sobre oscuro, sparklines con 1 observación, ruta de
  main.js, y que cada bloque esté completo.
- 1 dic 2026 — Descargados 10/10 archivos v3 a Descargas del Mac
  (tarea de recuperación; sin modificar el chat, sin aplicar nada).
  Pendiente: Cassiel los envía cuando esté en su Mac.
- 1 dic 2026 — V3 "El Radar" APLICADA y DESPLEGADA (commit bf619d2,
  deploy 3e2e6db2; gangaka.com 200 + sitemap 200 + ficha Claw 200;
  main.css en vivo con #C8F542). 22 tests en verde (6 nuevos:
  sparkline vacío/1 obs/2 obs, badge min/good/vacío, featured
  order+verdict, radar del día en home), build 21 páginas. Producto
  del día: MSI Claw 8 AI+ nueva — "Está en su mínimo histórico"
  (todos los verificados están en su mínimo: 1 observación cada
  uno). 12 sparklines en home (1 hero + 11 tarjetas), 11 badges.
  Orden de tarjetas: ratio precio/mínimo, desempate fecha más
  reciente. Nota: `git add -A` volvió a arrastrar
  .github/workflows/ci.yml y el push fue rechazado; se recompuso sin
  él (ci.yml sigue solo en local).
- Pendiente: verificar v2 token por token, aplicar, desplegar en
  Cloudflare Pages + verificación de Amazon US.
