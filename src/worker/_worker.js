// src/worker/_worker.js — Pages Advanced Mode (P0-3).
//
// Cloudflare Pages en modo Direct Upload NO compila un directorio
// functions/ (se serviría como archivo estático). En cambio, un
// _worker.js autocontenido en la raíz de la salida sí se despliega
// como Worker del proyecto (modo avanzado) y recibe TODAS las
// peticiones: este worker atiende POST /api/clicks y pasa el resto
// a los activos estáticos con env.ASSETS.fetch().
//
// Sin KV/D1 todavía: el evento queda en los logs del Worker
// (dashboard de Cloudflare → Workers & Pages → gangaka → Logs).
// La agregación (conteos por producto/tienda/día) necesita un
// binding KV — ver docs/CLICS.md.
//
// No guarda IPs ni cookies; el payload no incluye datos personales.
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
    return env.ASSETS.fetch(request);
  },
};
