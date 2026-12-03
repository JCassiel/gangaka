# Estándar de blog — Gangaka

**Fecha:** 3 de diciembre de 2026. **Estado:** vigente para todo post nuevo y para
enriquecer los existentes. **Decisión base (2 dic 2026):** desde el 2 de diciembre
NO se crean posts plantilla por producto — la ficha es canónica; el blog es para
guías reales, comparativas reales, Top 5 y noticias. Los 161 posts plantilla
publicados el 1–2 dic son una cohorte en prueba: veredicto con datos de GSC el
lunes 7 dic 2026 (si no traen impresiones → 301 a la ficha; si traen tráfico
→ se quedan y se diferencian). **No tocarlos hasta ese veredicto.**

## 1. Qué es un post de Gangaka

Un post responde una pregunta real que alguien busca ("qué audífonos ANC por
menos de $1,900", "G7 SE o Ultimate 2", "cómo elegir un power bank") con
**cifras verificadas en vivo** y una recomendación honesta. No es un resumen de
la ficha: es el criterio del sitio aplicado a varios productos a la vez. Cada
post ataca un dolor concreto (el control que no sirve para tu consola, el
power bank que no carga tu laptop, el shaker que huele mal) y termina diciendo
**para quién es cada uno** y cuál comprar según tu caso.

**Tipos (frontmatter `type`):**
- `listicle` — guías, comparativas y Top 5. Viven en `/blog/`.
- `news` — noticias (lanzamientos, preventas, caídas de precio verificadas).
  Viven en `/noticias/`, con plantilla propia (ver docs del 3 dic 2026).
- `product` — SOLO los 163 de la cohorte. No se crea ninguno nuevo.

## 2. Estructura por tipo

### Guía (ejemplo: guía ANC, guía de controles, guía de power banks)
1. **Hook de 2–3 líneas:** el dolor concreto, no la definición del producto.
2. **«Lo esencial»** (4–5 viñetas): los números que deciden la compra, con
   precios y fecha de verificación. Es lo que lee quien no sigue leyendo.
3. **Secciones numeradas** (3–5): cada una responde una pregunta (plataforma,
   capacidad, potencia, batería, sonido). Una idea por sección, con cifras.
4. **Tabla comparativa** de los productos del post (precio ficha, precio
   checkout verificado, lo que decide: ANC/batería/potencia, valoración).
5. **«Para quién es cada uno»**: una línea por producto, sin rodeos.
6. **«La recomendación corta»**: la respuesta en 3–4 líneas por caso de uso.
7. **Cierre de verificación:** fecha exacta de la verificación en vivo,
   tienda y advertencia si los precios dependen de una promo con fecha de fin.
8. **Caja «Dónde comprar»** (frontmatter `buy_products` con los ids): la
   plantilla la genera; nunca escribir los links a mano en el cuerpo.

### Comparativa (ejemplo: G7 SE vs Ultimate 2, Q45 vs Space One, Nexode vs Vention)
1. **Hook:** las dos filosofías opuestas en 2 líneas (alámbrico vs
   inalámbrico, barato con poca evidencia vs caro con mucha).
2. **Precio verificado** (ficha + checkout, tienda, valoración, vendidos) y
   la diferencia en pesos: cuánto pagas de más y por qué.
3. **La diferencia que decide** (joysticks, potencia, ANC): qué cambia en el
   uso real, no en la ficha.
4. **La trampa de variantes**: si el modelo verificado no es el que la gente
   cree (2.4G vs Bluetooth para Switch, color/talla agotados), decirlo.
5. **Tabla comparativa** + **«Y si quieres más»** (el salto al siguiente
   modelo, con su precio).
6. **Veredicto** por caso de uso, nunca un ganador absoluto.
7. **Cierre de verificación** + marcador `<!-- REVISAR: -->` mientras sea
   borrador.

### Top 5 (ejemplo: Top 5 mayor descuento, Top 5 fitness)
1. **Intro con criterio explícito:** qué mide el ranking, de dónde sale el
   orden (datos vivos del sitio), qué queda fuera y por qué (sin precio de
   lista no hay % que calcular; sin link no hay puesto).
2. **Un puesto = un dolor + cifras + «Ojo»**: el problema que resuelve, el
   precio y la lista, la evidencia (valoración, vendidos, vendedor) y la
   advertencia honesta (stock, variantes agotadas, checkout mayor que ficha
   por impuestos, cupón que vence).
3. **«Para quién sí / Para quién no»** por puesto.
4. **Mención fuera del top** si el sexto lugar quedó cerca (con su %).
5. **Fecha de verificación** en la intro y por puesto si difiere.

### Noticia (plantilla del 3 dic 2026)
Titular con novedad → autor/fecha/«Lectura de X min» → foto de portada real
→ hook de 2 líneas → «Lo esencial» (4–5 viñetas) → video oficial embebido
(youtube-nocookie) → 3–5 párrafos cortos → tabla de especificaciones →
«Precio y disponibilidad» con caja de oferta verificada (ficha + checkout +
cupones con vigencia) → divulgación de afiliado → relacionados → link a la
ficha. **Nunca** alude a una fecha de envío que no diga el listado (el RG DDS
no era «10 dic» sino «desde mediados de diciembre, a más tardar 31 ene 2027»).

## 3. Reglas de evidencia (duras)

- **Toda cifra viene de products.json o de una verificación en vivo**
  documentada (docs/MANTENIMIENTO_*, docs/SCOUTING_*, docs/VERIFICACION_*).
  Sin fuente, no se escribe.
- **Moneda siempre:** MX$ o USD, nunca `$` solo. En AliExpress, rango
  ficha–checkout y la advertencia de que el total varía por cuenta y cupones.
- **Fecha de verificación siempre**, en el cuerpo y en `updated`.
- **Lista inflada se dice:** si la lista del vendedor no es creíble (Q45
  MX$9,940.13 en el Ultimate 2, MX$3,848.10 en el Nexode 130W), se escribe
  «lista inflada» y no se usa su % como argumento.
- **«Mínimo histórico» solo con ≥7 observaciones** (regla del sitio). Con
  menos, «precio más bajo registrado».
- **REGLA DURA — reseñas:** NUNCA inventar reseñas ni atribuir citas a
  usuarios falsos. La síntesis honesta de reseñas reales es solo esto, y
  todo viene del listado verificado:
  - la valoración (ej. 4.8/5), el número de opiniones y los vendidos;
  - lo que la muestra dice: 5,888 opiniones = evidencia sólida; 26 opiniones
    = base delgada, «puede ser una ganga o puede no haber demostrado nada»;
  - las contradicciones de la propia ficha (Q30: 80 h según ficha, 70 h
    según título) y las advertencias del vendedor (reseñas agregadas de
    artículos similares, variante verificada, stock).
  - No se inventan temas de reseñas («los usuarios dicen que…») si no están
    en el listado. La opinión editorial del sitio se marca como tal
    («En nuestra opinión», «lo que vemos en Gangaka», «la compra sensata»).
- **No prometer lo que el listado no dice:** si la ficha no presume una
  característica (pantalla en el Nexode, Bluetooth en la variante 2.4G), se
  dice «no presume en su ficha», no que no la tenga.

## 4. Imágenes

- **Foto de portada por post** (frontmatter `image`, 1200×900, q85, sin
  EXIF, en `src/assets/blog/` o `src/assets/productos/` para noticias):
  generada con ChatGPT, variada (nunca la misma dos veces), en los colores
  de la marca, **sin texto dentro de la imagen**, verificada visualmente por
  Manolo antes de publicar. `image_alt` descriptivo; `image_credit` cuando
  la fuente es externa (Pexels: nombre del fotógrafo).
- **Fotos de producto = foto real** del fabricante o de la tienda oficial
  (nunca extraída del listado de AE/ML). El post no inventa el producto.
- **Sin portada, el borrador no se publica.** Los 5 borradores de abajo
  tienen el brief de imagen listo en la sección 7.
- Un post largo (guía) puede llevar una segunda imagen en una sección; mismo
  criterio, nunca repetida.

## 5. SEO y metadatos (profesional, siempre)

- `title` directo y con la pregunta que se busca (≤60 caracteres cuando se
  pueda); `description` ≤160 caracteres, con precio o cifra real y la fecha.
- `slug` corto, en español, sin fechas. `date` = día de publicación real;
  `updated` = día de la última verificación de cifras.
- Links internos a las fichas (`/producto/<id>/`) en cada mención de producto;
  nunca un link directo a la tienda en el cuerpo (la caja «Dónde comprar» es
  el único camino de salida).
- JSON-LD (Article + Product) y `og:image` los genera el build; el post solo
  aporta `image` + `image_alt`.
- Sin relleno de palabras clave, sin «la mejor oferta» sin datos, sin
  superlativos que la evidencia no sostenga.

## 6. Voz y tono

Directo, en «tú», como un amigo que ya verificó todo y te dice la verdad
incómoda (el barato con poca evidencia, la lista inflada, la variante que no
es para Switch). Frases cortas. Cero humo: si la diferencia es mínima
(MX$52.86 entre G7 SE y Ultimate 2), se dice «no dejes que decida por ti».
El lector debe salir sabiendo **qué comprar y por qué**, no solo informado.

## 7. Estado a 3 dic 2026 y qué falta

**Publicados (no tocar cifras sin re-verificar):**
- Guía ANC (903 palabras) — ya sigue el estándar; le falta «Para quién es
  cada uno» (se añade en este hito).
- Top 5 mayor descuento dic 2026 — ya sigue el estándar.
- Top 5 fitness dic 2026 — el mejor post del sitio; referencia de tono.
- Noticia RG DDS — ya sigue la plantilla de noticias.

**Borradores (enriquecer en este hito; cifras según su propio texto y
marcador REVISAR intacto — la re-verificación es al publicar):**
- Guía elegir control PC/móvil (769 palabras) — añadir tabla comparativa.
- Guía elegir power bank (590 palabras) — añadir tabla comparativa.
- Comparativa Q45 vs Space One (371 palabras, la más delgada) — añadir tabla
  + «Para quién es cada uno».
- Comparativa Nexode 130W vs Vention 100W (495 palabras) — añadir tabla.
- Comparativa G7 SE vs Ultimate 2 (472 palabras, publica 4 dic) — añadir
  tabla; NO tocar cifras, fecha ni el flujo de publicación del 4 dic.

**Briefs de imagen — HECHOS 3 dic 2026 (ChatGPT, verificadas visualmente por Manolo, 1200×900 q85 sin EXIF en `src/assets/blog/`, cableadas en el frontmatter de cada borrador):**
- Guía control: `guia-elegir-control-pc-movil.jpg` — control negro con joysticks, fondo lima oscuro, sin texto.
- Guía power bank: `guia-elegir-power-bank.jpg` — power bank negro con cable USB-C sobre escritorio, fondo crema, sin texto.
- Q45 vs Space One: `comparativa-soundcore-space-q45-vs-space-one.jpg` — dos auriculares over-ear negros, uno junto al otro, fondo crema, sin texto.
- Nexode vs Vention: `comparativa-ugreen-nexode-130w-vs-vention-100w.jpg` — dos power banks sobre mesa, uno con pantalla encendida, fondo crema, sin texto.
- G7 SE vs Ultimate 2: `comparativa-gamesir-g7-se-vs-8bitdo-ultimate-2.jpg` — dos controles, uno alámbrico y uno con base de carga, fondo lima oscuro, sin texto.

## 8. Flujo de publicación

1. Borrador con `draft: true` + `<!-- REVISAR: ... -->` (qué falta verificar).
2. Re-verificar precios/stock en vivo el día de publicar; ajustar cifras,
   `date`/`updated` al día real; quitar `draft` y el marcador.
3. Tests en limpio, build completo, commit (`docs:` o `sitio:` según toque),
   push, deploy, verificar en vivo con cache-buster.
4. Un post publicado se actualiza solo con re-verificación (nunca se edita
   una cifra de memoria).

## 9. Qué NO hacer (recordatorio)

- No crear posts plantilla por producto (decisión 2 dic, vigente).
- No inventar reseñas, citas ni usuarios (regla dura, §3).
- No citar el −92% del Ultimate 2 (lista inflada) ni ningún % de lista
  inflada como descuento real.
- No tocar los 161 posts plantilla hasta el veredicto GSC del 7 dic.
- No publicar sin portada verificada visualmente.
