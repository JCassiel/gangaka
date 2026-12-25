# Handoff — Loop Editorial Continuo de Gangaka

**Automatización asociada:** «Loop diario posts/noticias Gangaka» (diaria, 10:00 a. m. America/Mexico_City).
**Última actualización:** 2026-12-25.

## Reglas obligatorias por pieza
1. Solo repositorio `JCassiel/gangaka` (nunca tocar otros proyectos).
2. Frontmatter válido (`slug`, `date`, `updated`, `type: listicle`, `title`, `description` <=160 chars, `image`, `image_alt`, `image_credit`, `buy_products` con IDs reales en `data/products.json`).
3. **Imagen principal `>= 1600x900`**, sin texto, en `src/assets/blog/<slug>.jpg`. Verificar dimensiones reales con Pillow.
4. Sección **`## En corto`** al inicio con veredicto claro.
5. **Precios:** OMITIR por completo salvo verificación en vivo el mismo día (`America/Mexico_City`). No inventar precios, descuentos, stock ni fechas.
6. **Fuentes:** citar y enlazar fuentes oficiales/técnicas verificables con fecha de consulta.
7. **Enlaces internos:** solo a `/producto/<id>/` y `/blog/<slug>/` existentes en el repo. Nunca inventar URLs de afiliado.
8. **Verificación por lote:**
   - `python3 scripts/build.py --check`
   - `python3 -m pytest tests/test_blog.py tests/test_eeat_discover.py -q`
   - `git commit` + `git push origin master` (NO desplegar manualmente).

## Lotes publicados

### Lote 1 — 2026-12-25
- `como-funciona-cargador-gan-cuando-vale-la-pena-mexico-2026` — Cómo funciona un cargador GaN y cuándo sí vale la pena jubilar tu ladrillo viejo (2026)
- `hall-effect-vs-tmr-vs-potenciometro-joysticks-mexico-2026` — Joysticks Hall Effect vs TMR vs potenciómetro: qué cambia de verdad para evitar el drift (2026)
- `docs/HANDOFF_LOOP_EDITORIAL.md` — este handoff editorial

## Cola de siguientes lotes (sin duplicar)
- **Lote 2:**
  - Cómo funciona la cancelación activa de ruido (ANC) híbrida vs pasiva y qué ruidos NO puede borrar
  - Truco para ahorrar: cómo armar tu lista de espera y cazar el precio real en eventos de México sin caer en falsas ofertas
- **Lote 3:**
  - Guía de power banks para laptop y celular en México: watts, mAh reales, regla de aerolíneas (100 Wh) y cables
  - Códecs Bluetooth (SBC, AAC, LDAC, aptX): cuándo sí se nota la diferencia y cuándo es marketing
- **Lote 4:**
  - Navegación LiDAR vs giroscopio en aspiradoras robot (Dreame, Roborock, Xiaomi)
  - Creatina monohidratada en México: cómo leer la etiqueta, dosis real y qué mitos ignorar
- **Lote 5:**
  - Audífonos open-ear de clip vs in-ear con modo transparencia: cuál conviene para correr y oficina
  - Cómo elegir un hub o dock USB-C para laptop y Steam Deck sin perder video 4K ni carga rápida
- **Lote 6:**
  - Qué significan los lúmenes ANSI vs LED en proyectores portátiles
  - Cámaras de seguridad Wi-Fi para casa en México: almacenamiento local vs nube y privacidad
