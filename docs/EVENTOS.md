# Calendario de eventos y MSI por banco (G-EVENT, 3 dic 2026)

Página `/eventos/`: calendario de campañas de diciembre de 2026 y tabla
de meses sin intereses por banco. Solo fechas y condiciones documentadas;
cada evento cita su fuente en su tarjeta.

## Eventos (data/events.json)

| Evento | Fechas | Fuente |
|---|---|---|
| Cyber Monday de AliExpress | 30 nov – 3 dic 2026 | Calendario de AliExpress diciembre 2026 (alidatos.com) |
| Calendario de Adviento de Mercado Libre | desde el 1 dic, todo diciembre | Mercado Libre, vía Milenio (2 dic 2026) |
| Navidad de AliExpress (incluye el 12/12) | 7–13 dic 2026 | alidatos.com |
| Ofertas de temporada de AliExpress | 15–18 dic 2026 | alidatos.com |
| Brand Day de AliExpress | 20–23 dic 2026 | alidatos.com |
| Payday de AliExpress | 25–28 dic 2026 | alidatos.com — **por confirmar para México** |

- Las fechas de AliExpress están en horario del Pacífico (PT); para
  México pueden moverse unas horas.
- El 12/12 (sábado 12 dic) es el día fuerte dentro de la campaña de
  Navidad; el calentamiento empieza el 5 dic.
- El Payday es regional (las fechas de la tabla son de otros mercados):
  se publica como "por confirmar para México", no como fecha cerrada.

## MSI por banco (data/events.json → `msi`)

- Tarjeta Mercado Pago: hasta 24 MSI (verificado en ficha: PS5 Slim
  Digital, 2 dic 2026).
- BBVA: hasta 18 MSI (tope propio del banco, Centro de Ayuda de
  Mercado Pago).
- Bancos participantes (lista oficial de Mercado Libre, ayuda/2255):
  Afirme, American Express, Banamex, BanBajío, Banca Mifel, Banco
  Azteca, Banjercito, Banorte, Banregio, Bradescard, Citibanamex, Didi,
  Falabella, Finsus, HSBC, Inbursa, Invex, Konfio, Liverpool, NU, Plata,
  Revolut, Santander, Scotiabank, Stori y Ualá. Plazo según la ficha
  (3–24 MSI en Mercado Libre).
- Mercado Crédito (sin tarjeta): hasta 3 MSI en productos marcados.
- AliExpress: **sin MSI** — pago en una sola exhibición.
- Los MSI en Mercado Libre dependen de la publicación (solo las Premium
  los ofrecen) y de la tarjeta; el plazo exacto lo muestra cada ficha.

## Puerta de evidencia

`validate_events()` rompe el build si un evento no tiene fuente
documentada, si las fechas son inválidas o si el fin es anterior al
inicio. Para añadir un evento hay que citar la fuente y las fechas;
para añadir una fila MSI, citar su fuente.

## Lo que NO se publica aquí

- Códigos de promos bancarias por evento (p. ej. DIASANT12): vencen en
  días y no se publican sin verificación en vivo. Cuando una ficha
  muestra una promo bancaria, se anota en esa ficha.
- El cupón del RG DDS (PZGJMQY0GLFY) no entra en `coupons.json`: no hay
  ficha de ese producto; su verificación está en el artículo de noticias.

## Mantenimiento

- Al terminar cada campaña, su tarjeta pasa a "Terminado" sola (el
  estado sale de las fechas). Los eventos de enero se añaden en
  `data/events.json` con su fuente cuando el calendario se publique.
- Los 5 cupones verificados en checkout vencen el 3 dic 2026 (MXBF a
  las 19:59, PJ1B7FVZ044J a las 17:59:59): el cron de las 20:05 los verá
  desaparecer de `/cupones/` y de las fichas. El mecanismo del sello
  queda para el próximo cupón verificado (12/12, Navidad).
