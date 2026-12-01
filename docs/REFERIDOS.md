# Gangaka — Programas de afiliados (REFERIDOS)

Plantilla de estado por programa. Un programa pasa a CARGADO solo cuando
el link se copió de la cuenta de Cassiel y se verificó en vivo que el
botón de compra apunta a él. Nunca inventar un link.

Comisiones verificadas el 1 dic 2026 contra las fuentes oficiales de
cada programa (ver `docs/ARCHITECTURE.md` §6 para las reglas).

## 1. Amazon México — ⏳ PENDIENTE

- **Comisión verificada:** Cómputo/Videojuegos **5% con tope de $800 MXN
  por compra**; Celulares/Audio 7%; resto 8–10%.
- **Cookie:** 24 h.
- **Requisito:** 3 ventas calificadas en los primeros 180 días o la
  cuenta se cierra.
- **Cubre:** México.
- **Link:** `null` — recoger del navegador de Cassiel (cuenta Amazon
  Associates MX).
- **Fuente:** tabla oficial afiliados.amazon.com.mx.

## 2. Amazon US (Associates) — ⏳ PENDIENTE

- **Comisión verificada:** PC y componentes 2.5%; consolas y videojuegos
  físicos 1%; videojuegos digitales 2%; TV 2%; deportes 3%; audífonos
  3%; resto 4%. **Paga menos en tech que MX.**
- **Cookie:** 24 h.
- **Requisito:** cuenta Associates US + formulario W-8BEN (afiliado
  internacional).
- **Cubre:** resto de Latinoamérica que compra en amazon.com.
- **Link:** `null` — abrir la cuenta desde el navegador de Cassiel y
  recoger el link.
- **Fuente:** Amazon US Standard Commission Income Statement (nov 2026).

## 3. Mercado Libre Afiliados (México) — ⏳ PENDIENTE

- **Comisión verificada:** electrónica, celulares y computación **7%
  directa / 3.5% indirecta**. Otras fuentes reportan hasta 10–14% en
  algunas categorías.
- **Cookie:** reportada de forma inconsistente (24 h vs 30 días last-click).
- **Requisito:** cuenta ML MX + RFC y constancia de situación fiscal;
  pago mínimo $100 MXN.
- **Cubre:** México. El programa es **por país** (MX, Brasil, Argentina,
  Chile; Colombia parcial) y exige cuenta + situación fiscal local:
  como residente mexicano, Cassiel solo puede cobrar ML en México.
- **Link:** `null` — recoger del navegador de Cassiel (cuenta ML
  Afiliados MX).
- **Fuente:** tabla Hotmart nov 2026 + prensa del programa.

## 4. AliExpress Portals — ⏳ PENDIENTE

- **Comisión verificada:** electrónica **3–5%**; teléfonos 3%; moda
  hasta 9%. Tarifa por producto (se consulta en el panel, no hay tabla
  pública).
- **Cookie:** ~3 días (reportado).
- **Requisito:** cuenta Portals; pago mínimo ~$16 USD reportado.
- **Cubre:** todo Latinoamérica desde el día 1 (un solo programa global).
  Es la columna vertebral fuera de México.
- **Link:** `null` — recoger del navegador de Cassiel (cuenta Portals) +
  clave API para el seguimiento de precios.
- **Fuente:** panel de AliExpress Portals (tarifas por producto).

## Resumen

| Programa | Comisión tech | Cubre | Estado |
|---|---|---|---|
| Amazon MX | 5% (tope $800) | México | ⏳ PENDIENTE |
| Amazon US | 1–2.5% en tech | Resto LATAM | ⏳ PENDIENTE |
| Mercado Libre MX | 7% directa | México | ⏳ PENDIENTE |
| AliExpress | 3–5% | Toda LATAM | ⏳ PENDIENTE |

**Mecánica del sitio por país del visitante:** MX → Amazon MX + ML MX +
AliExpress; resto de LATAM → Amazon US + AliExpress. Detección por zona
horaria + idioma (misma técnica que la moneda local).
