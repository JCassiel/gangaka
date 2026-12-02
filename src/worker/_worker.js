// src/worker/_worker.js — Pages Advanced Mode (P0-3, P0-3b).
//
// Cloudflare Pages en modo Direct Upload NO compila un directorio
// functions/ (se serviría como archivo estático). En cambio, un
// _worker.js autocontenido en la raíz de la salida sí se despliega
// como Worker del proyecto (modo avanzado) y recibe TODAS las
// peticiones: este worker atiende POST /api/clicks, GET /api/clicks
// y POST /api/vitals, y pasa el resto a los activos estáticos con
// env.ASSETS.fetch().
//
// Conteos de clics (P0-3b): binding KV CLICS_KV, namespace
// "gangaka-clics" (creado por dashboard 2 dic 2026, entorno
// Production). Claves:
//   clics:total:<product_id>
//   clics:total:<product_id>:<store>
//   clics:<yyyy-mm-dd>:<product_id>:<store>
// Los incrementos van con ctx.waitUntil para no retrasar el 204.
// KV no tiene incremento atómico: a este volumen los conteos son
// aproximados (una escritura concurrente puede pisar a otra).
// Si el binding falta o el incremento falla, el beacon sigue
// devolviendo 204: nunca se rompe el clic por el conteo.
//
// No guarda IPs ni cookies; los payloads no incluyen datos personales.

function todayUTC() {
  return new Date().toISOString().slice(0, 10);
}

async function kvIncr(kv, key) {
  const cur = await kv.get(key);
  const n = (cur === null ? 0 : parseInt(cur, 10) || 0) + 1;
  await kv.put(key, String(n));
}

async function kvCount(kv, key) {
  const raw = await kv.get(key);
  return raw === null ? 0 : parseInt(raw, 10) || 0;
}

async function kvListCounts(kv, prefix) {
  // {sufijo: conteo} para todas las claves con ese prefijo.
  const out = {};
  let cursor;
  do {
    const page = await kv.list({ prefix, cursor });
    for (const k of page.keys) {
      out[k.name.slice(prefix.length)] = await kvCount(kv, k.name);
    }
    cursor = page.list_complete ? undefined : page.cursor;
  } while (cursor);
  return out;
}

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    if (url.pathname === "/api/clicks" && request.method === "POST") {
      try {
        const body = await request.json();
        const product_id = typeof body?.product_id === "string" ? body.product_id : "";
        const store = typeof body?.store === "string" && body.store
          ? body.store : "unknown";
        const page = typeof body?.page === "string" ? body.page : "";
        if (!product_id) {
          return new Response(null, { status: 400 });
        }
        console.log(JSON.stringify({
          event: "outgoing_click",
          product_id,
          store,
          page,
          ts: new Date().toISOString(),
        }));
        if (env.CLICS_KV) {
          const day = todayUTC();
          ctx.waitUntil((async () => {
            await Promise.all([
              kvIncr(env.CLICS_KV, `clics:total:${product_id}`),
              kvIncr(env.CLICS_KV, `clics:total:${product_id}:${store}`),
              kvIncr(env.CLICS_KV, `clics:${day}:${product_id}:${store}`),
            ]);
          })().catch((e) => console.log(JSON.stringify({
            event: "kv_error", error: String(e),
          }))));
        }
        return new Response(null, { status: 204 });
      } catch (e) {
        return new Response(null, { status: 400 });
      }
    }
    if (url.pathname === "/api/clicks" && request.method === "GET") {
      // P0-3b: lectura de conteos. ?product=<id> obligatorio.
      const product_id = url.searchParams.get("product") || "";
      if (!product_id || !/^[A-Za-z0-9_-]{1,100}$/.test(product_id)) {
        return new Response(null, { status: 400 });
      }
      if (!env.CLICS_KV) {
        return Response.json({
          product_id, total: 0, by_store: {}, last_7_days: {},
        });
      }
      const total = await kvCount(env.CLICS_KV, `clics:total:${product_id}`);
      const by_store = await kvListCounts(
        env.CLICS_KV, `clics:total:${product_id}:`);
      const last_7_days = {};
      const now = new Date();
      for (let i = 0; i < 7; i++) {
        const d = new Date(now.getTime() - i * 86400000)
          .toISOString().slice(0, 10);
        const day = await kvListCounts(
          env.CLICS_KV, `clics:${d}:${product_id}:`);
        if (Object.keys(day).length) {
          last_7_days[d] = day;
        }
      }
      return Response.json({ product_id, total, by_store, last_7_days },
        { headers: { "Cache-Control": "no-store" } });
    }
    if (url.pathname === "/api/vitals" && request.method === "POST") {
      // P1-22: Core Web Vitals reales (LCP, CLS, INP aproximado) medidos
      // en el navegador con PerformanceObserver (ver main.js). Sin KV,
      // quedan en los logs del Worker (ver docs/RENDIMIENTO.md).
      try {
        const body = await request.json();
        const path = typeof body?.path === "string" ? body.path.slice(0, 200) : "";
        const lcp = typeof body?.lcp_ms === "number" ? body.lcp_ms : null;
        const cls = typeof body?.cls === "number" ? body.cls : null;
        const inp = typeof body?.inp_ms === "number" ? body.inp_ms : null;
        if (!path || lcp === null || lcp < 0) {
          return new Response(null, { status: 400 });
        }
        console.log(JSON.stringify({
          event: "web_vitals",
          path,
          lcp_ms: lcp,
          cls,
          inp_ms: inp,
          ts: new Date().toISOString(),
        }));
        return new Response(null, { status: 204 });
      } catch (e) {
        return new Response(null, { status: 400 });
      }
    }
    return env.ASSETS.fetch(request);
  },
};
