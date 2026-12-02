# Fuentes de las imágenes del blog

Todas las imágenes de `/blog/` son fotos de **Pexels** (licencia Pexels:
uso gratuito, incluso comercial, sin atribución obligatoria). Se
descargaron, se verificaron visualmente y se guardan **en el repo**
(`src/assets/blog/`); el sitio nunca enlaza la imagen desde Pexels
(sin hotlink). El crédito al fotógrafo se muestra en el pie de foto de
cada post aunque la licencia no lo exija.

| Post | Archivo | Foto en Pexels | Fotógrafo |
|---|---|---|---|
| Cargador UGREEN 65W GaN | `ugreen-cargador-65w-gan.jpg` | [Adaptador multi-USB en la mano](https://www.pexels.com/photo/close-up-of-multi-usb-port-power-adapter-29356607/) (foto 29356607) | Pedro Paiva |
| Freidora Ninja Crispi | `ninja-crispi-freidora-aire.jpg` | [Freidora de aire y tostadora en cocina moderna](https://www.pexels.com/photo/modern-kitchen-with-air-fryer-and-toaster-29461935/) (foto 29461935) | Lisa Fotios |
| Amazon Echo Dot 5ª gen | `amazon-echo-dot-5.jpg` | [Amazon Echo negro sobre mesa](https://www.pexels.com/photo/black-amazon-echo-on-table-977296/) (foto 977296) | Fabian Hurnaus |
| Dock UGREEN Steam Deck 6-en-1 | `ugreen-steam-deck-dock-6-en-1.jpg` | [Primer plano de una Steam Deck](https://www.pexels.com/photo/a-close-up-shot-of-a-steam-deck-12670693/) (foto 12670693) | Edgar Almeida |
| Xiaomi Smart Band 9 Active | `xiaomi-smart-band-9-active.jpg` | [Smartwatch en la muñeca con app de entrenamiento](https://www.pexels.com/photo/person-wearing-black-smartwatch-5081922/) (foto 5081922) | cottonbro studio |
| TP-Link Tapo C200 | `tapo-c200.jpg` | [Cámara de seguridad interior instalada en casa](https://www.pexels.com/photo/home-monitoring-security-camera-24783389/) (foto 24783389) | Jakub Zerdzicki |
| Xiaomi TV Box S (3rd Gen) | `xiaomi-tv-box-s-3rd-gen.jpg` | [Sala con TV encendida mostrando streaming](https://www.pexels.com/photo/turned-on-flat-screen-smart-television-ahead-1444416/) (foto 1444416) | Lisa Fotios |
| 8BitDo Ultimate 2C | `8bitdo-ultimate-2c.jpg` | [Manos sosteniendo un control moderno](https://www.pexels.com/photo/faceless-gamer-with-modern-gamepad-at-home-7241436/) (foto 7241436) | Eren Li |
| Top 5 fitness diciembre 2026 | `top-5-fitness-diciembre-2026.jpg` | [Kettlebell violeta sobre fondo negro](https://www.pexels.com/photo/6455928/) (foto 6455928) | Julia Larson |

## Procesado

- Formato: JPEG, calidad 85, sin datos EXIF, ancho máximo 1260 px.
- La foto de la freidora era vertical (3811x5081) y se recortó a 16:9
  (1260x708) centrada para conservar la freidora y la tostadora.
- Las otras tres ya venían en horizontal 3:2 (1125x750) y se
  convirtieron de WebP a JPEG sin recortar.
- Las cuatro fotos de la ronda 3 (Band 9 Active, Tapo C200, TV Box S,
  8BitDo 2C) ya venían en horizontal 3:2 (1125x750) y se guardaron
  como JPEG calidad 85 sin EXIF, sin recortar.
- La foto del top 5 fitness era vertical (4000x6000) y se recortó a
  3:2 (1125x750) centrada para conservar la kettlebell sobre el fondo
  negro.

- 2 dic 2026 (SEO Discover): las 7 fotos de 1125x750 se ampliaron a 1200 px de ancho (Lanczos, calidad 85, sin EXIF) para cumplir el mínimo de Google Discover (1200 px). La de la freidora ya medía 1260x708.
