// Harness node para el envío de ofertas (G-USER, 3 dic 2026).
// Carga el main.js real del build con un DOM mínimo y ejercita la
// lógica pura del mailto (window.__gangakaSubmitOffer): asunto, cuerpo,
// codificación y casos sin nombre/enlace/precio/tienda. Uso:
// node submit_offer.js <ruta-a-main.js>  Sale 0 si todo pasa, 1 con
// el detalle si algo falla.
"use strict";
const fs = require("fs");

const mainJs = process.argv[2];
if (!mainJs) { console.error("falta la ruta a main.js"); process.exit(2); }

// DOM mínimo: todos los init hacen no-op (sin elementos en la página).
global.window = { addEventListener: () => {} };
global.document = {
  readyState: "complete",
  addEventListener: () => {},
  querySelectorAll: () => [],
  querySelector: () => null,
  getElementById: () => null,
  createElement: () => ({
    style: {}, setAttribute() {}, appendChild() {}, addEventListener() {},
  }),
  body: { appendChild() {}, removeChild() {} },
  documentElement: {
    lang: "es",
    getAttribute: () => null,
    setAttribute() {},
    removeAttribute() {},
  },
};
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {} };

const src = fs.readFileSync(mainJs, "utf-8");
eval(src); // eslint-disable-line no-eval

const S = global.window.__gangakaSubmitOffer;
if (!S) { console.error("main.js no expone __gangakaSubmitOffer"); process.exit(2); }

const failures = [];
function check(name, cond, detail) {
  if (cond) { console.log("ok - " + name); }
  else { failures.push(name + (detail ? " (" + detail + ")": "")); console.log("FAIL - " + name); }
}

const base = {
  email: "contacto@gangaka.com",
  name: "Soundcore Space Q45",
  link: "https://www.mercadolibre.com.mx/p/MLM2333606455",
  price: "$1,599.01 MXN",
  store: "mercadolibre-mx",
  comment: "Blanca, solo quedan 2",
};

// 1) El mailto lleva el correo, el asunto y el cuerpo codificados.
const href = S.submitOfferMailto(base);
check("mailto al contacto", href && href.startsWith("mailto:contacto@gangaka.com?"));
check("asunto con nombre", href && decodeURIComponent(href.split("subject=")[1].split("&body=")[0]) === "Propuesta de oferta: Soundcore Space Q45", href);
const body = href ? decodeURIComponent(href.split("&body=")[1]) : "";
check("cuerpo con producto", body.includes("Producto: Soundcore Space Q45"));
check("cuerpo con tienda", body.includes("Tienda: Mercado Libre"));
check("cuerpo con enlace", body.includes("Enlace: https://www.mercadolibre.com.mx/p/MLM2333606455"));
check("cuerpo con precio", body.includes("Precio visto: $1,599.01 MXN"));
check("cuerpo con comentario", body.includes("Comentario: Blanca, solo quedan 2"));

// 2) Sin comentario, el cuerpo dice "—" en vez de dejarlo vacío.
const sinComentario = S.submitOfferMailto({ ...base, comment: "  " });
check("sin comentario = guion", sinComentario && decodeURIComponent(sinComentario.split("&body=")[1]).includes("Comentario: —"));

// 3) Un "&" en el comentario no rompe la query del mailto.
const conAmp = S.submitOfferMailto({ ...base, comment: "precio & envío" });
check("ampersand codificado", conAmp && conAmp.includes("precio%20%26%20env%C3%ADo"));

// 4) Sin nombre, enlace, precio o tienda no hay mailto.
check("sin nombre = null", S.submitOfferMailto({ ...base, name: "  " }) === null);
check("sin enlace = null", S.submitOfferMailto({ ...base, link: "" }) === null);
check("enlace sin http = null", S.submitOfferMailto({ ...base, link: "www.mercadolibre.com.mx/p/1" }) === null);
check("sin precio = null", S.submitOfferMailto({ ...base, price: "" }) === null);
check("sin tienda = null", S.submitOfferMailto({ ...base, store: "" }) === null);
check("tienda rara = null", S.submitOfferMailto({ ...base, store: "amazon-mx" }) === null);
check("sin correo = null", S.submitOfferMailto({ ...base, email: "" }) === null);

// 5) Solo las dos tiendas vivas existen, con su etiqueta.
check("2 tiendas", Object.keys(S.SUBMIT_STORES).length === 2);
check("etiqueta aliexpress", S.SUBMIT_STORES.aliexpress === "AliExpress");
check("etiqueta mercadolibre", S.SUBMIT_STORES["mercadolibre-mx"] === "Mercado Libre");

if (failures.length) {
  console.error("FALLOS: " + failures.join("; "));
  process.exit(1);
}
console.log("Enviar oferta OK");
