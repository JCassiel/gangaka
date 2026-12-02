# Brief — og-image de Gangaka (BORRADOR, 1 dic 2026)

Imagen social (Open Graph / X) de gangaka.com: la que se ve cuando
alguien comparte el sitio en redes. Pendiente señalado en
`docs/PLAN_TRAFICO_ORGANICO.md` §3.2: sin imagen social no hay buen
CTR en difusión. **Borrador: la imagen la genera Gemini Neon (Alto)
o ChatGPT Astra 6.2 (Work, esfuerzo alto), Manolo la verifica y la
conecta al build; nada se publica sin la aprobación de Cassiel.**

Identidad: `docs/IDENTIDAD_EL_RADAR.md` ("El Radar", elegida 1 dic
2026). Este brief no cambia la identidad, la aplica a un solo asset.

## Formato

- **1200 × 630 px**, PNG (vale para `og:image` y para
  `twitter:summary_large_image`).
- Una sola imagen genérica de marca (no de un producto): un precio
  concreto se quedaría viejo en días.

## Composición

- Fondo **#0E1513** (tinta verdosa casi negra). Sin gradiente
  morado-azul, sin foto de stock.
- Una tarjeta o banda en **#141D19** (superficie) si hace falta
  separar el texto del fondo.
- **Wordmark "GANGAKA"** en Space Grotesk 700, tracking -0,03em,
  color crema **#F2EFE6**, grande y legible a tamaño de vista previa
  (la imagen se ve pequeña en los feeds: el nombre debe leerse).
- **Sparkline del precio** cruzando la imagen: línea fina en lima
  **#C8F542** dibujándose, con el mínimo histórico marcado con un
  punto lima. Es el gesto de la identidad ("El Radar"): el historial
  es el héroe. La línea es decorativa de marca, no el historial de
  un producto real (no lleva cifras: una cifra en la imagen genérica
  sería un precio inventado o viejo).
- **Tagline en IBM Plex Mono, mayúsculas, tracking +0,15em,
  color #A8B5AC:** `EL RADAR DE OFERTAS TECH Y FITNESS`.
- **Dominio en IBM Plex Mono, #A8B5AC:** `gangaka.com`.
- Un solo acento por vista: el lima. El coral #FF5C38 (subidas /
  "no compres aún") no va en esta imagen.

## Texto exacto (nada más)

- `GANGAKA`
- `EL RADAR DE OFERTAS TECH Y FITNESS`
- `gangaka.com`

Sin eslóganes extra, sin "-20%", sin contadores de urgencia, sin
emojis, sin precios. Si el generador añade texto que no está aquí,
se descarta y se regenera.

## Verificación (Manolo, antes de conectar)

1. Abrir la imagen y mirarla: texto legible, sin letras cortadas ni
   errores de ortografía, sin elementos extra.
2. Comprobar tamaño 1200 × 630 y peso razonable (< 300 KB).
3. Vista previa a tamaño pequeño (como se ve en un feed): el nombre
   y el tagline se leen.
4. Solo entonces se conecta: archivo en los assets del sitio y
   `<meta property="og:image">` + `twitter:image` en todas las
   páginas (vía `build.py`), con test que falle si falta.

## Entrega

- Archivo: `og-image.png` (1200 × 630) en los assets del sitio.
- Commit: `sitio: og-image de marca` (después de la aprobación de
  Cassiel de la imagen), con tests en verde y deploy verificado.
