// Harness node para el simulador de costo en puerta (3 dic 2026).
// Carga el main.js real del build con un DOM mínimo y ejercita la
// lógica pura del desglose (window.__gangakaDoorCost) con datos de
// prueba. Uso: node door_cost.js <ruta-a-main.js>
// Sale 0 si todo pasa, 1 con el detalle si algo falla.
"use strict";
const fs = require("fs");

const mainJs = process.argv[2];
if (!mainJs) { console.error("falta la ruta a main.js"); process.exit(2); }

// DOM mínimo: todos los init hacen no-op (sin elementos en la página).
global.window = { addEventListener: () => {}, location: { search: "" } };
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
// (navigator no se toca: en Node 24 es solo-lectura y main.js solo lo
// usa en rutas que no se ejecutan sin elementos en la página.)
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {} };

const src = fs.readFileSync(mainJs, "utf-8");
eval(src); // eslint-disable-line no-eval

const D = global.window.__gangakaDoorCost;
if (!D) { console.error("main.js no expone __gangakaDoorCost"); process.exit(2); }

let failures = 0;
function check(name, cond, detail) {
  if (cond) { console.log("ok - " + name); return; }
  failures += 1;
  console.error("FALLO - " + name + (detail ? ": " + detail : ""));
}

// 1. AliExpress con rango y cupones vencidos (caso AYN Thor Max).
const ae = D.doorCostBreakdown({
  id: "ayn-thor-max", name: "AYN Thor Max", store: "aliexpress",
  store_name: "AliExpress", ficha: 10534.9, currency: "MXN",
  envio_impuestos: 257.64, descuentos: 1720,
  total_min: 9072.54, total_max: 10792.54, fecha: "2026-12-03",
  cupones_vencidos: true, envio_gratis: false, sin_dato: null,
});
check("AE rango: sin error", !ae.error, JSON.stringify(ae));
check("AE rango: 3 líneas", ae.lines && ae.lines.length === 3);
check("AE rango: ficha con MXN",
  ae.lines[0].value.includes("MXN")
  && /10[,.]?535|10534/.test(ae.lines[0].value), ae.lines[0].value);
check("AE rango: envío con MXN",
  ae.lines[1].value.includes("MXN")
  // formatMoney redondea a 0 decimales desde 100: 257.64 -> "$258 MXN".
  && /257[,.]?64|258/.test(ae.lines[1].value), ae.lines[1].value);
check("AE rango: total es rango con MXN",
  ae.total.includes("–") && ae.total.includes("MXN"), ae.total);
check("AE rango: aviso de cupones vencidos",
  ae.warnings.length === 1 && ae.warnings[0].includes("3 dic 2026"),
  JSON.stringify(ae.warnings));

// 2. AliExpress con envío gratis y sin descuentos (total único).
const aeFree = D.doorCostBreakdown({
  id: "ugreen-caja-ssd-m2-20gbps", name: "UGREEN Caja SSD",
  store: "aliexpress", store_name: "AliExpress", ficha: 617.9,
  currency: "MXN", envio_impuestos: 0, descuentos: 0,
  total_min: 617.9, total_max: 617.9, fecha: "2026-12-03",
  cupones_vencidos: false, envio_gratis: false, sin_dato: null,
});
check("AE gratis: envío Gratis", aeFree.lines[1].value === "Gratis");
check("AE gratis: sin descuentos",
  aeFree.lines[2].value === "Sin descuentos");
check("AE gratis: total único sin rango",
  !aeFree.total.includes("–") && aeFree.total.includes("MXN"),
  aeFree.total);
check("AE gratis: sin avisos", aeFree.warnings.length === 0);

// 3. Mercado Libre con envío gratis (total = ficha).
const ml = D.doorCostBreakdown({
  id: "mario-kart-world-switch-2", name: "Mario Kart World (Switch 2)",
  store: "mercadolibre-mx", store_name: "Mercado Libre", ficha: 1364.75,
  currency: "MXN", envio_impuestos: 0, descuentos: 0,
  total_min: 1364.75, total_max: 1364.75, fecha: "2026-12-02",
  cupones_vencidos: false, envio_gratis: true, sin_dato: null,
});
check("ML: envío Gratis", ml.lines[1].value === "Gratis");
check("ML: nota de envío verificado",
  ml.lines[1].note.includes("nota verificada"), ml.lines[1].note);
check("ML: descuentos no aplican",
  ml.lines[2].note.includes("Mercado Libre"), ml.lines[2].note);
check("ML: total único", !ml.total.includes("–"), ml.total);

// 4. Sin dato suficiente: error con el motivo, nunca cifras inventadas.
const noData = D.doorCostBreakdown({
  id: "kettlebell-12kg-hierro", name: "Kettlebell 12 kg de Hierro Fundido",
  store: "mercadolibre-mx", store_name: "Mercado Libre", ficha: 839,
  currency: "MXN", envio_impuestos: null, descuentos: null,
  total_min: null, total_max: null, fecha: "2026-12-02",
  cupones_vencidos: false, envio_gratis: false,
  sin_dato: "Envío no verificado: la nota del producto no confirma envío gratis.",
});
check("Sin dato: error con el motivo",
  noData.error && noData.error.includes("Envío no verificado"),
  JSON.stringify(noData));
check("Sin dato: no hay líneas ni total",
  !noData.lines && !noData.total);

// 5. Producto inexistente.
const missing = D.doorCostBreakdown(null);
check("Nulo: error de no encontrado",
  missing.error && missing.error.includes("no encontrado"),
  JSON.stringify(missing));

if (failures) {
  console.error(failures + " fallos en el simulador de costo en puerta");
  process.exit(1);
}
console.log("DoorCost OK");
