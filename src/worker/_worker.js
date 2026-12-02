// src/worker/_worker.js — Pages Advanced Mode (P0-3).
//
// Cloudflare Pages en modo Direct Upload NO compila un directorio
// functions/ (se serviría como archivo estático). En cambio, un
// _worker.js autocontenido en la raíz de la salida sí se despliega
// como Worker del proyecto (modo avanzado) y recibe TODAS las
// peticiones: este worker atiende POST /api/clicks y POST /api/vitals
// y pasa el resto a los activos estáticos con env.ASSETS.fetch().
//
// Sin KV/D1 todavía: los eventos quedan en los logs del Worker
// (dashboard de Cloudflare → Workers & Pages → gangaka → Logs).
// La agregación (conteos por producto/tienda/día) necesita un
// binding KV — ver docs/CLICS.md.
//
// No guarda IPs ni cookies; los payloads no incluyen datos personales.
export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    if (url.pathname === "/api/clicks" && request.method === "POST") {
      try {
        const body = await request.json();
        const product_id = typeof body?.product_id === "string" ? body.product_id : "";
        const store = typeof body?.store === "string" ? body.store : "";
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
        return new Response(null, { status: 204 });
      } catch (e) {
        return new Response(null, { status: 400 });
      }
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
