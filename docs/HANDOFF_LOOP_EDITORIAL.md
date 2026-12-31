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

## Enfoque prioritario: Evergreen 2027 (loop diario)
Prioridad del loop diario en `docs/HANDOFF_LOOP_EDITORIAL.md`: publicar contenido **evergreen duradero para posicionar en 2027**, buscable todo el año, alternando:
- comparativas,
- «cómo funciona X»,
- trucos para ahorrar (dinero, energía, tiempo, datos, batería),
- guías de compra y mantenimiento duraderas (qué mirar, errores, para quién sí/no),
- notas especulativas **solo cuando aporten**, marcadas explícitamente como rumor/especulación y separando **Lo confirmado**, **Lo filtrado / rumoreado**, **Nuestra especulación** y **Lo que sigue sin confirmarse**.

**Reglas obligatorias por post (sin excepción):**
1. Título gancho claro, honesto y buscable en español de México; portada `1600×900` sin texto en `src/assets/blog/<slug>.jpg` usando `/tmp/make_cover.py` y fotos reales de `src/assets/productos/`.
2. Sección `## En corto` al inicio con veredicto o resumen esencial.
3. **PROHIBIDO usar tablas.**
4. Fuentes citadas y enlazadas verificadas en vivo (`2026-12-25`); no inventar datos, fechas, specs ni disponibilidad.
5. Precios omitidos salvo verificación en vivo el mismo día (`America/Mexico_City`) con fecha explícita; en guías evergreen omitir precios.
6. Cierre con un **párrafo comparativo final** (solo párrafo) con hipervínculos a productos parecidos ya existentes en `data/products.json` (`/producto/<id>/`), sin inventar afiliados ni enlaces.
7. Validación por lote: `python3 scripts/build.py --check`, actualización de este handoff, `git commit` y `git push origin master` (NO desplegar manualmente, NO tocar TrabajaIA).

## Lotes publicados

### Lote 1 — 2026-12-25 (`66d0757`)
- `como-funciona-cargador-gan-cuando-vale-la-pena-mexico-2026` — Cómo funciona un cargador GaN y cuándo sí vale la pena jubilar tu ladrillo viejo (2026)
- `hall-effect-vs-tmr-vs-potenciometro-joysticks-mexico-2026` — Joysticks Hall Effect vs TMR vs potenciómetro: qué cambia de verdad para evitar el drift (2026)
- `docs/HANDOFF_LOOP_EDITORIAL.md` — este handoff editorial

### Lote 2 — 2026-12-25 (`1d0f0f9`)
- `como-funciona-anc-hibrido-vs-pasivo-que-ruidos-no-borra-mexico-2026` — Cómo funciona el ANC híbrido vs pasivo en audífonos y qué ruidos NO puede borrar (2026)
- `como-armar-lista-espera-cazar-precio-real-mexico-2026` — Cómo armar tu lista de espera para cazar precios reales en México y no comprar por impulso (2026)

### Lote 3 — 2026-12-25 (`b2446d6`)
- `guia-power-banks-laptop-celular-watts-wh-aerolineas-mexico-2026` — Guía de power banks para laptop y celular: watts, mAh reales y la regla de 100 Wh en vuelos (2026)
- `codecs-bluetooth-sbc-aac-ldac-aptx-cuando-se-nota-mexico-2026` — Códecs Bluetooth (SBC, AAC, LDAC y aptX): cuándo SÍ se nota la diferencia y cuándo es marketing (2026)

### Lote 4 — 2026-12-25 (`2ee2d5e`)
- `lidar-vs-giroscopio-aspiradoras-robot-como-funciona-mexico-2026` — Cómo funciona la navegación LiDAR vs giroscopio en aspiradoras robot (2026)
- `guia-creatina-monohidratada-mexico-etiqueta-dosis-mitos-2026` — Creatina monohidratada en México: cómo leer la etiqueta, dosis real y qué mitos ignorar (2026)

### Lote 5 — 2026-12-25 (`097c6e2`)
- `open-ear-clip-vs-in-ear-transparencia-correr-oficina-mexico-2026` — Audífonos open-ear de clip vs in-ear con modo transparencia: cuál conviene para correr y oficina (2026)
- `guia-hub-dock-usb-c-laptop-steam-deck-4k-carga-mexico-2026` — Cómo elegir un hub o dock USB-C para laptop y Steam Deck sin perder video 4K ni carga rápida (2026)

### Lote 6 — 2026-12-25 (`f226e88`)
- `lumenes-ansi-vs-led-proyectores-portatiles-como-leer-ficha-mexico-2026` — Qué significan los lúmenes ANSI vs LED en proyectores portátiles y por qué muchos no se ven de día (2026)
- `camaras-wifi-casa-mexico-microsd-vs-nube-privacidad-guia-2026` — Cámaras de seguridad Wi-Fi para casa en México: microSD vs nube, privacidad y qué revisar antes de instalar (2026)

### Lote 7 — 2026-12-25 (`f6262c4`)
- `como-funciona-carga-inalambrica-qi2-iman-calor-eficiencia-mexico-2026` — Cómo funciona la carga inalámbrica Qi2: imanes, calor real y cuándo conviene frente a un cable USB-C (2026)
- `guia-ssd-externo-vs-caja-m2-nvme-usb-c-mexico-2026` — SSD externo armado vs caja M.2 NVMe USB-C: velocidades reales (10 vs 20 Gbps) y qué cable necesitas (2026)

### Lote 8 — 2026-12-25 (`d583ecf`)
- `como-funciona-dac-usb-c-cuando-mejora-audio-audifonos-mexico-2026` — Cómo funciona un adaptador DAC USB-C a 3.5 mm y cuándo sí mejora el sonido de tus audífonos (2026)
- `guia-smartwatch-gps-integrado-vs-gps-conectado-correr-mexico-2026` — GPS integrado vs GPS conectado al celular en smartwatches: qué cambia al salir a correr o en bici (2026)

### Lote 9 — 2026-12-25 (`2a179ef`)
- `guia-webcam-usb-vs-camara-laptop-iluminacion-microfono-home-office-2026` — Webcam USB externa vs cámara de laptop: cuándo sí mejora tus videollamadas y qué importa más que la resolución (2026)
- `guia-tv-box-streaming-vs-smart-tv-vieja-codec-av1-mexico-2026` — TV Box externo vs cambiar de televisión: cómo revivir una pantalla vieja y qué revisar en HDMI y códecs (2026)

### Lote 10 — 2026-12-25 (`95083cc`)
- `ipx7-vs-ip67-bocinas-bluetooth-alberca-playa-mexico-2026` — Qué significan IPX7 vs IP67 en bocinas Bluetooth portátiles (y cuándo NO meterlas a la alberca) (2026)
- `como-funcionan-localizadores-bluetooth-tag-vs-gps-limites-mexico-2026` — Cómo funcionan los localizadores Bluetooth tipo tag y qué límites tienen frente a un GPS real (2026)

### Lote 11 — 2026-12-25 (`288842c`)
- `guia-cargador-auto-alta-potencia-laptop-celular-usb-pd-mexico-2026` — Cómo elegir un cargador de auto de alta potencia para laptop y celular sin dañar la batería (2026)
- `adaptador-wifi-6-usb-laptop-vieja-cuando-mejora-mexico-2026` — Adaptador WiFi 6 USB para laptop vieja: cuándo sí mejora tu internet y cuándo el límite es tu módem (2026)

### Lote 12 — 2026-12-25 (`873fe2c`)
- `tablet-estudiar-leer-vs-laptop-ligera-cuando-alcanza-mexico-2026` — Tablet para estudiar y leer vs laptop ligera: cuándo sí alcanza una tablet y cuándo te va a frenar (2026)
- `proteina-whey-vs-vegetal-mexico-etiqueta-digestibilidad-guia-2026` — Proteína whey vs vegetal en México: qué revisar en la etiqueta antes de comprar (2026)

### Lote 13 — 2026-12-25 (`5567c3a`)
- `guia-brazo-soporte-monitor-vesa-grosor-escritorio-mexico-2026` — Cómo elegir un brazo o soporte para monitor sin dañar tu escritorio: VESA, peso y grosor de tabla (2026)
- `teclado-mecanico-75-vs-tkl-vs-completo-oficina-gaming-mexico-2026` — Teclado mecánico 75% vs TKL vs completo: qué formato conviene para oficina y gaming (2026)

### Lote 14 — 2026-12-25 (`c9e25a7`)
- `freidora-aire-vs-horno-electrico-compacto-consumo-luz-mexico-2026` — Cómo funciona una freidora de aire vs horno eléctrico compacto: qué sí ahorra luz y tiempo (2026)
- `consolas-retro-portatiles-linux-vs-android-emuladores-mexico-2026` — Consolas retro portátiles Linux vs Android: qué diferencia real hay al jugar emuladores (2026)

### Lote 15 — 2026-12-25 (`fe1b917`)
- `iem-cable-vs-audifonos-bluetooth-cuando-conviene-cable-mexico-2026` — Audífonos IEM con cable vs Bluetooth: cuándo sigue ganando el cable en sonido, latencia y durabilidad (2026)
- `kettlebell-vs-mancuernas-casa-espacio-progresion-mexico-2026` — Kettlebell vs mancuernas para entrenar en casa: espacio, ejercicios y cómo empezar sin lesionarte (2026)

### Lote 16 — 2026-12-25 (`1ae86c5`)
- `audifonos-abiertos-vs-cerrados-estudio-casa-hifiman-sony-mexico-2026` — Audífonos abiertos vs cerrados para música en casa: escenario sonoro, fugas y cuál conviene (2026)
- `alexa-bocina-inteligente-vs-bocina-bluetooth-casa-mexico-2026` — Bocina inteligente con asistente vs bocina Bluetooth portátil: privacidad, rutinas y cuál encaja en tu cuarto (2026)

### Lote 17 — 2026-12-25 (`0b8ee7e`)
- `fire-tv-stick-vs-tv-box-streaming-cual-conviene-mexico-2026` — Stick HDMI vs TV Box de escritorio para streaming: puertos, calor y estabilidad Wi-Fi (2026)
- `consola-portatil-hibrida-vs-consola-sobremesa-tv-mexico-2026` — Consola híbrida portátil vs consola de sobremesa: qué cambia en catálogo, espacio y cómo juegas en casa (2026)

### Lote 18 — 2026-12-25 (`e231f9c`)
- `celular-gama-alta-vs-gama-media-alta-camara-bateria-mexico-2026` — Celular gama alta vs gama media-alta en México: en qué SÍ se nota el salto y dónde pagas de más (2026)
- `reloj-deportivo-garmin-vs-smartwatch-urbano-bateria-metricas-mexico-2026` — Reloj deportivo dedicado vs smartwatch urbano: métricas de entrenamiento, batería real y qué revisar (2026)

### Lote 19 — 2026-12-25 (`1ab9bda`)
- `hub-usb-3-interruptores-vs-hub-pasivo-energia-externa-mexico-2026` — Hub USB 3.0 con interruptores individuales vs hub pasivo: cuándo necesitas energía dedicada (2026)
- `cargador-gan-pantalla-inteligente-vs-compacto-utilidad-real-mexico-2026` — Cargador GaN con pantalla inteligente vs compacto: cuándo sí sirve ver los watts en tiempo real (2026)

### Lote 20 — 2026-12-25 (`bbc6c4d`)
- `bocina-bluetooth-power-bank-vs-ultracompacta-viaje-mexico-2026` — Bocina Bluetooth con función power bank vs ultracompacta: peso, autonomía y cuál llevar de viaje (2026)
- `audio-bluetooth-multipunto-conectar-laptop-celular-mexico-2026` — Audio Bluetooth multipunto: cómo conectar laptop y celular a la vez sin pelear con el menú (2026)

### Lote 21 — 2026-12-25 (`40fe10e`)
- `audifonos-over-ear-vs-on-ear-comodidad-lentes-calor-mexico-2026` — Audífonos over-ear vs on-ear: qué cambia en comodidad si usas lentes o vives en clima caluroso (2026)
- `pulsera-inteligente-vs-reloj-basico-sueno-pasos-mexico-2026` — Pulsera inteligente vs reloj básico para medir sueño y pasos: comodidad al dormir y precisión real (2026)

### Lote 22 — 2026-12-25 (`3c66f55`)
- `licuadora-personal-vs-licuadora-tradicional-cocina-chica-mexico-2026` — Licuadora personal vs licuadora tradicional: limpieza, potencia real y cuándo sí sustituye a la grande (2026)
- `celular-economico-4g-vs-gama-media-almacenamiento-ram-mexico-2026` — Celular económico en México: por qué la RAM y el almacenamiento importan más que los megapíxeles (2026)

### Lote 23 — 2026-12-25 (`3eb7e78`)
- `como-cuidar-bateria-laptop-celular-ciclos-calor-carga-80-mexico-2026` — Cómo cuidar la batería de tu laptop y celular: calor, ciclos reales y si sirve limitar la carga al 80% (2026)
- `guia-audifonos-in-ear-economicos-puntas-silicon-ajuste-mexico-2026` — Por qué tus audífonos in-ear se caen o suenan sin graves: guía rápida de puntas de silicón y ajuste (2026)

### Lote 24 — 2026-12-25 (`9ee69c7`)
- `control-bluetooth-vs-dongle-2-4ghz-latencia-pc-switch-mexico-2026` — Control inalámbrico por Bluetooth vs dongle 2.4 GHz: latencia real, polling rate y estabilidad en PC (2026)
- `trucos-ahorrar-envio-gratis-aliexpress-mercado-libre-mexico-2026` — Cómo aprovechar envíos gratis y consolidados en México sin comprar relleno innecesario (2026)

### Lote 25 — 2026-12-25 (`0277153`)
- `audifonos-anc-vs-aislamiento-oficina-abierta-llamadas-mexico-2026` — Audífonos con ANC vs aislamiento pasivo para oficina abierta: llamadas, voces y qué esperar (2026)
- `cargador-65w-vs-100w-laptop-trabajo-cuando-sobra-potencia-mexico-2026` — Cargador de 65W vs 100W para laptop de trabajo: cuándo sobra potencia y cuándo te quedas corto (2026)

### Lote 26 — 2026-12-25 (`6f276fb`)
- `como-leer-potencia-succion-pa-aspiradora-robot-cepillo-trapeador-mexico-2026` — Cómo leer la potencia real de una aspiradora robot: por qué los pascales (Pa) no lo son todo (2026)
- `pantalla-amoled-vs-tft-smartwatch-sol-bateria-mexico-2026` — Pantalla AMOLED vs TFT en smartwatches: visibilidad bajo el sol en México e impacto en batería (2026)

### Lote 27 — 2026-12-25 (`2f04605`)
- `como-elegir-audifonos-correr-gimnasio-ipx4-ipx5-sudor-mexico-2026` — Cómo elegir audífonos para correr o gimnasio: resistencia al sudor (IPX4/IPX5), agarre y limpieza (2026)
- `hub-usb-c-4k30hz-vs-4k60hz-diferencia-practica-monitor-mexico-2026` — HDMI 4K a 30 Hz vs 60 Hz en hubs USB-C: por qué el mouse se siente lento y cuándo sí alcanza 30 Hz (2026)

### Lote 28 — 2026-12-25 (`eb41bc6`)
- `audifonos-open-ear-segunda-generacion-llamadas-viento-mexico-2026` — Audífonos open-ear en la calle: cómo manejan el viento, las llamadas y la fuga de sonido (2026)
- `reloj-inteligente-pantalla-cuadrada-vs-redonda-notificaciones-mexico-2026` — Smartwatch cuadrado vs redondo: cuál lee mejor mensajes de WhatsApp y mapas al entrenar (2026)

### Lote 29 — 2026-12-25 (`1bae32d`)
- `audifonos-economicos-bluetooth-latencia-juegos-modo-juego-mexico-2026` — Modo juego (baja latencia) en audífonos Bluetooth: qué mejora de verdad en celular y qué no (2026)
- `trucos-cuidar-cables-usb-c-conectores-durar-anos-mexico-2026` — Cómo hacer que tus cables y cargadores USB-C duren años: dobleces, polvo en el puerto y potencia (2026)

### Lote 30 — 2026-12-25 (`7f33b18`)
- `guia-elegir-diadema-anc-viajes-avion-autobus-plegable-mexico-2026` — Cómo elegir diadema con ANC para viajes en avión y autobús: estuche, plegado y cable auxiliar (2026)
- `como-limpiar-audifonos-in-ear-diadema-sin-danar-malla-mexico-2026` — Cómo limpiar tus audífonos in-ear y de diadema sin dañar la malla ni las almohadillas (2026)

### Lote 31 — 2026-12-25 (`63ef7df`)
- `como-diferenciar-cargador-seguro-vs-generico-riesgoso-mexico-2026` — Cómo diferenciar un cargador USB-C seguro de uno genérico riesgoso en México (2026)
- `correa-silicon-vs-nylon-vs-acero-smartwatch-clima-ejercicio-mexico-2026` — Correa de silicón vs nylon vs acero para tu smartwatch: cuál conviene según clima y ejercicio (2026)

### Lote 32 — 2026-12-25 (`cbb3e79`)
- `como-evitar-compras-repetidas-inventario-gadgets-ofertas-mexico-2026` — Cómo evitar compras repetidas en casa usando un inventario simple de gadgets antes de ofertas (2026)
- `que-revisar-garantia-electronicos-mexico-vs-importados-guia-2026` — Qué revisar en la garantía y devolución de audífonos y tech comprados en México vs importados (2026)

### Lote 33 — 2026-12-25 (`6f502b5`)
- `como-funciona-cancelacion-ruido-microfono-enc-llamadas-juntas-mexico-2026` — Qué es el ENC en micrófonos de audífonos y cómo mejora tus llamadas en la calle (2026)
- `guia-proteger-pantalla-consola-portatil-tablet-mica-vidrio-mexico-2026` — Mica de vidrio templado vs mate antirreflejo en consola portátil y tablet: cuándo conviene cada una (2026)

### Lote 34 — 2026-12-25 (`50919ba`)
- `como-funciona-usb-c-power-delivery-pps-carga-rapida-segura-mexico-2026` — Qué es PPS en cargadores USB-C PD y por qué algunos teléfonos cargan más fresco con él (2026)
- `guia-elegir-microfono-usb-home-office-podcast-dinamico-condensador-2026` — Micrófono USB de condensador vs dinámico para home office: ruido de cuarto y posición correcta (2026)

### Lote 35 — 2026-12-25 (`0e3fbfd`)
- `como-usar-dos-monitores-laptop-escritorio-orden-productividad-mexico-2026` — Cómo conectar dos monitores a tu laptop sin enredos: hubs, cables HDMI/DisplayPort y ergonomía (2026)
- `cuando-conviene-cambiar-bateria-vs-comprar-power-bank-celular-mexico-2026` — Batería desgastada en tu celular: cuándo conviene cambiarla y cuándo basta un power bank (2026)

### Lote 36 — 2026-12-25 (`6de354f`)
- `como-configurar-camara-wifi-zonas-deteccion-evitar-falsas-alertas-2026` — Cómo configurar zonas de detección en cámaras Wi-Fi para evitar falsas alertas todo el día (2026)
- `guia-sonido-espacial-audio-360-audifonos-cuando-activarlo-mexico-2026` — Audio espacial y 360 en audífonos: cuándo suma en películas y cuándo arruina tu música (2026)

### Lote 37 — 2026-12-25 (`da2688d`)
- `ssd-rapido-vs-mas-ram-laptop-vieja-que-actualizar-primero-mexico-2026` — Cómo saber si necesitas un SSD más rápido vs más RAM en una laptop vieja (2026)
- `brillo-proyector-recamara-vs-sala-distancia-pared-mexico-2026` — Cómo elegir el brillo y distancia correctos en proyectores para recámara vs sala (2026)

### Lote 38 — 2026-12-25 (`cf566ef`)
- `audifonos-segunda-mano-reacondicionados-higiene-bateria-mexico-2026` — Qué revisar al comprar audífonos de segunda mano o reacondicionados: higiene, batería y almohadillas (2026)
- `como-organizar-cables-escritorio-15-minutos-sin-gastar-mas-mexico-2026` — Cómo organizar cables de escritorio en 15 minutos sin gastar de más (2026)

### Lote 39 — 2026-12-25 (`67985d9`)
- `como-elegir-funda-estuche-rigido-audifonos-consolas-viaje-mexico-2026` — Cómo proteger audífonos y consolas portátiles en la mochila: estuches rígidos vs bolsas de tela (2026)
- `cuando-conviene-bocina-estereo-par-tws-vs-una-grande-mexico-2026` — Dos bocinas Bluetooth en estéreo (TWS) vs una sola bocina grande: qué suena mejor en casa o patio (2026)

### Lote 40 — 2026-12-25 (`fbddcab`)
- `como-funciona-carga-rapida-celular-calor-mitos-noche-mexico-2026` — Carga rápida de 30W a 100W en celulares: qué pasa con el calor y si conviene cargarlo de noche (2026)
- `guia-mantenimiento-aspiradora-robot-filtros-cepillos-sensores-mexico-2026` — Mantenimiento básico de tu aspiradora robot: cuándo limpiar sensores, cepillos y filtro HEPA (2026)

### Lote 41 — 2026-12-25 (`449ec2d`)
- `como-elegir-control-movil-telescopico-vs-bluetooth-clip-mexico-2026` — Control telescópico USB-C/Bluetooth vs clip para celular: peso, funda y comodidad al jugar (2026)
- `como-aprovechar-modo-pc-tablet-android-teclado-mouse-mexico-2026` — Cómo usar tu tablet Android con teclado y mouse para estudiar o viajar ligero (2026)

### Lote 42 — 2026-12-25 (`ff85dd1`)
- `que-revisar-antes-comprar-smartwatch-regalo-compatibilidad-ios-android-2026` — Qué revisar antes de regalar un smartwatch en México: compatibilidad iOS/Android, tamaño y app (2026)
- `trucos-reducir-ruido-escritorio-home-office-microfono-teclado-mexico-2026` — Trucos baratos para reducir el ruido de tu teclado y cuarto en juntas de home office (2026)

### Lote 43 — 2026-12-25 (`b0b0078`)
- `audifonos-ninos-jovenes-limite-volumen-85db-comodidad-mexico-2026` — Cómo elegir audífonos para niños o jóvenes: límite de volumen de 85 dB, peso y comodidad (2026)
- `checklist-mochila-tech-viaje-cables-adaptadores-vuelo-mexico-2026` — Checklist para preparar tu mochila tech de viaje sin olvidar cables ni adaptadores (2026)

### Lote 44 — 2026-12-25 (`273b559`)
- `hub-usb-c-ethernet-gigabit-vs-wifi-6-home-office-mexico-2026` — Ethernet Gigabit por hub USB-C vs adaptador WiFi 6: cuál da videollamadas más estables en casa (2026)
- `como-evitar-sobrecalentamiento-laptop-cerrada-dock-clamshell-mexico-2026` — Cómo evitar sobrecalentamiento al usar tu laptop cerrada con dock (clamshell mode) (2026)

### Lote 45 — 2026-12-25 (`c0e062f`)
- `como-elegir-calibracion-ecualizador-audifonos-app-sin-distorsion-mexico-2026` — Cómo ecualizar tus audífonos desde la app sin arruinar los bajos ni saturar las voces (2026)
- `que-revisar-antes-comprar-aspiradora-robot-casas-dos-pisos-alfombras-2026` — Aspiradora robot en casa de dos pisos o con alfombras: mapas múltiples, umbrales y qué revisar (2026)

### Lote 46 — 2026-12-25 (`d984590`)
- `trucos-prolongar-bateria-smartwatch-notificaciones-brillo-gps-mexico-2026` — 5 ajustes simples para duplicar los días de batería de tu smartwatch (2026)
- `como-conectar-audifonos-bluetooth-tv-consola-latencia-adaptador-2026` — Cómo conectar audífonos Bluetooth a tu tele o consola sin que el sonido llegue tarde (2026)

### Lote 47 — 2026-12-25 (`cc523a6`)
- `cuando-conviene-cambiar-cargador-viejo-silicio-por-estacion-escritorio-2026` — Señales claras de que tu extensión llena de cargadores necesita una estación GaN fija (2026)
- `guia-iluminacion-escritorio-videollamadas-cansancio-visual-mexico-2026` — Cómo acomodar la luz de tu escritorio para verte mejor en cámara y cansar menos la vista (2026)

### Lote 48 — 2026-12-25 (`1144535`)
- `como-elegir-bocina-portatil-departamento-chico-sin-molestar-vecinos-2026` — Cómo elegir y colocar una bocina Bluetooth en departamento chico para buen sonido sin vibrar paredes (2026)
- `guia-respaldo-fotos-celular-ssd-externo-nube-regla-3-2-1-mexico-2026` — Cómo respaldar las fotos de tu celular y laptop con la regla 3-2-1 sin pagar nubes enormes (2026)

### Lote 49 — 2026-12-25 (`28daa7c`)
- `ergonomia-escritorio-altura-silla-tapete-dolor-muneca-teclado-2026` — Cómo elegir tapete y altura de silla para no terminar con dolor de muñeca al usar teclado (2026)
- `interferencias-bluetooth-casa-paredes-microondas-wifi-24ghz-2026` — Cómo evitar perder señal Bluetooth en casa con paredes gruesas o microondas (2026)

### Lote 50 — 2026-12-25 (`b9d7e77`)
- `consumo-electrico-real-setup-home-office-cargadores-gan-mexico-2026` — Cómo revisar el consumo eléctrico real de tu setup home office y evitar sobrecargar contactos (2026)
- `regalos-tech-utiles-segun-rutina-oficina-gym-viaje-mexico-2026` — Cómo elegir regalos tech útiles según la rutina diaria: oficina, gimnasio y viajes (2026)

### Lote 51 — 2026-12-25 (`0aa5392`)
- `como-funciona-modo-transparencia-audifonos-microfonos-seguridad-2026` — Cómo funciona el modo transparencia en audífonos y cuándo NO reemplaza quitártelos (2026)
- `guia-calibrar-joysticks-deadzone-control-pc-switch-mexico-2026` — Qué es la zona muerta (deadzone) en un control y cómo calibrarla en PC o Switch (2026)

### Lote 52 — 2026-12-25 (`aae398b`)
- `que-revisar-antes-comprar-power-bank-vuelos-internacionales-wh-2026` — Qué revisar en la etiqueta de tu power bank antes de pasar seguridad en el aeropuerto (2026)
- `como-elegir-audifonos-dormir-de-lado-comodidad-ruido-mexico-2026` — Audífonos para dormir de lado o viajar en camión nocturno: tamaño, presión y cuidado del oído (2026)

### Lote 53 — 2026-12-25
- `cuando-conviene-cambiar-cable-hdmi-4k-60hz-hdr-tv-box-consola-2026` — Cuándo un cable HDMI viejo limita tu TV Box o consola 4K y cómo saber cuál comprar (2026)
- `como-usar-smartwatch-medir-zonas-frecuencia-cardiaca-correr-2026` — Cómo leer las zonas de frecuencia cardiaca en tu smartwatch para correr sin agotarte de más (2026)

### Lote 54 — 2026-12-25 (`c6ef09e`)
- `guia-almacenamiento-consolas-portatiles-microsd-velocidad-a2-2026` — Cómo elegir tarjeta microSD para consola portátil o cámara Wi-Fi: qué significan U3, V30 y A2 (2026)
- `como-evitar-que-tu-robot-aspirador-se-atore-cables-tapetes-casa-2026` — 5 cambios rápidos en tu casa para que la aspiradora robot nunca se atore ni pida rescate (2026)

### Lote 55 — 2026-12-25 (`4b7be24`)
- `cable-usb-c-60w-vs-100w-vs-240w-epr-cargador-gan-mexico-2026` — Cómo elegir el cable USB-C correcto (60W vs 100W vs 240W EPR) para no frenar tu cargador GaN (2026)
- `privacidad-notificaciones-reloj-inteligente-mensajes-oficina-2026` — Cómo usar tu reloj inteligente sin perder privacidad en notificaciones de WhatsApp y banco (2026)

### Lote 56 — 2026-12-25 (`6ed9244`)
- `como-elegir-control-retro-juegos-2d-dpad-cruceta-switch-pc-2026` — Qué revisar en la cruceta (D-pad) de un control para juegos 2D, plataformas y pelea (2026)
- `cuando-conviene-cambiar-almohadillas-audifonos-diadema-sonido-anc-2026` — Cuándo cambiar las almohadillas de tus audífonos de diadema: cómo afectan al ANC y a los bajos (2026)

### Lote 57 — 2026-12-25 (`ca3a6c5`)
- `como-ahorrar-espacio-cocina-chica-electrodomesticos-compactos-2026` — Electrodomésticos compactos para cocina chica en México: qué sí se usa a diario y qué estorba (2026)
- `guia-suplementos-basicos-gimnasio-principiantes-creatina-proteina-2026` — Suplementos básicos para empezar el gimnasio en México: qué tiene respaldo y qué puedes ignorar (2026)

### Lote 58 — 2026-12-25 (`4d88681`)
- `como-mejorar-audio-laptop-sin-bocinas-grandes-dac-iem-diadema-2026` — Cómo mejorar el sonido de tu laptop en escritorio sin ocupar espacio con bocinas grandes (2026)
- `que-revisar-antes-comprar-tablet-ninos-control-parental-funda-2026` — Qué revisar antes de comprar una tablet para niños o estudiantes: control parental, funda y pantalla (2026)

### Lote 59 — 2026-12-25
- `como-preparar-sala-cine-casero-proyector-portatil-bocina-bluetooth-2026` — Cómo armar una noche de cine con proyector portátil y bocina Bluetooth sin desfase de audio (2026)
- `como-elegir-hub-usb-c-macbook-windows-puertos-esenciales-mexico-2026` — Qué puertos sí necesitas en un hub USB-C para MacBook o laptop Windows en 2026

### Lote 60 — 2026-12-25 (`f67efea`)
- `guia-seguridad-basica-smart-home-contrasenas-red-invitados-mexico-2026` — Seguridad básica para tu hogar inteligente: red de invitados Wi-Fi, 2FA y actualizaciones (2026)
- `como-elegir-audifonos-llamadas-trabajo-remoto-microfono-autonomia-2026` — Cómo elegir audífonos para trabajo remoto de 8 horas: comodidad, multipunto y micrófono claro (2026)

### Lote 61 — 2026-12-25 (`8850d8c`)
- `control-inalambrico-base-carga-vs-cable-usb-c-pc-xbox-mexico-2026` — Control inalámbrico con base de carga vs cable USB-C: comodidad diaria y cero batería muerta (2026)
- `cargador-escritorio-compartido-pareja-cuarto-reparto-watts-2026` — Qué revisar al elegir un cargador de escritorio para compartir en pareja o cuarto (2026)

### Lote 62 — 2026-12-25 (`f37d5ee`)
- `como-elegir-audifonos-podcasts-audiolibros-voces-claras-mexico-2026` — Qué buscar en unos audífonos si escuchas sobre todo podcasts y audiolibros (2026)
- `cuando-conviene-dock-steam-deck-9-en-1-vs-6-en-1-tv-monitor-2026` — Dock 6-en-1 vs 9-en-1 para Steam Deck y portátiles PC: qué puertos sí valen la diferencia (2026)

### Lote 63 — 2026-12-25 (`bad4c7c`)
- `como-configurar-horarios-aspiradora-robot-sin-molestar-home-office-2026` — Cómo programar horarios y modos silenciosos en tu aspiradora robot si trabajas desde casa (2026)
- `como-elegir-smartwatch-bateria-larga-sin-cargar-cada-noche-2026` — Por qué muchos usuarios prefieren un smartwatch de 7 a 14 días de batería frente a uno de carga diaria (2026)

### Lote 64 — 2026-12-25
- `que-revisar-en-ficha-tecnica-audifonos-bluetooth-version-53-54-2026` — Bluetooth 5.3 vs 5.4 en audífonos: qué cambia de verdad en consumo y estabilidad (2026)
- `como-cuidar-pantalla-amoled-smartwatch-celular-evitar-burn-in-2026` — Cómo evitar marcas fijas (burn-in) en pantallas AMOLED de relojes y celulares (2026)

### Lote 65 — 2026-12-25 (`15ae4e4`)
- `guia-entrenamiento-fuerza-casa-espacio-minimo-equipo-esencial-2026` — Equipo mínimo para entrenar fuerza en un departamento chico en México sin llenar la sala (2026)
- `como-elegir-power-bank-emergencias-apagones-casa-mexico-2026` — Qué power bank tener cargado en casa para apagones, tormentas o trabajo remoto de emergencia (2026)

### Lote 66 — 2026-12-25 (`eaf7b22`)
- `como-elegir-bocina-bluetooth-regadera-bano-humedad-vapor-mexico-2026` — Bocina Bluetooth para la regadera o baño: por qué el vapor caliente es distinto a una salpicadura (2026)
- `como-revisar-compatibilidad-control-android-iphone-cloud-gaming-2026` — Cómo confirmar si tu control sirve para Xbox Cloud Gaming, GeForce NOW y juegos móviles (2026)

### Lote 67 — 2026-12-25 (`7618191`)
- `primer-reloj-deportivo-sin-pagar-funciones-avanzadas-mexico-2026` — Cómo elegir el primer reloj deportivo sin pagar funciones avanzadas que no usas (2026)
- `cargador-pared-viaje-dos-equipos-sin-bloquear-contactos-mexico-2026` — Qué revisar al elegir un cargador de pared de viaje para dos equipos sin bloquear contactos (2026)

### Lote 68 — 2026-12-25 (`9006aab`)
- `como-usar-hub-usb-c-tablet-android-presentar-pasar-archivos-2026` — Cómo usar un hub USB-C en tablet Android para presentar en proyector o pasar archivos (2026)
- `microfono-escritorio-vs-microfono-audifonos-juntas-home-office-2026` — Cuándo sí conviene un micrófono de escritorio vs el micrófono de tus audífonos (2026)

### Lote 69 — 2026-12-25 (`eb0fa76`)
- `como-elegir-teclado-mecanico-silencioso-oficina-switches-lineales-2026` — Cómo elegir un teclado mecánico para oficina sin volver locos a tus compañeros (2026)
- `como-proteger-camara-wifi-cortes-luz-internet-casa-mexico-2026` — Qué pasa con tu cámara Wi-Fi cuando se va la luz o el internet y cómo minimizar puntos ciegos (2026)

### Lote 70 — 2026-12-25 (`51e6391`)
- `como-combinar-creatina-proteina-rutina-diaria-sin-complicarse-2026` — Cómo combinar creatina y proteína en tu rutina diaria sin horarios complicados (2026)
- `que-revisar-antes-comprar-bocina-portatil-reuniones-jardin-2026` — Qué revisar antes de comprar una bocina portátil para reuniones en jardín o terraza (2026)

### Lote 71 — 2026-12-25 (`212c273`)
- `como-evitar-fatiga-auditiva-diadema-trabajo-estudio-diario-2026` — Cómo evitar fatiga auditiva y calor al usar diadema todos los días en trabajo o estudio (2026)
- `como-elegir-adaptador-bluetooth-usb-pc-escritorio-sin-antena-2026` — Cómo conectar audífonos y controles inalámbricos a una PC de escritorio sin Bluetooth ni Wi-Fi (2026)

### Lote 72 — 2026-12-25 (`ba8cca2`)
- `como-preparar-celular-viejo-como-reproductor-musica-audio-casa-2026` — Cómo reciclar un celular viejo como reproductor de música dedicado en casa con DAC USB-C (2026)
- `como-ahorrar-bateria-consola-portatil-viajes-largos-brillo-avion-2026` — 4 ajustes rápidos para estirar la batería de tu consola portátil en vuelos y viajes en camión (2026)

### Lote 73 — 2026-12-25 (`7dcec7e`)
- `cargador-inalambrico-qi2-calor-como-corregirlo-mexico-2026` — Cómo saber si tu cargador inalámbrico Qi2 se está calentando de más y cómo corregirlo (2026)
- `aspiradora-robot-mascotas-pelo-largo-cepillo-filtro-mexico-2026` — Qué revisar al elegir una aspiradora robot para casa con perros o gatos de pelo largo (2026)

### Lote 74 — 2026-12-25 (`f84aa9b`)
- `kit-basico-streaming-youtube-twitch-webcam-microfono-mexico-2026` — Cómo armar un kit básico de streaming para empezar en YouTube o Twitch sin gastar de más (2026)
- `puerto-usb-c-laptop-video-carga-rapida-simbolos-mexico-2026` — Cómo saber qué puerto USB-C de tu laptop sí da video y carga rápida al mismo tiempo (2026)

### Lote 75 — 2026-12-25 (`97afcd7`)
- `como-elegir-audifonos-viajes-carretera-autobus-ruido-motor-2026` — Cómo elegir audífonos para viajes largos en carretera y autobús en México (2026)
- `como-elegir-smartwatch-nadar-alberca-5atm-ip68-diferencia-2026` — 5 ATM vs IP68 en smartwatches: cuál sí resiste nadar en alberca y cuál solo aguanta lluvia (2026)

### Lote 76 — 2026-12-25 (`c0676a6`)
- `como-guardar-cables-cargadores-viaje-sin-enredos-estuche-2026` — Cómo empacar cargadores, power bank y cables en tu maleta de mano sin enredos (2026)
- `cuando-conviene-bocina-inteligente-cocina-temporizadores-recetas-2026` — Cómo sacarle provecho a una bocina inteligente en la cocina: temporizadores, listas y música sin tocar nada (2026)

### Lote 77 — 2026-12-25 (`015a360`)
- `como-elegir-control-pc-multijugador-local-amigos-casa-2026` — Qué revisar al comprar controles extra para jugar multijugador local en casa en PC o Switch (2026)
- `como-preparar-escritorio-minimalista-pocos-cables-home-office-2026` — Tres piezas clave para pasar de un escritorio lleno de cables a un espacio limpio y funcional (2026)

### Lote 78 — 2026-12-25 (`4a1ae0c`)
- `como-elegir-audifonos-estudiar-biblioteca-aislamiento-sin-fugas-2026` — Audífonos para estudiar en biblioteca o cafetería: cero fugas de sonido y comodidad por horas (2026)
- `como-revisar-salud-ssd-externo-evitar-perder-archivos-mexico-2026` — Señales tempranas de que tu SSD externo necesita respaldo urgente y cómo cuidarlo (2026)

### Lote 79 — 2026-12-25 (`14ac6ac`)
- `primer-reloj-gps-integrado-entrenar-sin-celular-mexico-2026` — Cómo elegir tu primer reloj con GPS integrado para entrenar sin celular en México (2026)
- `organizar-cables-usb-c-por-potencia-60w-100w-evitar-compras-2026` — Cómo organizar tus cables USB-C por potencia (60W vs 100W) para no comprar repetidos (2026)

### Lote 80 — 2026-12-25 (`2edd838`)
- `como-cuidar-puntas-bisagras-estuche-audifonos-durar-mas-2026` — Cómo cuidar las puntas, bisagras y estuche de tus audífonos para que duren más de dos años (2026)
- `camara-wifi-vigilar-mascota-mientras-trabajas-audio-bidireccional-2026` — Qué revisar al elegir una cámara Wi-Fi para vigilar a tu mascota mientras trabajas (2026)

### Lote 81 — 2026-12-25 (`1ddcb8d`)
- `como-elegir-power-bank-compacto-vs-alta-capacidad-mochila-diaria-2026` — Power bank compacto vs alta capacidad: cuál sí conviene cargar en tu mochila diaria (2026)
- `cuando-conviene-cambiar-funda-tablet-teclado-integrado-vs-externo-2026` — Funda con teclado integrado vs teclado Bluetooth aparte para tablet: cuál conviene más (2026)

### Lote 82 — 2026-12-25 (`0e036be`)
- `como-ajustar-altura-camara-web-monitores-dobles-videollamadas-2026` — Cómo ajustar la altura de tu cámara web con monitores dobles para videollamadas (2026)
- `como-elegir-audifonos-open-ear-ciclismo-caminata-urbana-mexico-2026` — Audífonos open-ear para ciclismo y caminata urbana: qué revisar antes de comprar (2026)

### Lote 83 — 2026-12-25 (`6c6a769`)
- `como-evitar-que-tu-smartwatch-mida-mal-pasos-calorias-consejos-2026` — Cómo evitar que tu smartwatch mida mal pasos y calorías: ajustes clave (2026)
- `como-elegir-cargador-auto-viajes-familiares-multiples-puertos-2026` — Cómo elegir un cargador de auto para viajes familiares con varios celulares (2026)

### Lote 84 (noticias especulativas) — 2026-12-25 (`d35a3a1`)
- `retroid-pocket-flip-3-oled-6-pulgadas-120hz-qcs8550-2026` — Retroid Pocket Flip 3: confirman pantalla OLED de 6 pulgadas a 120 Hz y chip QCS8550 (2026)
- `dualsense-cfi-zct3-fcc-rumor-joysticks-tmr-ps5-2026` — Nuevo mando DualSense CFI-ZCT3 aparece en la FCC: qué se sabe y qué es solo rumor (2026)

### Lote 85 (noticias especulativas) — 2026-12-25 (`e08dea2`)
- `samsung-magnet-wireless-charger-trio-25w-qi2-2-filtrado-2026` — Samsung Magnet Wireless Charger Trio de 25 W: qué se filtró y qué falta confirmar (2026)
- `casio-g-shock-frogman-gwf-300-filtrado-mip-300m-2026` — Se filtra el Casio G-Shock Frogman GWF-300: pantalla MIP y 300 metros bajo el agua (2026)

### Lote 86 (noticias especulativas) — 2026-12-25 (`fa8a35e`)
- `samsung-galaxy-watch-microled-prototipo-6000-nits-2026` — Samsung prueba pantallas microLED de 6,000 nits para futuros Galaxy Watch: qué tan cerca está (2026)
- `android-18-mejoras-consolas-portatiles-controles-dead-zone-2026` — Android 18 prepara ajustes nativos de zona muerta y sensibilidad para controles y portátiles (2026)

### Lote 87 (noticias especulativas) — 2026-12-25 (`014eae9`)
- `samsung-galaxy-watch-10-ultra-3-posible-5g-gsma-2026` — Samsung Galaxy Watch 10 o Watch Ultra 3 aparecen en registros con posible 5G: qué se sabe (2026)
- `lenovo-legion-go-2-refresh-arc-g3-extreme-tmr-2026` — Lenovo Legion Go 2 refresh filtrado: Intel Arc G3 Extreme, Thunderbolt 4 y joysticks TMR (2026)

### Lote 88 (noticias especulativas) — 2026-12-25 (`609b310`)
- `oneplus-cargador-multipuerto-plegable-140w-rumor-2026` — OnePlus adelanta un nuevo cargador multipuerto plegable: rumor de 140 W y qué falta saber (2026)
- `casio-g-shock-rangeman-gpr-h1000r-1a3-mip-gps-filtrado-2026` — Se filtra el nuevo Casio G-Shock Rangeman GPR-H1000R-1A3: pantalla MIP, GPS y tono verde oliva (2026)

### Lote 89 (noticias especulativas) — 2026-12-25 (`363754b`)
- `8bitdo-control-abxy-intercambiable-ces-2027-rumor-2026` — 8BitDo adelanta un control con botones ABXY intercambiables previo a CES 2027 (2026)
- `gamesir-kaleid-2-8k-pc-ces-2027-sin-xbox-rumor-2026` — GameSir Kaleid 2 8K PC llegará a CES 2027: carcasa transparente y dudas sobre soporte Xbox (2026)

### Lote 90 (noticias especulativas) — 2026-12-25 (`e16b6e3`)
- `gamesir-g7-ultra-cuatro-botones-traseros-rival-elite-2026` — GameSir confirma el G7 Ultra con cuatro botones traseros: así apunta al Xbox Elite Series 2 (2026)
- `xiaomi-18t-pro-max-tres-modelos-filtrados-2026` — Xiaomi 18T crecería a tres modelos en 2027, incluyendo un posible Pro Max global (2026)

### Lote 91 (noticias especulativas) — 2026-12-25 (`3355790`)
- `anbernic-rg-47g1-vertical-snapdragon-120hz-2026` — Anbernic RG 47G1: la primera vertical con Snapdragon y pantalla de 120 Hz ya salió en China (2026)
- `jsaux-voidjoy-pro-elite-control-modular-8k-tmr-2026` — Jsaux Voidjoy Pro Elite: el control modular con touchpads y 8K que apunta al Steam Controller (2026)

### Lote 92 (noticias especulativas) — 2026-12-25 (`7885126`)
- `xiaomi-redmi-note-18-pro-bateria-9350mah-china-2026` — Xiaomi Redmi Note 18 y Note 18 Pro estrenan baterías gigantes en China: qué falta para saber si llegan a México (2026)
- `ugreen-pb730-power-bank-165w-cables-integrados-2026` — Ugreen PB730: power bank de 165 W con dos cables integrados y pantalla TFT (2026)

### Lote 93 (evergreen 2027) — 2026-12-25 (`24accf2`)
- `licuadora-freidora-aire-pareja-departamento-chico-2027` — Cómo elegir licuadora y freidora de aire para pareja o departamento chico sin llenar la cocina (2027)
- `preparar-consola-retro-portatil-viaje-respaldo-microsd-2027` — Cómo preparar tu consola retro portátil para viajar: respaldo de microSD, batería y carga segura (2027)

### Lote 94 (evergreen 2027) — 2026-12-25 (`4d40368`)
- `trabajar-en-cafes-con-laptop-cargador-gan-ergonomia-2027` — Cómo armar un kit ligero para trabajar desde cafés con laptop sin dolor de cuello ni quedarte sin batería (2027)
- `audifonos-diadema-vs-in-ear-casa-trabajo-cual-conviene-2027` — Audífonos de diadema vs in-ear para trabajar y escuchar música en casa: cuál conviene según tu rutina (2027)

### Lote 95 (evergreen 2027) — 2026-12-25
- `trucos-ahorrar-bateria-smartwatch-gps-uso-diario-2027` — Trucos reales para ahorrar batería en tu smartwatch con GPS sin perder notificaciones clave (2027)
- `errores-comunes-al-comprar-cargador-gan-multipuerto-2027` — Errores comunes al comprar un cargador GaN multipuerto (y cómo evitar pagar watts que no usas) (2027)

### Lote 96 (evergreen 2027) — 2026-12-25
- `adaptador-wifi-6-usb-laptop-vieja-cuando-mejora-mexico-2026` — Adaptador Wi-Fi 6 USB: cuándo mejora una laptop vieja y cuándo no (2027); pieza existente ampliada con compatibilidad, diagnóstico, límites de router y puerto, recomendaciones y FAQ.
- Sin cambios de código ni plantillas. Se conservó la portada 1600×900 y se actualizó su alt descriptivo.

### Lote 97 (evergreen 2027) — 2026-12-25
- `guia-mantenimiento-aspiradora-robot-filtros-cepillos-sensores-mexico-2026` — Cómo limpiar y mantener una aspiradora robot sin dañar sensores ni filtro (2027); pieza existente ampliada con pasos seguros, excepciones por modelo, síntomas y FAQ.
- Sin cambios de código ni plantillas. Se conservó la portada 1600×900.

### Lote 98 (evergreen 2027) — 2026-12-25
- `guia-almacenamiento-consolas-portatiles-microsd-velocidad-a2-2026` — Cómo elegir una microSD para consola portátil o cámara Wi-Fi (2027); pieza existente ampliada y corregida con compatibilidad, clases, A1/A2, resistencia, respaldo y FAQ.
- Sin cambios de código ni plantillas. Se conservó la portada existente.

### Lote 99 (evergreen 2027) — 2026-12-25
- `como-cuidar-bateria-laptop-celular-ciclos-calor-carga-80-mexico-2026` — Cómo cuidar la batería de tu laptop y celular sin obsesionarte con el 100% (2027); pieza existente ampliada con hábitos, límites, carga compatible, power banks y FAQ.
- Sin cambios de código ni plantillas. Se conservó la portada 1600×900.

### Lote 100 (evergreen 2027) — 2026-12-25
- `como-elegir-teclado-mecanico-silencioso-oficina-switches-lineales-2026` — Cómo elegir un teclado mecánico menos ruidoso para oficina (2027); pieza existente ampliada con fuentes del ruido, hot-swap, ergonomía, distribución y FAQ.
- Sin cambios de código ni plantillas. Se conservó la portada existente.

## Cola de siguientes lotes (sin duplicar)
- **Lote 101 (evergreen 2027):**
  - Cómo funciona el Bluetooth multipunto en audífonos y cuándo sí te ahorra tiempo (`soundcore-liberty-4-nc`, `anker-soundcore-life-q30`, `huawei-freeclip`)
  - Cómo cuidar y mantener una aspiradora robot para que no pierda succión (`xiaomi-robot-vacuum-e5`, `xiaomi-robot-vacuum-s40`)
- **Lote 97 (evergreen 2027):**
  - Cómo mantener calibrados tus joysticks Hall Effect y TMR para jugar años sin drift (`gamesir-cyclone-2`, `gamesir-tarantula-pro`, `8bitdo-ultimate-2c`)
  - Cómo ahorrar datos móviles y batería al usar tu tablet en viajes (`xiaomi-pad-7`, `xiaomi-redmi-pad-2`)

---

## Cola de Posicionamiento — v3.6.0 — Semanas 2 a 4 (25% Gangaka / 75% TrabajaIA, 2026-12-30)

Regla editorial transversal: **máximo 5 posts editoriales/semana solo con datos verificados**.

- **Semana 2:** verificar recrawl de `/sitemap-purga.xml` en Search Console; revisar bloques de precio hoy / promedio 90d / mínimo / veredicto en los top productos; verificar que `flash_410` devuelva HTTP `410 Gone` desde `_worker.js`.
- **Semana 3:** enriquecer los hubs `/tech/`, `/fitness/`, `/descuentos-reales/` y `/hoy/` con enlazado interno a los productos evergreen con historial 90d; revisar CTR y consultas en GSC.
- **Semana 4:** retirar `/sitemap-purga.xml` tras confirmar la caída de `noindex` en GSC; auditar productos sin historial suficiente y evaluar cuáles pasan a `flash_410`.

### Métricas de lunes con umbrales
| Métrica | Umbral objetivo (lunes) | Acción si no se cumple |
| --- | --- | --- |
| URLs `noindex` recrawleadas (`sitemap-purga.xml`) | ≥ 40% en S2, ≥ 80% en S4 | Reenviar `sitemap-purga.xml` en GSC |
| Errores 404/soft-404 de flash deals expirados | 0 (deben dar `410 Gone`) | Agregar URLs a `data/gone_urls.json` |
| Impresiones orgánicas semanales | +10% semana a semana | Optimizar titles de top categorías y productos |
| CTR en `/hoy/` y `/descuentos-reales/` | ≥ 2.5% | Ajustar respuesta de 50 palabras y metadatos |
| Posts editoriales publicados / semana | ≤ 5 (solo datos verificados) | Priorizar calidad y verificación sobre volumen |
