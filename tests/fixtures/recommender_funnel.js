// Harness node para el embudo del recomendador (3 dic 2026).
// Carga el main.js real del build con un DOM mínimo y ejercita la
// lógica pura del embudo (window.__gangakaRecommender) con datos de
// prueba. Uso: node recommender_funnel.js <ruta-a-main.js>
// Sale 0 si todo pasa, 1 con el detalle si algo falla.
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
// (navigator no se toca: en Node 24 es solo-lectura y main.js solo lo
// usa en rutas que no se ejecutan sin elementos en la página.)
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {} };

const src = fs.readFileSync(mainJs, "utf-8");
eval(src); // eslint-disable-line no-eval

const R = global.window.__gangakaRecommender;
if (!R) { console.error("main.js no expone __gangakaRecommender"); process.exit(2); }

const failures = [];
function check(name, cond, detail) {
  if (cond) { console.log("ok - " + name); }
  else { failures.push(name + (detail ? " (" + detail + ")" : "")); console.log("FAIL - " + name); }
}
function eq(a, b) { return a === b; }

const H = (id, price, rating, reviews, value) => ({
  id, name: id, url: "/producto/" + id + "/", price, currency: "MXN",
  rating, reviews, ratio: 1.1, value, image: id + ".jpg",
});
const data = {
  handhelds: [
    H("barato", 900, 4.2, 50, 70),
    H("valor", 1400, 4.5, 200, 88),
    H("premium", 2900, 4.9, 1500, 82),
    H("caro", 7500, null, null, 60),
  ],
  suplementos: [
    { ...H("crea-barata", 520, 4.1, 80, 75), type: "creatina", per100g: 140 },
    { ...H("crea-premium", 950, 4.8, 400, 80), type: "creatina", per100g: 210 },
    { ...H("crea-cara", 2600, 4.9, 900, 85), type: "creatina", per100g: 300 },
    { ...H("whey", 900, 4.8, 121, 84), type: "proteína", per100g: 81.26 },
  ],
};

// 1) Mejor precio: el más barato en banda.
let r = R.recommendFromData(data, "handhelds", { budget: "1500", priority: "price" });
check("precio: el más barato en banda", eq(r.top[0].id, "barato"), r.top.map(c => c.id).join(","));
check("precio: sin fallback en banda", r.fallback === false);
check("precio: hasta 3 con alternativas", r.top.length === 2 && eq(r.top[1].id, "valor"));

// 2) Mejor valor: el mayor Valor en banda.
r = R.recommendFromData(data, "handhelds", { budget: "1500", priority: "value" });
check("valor: el mayor Valor en banda", eq(r.top[0].id, "valor"), r.top.map(c => c.id).join(","));

// 3) Premium en banda: la mejor calidad (rating), no el más caro.
r = R.recommendFromData(data, "handhelds", { budget: "1500", priority: "premium" });
check("premium en banda: mejor rating", eq(r.top[0].id, "valor"), r.top.map(c => c.id).join(","));

// 4) Premium en banda alta: rating 4.9 gana; sin rating va al final.
r = R.recommendFromData(data, "handhelds", { budget: "8000", priority: "premium" });
check("premium banda alta: mejor rating", eq(r.top[0].id, "premium"), r.top.map(c => c.id).join(","));
check("premium banda alta: sin rating al final", r.top[r.top.length - 1].id === "caro");

// 5) Premium sin nada en banda: dentro de 2x del tope, mejor calidad;
//    el motivo avisa que supera el presupuesto.
r = R.recommendFromData(data, "suplementos", { type: "creatina", budget: "500", priority: "premium" });
check("premium fuera de banda: mejor calidad dentro de 2x", eq(r.top[0].id, "crea-premium"), r.top.map(c => c.id).join(","));
check("premium fuera de banda: fallback", r.fallback === true);
check("premium fuera de banda: no salta a 2.6x", !r.top.some(c => c.id === "crea-cara"));
const motivo5 = R.reasonFor(r.top[0], "premium", r.bandTop);
check("premium fuera de banda: motivo avisa el sobreprecio", motivo5.includes("Supera tu presupuesto") && motivo5.includes("950"), motivo5);

// 6) Premium sin nada dentro de 2x: el más barato por encima, avisando.
const soloCara = { suplementos: [data.suplementos[2]], handhelds: [] };
r = R.recommendFromData(soloCara, "suplementos", { type: "creatina", budget: "500", priority: "premium" });
check("premium sin 2x: el más cercano", eq(r.top[0].id, "crea-cara") && r.top.length === 1);
check("premium sin 2x: motivo avisa", R.reasonFor(r.top[0], "premium", r.bandTop).includes("Supera tu presupuesto"));

// 7) Premium sin rating en ningún candidato: manda el Valor y lo dice.
const sinRating = { handhelds: [H("a", 1000, null, null, 60), H("b", 1200, null, null, 75)], suplementos: [] };
r = R.recommendFromData(sinRating, "handhelds", { budget: "any", priority: "premium" });
check("premium sin rating: manda el Valor", eq(r.top[0].id, "b"));
check("premium sin rating: motivo lo dice", R.reasonFor(r.top[0], "premium", r.bandTop).includes("Sin rating verificado"));

// 8) Valor sin nada en banda: el más cercano por encima, avisando.
const soloCaros = { handhelds: [data.handhelds[2], data.handhelds[3]], suplementos: [] };
r = R.recommendFromData(soloCaros, "handhelds", { budget: "1500", priority: "value" });
check("valor fuera de banda: el más cercano", eq(r.top[0].id, "premium") && r.fallback === true);
check("valor fuera de banda: motivo avisa", R.reasonFor(r.top[0], "value", r.bandTop).includes("Supera tu presupuesto"));

// 9) Motivo de precio en suplementos incluye el precio por 100 g.
const motivo9 = R.reasonFor(data.suplementos[3], "price", 1000);
check("precio suplemento: motivo con precio por 100 g", motivo9.includes("por cada 100 g") && motivo9.includes("81.26"), motivo9);

// 10) El filtro por tipo de suplemento se respeta.
r = R.recommendFromData(data, "suplementos", { type: "proteína", budget: "any", priority: "price" });
check("suplementos: filtro por tipo", r.top.length === 1 && eq(r.top[0].id, "whey"));

// 11) Motivo de valor con cifras reales.
const motivo11 = R.reasonFor(data.handhelds[1], "value", 1500);
check("valor: motivo con Valor y precio", motivo11.includes("Valor 8.8") && motivo11.includes("1,400"), motivo11);

// 12) Motivo de precio en banda: lleva el precio (defecto 3 dic 2026:
//    decía solo "El precio más bajo en tu presupuesto", sin cifras).
const motivo12 = R.reasonFor(data.handhelds[0], "price", 1500);
check("precio en banda: motivo con precio", motivo12.includes("El precio más bajo en tu presupuesto") && motivo12.includes("900"), motivo12);

// 13) Motivo fuera de presupuesto (valor): sin "en tu presupuesto",
//    con "el más cercano a tu presupuesto" y ambas cifras (tope y precio).
const motivo13 = R.reasonFor(data.handhelds[2], "value", 1500);
check("valor fuera de banda: sin 'en tu presupuesto'", !motivo13.includes("en tu presupuesto"), motivo13);
check("valor fuera de banda: 'el más cercano a tu presupuesto' + ambas cifras",
  motivo13.includes("el más cercano a tu presupuesto") && motivo13.includes("2,900") && motivo13.includes("1,500"), motivo13);

// 14) Motivo fuera de presupuesto (precio, suplemento): el caso Birdman
//    Falcon Whey $979 con tope $500; el precio por 100 g se conserva.
const motivo14 = R.reasonFor(data.suplementos[3], "price", 500);
check("precio suplemento fuera de banda: sin 'en tu presupuesto'", !motivo14.includes("en tu presupuesto"), motivo14);
check("precio suplemento fuera de banda: cercano + ambas cifras + por 100 g",
  motivo14.includes("el más cercano a tu presupuesto") && motivo14.includes("900") && motivo14.includes("500") && motivo14.includes("81.26"), motivo14);

// 15) Motivo premium fuera de banda: con precio y sin "en tu presupuesto".
const motivo15 = R.reasonFor(data.suplementos[1], "premium", 500);
check("premium fuera de banda: motivo con precio y cercano",
  motivo15.includes("950") && motivo15.includes("el más cercano a tu presupuesto") && !motivo15.includes("en tu presupuesto"), motivo15);

// 16) Alternativas: motivo propio con sus cifras, nunca copia del principal.
const main16 = R.reasonFor(data.handhelds[1], "price", 1500);
const alt16 = R.reasonFor(data.handhelds[1], "price", 1500, 0, true);
check("alternativa precio: motivo propio, no copia", alt16 !== main16 && alt16.includes("1,400") && alt16.includes("También en tu presupuesto"), alt16);
const alt16v = R.reasonFor(data.handhelds[1], "value", 1500, 0, true);
check("alternativa valor: Valor y precio propios", alt16v.includes("Valor 8.8") && alt16v.includes("1,400") && !alt16v.includes("el más alto"), alt16v);
const alt16o = R.reasonFor(data.handhelds[2], "value", 1500, 0, true);
check("alternativa fuera de banda: sin 'en tu presupuesto'", !alt16o.includes("en tu presupuesto") && alt16o.includes("2,900"), alt16o);

// 17) Por debajo del rango elegido: honesto, sin "en tu presupuesto".
const motivo17 = R.reasonFor(data.handhelds[0], "price", 8000, 1500);
check("por debajo del rango: motivo honesto con ambas cifras",
  motivo17.includes("Por debajo de tu presupuesto") && motivo17.includes("900") && motivo17.includes("1,500") && !motivo17.includes("en tu presupuesto"), motivo17);

// 18) G10: RG35XX H ($1,499) como alternativa NUNCA afirma ser
//    "el precio más bajo" cuando la PRO ($1,195) es la principal.
const rg = { handhelds: [
  H("rg35xx-pro", 1195, 4.6, 300, 66),
  H("rg35xx-h", 1499, 4.5, 250, 64),
  H("switch-2", 10999, 4.8, 900, 77),
], suplementos: [] };
r = R.recommendFromData(rg, "handhelds", { budget: "1500", priority: "price" });
check("G10 RG35XX: principal es la PRO", eq(r.top[0].id, "rg35xx-pro"), r.top.map(c => c.id).join(","));
const alt18 = R.reasonFor(r.top[1], "price", r.bandTop, r.bandLo, true);
check("G10 RG35XX H: alternativa no dice 'el precio más bajo'",
  !alt18.includes("El precio más bajo") && alt18.includes("También en tu presupuesto") && alt18.includes("1,499"), alt18);

// 19) G10: candidato único en banda → inBandCount === 1.
r = R.recommendFromData(data, "suplementos", { type: "proteína", budget: "any", priority: "price" });
check("G10 candidato único: inBandCount 1", r.inBandCount === 1 && r.top.length === 1, "inBandCount=" + r.inBandCount);

// 20) G10: las 3 prioridades coinciden cuando hay un solo elegible.
const soloUno = { handhelds: [H("unico", 900, 4.2, 50, 70), H("caro", 7500, null, null, 60)], suplementos: [] };
const tops20 = ["price", "value", "premium"].map(p =>
  R.recommendFromData(soloUno, "handhelds", { budget: "1500", priority: p }).top[0]);
check("G10 convergencia: las 3 prioridades devuelven el mismo",
  tops20.every(t => t && t.id === "unico"), tops20.map(t => t && t.id).join(","));
check("G10 convergencia: inBandCount 1", R.recommendFromData(soloUno, "handhelds", { budget: "1500", priority: "price" }).inBandCount === 1);

if (failures.length) {
  console.error("\n" + failures.length + " fallo(s):\n- " + failures.join("\n- "));
  process.exit(1);
}
console.log("\nEmbudo OK: " + 20 + " grupos de aserciones en verde.");
