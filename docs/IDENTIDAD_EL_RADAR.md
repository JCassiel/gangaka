# Identidad — "El Radar" (elegida por Cassiel, 1 dic 2026)

Dirección visual de Gangaka, elegida entre 4 propuestas de la
investigación de competencia y diseño (`~/workspace/research_notes/
gangaka-competencia-diseno-20261202-0033/report.md`, §6, dirección A).
Calidad antes que cantidad: la identidad nace de **3 decisiones
fuertes** y todo lo demás es neutro y contenido.

## Las 3 decisiones

1. **Oscuro, dato primero.** Gangaka no es una tienda, es un radar de
   precios. Fondo casi negro verdoso, acento lima eléctrico. El modo
   oscuro es nativo: no hay modo claro, la identidad ES oscura.
2. **Tipografía con carácter.** Space Grotesk para titulares y UI;
   IBM Plex Mono para precios, fechas y etiquetas de datos. Nada de
   Inter/Roboto como fuente principal.
3. **El historial es el héroe.** Cada tarjeta lleva un sparkline SVG
   del precio con el mínimo histórico marcado; la home abre con el
   "radar" del producto del día: línea de precio dibujándose, mínimo
   histórico señalado, veredicto en una frase.

## Tokens

```css
:root {
  --fondo: #0E1513;            /* tinta verdosa casi negra */
  --superficie: #141D19;       /* tarjetas, un paso arriba del fondo */
  --tinta: #F2EFE6;            /* crema, texto principal */
  --tinta-2: #A8B5AC;          /* texto secundario, verde-gris */
  --linea: rgba(242, 239, 230, 0.14);  /* bordes y filetes */
  --acento: #C8F542;           /* lima eléctrico: mínimos y caídas */
  --alerta: #FF5C38;           /* coral: subidas / "no compres aún" */
}
```

- Espaciado: 4 / 8 / 16 / 24 / 48 px.
- Radios: pequeños (4–8 px) o cero; nada de píldoras `9999px`.
- Sombras: casi ninguna; la jerarquía se hace con color y borde, no
  con sombra suave apilada.

## Tipografía (Google Fonts, 2 familias variables, display=swap)

- **Space Grotesk** (500 / 700): titulares, UI, nombre de producto.
  Titulares con tracking -0,03em.
- **IBM Plex Mono** (400 / 600): precios, fechas, etiquetas de datos.
  Etiquetas en mayúscula con tracking +0,15em.
- Fallback de sistema si las fuentes no cargan (sin bloquear el
  render).

## El gesto: sparkline + veredicto

- **Tarjeta:** sparkline SVG del historial del producto (solo cuando
  hay observaciones reales en `price_history.json`; sin historial, no
  hay línea, nunca inventada). Punto marcado en el mínimo histórico.
  Badge "Mínimo histórico" cuando el precio actual es el mínimo;
  "Buen precio" cuando está cerca (umbral definido en el build y
  documentado).
- **Home:** radar del producto del día — el verificado con mayor caída
  frente a su mínimo histórico (si ninguno tiene historial, el
  verificado más reciente por `source_date`). Línea dibujándose con
  CSS (`stroke-dashoffset`), mínimo señalado, veredicto en una frase
  con cifras reales ("Hoy está $210 bajo su mínimo de 90 días").
- **Un solo momento de movimiento:** reveal escalonado de las
  tarjetas al cargar + el sparkline dibujándose. Nada más.
  Respetar `prefers-reduced-motion`.

## Lista de veto (ninguna dirección la rompe)

No Inter/Roboto como fuente principal; no gradiente morado-azul; no
héroe con foto de stock; no plantilla de 9 secciones; no más de 2
familias tipográficas; no más de 1 acento por vista; no badges de -%
como único contenido de la tarjeta (siempre con el sparkline o el
sello de mínimo); no contadores de urgencia falsos; no emojis en la
interfaz.

## Implementación (estático, sin frameworks pesados)

Un `main.css` con los tokens + 2 fuentes variables + HTML semántico +
JS mínimo (reveal escalonado con CSS, dibujo del sparkline SVG).
El gráfico de historial es SVG hecho a mano por tarjeta (0 KB de
librería). El build genera el SVG desde `price_history.json` con una
función pura; Gemini diseña y define los tokens que necesita, Manolo
implementa el cableado en `build.py` (ver brief v3, §6).
