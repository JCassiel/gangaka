// src/worker/_worker.js — Pages Advanced Mode (P0-3, P0-3b, G-VOTO).
//
// Cloudflare Pages en modo Direct Upload NO compila un directorio
// functions/ (se serviría como archivo estático). En cambio, un
// _worker.js autocontenido en la raíz de la salida sí se despliega
// como Worker del proyecto (modo avanzado) y recibe TODAS las
// peticiones: este worker atiende POST /api/clicks, GET /api/clicks,
// POST /api/vitals, POST /api/votes y GET /api/votes, y pasa el resto
// a los activos estáticos con env.ASSETS.fetch().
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
// Votos comunitarios (G-VOTO, 3 dic 2026): mismo namespace y binding.
// Claves:
//   votos:total:<product_id>:up
//   votos:total:<product_id>:down
// Un voto por navegador por producto se guarda en localStorage del
// cliente (gangaka:voto:<id>); el servidor solo aplica el delta que el
// cliente declara (previous -> vote) y limita el abuso por IP con dos
// claves de corta vida (hash SHA-256 de la IP, TTL 60 s; nunca la IP
// en claro ni cookies):
//   votos:rl:<sha256(ip)>            — máx. 10 votos/min por IP
//   votos:rl:<sha256(ip)>:<product>  — 1 cambio por producto cada 60 s
// Sin KV, el voto se acepta (200) con los conteos calculados en
// memoria, pero no persiste.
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

// G-VOTO: hash de la IP solo para el límite de abuso (TTL 60 s).
async function sha256Hex(text) {
  const buf = await crypto.subtle.digest(
    "SHA-256", new TextEncoder().encode(text));
  return [...new Uint8Array(buf)]
    .map((b) => b.toString(16).padStart(2, "0")).join("");
}

// G-VOTO: límite de abuso en memoria del isolate (0 ops KV). Máx. 10 votos/min
// por IP y 1 cambio por producto cada 60 s.
const voteRlMin = new Map();
const voteRlProd = new Map();
function isVoteRateLimited(ipHash, productId) {
  const now = Date.now();
  if (voteRlMin.size > 2000) {
    for (const [k, v] of voteRlMin) if (now - v.at > 60000) voteRlMin.delete(k);
  }
  if (voteRlProd.size > 4000) {
    for (const [k, v] of voteRlProd) if (now - v > 60000) voteRlProd.delete(k);
  }
  const prodKey = `${ipHash}|${productId}`;
  const lastProd = voteRlProd.get(prodKey);
  if (lastProd && now - lastProd < 60000) return true;
  const rec = voteRlMin.get(ipHash);
  if (rec && now - rec.at < 60000 && rec.count >= 10) return true;
  if (!rec || now - rec.at >= 60000) {
    voteRlMin.set(ipHash, { at: now, count: 1 });
  } else {
    rec.count += 1;
  }
  voteRlProd.set(prodKey, now);
  return false;
}

function voteCounts(up, down) {
  return { up, down, score: up - down };
}

// In-memory per-isolate rate limiter for clicks (zero KV ops).
// Blocks bot loops and accidental double-fires without hitting KV.
const clickRl = new Map();
function isClickRateLimited(ip, key) {
  const now = Date.now();
  if (clickRl.size > 2000) {
    for (const [k, v] of clickRl) if (now - v.at > 60000) clickRl.delete(k);
  }
  const id = `${ip}|${key}`;
  const rec = clickRl.get(id);
  if (!rec || now - rec.at > 60000) {
    clickRl.set(id, { at: now, count: 1 });
    return false;
  }
  if (rec.count >= 10) return true;
  rec.count += 1;
  return false;
}

// In-memory per-isolate daily rate limiter for comunidad (zero KV ops).
const comunidadRl = new Map();
function isComunidadRateLimited(day, alias, bucket, max) {
  if (comunidadRl.size > 4000) {
    for (const k of comunidadRl.keys()) if (!k.startsWith(day + "|")) comunidadRl.delete(k);
  }
  const id = `${day}|${alias}|${bucket}`;
  const used = comunidadRl.get(id) || 0;
  if (used >= max) return true;
  comunidadRl.set(id, used + 1);
  return false;
}

// Isolate cache (300 s) for daily comunidad podio counts so misses for
// different ?product=<slug> don't repeat kv.list + N kv.get.
let podioCache = { day: "", at: 0, counts: null };

async function kvIncrClickAgg(kv, productId, store, day) {
  const key = `clics:agg:${productId}`;
  let data;
  try {
    const raw = await kv.get(key);
    data = raw ? JSON.parse(raw) : { total: 0, by_store: {}, days: {} };
  } catch {
    data = { total: 0, by_store: {}, days: {} };
  }
  if (!data || typeof data !== "object") data = { total: 0, by_store: {}, days: {} };
  if (!data.by_store || typeof data.by_store !== "object") data.by_store = {};
  if (!data.days || typeof data.days !== "object") data.days = {};
  data.total = (parseInt(data.total, 10) || 0) + 1;
  data.by_store[store] = (parseInt(data.by_store[store], 10) || 0) + 1;
  if (!data.days[day] || typeof data.days[day] !== "object") data.days[day] = {};
  data.days[day][store] = (parseInt(data.days[day][store], 10) || 0) + 1;
  // Prune days older than 14 days to keep the JSON small.
  const dayKeys = Object.keys(data.days).sort();
  if (dayKeys.length > 14) {
    for (const old of dayKeys.slice(0, dayKeys.length - 14)) delete data.days[old];
  }
  await kv.put(key, JSON.stringify(data));
}

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    if (url.pathname.startsWith("/api/cuenta")) {
      return cuentaG(request, env, url);
    }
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
        const ip = request.headers.get("CF-Connecting-IP") || "anon";
        if (env.CLICS_KV && !isClickRateLimited(ip, product_id)) {
          const day = todayUTC();
          ctx.waitUntil(
            kvIncrClickAgg(env.CLICS_KV, product_id, store, day)
              .catch((e) => console.log(JSON.stringify({
                event: "kv_error", error: String(e),
              }))));
        }
        return new Response(null, { status: 204 });
      } catch (e) {
        return new Response(null, { status: 400 });
      }
    }
    if (url.pathname === "/api/clicks" && request.method === "GET") {
      // P0-3b: lectura de conteos agregados (0 kv.list, 1 kv.get, edge cache 300s).
      const product_id = url.searchParams.get("product") || "";
      if (!product_id || !/^[A-Za-z0-9_-]{1,100}$/.test(product_id)) {
        return new Response(null, { status: 400 });
      }
      const cacheKey = new Request(url.origin + "/api/clicks?product=" + product_id);
      const edgeCache = (typeof caches !== "undefined" && caches.default) ? caches.default : null;
      if (edgeCache) {
        const hit = await edgeCache.match(cacheKey);
        if (hit) return hit;
      }
      if (!env.CLICS_KV) {
        return Response.json({
          product_id, total: 0, by_store: {}, last_7_days: {},
        });
      }
      let total = 0;
      let by_store = {};
      const last_7_days = {};
      try {
        const raw = await env.CLICS_KV.get(`clics:agg:${product_id}`);
        if (raw) {
          const data = JSON.parse(raw);
          total = parseInt(data?.total, 10) || 0;
          by_store = (data?.by_store && typeof data.by_store === "object") ? data.by_store : {};
          const days = (data?.days && typeof data.days === "object") ? data.days : {};
          const now = new Date();
          for (let i = 0; i < 7; i++) {
            const d = new Date(now.getTime() - i * 86400000).toISOString().slice(0, 10);
            if (days[d] && typeof days[d] === "object" && Object.keys(days[d]).length) {
              last_7_days[d] = days[d];
            }
          }
        }
      } catch (e) {
        console.log(JSON.stringify({ event: "kv_error", error: String(e) }));
      }
      const resp = Response.json({ product_id, total, by_store, last_7_days },
        { headers: { "Cache-Control": "public, max-age=300, s-maxage=300" } });
      if (edgeCache && ctx?.waitUntil) ctx.waitUntil(edgeCache.put(cacheKey, resp.clone()).catch(() => {}));
      return resp;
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
    if (url.pathname === "/api/votes" && request.method === "POST") {
      // G-VOTO: un voto por producto. Body:
      // {product_id, vote: "up"|"down"|"none",
      //  previous: "up"|"down"|"none"} — el cliente declara su voto
      // anterior (localStorage) y el servidor aplica el delta.
      try {
        const body = await request.json();
        const product_id = typeof body?.product_id === "string"
          ? body.product_id : "";
        const vote = body?.vote === "up" || body?.vote === "down"
          ? body.vote : "none";
        const previous = body?.previous === "up"
          || body?.previous === "down" ? body.previous : "none";
        if (!product_id || !/^[A-Za-z0-9_-]{1,100}$/.test(product_id)) {
          return new Response(null, { status: 400 });
        }
        if (vote === "none" && previous === "none") {
          return new Response(null, { status: 400 });
        }
        let up = 0;
        let down = 0;
        let prevUp = 0;
        let prevDown = 0;
        if (env.CLICS_KV) {
          const ip = request.headers.get("CF-Connecting-IP") || "";
          const ipHash = ip ? await sha256Hex(ip) : "sin-ip";
          if (isVoteRateLimited(ipHash, product_id)) {
            return new Response(null, { status: 429 });
          }
          [up, down] = await Promise.all([
            kvCount(env.CLICS_KV, `votos:total:${product_id}:up`),
            kvCount(env.CLICS_KV, `votos:total:${product_id}:down`),
          ]);
          prevUp = up;
          prevDown = down;
        }
        if (previous === "up") up = Math.max(0, up - 1);
        if (previous === "down") down = Math.max(0, down - 1);
        if (vote === "up") up += 1;
        if (vote === "down") down += 1;
        console.log(JSON.stringify({
          event: "vote",
          product_id, vote, previous,
          ts: new Date().toISOString(),
        }));
        if (env.CLICS_KV) {
          // Como los clics: sin incremento atómico, los conteos son
          // aproximados si dos votos llegan a la vez.
          // Solo escribir el contador que cambió (1 put en voto normal vs 2).
          const puts = [];
          if (up !== prevUp) puts.push(env.CLICS_KV.put(`votos:total:${product_id}:up`, String(up)));
          if (down !== prevDown) puts.push(env.CLICS_KV.put(`votos:total:${product_id}:down`, String(down)));
          if (puts.length) {
            ctx.waitUntil(Promise.all(puts).catch((e) => console.log(JSON.stringify({
              event: "kv_error", error: String(e),
            }))));
          }
        }
        return Response.json(
          { product_id, ...voteCounts(up, down) },
          { headers: { "Cache-Control": "no-store" } });
      } catch (e) {
        return new Response(null, { status: 400 });
      }
    }
    if (url.pathname === "/api/votes" && request.method === "GET") {
      // G-VOTO: lectura de conteos. ?product=<id> (un producto) o
      // ?products=<id1>,<id2>,... (lote, máx. 100, para los listados).
      const single = url.searchParams.get("product") || "";
      const batch = url.searchParams.get("products") || "";
      const ids = single ? [single]
        : batch.split(",").map((s) => s.trim()).filter(Boolean);
      if (!ids.length || ids.length > 100) {
        return new Response(null, { status: 400 });
      }
      for (const id of ids) {
        if (!/^[A-Za-z0-9_-]{1,100}$/.test(id)) {
          return new Response(null, { status: 400 });
        }
      }
      const votes = {};
      const cacheKey = new Request(url.origin + "/api/votes?" + (single ? "product=" + single : "products=" + ids.join(",")));
      const edgeCache = (typeof caches !== "undefined" && caches.default) ? caches.default : null;
      if (edgeCache) {
        const hit = await edgeCache.match(cacheKey);
        if (hit) return hit;
      }
      if (env.CLICS_KV) {
        try {
          const entries = await Promise.all(ids.map(async (id) => {
            const [up, down] = await Promise.all([
              kvCount(env.CLICS_KV, `votos:total:${id}:up`),
              kvCount(env.CLICS_KV, `votos:total:${id}:down`),
            ]);
            return [id, voteCounts(up, down)];
          }));
          for (const [id, counts] of entries) votes[id] = counts;
        } catch (e) {
          console.log(JSON.stringify({ event: "kv_error", error: String(e) }));
          for (const id of ids) votes[id] = voteCounts(0, 0);
        }
      } else {
        for (const id of ids) votes[id] = voteCounts(0, 0);
      }
      const resp = single
        ? Response.json({ product_id: single, ...votes[single] },
            { headers: { "Cache-Control": "public, max-age=120, s-maxage=120" } })
        : Response.json({ votes },
            { headers: { "Cache-Control": "public, max-age=120, s-maxage=120" } });
      if (edgeCache && ctx?.waitUntil) ctx.waitUntil(edgeCache.put(cacheKey, resp.clone()).catch(() => {}));
      return resp;
    }

    // Comunidad MVP (21 dic): votos un toque, comentarios cortos y podio.
    if (url.pathname === "/api/comunidad" && request.method === "POST") {
      try {
        const body = await request.json();
        const alias = String(body?.alias || "").slice(0, 40);
        const emoji = String(body?.emoji || "🦝").slice(0, 4);
        const product = String(body?.product || "").slice(0, 100);
        const action = String(body?.action || "").slice(0, 40);
        let text = String(body?.text || "").slice(0, 180).replace(/https?:\/\/\S+/g, "").replace(/www\.\S+/g, "").replace(/<[^>]*>/g, "").replace(/[\u0000-\u001f\u007f]/g, " ").trim();
        const bad = /(puto|puta|mierda|pendejo|idiota|estupido|estúpido|imbecil|imbécil|culero|verga|pinche)/i;
        if (bad.test(text) || /(union\s+select|drop\s+table|insert\s+into|delete\s+from|--|;\s*select)/i.test(text)) return new Response(null, { status: 422 });
        // Lista blanca estricta: nada de HTML en alias/emoji/producto/accion (anti-XSS).
        const emojisOk = ["🦝","🦎","🐾","🐕","🦫","🦉"];
        const accionesOk = ["si","no","Lo quiero ❤️","Paso","comentario","respuesta","voto_comentario","estrellas","idea","reporte","reporte_comentario"];
        if (!/^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9]{3,30}$/.test(alias) || !emojisOk.includes(emoji)
            || !/^[a-z0-9][a-z0-9-]{0,99}$/.test(product) || !accionesOk.includes(action)
            || !env.CLICS_KV) return new Response(null, { status: 400 });
        const day = todayUTC();
        // Limite diario por alias en memoria del isolate (0 ops KV).
        const bucket = action === "comentario" ? "comentario" : "accion";
        const limitMax = action === "comentario" ? 10 : 40;
        if (isComunidadRateLimited(day, alias, bucket, limitMax)) {
          return new Response(null, { status: 429 });
        }
        // Reportar no da puntos al instante: la medalla llega solo si se valida.
        const pts = (action === "comentario" || action === "respuesta") ? 15 : (action === "reporte" || action === "reporte_comentario") ? 0 : 5;
        let cur = 0;
        let nextPts = 0;
        if (pts > 0) {
          const scoreKey = `comunidad:puntos:${day}:${alias}`;
          cur = parseInt(await env.CLICS_KV.get(scoreKey) || "0", 10) || 0;
          nextPts = Math.min(cur + pts, 60);
          if (nextPts !== cur) {
            await env.CLICS_KV.put(scoreKey, String(nextPts), { expirationTtl: 60*60*24*8 });
          }
        }
        // KV 26 dic: sin put de perfil por accion; el emoji viaja en feed/comentario.
        let comentarioId = null;
        if ((action === "comentario" || action === "respuesta") && text.length >= 3) {
          const key = `comunidad:comentarios:${product}`;
          const list = JSON.parse(await env.CLICS_KV.get(key) || "[]");
          const ts = Date.now(); comentarioId = String(ts);
          const padre = action === "respuesta" ? String(body?.padre || "").slice(0, 30) : null;
          list.unshift({ id: comentarioId, alias, emoji, text, ts, padre: /^\d{10,16}$/.test(padre || "") ? padre : null, votos: 0 });
          await env.CLICS_KV.put(key, JSON.stringify(list.slice(0, 100)));
        }
        if (action === "idea") {
          if (text.length < 3) return new Response(null, { status: 400 });
          const key = `comunidad:ideas:${day}:${alias}:${Date.now()}`;
          await env.CLICS_KV.put(key, JSON.stringify({ alias, emoji, texto: text, ts: Date.now() }), { expirationTtl: 60*60*24*180 });
          return Response.json({ ok: true, puntos: 25 });
        }
        if (action === "estrellas") {
          const valor = parseInt(text, 10);
          if (![1, 2, 3, 4, 5].includes(valor)) return new Response(null, { status: 400 });
          const eKey = `comunidad:estrellas:${product}:${alias}`;
          await env.CLICS_KV.put(eKey, String(valor), { expirationTtl: 60*60*24*180 });
          return Response.json({ ok: true });
        }
        if (action === "voto_comentario") {
          const target = text.slice(0, 30);
          if (!/^\d{10,16}$/.test(target)) return new Response(null, { status: 400 });
          const vKey = `comunidad:votos-com:${product}:${target}`;
          const votantes = JSON.parse(await env.CLICS_KV.get(vKey) || "[]");
          const key = `comunidad:comentarios:${product}`;
          const list = JSON.parse(await env.CLICS_KV.get(key) || "[]");
          const ya = votantes.includes(alias);
          if (ya) { const i = votantes.indexOf(alias); votantes.splice(i, 1); } else votantes.push(alias);
          for (const c of list) if (String(c.id || c.ts) === target) c.votos = votantes.length;
          await env.CLICS_KV.put(vKey, JSON.stringify(votantes), { expirationTtl: 60*60*24*90 });
          await env.CLICS_KV.put(key, JSON.stringify(list.slice(0, 100)));
          return Response.json({ ok: true, votos: votantes.length, votado: !ya });
        }
        if (action === "reporte_comentario") {
          // text = id del comentario. Un reporte por alias; con 3 distintos se oculta para revision.
          const target = text.slice(0, 30);
          if (!/^\d{10,16}$/.test(target)) return new Response(null, { status: 400 });
          const rKey = `comunidad:reportes:${product}:${target}`;
          const reportes = JSON.parse(await env.CLICS_KV.get(rKey) || "[]");
          if (!reportes.includes(alias)) {
            reportes.push(alias);
            await env.CLICS_KV.put(rKey, JSON.stringify(reportes), { expirationTtl: 60*60*24*90 });
          }
          if (reportes.length >= 3) {
            const key = `comunidad:comentarios:${product}`;
            const list = JSON.parse(await env.CLICS_KV.get(key) || "[]");
            for (const c of list) if (String(c.id || c.ts) === target) c.hidden = true;
            await env.CLICS_KV.put(key, JSON.stringify(list.slice(0, 50)));
            const feed = JSON.parse(await env.CLICS_KV.get("comunidad:feed") || "[]");
            await env.CLICS_KV.put("comunidad:feed", JSON.stringify(feed.filter((x) => String(x.id || "") !== target)));
          }
          return Response.json({ ok: true, reportes: reportes.length });
        }
        const feedKey = "comunidad:feed";
        const feed = JSON.parse(await env.CLICS_KV.get(feedKey) || "[]");
        feed.unshift({ id: comentarioId, alias, emoji, product, action, text: (action === "comentario" || action === "respuesta") ? text : "", ts: Date.now() });
        await env.CLICS_KV.put(feedKey, JSON.stringify(feed.slice(0, 100)));
        return Response.json({ ok: true, points: Math.min(cur + pts, 60) });
      } catch (e) { return new Response(null, { status: 400 }); }
    }
    if (url.pathname === "/api/comunidad" && request.method === "GET") {
      if (!env.CLICS_KV) return Response.json({ podio: [], feed: [], comentarios: [] });
      const productRaw = url.searchParams.get("product") || "";
      const product = /^[a-z0-9][a-z0-9-]{0,99}$/.test(productRaw) ? productRaw : "";
      // KV 30 dic: respuesta publica cacheada en el edge 300 s; las
      // visitas repetidas no tocan KV (frescura de minutos, aceptada).
      const cacheKey = new Request(url.origin + "/api/comunidad?product=" + product);
      const edgeCache = (typeof caches !== "undefined" && caches.default) ? caches.default : null;
      if (edgeCache) { const hit = await edgeCache.match(cacheKey); if (hit) return hit; }
      try {
        const day = todayUTC();
        const nowMs = Date.now();
        let counts;
        if (podioCache.day === day && podioCache.counts && nowMs - podioCache.at < 300000) {
          counts = podioCache.counts;
        } else {
          counts = await kvListCounts(env.CLICS_KV, `comunidad:puntos:${day}:`);
          podioCache = { day, at: nowMs, counts };
        }
        const podio = Object.entries(counts).map(([alias, points]) => ({ alias, points }))
          .sort((a, b) => b.points - a.points).slice(0, 10);
        const feed = JSON.parse(await env.CLICS_KV.get("comunidad:feed") || "[]");
        // Emoji del podio desde el propio feed: cero get de perfil.
        const emojiPorAlias = {};
        for (const x of feed) if (x.alias && x.emoji && !emojiPorAlias[x.alias]) emojiPorAlias[x.alias] = x.emoji;
        for (const item of podio) item.emoji = emojiPorAlias[item.alias] || "🦝";
        const comentarios = (product ? JSON.parse(await env.CLICS_KV.get(`comunidad:comentarios:${product}`) || "[]") : []).filter((c) => !c.hidden);
        let estrellas = { promedio: 0, total: 0 };
        if (product) {
          const vals = await kvListCounts(env.CLICS_KV, `comunidad:estrellas:${product}:`);
          const nums = Object.values(vals).map((v) => parseInt(v, 10)).filter((v) => v >= 1 && v <= 5);
          if (nums.length) estrellas = { promedio: Math.round(nums.reduce((a, b) => a + b, 0) / nums.length * 10) / 10, total: nums.length };
        }
        const hoy = feed.filter((x) => Date.now() - x.ts < 86400e3);
        const porProducto = {};
        for (const x of hoy) porProducto[x.product] = (porProducto[x.product] || 0) + 1;
        const caliente = Object.entries(porProducto).map(([product, actividad]) => ({ product, actividad }))
          .sort((a, b) => b.actividad - a.actividad).slice(0, 8);
        const resp = Response.json({ podio, feed: feed.slice(0, 30), comentarios, caliente, estrellas },
          { headers: { "Cache-Control": "public, max-age=300, s-maxage=300" } });
        if (edgeCache && ctx?.waitUntil) ctx.waitUntil(edgeCache.put(cacheKey, resp.clone()).catch(() => {}));
        return resp;
      } catch (e) {
        console.log(JSON.stringify({ event: "kv_error", error: String(e) }));
        return Response.json({ podio: [], feed: [], comentarios: [], caliente: [], estrellas: { promedio: 0, total: 0 } },
          { headers: { "Cache-Control": "public, max-age=60, s-maxage=60" } });
      }
    }
    // Cabeceras de seguridad en cada respuesta estática (loop nocturno
    // 14 dic 2026, mismo set que TrabajaIA; sin CSP a propósito por
    // scripts/estilos inline). Las rutas /api/* responden antes y no
    // pasan por aquí.
    // Política de expiración SEO: flash deals irrelevantes expirados
    // listados en /gone-urls.json devuelven HTTP 410 Gone.
    if (request.method === "GET" && url.pathname.startsWith("/producto/")) {
      try {
        const goneReq = new Request(new URL("/gone-urls.json", url.origin).toString());
        const goneRes = await env.ASSETS.fetch(goneReq);
        if (goneRes && goneRes.ok) {
          const goneList = await goneRes.json();
          const normPath = url.pathname.endsWith("/") ? url.pathname : `${url.pathname}/`;
          if (Array.isArray(goneList) && (goneList.includes(normPath) || goneList.includes(url.pathname))) {
            return new Response("410 Gone", {
              status: 410,
              headers: {
                "content-type": "text/plain; charset=utf-8",
                "x-robots-tag": "noindex",
                "cache-control": "public, max-age=3600",
              },
            });
          }
        }
      } catch (_) { /* Si no existe gone-urls.json, continúa normal. */ }
    }
    const response = await env.ASSETS.fetch(request);
    const headers = new Headers(response.headers);
    // Migrar sesiones HttpOnly anteriores sin consultar KV ni personalizar el HTML.
    if (/^\/cazadores\/?$/.test(url.pathname) && request.method === "GET") {
      const cookies = request.headers.get("Cookie") || "";
      const hasSession = /(?:^|;\s*)gangaka_cuenta=[^;]+/.test(cookies);
      const hasHint = /(?:^|;\s*)__Host-gangaka_hint=1(?:;|$)/.test(cookies);
      if (hasSession !== hasHint) {
        headers.set("Cache-Control", "private, no-store");
        headers.append("Set-Cookie", cuentaHintG(hasSession));
      }
    }
    headers.set("X-Frame-Options", "DENY");
    headers.set("X-Content-Type-Options", "nosniff");
    headers.set("Referrer-Policy", "strict-origin-when-cross-origin");
    headers.set("Permissions-Policy",
      "camera=(), microphone=(), geolocation=(), payment=()");
    headers.set("Cross-Origin-Opener-Policy", "same-origin");
    return new Response(response.body, {
      status: response.status,
      statusText: response.statusText,
      headers,
    });
  },
};

/* Cuenta con Google (23 dic 2026): GIS en el cliente, JWT verificado
   contra Google, sesión opaca en KV CLICS_KV, perfil cazador guardado
   por cuenta. El modo invitado/local no cambia. */
const GOOGLE_CLIENT_ID_G = "379707724920-ci121rae0vce6rtks0oohj0ikoqegj07.apps.googleusercontent.com";
const CUENTA_COOKIE_G = "gangaka_cuenta";
function b64urlDecodeG(s){s=s.replace(/-/g,"+").replace(/_/g,"/");while(s.length%4)s+="=";return Uint8Array.from(atob(s),c=>c.charCodeAt(0))}
async function verifyGoogleJwtG(token){
  const parts=String(token||"").split("."); if(parts.length!==3) throw new Error("token");
  const head=JSON.parse(new TextDecoder().decode(b64urlDecodeG(parts[0])));
  const payload=JSON.parse(new TextDecoder().decode(b64urlDecodeG(parts[1])));
  if(payload.aud!==GOOGLE_CLIENT_ID_G) throw new Error("aud");
  if(!["accounts.google.com","https://accounts.google.com"].includes(payload.iss)) throw new Error("iss");
  if(payload.exp*1000<Date.now()) throw new Error("exp");
  const jwks=await (await fetch("https://www.googleapis.com/oauth2/v3/certs")).json();
  const jwk=jwks.keys.find(k=>k.kid===head.kid); if(!jwk) throw new Error("kid");
  const key=await crypto.subtle.importKey("jwk",jwk,{name:"RSASSA-PKCS1-v1_5",hash:"SHA-256"},false,["verify"]);
  const ok=await crypto.subtle.verify("RSASSA-PKCS1-v1_5",key,b64urlDecodeG(parts[2]),new TextEncoder().encode(parts[0]+"."+parts[1]));
  if(!ok) throw new Error("sig");
  return payload;
}
function cuentaCookieG(request){
  const raw=(request.headers.get("Cookie")||"").split(";").map(s=>s.trim()).find(s=>s.startsWith(CUENTA_COOKIE_G+"="));
  return raw?decodeURIComponent(raw.slice(CUENTA_COOKIE_G.length+1)):null;
}
// Indicio sin identidad ni autoridad. Solo la sesión en KV autentica.
function cuentaHintG(active) {
  return "__Host-gangaka_hint=" + (active ? "1" : "") +
    "; Path=/; Secure; SameSite=Lax; Max-Age=" + (active ? 90*86400 : 0);
}
async function cuentaG(request,env,url){
  const j=(d,st=200,h={})=>Response.json(d,{status:st,headers:{"Cache-Control":"no-store","X-Robots-Tag":"noindex",...h}});
  function sessionResponse(data, cookie, active) {
    const response = j(data);
    response.headers.append("Set-Cookie", cookie);
    response.headers.append("Set-Cookie", cuentaHintG(active));
    return response;
  }
  try{
    if(!env.CLICS_KV) return j({ok:false,error:"Cuenta aún no disponible."},503);
    if(url.pathname==="/api/cuenta/google"&&request.method==="POST"){
      const body=await request.json().catch(()=>({}));
      const p=await verifyGoogleJwtG(body.credential);
      const sid=crypto.randomUUID()+crypto.randomUUID();
      const nombre=String(p.given_name||p.name||"").slice(0,40);
      await env.CLICS_KV.put("cuenta:sesion:"+sid,JSON.stringify({sub:p.sub,nombre}),{expirationTtl:90*86400});
      const perfil=JSON.parse(await env.CLICS_KV.get("cuenta:v1:"+p.sub)||"null");
      const cookie=CUENTA_COOKIE_G+"="+encodeURIComponent(sid)+"; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age="+(90*86400);
      return sessionResponse({ok:true,nombre,perfil}, cookie, true);
    }
    const sid=cuentaCookieG(request);
    const sesion=sid?JSON.parse(await env.CLICS_KV.get("cuenta:sesion:"+sid)||"null"):null;
    if(url.pathname==="/api/cuenta"&&request.method==="GET"){
      if(!sesion) return j({ok:true,conectado:false});
      const perfil=JSON.parse(await env.CLICS_KV.get("cuenta:v1:"+sesion.sub)||"null");
      return j({ok:true,conectado:true,nombre:sesion.nombre,perfil});
    }
    if(url.pathname==="/api/cuenta/salir"&&request.method==="POST"){
      if(sid && sesion) await env.CLICS_KV.delete("cuenta:sesion:"+sid);
      return sessionResponse({ok:true}, CUENTA_COOKIE_G+"=; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age=0", false);
    }
    if(!sesion) return j({ok:false,error:"Inicia sesión con Google."},401);
    if(url.pathname==="/api/cuenta/perfil"&&request.method==="POST"){
      const body=await request.json().catch(()=>({}));
      const p=body.perfil&&typeof body.perfil==="object"?body.perfil:{};
      const perfil={alias:String(p.alias||"").slice(0,40),emoji:String(p.emoji||"🦊").slice(0,4)};
      await env.CLICS_KV.put("cuenta:v1:"+sesion.sub,JSON.stringify(perfil));
      return j({ok:true});
    }
    return j({ok:false,error:"Ruta no encontrada."},404);
  }catch(e){ return j({ok:false,error:"No se pudo verificar la cuenta."},400); }
}
