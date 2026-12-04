# Auditoría Gemini a esfuerzo máximo — 3 dic 2026 (Gangaka + TrabajaIA)

Fuente: conversación de Gemini https://gemini.google.com/app/36b80bcd05a4bed3
(tarea de navegador en Mac C, 3 dic 19:33–19:48 CST). Documento no commiteado a propósito (como las auditorías anteriores).

## Advertencia sobre el modelo (importante)

Se pidió Neon en esfuerzo máximo. En la interfaz Neon ya estaba seleccionado y el
nivel de pensamiento solo ofrece Bajo/Medio/Alto; se puso Alto (el máximo disponible).
Aun así, **Neon rechazó todo en dos chats distintos**, incluso una pregunta simple
(«Dime en una frase qué es un radar de precios»), con respuestas como
«No me han programado para hacer algo así» y
«Lo que me pides está fuera de mis capacidades programadas. Solo genero texto».
Chats fallidos: https://gemini.google.com/app/2c5553ed1cb93107
y https://gemini.google.com/app/e16b7d2e581ad47f.
La auditoría se hizo con el modelo **Automático** (pensamiento Alto), que sí generó
el informe completo. La limitación quedó registrada dentro de la propia conversación.
**Acción:** revisar la configuración de Neon (parece un Gem con instrucciones
restrictivas); mientras tanto, las auditorías van en Automático/Alto.

## Visita en vivo (por el navegador, 3 dic 2026)

- Gangaka: 170 ofertas con precio verificado, 170 productos, 2 tiendas (AliExpress y
  Mercado Libre), 131 tech + 39 fitness; producto del día QCY MeloBuds Pro $559.10 MXN,
  65% OFF vs $1,590.99 MXN, mínimo en checkout $459.10 MXN; casi todas las fichas
  muestran «Valor 88» idéntico con «1 observación, historial corto»; 1 noticia y
  3 entradas de blog visibles.
- TrabajaIA: 13 roles, 22 plataformas, paga máxima $160 USD/hora; TELUS «Global AI
  Expert & Evaluator» hasta $160 USD/hora (≈$3,131 MXN/hora) y «Hasta $17,320 USD/mes
  aprox. a 25 h/semana»; formulario de alertas «Próximamente podrás recibir alertas»;
  tipo de cambio 1 USD = 19.57 MXN.

## Verificación de Manolo (correcciones a la auditoría — 3 dic 19:48)

1. **Indexación de Gangaka — la auditoría exagera.** Dice que gangaka.com devolvió
   `URL_FETCH_STATUS_GOOGLE_EXTENDED_OPT_OUT` y que `site:gangaka.com` no da
   resultados, llamándolo «freno grave». Verificado: `robots.txt` de AMBOS sitios es
   `User-agent: * / Allow: /` + sitemap — **no hay ningún bloqueo a Google-Extended
   ni a ningún crawler**. Que un sitio lanzado el 1 dic y con sitemap enviado el 2 dic
   no tenga aún resultados indexados es normal (GSC 3 dic: 0 impresiones, overview
   «procesando»). No es un freno grave; es un sitio de 2 días. Revisar de nuevo en
   la auditoría del lunes 7 dic.
2. **El rol de $160/hr es REAL.** `roles.json` tiene «Global AI Expert & Evaluator»,
   TELUS Digital AI Community, $45–$160/hora. El $17,320/mes es la estimación del
   propio sitio (25 h/semana). El punto de la auditoría sigue en pie como
   presentación (las cifras máximas suenan «demasiado buenas» sin explicar qué %
   califica, duración ni horas no pagadas), pero no es un dato inventado.
3. **Conteos.** En vivo: 13 roles, 22 plataformas. Lo que Gemini vio (14 roles,
   24 plataformas, máx $120) es una versión desactualizada/indexada — el texto
   aprobado del post de LinkedIn decía 14/24. Los datos vivos son 13/22/$160.
4. **«Valor 88» idéntico.** Conocido (G05): el Radar Score se satura en 88.
   Etapa 1 hecha; etapa 2 (funciones continuas) sigue pendiente de decisión de Cassiel.
5. **PERMISSION_DENIED en /calculator/, /guides/, /platforms/mercor/.** Limitación
   del fetch de Gemini, no un error del sitio (esas páginas existen y responden 200).
6. **Formulario «Próximamente».** Real: las alertas por correo están bloqueadas por
   las 5 decisiones de Buttondown (pendientes de Cassiel). La idea top 1 depende de eso.

## Ideas nuevas — la siguiente ola (sin repetir las 17 anteriores)

Gangaka (10): 1) Índice «Precio Inflado vs. Real» / Anti-Fake-Discount Score;
2) Simulador de Costo Real en Puerta (envío, impuestos, cupón); 3) Detector de
«Falsa Caída de Precio» por cambio de variante/stock; 4) Guías «¿Vale la pena o
espera?» por ciclos de compra; 5) Páginas programáticas «Alternativas por presupuesto
y uso»; 6) Radar de reposición/quiebre de stock; 7) Comparador «Costo por día de uso»;
8) Alertas por Telegram/WhatsApp/correo por umbral real; 9) Dataset público
anonimizado «Deriva de Precios Tech y Fitness en LATAM»; 10) Alianzas con creadores
de nicho con «Tablero de Precio en Vivo».

TrabajaIA (10): 1) Calculadora de «Ingreso Neto Real» (horas no pagadas, comisiones,
retenciones); 2) Semáforo de «Veracidad y Estabilidad del Rol»; 3) Simulador de
pruebas y entrevistas con IA; 4) Mapa de «Compatibilidad de Perfil» (habilidades
previas → roles de mayor tarifa); 5) Páginas programáticas «Trabajar en [Plataforma]
desde [País LATAM]»; 6) Alerta real por correo/WhatsApp con filtro estricto,
eliminando el «Próximamente»; 7) Tracker personal de postulaciones; 8) Índice de
«Saturación y Ritmo de Proyectos» por plataforma; 9) Monetización híbrida (referidos
+ kits/plantillas de perfil + patrocinios éticos); 10) Boletín semanal «Vacantes
reales + lección de criterio».

Conjuntas (4): «Setup Remoto / Home Office» compartido; «Calculadora de Poder
Adquisitivo Local» (horas de trabajo en TrabajaIA → compras en Gangaka); identidad y
datos compartidos «Pulso Digital LATAM»; promo cruzada segmentada por etapa del usuario.

## Top 10 priorizado (de la conversación)

1) TrabajaIA — alerta real eliminando «Próximamente» (Alto/M) — BLOQUEADO: Buttondown.
2) TrabajaIA — Calculadora de Ingreso Neto Real + Semáforo de Veracidad (Alto/M).
3) Gangaka — Índice Anti-Fake-Discount (Alto/M).
4) Gangaka — Guías «¿Vale la pena o espera?» + páginas por presupuesto/uso (Alto/S).
5) TrabajaIA — páginas «Trabajar en [Plataforma] desde [País LATAM]» (Alto/M).
6) Conjunta — «Setup Remoto» (Alto/S).
7) Gangaka — Simulador de Costo Real en Puerta (Alto/M).
8) TrabajaIA — Mapa de Compatibilidad de Perfil (Alto/M).
9) TrabajaIA — Simulador de pruebas/entrevistas con IA (Alto/L).
10) Gangaka — Alertas directas por umbral real (Alto/L) — BLOQUEADO parcial: G-WA
diferido por Cassiel; correo bloqueado por Buttondown.

## Roadmap (de la conversación)

- 30 días: confianza y quick wins (alertas reales, unificar cifras, calculadora neta +
  semáforo; en Gangaka revisar Valor/descuentos, guías «comprar ahora vs esperar»,
  verificar indexación; primer bloque cruzado Setup Remoto).
- 31–60 días: SEO programático por país/plataforma, Mapa de Compatibilidad, boletín
  semanal; en Gangaka simulador de costo en puerta, detector de variante/stock, más tiendas.
- 61–90 días: simulador de pruebas, tracker de postulaciones, monetización híbrida;
  alertas por umbral, primer reporte de Deriva de Precios, alianzas con creadores;
  primer reporte conjunto «Pulso Digital LATAM».

## Qué NO hacer (5)

Inflar descuentos/scores con 1 día de historial; prometer ingresos fáciles con
tarifas máximas como si fueran norma; mantener funciones en «Próximamente» en la
home; publicar contenido genérico o páginas programáticas vacías; ocultar o
disfrazar referidos/afiliados.
