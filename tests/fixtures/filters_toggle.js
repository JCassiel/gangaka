// Harness node para los filtros colapsables (3 dic 2026).
// Carga el main.js real del build con un DOM mínimo y ejercita la
// lógica pura del colapso (window.__gangakaFilters) con estados de
// prueba. Uso: node filters_toggle.js <ruta-a-main.js>
// Sale 0 si todo pasa, 1 con el detalle si algo falla.
"use strict";
const fs = require("fs");

const mainJs = process.argv[2];
if (!mainJs) { console.error("falta la ruta a main.js"); process.exit(2); }

// DOM mínimo: todos los init hacen no-op (sin elementos en la página).
global.window = { addEventListener: () => {} };
global.location = { pathname: "/" };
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

const F = global.window.__gangakaFilters;
if (!F) { console.error("main.js no expone __gangakaFilters"); process.exit(2); }

const failures = [];
function check(name, cond, detail) {
  if (cond) { console.log("ok - " + name); }
  else { failures.push(name + (detail ? " (" + detail + ")" : "")); console.log("FAIL - " + name); }
}
function eq(a, b) { return a === b; }

const empty = {
  query: "", sort: "value", maxBudget: null, store: "all",
  brand: "all", minDiscount: 0, onlyVerified: false, category: "all",
};

// 1) Sin filtros: 0 activos.
check("vacío: 0 activos", eq(F.countActiveFiltersFrom(empty), 0));

// 2) Cada filtro por separado suma 1.
check("búsqueda suma 1", eq(F.countActiveFiltersFrom({ ...empty, query: "audifonos" }), 1));
check("orden distinto de value suma 1", eq(F.countActiveFiltersFrom({ ...empty, sort: "price-asc" }), 1));
check("presupuesto suma 1", eq(F.countActiveFiltersFrom({ ...empty, maxBudget: 1000 }), 1));
check("tienda suma 1", eq(F.countActiveFiltersFrom({ ...empty, store: "aliexpress" }), 1));
check("marca suma 1", eq(F.countActiveFiltersFrom({ ...empty, brand: "soundcore" }), 1));
check("descuento suma 1", eq(F.countActiveFiltersFrom({ ...empty, minDiscount: 40 }), 1));
check("solo verificado suma 1", eq(F.countActiveFiltersFrom({ ...empty, onlyVerified: true }), 1));
check("categoría suma 1", eq(F.countActiveFiltersFrom({ ...empty, category: "audio" }), 1));

// 3) Los valores por defecto no cuentan.
check("orden value no cuenta", eq(F.countActiveFiltersFrom({ ...empty, sort: "value" }), 0));
check("tienda all no cuenta", eq(F.countActiveFiltersFrom({ ...empty, store: "all" }), 0));
check("descuento 0 no cuenta", eq(F.countActiveFiltersFrom({ ...empty, minDiscount: 0 }), 0));
check("categoría all no cuenta", eq(F.countActiveFiltersFrom({ ...empty, category: "all" }), 0));

// 4) Todos activos: 8.
check("todos: 8 activos", eq(F.countActiveFiltersFrom({
  query: "x", sort: "price-asc", maxBudget: 500, store: "aliexpress",
  brand: "soundcore", minDiscount: 20, onlyVerified: true, category: "audio",
}), 8));

// 5) Estado inicial del panel.
check("portada o móvil sin filtros: colapsado", F.filtersStartCollapsed(true, 0) === true);
check("portada o móvil con filtros: abierto", F.filtersStartCollapsed(true, 2) === false);
check("catálogo de escritorio sin filtros: abierto", F.filtersStartCollapsed(false, 0) === false);
check("catálogo de escritorio con filtros: abierto", F.filtersStartCollapsed(false, 3) === false);

if (failures.length) {
  console.error("FALLOS: " + failures.join("; "));
  process.exit(1);
}
console.log("Filtros OK");
