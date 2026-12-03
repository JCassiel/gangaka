// Harness node para el reporte estructurado (G-REPORT, 3 dic 2026).
// Carga el main.js real del build con un DOM mínimo y ejercita la
// lógica pura del mailto (window.__gangakaReport): asunto, cuerpo,
// codificación y casos sin tipo/correo/id. Uso: node report.js
// <ruta-a-main.js>  Sale 0 si todo pasa, 1 con el detalle si algo falla.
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

const R = global.window.__gangakaReport;
if (!R) { console.error("main.js no expone __gangakaReport"); process.exit(2); }

const failures = [];
function check(name, cond, detail) {
  if (cond) { console.log("ok - " + name); }
  else { failures.push(name + (detail ? " (" + detail + ")": "")); console.log("FAIL - " + name); }
}

const base = {
  email: "contacto@gangaka.com",
  id: "nintendo-switch-2",
  name: "Nintendo Switch 2",
  type: "precio",
  comment: "En la tienda ya cuesta $11,499",
  price: "$10,999 MXN",
};

// 1) El mailto lleva el correo, el asunto y el cuerpo codificados.
const href = R.reportMailto(base);
check("mailto al contacto", href && href.startsWith("mailto:contacto@gangaka.com?"));
check("asunto con id y tipo", href && decodeURIComponent(href.split("subject=")[1].split("&body=")[0]) === "Problema con la oferta: nintendo-switch-2 — El precio cambió", href);
const body = href ? decodeURIComponent(href.split("&body=")[1]) : "";
check("cuerpo con producto", body.includes("Producto: Nintendo Switch 2 (nintendo-switch-2)"));
check("cuerpo con tipo", body.includes("Tipo de problema: El precio cambió"));
check("cuerpo con precio", body.includes("Precio publicado en Gangaka: $10,999 MXN"));
check("cuerpo con comentario", body.includes("Comentario: En la tienda ya cuesta $11,499"));
check("cuerpo con página", body.includes("Página: https://gangaka.com/producto/nintendo-switch-2/"));

// 2) Sin comentario, el cuerpo dice "—" en vez de dejarlo vacío.
const sinComentario = R.reportMailto({ ...base, comment: "  " });
check("sin comentario = guion", sinComentario && decodeURIComponent(sinComentario.split("&body=")[1]).includes("Comentario: —"));

// 3) Un "&" en el comentario no rompe la query del mailto.
const conAmp = R.reportMailto({ ...base, comment: "precio & envío" });
check("ampersand codificado", conAmp && conAmp.includes("precio%20%26%20env%C3%ADo"));

// 4) Sin tipo, sin correo o sin id no hay mailto.
check("sin tipo = null", R.reportMailto({ ...base, type: "" }) === null);
check("tipo raro = null", R.reportMailto({ ...base, type: "bogus" }) === null);
check("sin correo = null", R.reportMailto({ ...base, email: "" }) === null);
check("sin id = null", R.reportMailto({ ...base, id: "" }) === null);

// 5) Los 5 tipos existen con su etiqueta.
check("5 tipos", Object.keys(R.REPORT_TYPE_LABELS).length === 5);
check("etiqueta agotado", R.REPORT_TYPE_LABELS.agotado === "Agotado");
check("etiqueta enlace", R.REPORT_TYPE_LABELS.enlace === "Enlace roto");
check("etiqueta producto", R.REPORT_TYPE_LABELS.producto === "Producto equivocado");
check("etiqueta otro", R.REPORT_TYPE_LABELS.otro === "Otro");

if (failures.length) {
  console.error("FALLOS: " + failures.join("; "));
  process.exit(1);
}
console.log("Reporte OK");
