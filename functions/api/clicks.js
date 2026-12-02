// functions/api/clicks.js — colector de clics salientes (P0-3).
//
// Cada clic en un botón de compra envía un beacon POST con
// {product_id, store, page}. Sin KV/D1 todavía: el evento queda en los
// logs de la Function (dashboard de Cloudflare → Pages → gangaka →
// Logs). La agregación (conteos por producto/tienda/día) necesita un
// binding KV — ver docs/CLICS.md.
//
// No guarda IPs ni cookies; el payload no incluye datos personales.
export async function onRequestPost(context) {
  try {
    const body = await context.request.json();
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
