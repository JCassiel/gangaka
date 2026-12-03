// Harness node para el voto comunitario (G-VOTO, 3 dic 2026).
// Carga el main.js real del build con un DOM mínimo y ejercita la
// lógica pura del voto (window.__gangakaVotes): cambio de voto,
// retirada y delta de conteos. Uso: node votes.js <ruta-a-main.js>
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
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {} };

const src = fs.readFileSync(mainJs, "utf-8");
eval(src); // eslint-disable-line no-eval

const V = global.window.__gangakaVotes;
if (!V) { console.error("main.js no expone __gangakaVotes"); process.exit(2); }

const failures = [];
function check(name, cond, detail) {
  if (cond) { console.log("ok - " + name); }
  else { failures.push(name + (detail ? " (" + detail + ")" : "")); console.log("FAIL - " + name); }
}
function eq(a, b) { return JSON.stringify(a) === JSON.stringify(b); }

// 1) voteNextState: votar, retirar y cambiar.
check("sin voto + up = up", eq(V.voteNextState("none", "up"), { vote: "up", previous: "none" }));
check("sin voto + down = down", eq(V.voteNextState("none", "down"), { vote: "down", previous: "none" }));
check("mismo voto lo retira", eq(V.voteNextState("up", "up"), { vote: "none", previous: "up" }));
check("mismo down lo retira", eq(V.voteNextState("down", "down"), { vote: "none", previous: "down" }));
check("up -> down cambia", eq(V.voteNextState("up", "down"), { vote: "down", previous: "up" }));
check("down -> up cambia", eq(V.voteNextState("down", "up"), { vote: "up", previous: "down" }));
check("sin clic no cambia", eq(V.voteNextState("up", "none"), { vote: "up", previous: "up" }));
check("valores raros = none", eq(V.voteNextState("bogus", "up"), { vote: "up", previous: "none" }));
check("clic raro no cambia", eq(V.voteNextState("up", "bogus"), { vote: "up", previous: "up" }));

// 2) applyVoteDelta: el delta se aplica al anterior y al nuevo.
check("primer up", eq(V.applyVoteDelta({ up: 0, down: 0 }, "none", "up"), { up: 1, down: 0, score: 1 }));
check("retirar up", eq(V.applyVoteDelta({ up: 5, down: 2 }, "up", "none"), { up: 4, down: 2, score: 2 }));
check("cambiar up a down", eq(V.applyVoteDelta({ up: 5, down: 2 }, "up", "down"), { up: 4, down: 3, score: 1 }));
check("retirar sin conteo no baja de 0", eq(V.applyVoteDelta({ up: 0, down: 0 }, "up", "none"), { up: 0, down: 0, score: 0 }));
check("neto negativo", eq(V.applyVoteDelta({ up: 3, down: 3 }, "none", "down"), { up: 3, down: 4, score: -1 }));
check("sin cambio", eq(V.applyVoteDelta({ up: 2, down: 1 }, "none", "none"), { up: 2, down: 1, score: 1 }));

// 3) voteScore: neto de positivos menos negativos.
check("score 5-2", V.voteScore(5, 2) === 3);
check("score 0-0", V.voteScore(0, 0) === 0);
check("score negativo", V.voteScore(2, 5) === -3);

if (failures.length) {
  console.error("FALLOS: " + failures.join("; "));
  process.exit(1);
}
console.log("Votos OK");
