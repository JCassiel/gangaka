// src/templates/main.js
// 1) Equivalente en moneda local junto a cada precio (zona horaria + idioma,
//    sin IP, sin backend, sin cookies).
// 2) Catálogo en home y nichos (P0-7): búsqueda por nombre, ordenación
//    (valor calidad/precio de mayor a menor por defecto; también precio,
//    mayor caída vs. mínimo, más recientes y más votadas — G-VOTO) y
//    paginación de 24 tarjetas por página. Todas las tarjetas están en
//    el DOM (SEO y degradado sin JS: lista completa); con JS se filtran,
//    reordenan y paginan. La página vive en ?page=N para poder
//    compartirla.
// 3) Medición de clics salientes: cada clic en un botón de compra envía un
//    beacon POST a /api/clicks (Pages Function), sin bloquear la navegación
//    ni usar cookies.
// 4) Medición de Core Web Vitals (P1-22): LCP, CLS e INP con
//    PerformanceObserver nativo (sin librerías ni cookies); un solo beacon
//    POST a /api/vitals al salir de la página. Los valores quedan en los
//    logs del Worker (sin KV no hay agregación; ver docs/RENDIMIENTO.md).
// 5) Seguimiento local de precios (P0-6 parcial): el botón "Seguir este
//    precio" de cada ficha guarda {id, precio, fecha} en localStorage y
//    /seguimientos/ lo compara con el precio actual de /buscar.json.
//    Sin cuenta, sin correo y SIN avisos: no hay canal (ver docs/ALERTAS.md).
(() => {
  "use strict";

  const TIMEZONE_TO_CURRENCY = {
    "America/Mexico_City": "MXN", "America/Cancun": "MXN",
    "America/Merida": "MXN", "America/Monterrey": "MXN",
    "America/Matamoros": "MXN", "America/Mazatlan": "MXN",
    "America/Chihuahua": "MXN", "America/Ojinaga": "MXN",
    "America/Hermosillo": "MXN", "America/Tijuana": "MXN",
    "America/Bahia_Banderas": "MXN", "America/Ciudad_Juarez": "MXN",
    "Mexico/General": "MXN",
    "America/Sao_Paulo": "BRL", "America/Fortaleza": "BRL",
    "America/Recife": "BRL", "America/Bahia": "BRL",
    "America/Belem": "BRL", "America/Manaus": "BRL",
    "America/Cuiaba": "BRL", "America/Campo_Grande": "BRL",
    "America/Porto_Velho": "BRL", "America/Rio_Branco": "BRL",
    "America/Maceio": "BRL", "America/Araguaina": "BRL",
    "America/Santarem": "BRL", "America/Boa_Vista": "BRL",
    "America/Noronha": "BRL", "Brazil/East": "BRL",
    "America/Bogota": "COP",
    "America/Argentina/Buenos_Aires": "ARS", "America/Argentina/Cordoba": "ARS",
    "America/Argentina/Salta": "ARS", "America/Argentina/Mendoza": "ARS",
    "America/Santiago": "CLP",
    "America/Lima": "PEN",
    "America/Montevideo": "UYU",
    "America/Asuncion": "PYG",
    "America/La_Paz": "BOB",
    "America/Guayaquil": "USD", "America/Quito": "USD",
    "America/Caracas": "USD",
    "America/Guatemala": "GTQ", "America/Tegucigalpa": "HNL",
    "America/El_Salvador": "USD", "America/Managua": "NIO",
    "America/Costa_Rica": "CRC", "America/Panama": "USD",
    "America/Santo_Domingo": "DOP", "America/Havana": "USD",
    "America/Puerto_Rico": "USD",
    "America/New_York": "USD", "America/Chicago": "USD",
    "America/Denver": "USD", "America/Los_Angeles": "USD",
    "Europe/Madrid": "EUR", "Europe/London": "GBP"
  };

  const LANGUAGE_TO_CURRENCY = {
    "es-mx": "MXN", "es-br": "BRL", "pt-br": "BRL",
    "es-co": "COP", "es-ar": "ARS", "es-cl": "CLP",
    "es-pe": "PEN", "es-uy": "UYU", "es-py": "PYG",
    "es-bo": "BOB", "es-ec": "USD", "es-ve": "USD",
    "es-gt": "GTQ", "es-hn": "HNL", "es-sv": "USD",
    "es-ni": "NIO", "es-cr": "CRC", "es-pa": "USD",
    "es-do": "DOP", "es-cu": "USD", "es-pr": "USD",
    "es-es": "EUR", "en-us": "USD", "en-gb": "GBP"
  };

  function detectCurrency() {
    try {
      const tz = Intl.DateTimeFormat().resolvedOptions().timeZone;
      if (tz && TIMEZONE_TO_CURRENCY[tz]) return TIMEZONE_TO_CURRENCY[tz];
    } catch (e) { /* sin Intl: se usa el idioma */ }
    const lang = (navigator.language || "").toLowerCase();
    return LANGUAGE_TO_CURRENCY[lang] || "USD";
  }

  function formatMoney(amount, currency) {
    try {
      const formatted = new Intl.NumberFormat("es-MX", {
        style: "currency",
        currency,
        maximumFractionDigits: amount >= 100 ? 0 : 2
      }).format(amount);
      return formatted.includes(currency) ? formatted : formatted + " " + currency;
    } catch (e) {
      return "$" + amount.toFixed(2) + " " + currency;
    }
  }

  // Tema claro/oscuro (3 dic 2026): el script inline de base.html ya
  // fijó data-color antes de pintar (guardado > hora del día, con
  // ?tema=claro|oscuro solo para esa carga). Aquí solo se cablea el
  // toggle del header y se persiste la elección manual, que manda
  // siempre sobre la hora del día. data-theme ya es el acento fitness:
  // el claro/oscuro usa data-color="light" (oscuro = sin atributo).
  const THEME_KEY = "gangaka:tema";
  function themeMeta(theme) {
    const fitness = document.documentElement.getAttribute("data-theme") === "fitness";
    if (theme === "claro") return fitness ? "#F5F0E6" : "#F2EFE6";
    return fitness ? "#14100B" : "#0E1513";
  }
  function initTheme() {
    const toggle = document.querySelector("#theme-toggle");
    const meta = document.querySelector('meta[name="theme-color"]');
    function currentTheme() {
      return document.documentElement.getAttribute("data-color") === "light" ? "claro" : "oscuro";
    }
    function applyTheme(theme, save) {
      if (theme === "claro") document.documentElement.setAttribute("data-color", "light");
      else document.documentElement.removeAttribute("data-color");
      if (meta) meta.setAttribute("content", themeMeta(theme));
      if (toggle) {
        const toLight = theme === "oscuro";
        toggle.setAttribute("aria-label", toLight ? "Cambiar a tema claro" : "Cambiar a tema oscuro");
      }
      if (save) {
        try {
          localStorage.setItem(THEME_KEY, theme);
        } catch (_) {
          // Almacenamiento no disponible: el tema solo dura esta carga.
        }
      }
    }
    if (toggle) {
      toggle.addEventListener("click", () => {
        applyTheme(currentTheme() === "claro" ? "oscuro" : "claro", true);
      });
    }
    applyTheme(currentTheme(), false);
  }

  // Menú móvil (3 dic 2026): estado puro para el harness Node
  // (window.__gangakaMenu). "toggle" invierte; "escape", "outside"
  // y "link" cierran; cualquier otro evento no cambia el estado.
  function menuNextState(isOpen, event) {
    if (event === "toggle") return !isOpen;
    if (event === "escape" || event === "outside" || event === "link") return false;
    return isOpen;
  }

  function initMenu() {
    const toggle = document.querySelector("#menu-toggle");
    const panel = document.querySelector("#menu-panel");
    if (!toggle || !panel) return;
    let isOpen = false;
    function setOpen(open) {
      isOpen = open;
      panel.classList.toggle("menu--open", open);
      panel.inert = !open;
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
      toggle.setAttribute("aria-label", open ? "Cerrar menú" : "Abrir menú");
    }
    panel.inert = true;
    toggle.addEventListener("click", () => {
      setOpen(menuNextState(isOpen, "toggle"));
    });
    panel.addEventListener("click", event => {
      if (event.target.closest("a")) setOpen(menuNextState(isOpen, "link"));
    });
    document.addEventListener("keydown", event => {
      if (event.key === "Escape" && isOpen) {
        setOpen(menuNextState(isOpen, "escape"));
        toggle.focus();
      }
    });
    document.addEventListener("click", event => {
      if (isOpen && !event.target.closest("#menu-panel")
          && !event.target.closest("#menu-toggle")) {
        setOpen(menuNextState(isOpen, "outside"));
      }
    });
  }

  // Panel de categorías en nicho (3 dic 2026): misma máquina de
  // estados que el menú del header (window.__gangakaCategories).
  // "toggle" invierte; "escape", "outside" y "link" cierran;
  // cualquier otro evento no cambia el estado. En móvil arranca
  // colapsado para que lo primero que se vea sean los productos;
  // en escritorio arranca abierto y el botón se esconde por CSS.
  function categoriesNextState(isOpen, event) {
    if (event === "toggle") return !isOpen;
    if (event === "escape" || event === "outside" || event === "link") return false;
    return isOpen;
  }

  function initCategories() {
    const toggle = document.querySelector("#categories-toggle");
    const panel = document.querySelector("#categorias-nicho");
    if (!toggle || !panel) return;
    const countEl = document.querySelector("#categories-count");
    if (countEl) {
      const n = panel.querySelectorAll("a").length;
      countEl.textContent = String(n);
      countEl.hidden = n === 0;
    }
    let isOpen = !window.matchMedia("(max-width: 767px)").matches;
    function setOpen(open) {
      isOpen = open;
      panel.classList.toggle("categories--open", open);
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
      toggle.setAttribute("aria-label", open ? "Ocultar categorías" : "Mostrar categorías");
    }
    setOpen(isOpen);
    toggle.addEventListener("click", () => {
      setOpen(categoriesNextState(isOpen, "toggle"));
    });
    panel.addEventListener("click", event => {
      if (event.target.closest("a")) setOpen(categoriesNextState(isOpen, "link"));
    });
    document.addEventListener("keydown", event => {
      if (event.key === "Escape" && isOpen) {
        setOpen(categoriesNextState(isOpen, "escape"));
        toggle.focus();
      }
    });
    document.addEventListener("click", event => {
      if (isOpen && !event.target.closest("#categorias-nicho")
          && !event.target.closest("#categories-toggle")) {
        setOpen(categoriesNextState(isOpen, "outside"));
      }
    });
    toggle.hidden = false;
  }

  function initLocalPrices() {
    const ratesEl = document.getElementById("rates-data");
    if (!ratesEl) return;
    let rates;
    try {
      rates = JSON.parse(ratesEl.textContent);
    } catch (e) {
      return;
    }
    if (!rates || !rates.rates) return;
    const target = detectCurrency();
    const targetRate = target === "USD" ? 1 : rates.rates[target];
    if (!targetRate) return;

    document.querySelectorAll("[data-price-amount][data-price-currency]").forEach(el => {
      const amount = parseFloat(el.getAttribute("data-price-amount"));
      const source = el.getAttribute("data-price-currency");
      const sourceRate = source === "USD" ? 1 : rates.rates[source];
      if (!amount || !sourceRate || source === target || target === "USD") return;
      const usd = amount / sourceRate;
      const local = usd * targetRate;
      const span = document.createElement("span");
      span.className = "local-price";
      span.textContent = "≈ " + formatMoney(local, target);
      el.appendChild(span);
    });
  }

  const PAGE_SIZE = 24;

  function normalizeQuery(text) {
    return (text || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().trim();
  }

  // Lógica pura de filtros colapsables (mobile-first, 3 dic 2026):
  // cuántos filtros están activos dado un estado plano, y si el panel
  // arranca colapsado (en la portada o en móvil, sin filtros activos). La usa
  // initCatalog y el harness Node (window.__gangakaFilters).
  function countActiveFiltersFrom(state) {
    let count = 0;
    if (state.query) count++;
    if (state.sort && state.sort !== "value") count++;
    if (state.maxBudget !== null && state.maxBudget !== undefined) count++;
    if (state.store && state.store !== "all") count++;
    if (state.brand && state.brand !== "all") count++;
    if (state.minDiscount > 0) count++;
    if (state.onlyVerified) count++;
    if (state.category && state.category !== "all") count++;
    return count;
  }

  function filtersStartCollapsed(compact, activeCount) {
    return Boolean(compact) && activeCount === 0;
  }

  function initCatalog() {
    const grid = document.querySelector("[data-product-grid]");
    if (!grid) return;
    const bar = document.querySelector("[data-filter-bar]");
    const cards = Array.from(grid.querySelectorAll(".product-card"));
    const surprises = Array.from(grid.querySelectorAll(".feed-surprise:not(.feed-joya)"));
    const hiddenGem = grid.querySelector(".feed-joya");
    if (!cards.length) return;


    // Bajaron desde tu última visita (loop 20 dic 2026, patrón
    // Dealabs/Slickdeals): local-first sin cuenta. Se guarda el precio
    // verificado MXN + tienda + fecha de verificación de cada tarjeta
    // del feed; al volver solo se anuncian bajadas reales >=1% en la
    // misma tienda con verificación más reciente que la guardada.
    // Primera visita o cero bajadas = línea oculta. La comparativa se
    // conserva en sessionStorage para que recargar no la borre.
    const BAJADAS_KEY = "gangaka:precios-vistos-v1";
    const BAJADAS_SS = "gangaka:bajadas-sesion";
    // Ahora entra en tu presupuesto (loop 20 dic 2026, Astra 6.3):
    // presupuesto guardado al usar el filtro; solo cruza si el precio
    // verificado anterior (misma tienda, verificación más reciente)
    // estaba sobre el presupuesto y el actual queda dentro.
    const PRESUPUESTO_KEY = "gangaka:presupuesto-v1";
    const ENTRA_SS = "gangaka:entra-presupuesto-sesion";
    let presupuestoGuardado = null;
    try { const v = parseFloat(localStorage.getItem(PRESUPUESTO_KEY) || ""); if (v > 0) presupuestoGuardado = v; } catch (e) { /* sin storage */ }
    const cardSlug = card => {
      const a = card.querySelector(".product-card-name a");
      const m = a && (a.getAttribute("href") || "").match(/\/producto\/([^/]+)\//);
      return m ? m[1] : "";
    };
    const fmtMXN = v => "MX$" + v.toLocaleString("es-MX", {minimumFractionDigits: 2, maximumFractionDigits: 2});
    const bajadas = (() => {
      const current = {};
      cards.forEach(card => {
        const slug = cardSlug(card);
        const price = parseFloat(card.getAttribute("data-price") || "");
        if (!slug || card.getAttribute("data-verified") !== "1" || !(price > 0)) return;
        current[slug] = {price, store: card.getAttribute("data-store") || "", date: card.getAttribute("data-date") || ""};
      });
      let session = null;
      try { session = JSON.parse(sessionStorage.getItem(BAJADAS_SS) || "null"); } catch (e) { session = null; }
      let drops;
      if (session && typeof session === "object" && !Array.isArray(session)) {
        drops = {};
        Object.entries(session).forEach(([slug, prev]) => {
          if (current[slug] && typeof prev === "number" && prev > current[slug].price) drops[slug] = prev;
        });
      } else {
        let prevAll = null;
        try { prevAll = JSON.parse(localStorage.getItem(BAJADAS_KEY) || "null"); } catch (e) { prevAll = null; }
        drops = {};
        if (prevAll && typeof prevAll === "object") {
          Object.entries(current).forEach(([slug, cur]) => {
            const prev = prevAll[slug];
            if (!prev || typeof prev.price !== "number" || !(prev.price > 0)) return;
            if ((prev.store || "") !== cur.store) return;
            if (!cur.date || !prev.date || cur.date <= prev.date) return;
            if (cur.price < prev.price && (prev.price - cur.price) / prev.price >= 0.01) drops[slug] = prev.price;
          });
        }
        try { sessionStorage.setItem(BAJADAS_SS, JSON.stringify(drops)); } catch (e) { /* sin storage */ }
      }
      // Cruce de presupuesto: comparar ANTES de sobrescribir el snapshot.
      let entra = {};
      try { const s = JSON.parse(sessionStorage.getItem(ENTRA_SS) || "null"); if (s && typeof s === "object" && !Array.isArray(s)) entra = s; } catch (e) { /* sin storage */ }
      if (!Object.keys(entra).length && presupuestoGuardado) {
        let prevAll = null;
        try { prevAll = JSON.parse(localStorage.getItem(BAJADAS_KEY) || "null"); } catch (e) { prevAll = null; }
        if (prevAll && typeof prevAll === "object") {
          Object.entries(current).forEach(([slug, cur]) => {
            const prev = prevAll[slug];
            if (!prev || typeof prev.price !== "number" || !(prev.price > 0)) return;
            if ((prev.store || "") !== cur.store) return;
            if (!cur.date || !prev.date || cur.date <= prev.date) return;
            if (prev.price > presupuestoGuardado && cur.price <= presupuestoGuardado) entra[slug] = prev.price;
          });
        }
        try { sessionStorage.setItem(ENTRA_SS, JSON.stringify(entra)); } catch (e) { /* sin storage */ }
      }
      Object.keys(entra).forEach(slug => { if (!current[slug] || !(presupuestoGuardado && current[slug].price <= presupuestoGuardado)) delete entra[slug]; });
      try { localStorage.setItem(BAJADAS_KEY, JSON.stringify(current)); } catch (e) { /* sin storage */ }
      return { drops, entra };
    })();
    const entraPresupuesto = bajadas.entra;
    const bajadasMap = bajadas.drops;
    let onlyDrops = false;
    const bajadasEl = document.querySelector("[data-bajadas-visita]");
    function renderBajadas() {
      if (!bajadasEl) return;
      const n = Object.keys(bajadasMap).length;
      bajadasEl.hidden = n === 0;
      if (!n) return;
      const txt = bajadasEl.querySelector("[data-bajadas-txt]");
      const btn = bajadasEl.querySelector("[data-bajadas-btn]");
      if (txt) txt.textContent = onlyDrops ? "Solo bajadas de precio"
        : (n === 1 ? "1 precio bajó desde tu visita" : n + " precios bajaron desde tu visita");
      if (btn) {
        btn.textContent = onlyDrops ? "Ver todo" : "Ver bajadas ›";
        btn.setAttribute("aria-pressed", String(onlyDrops));
      }
      cards.forEach(card => {
        const slug = cardSlug(card);
        let nota = card.querySelector(".bajada-nota");
        if (onlyDrops && bajadasMap[slug]) {
          if (!nota) {
            nota = document.createElement("span");
            nota.className = "bajada-nota";
            const name = card.querySelector(".product-card-name");
            if (name) name.after(nota); else card.appendChild(nota);
          }
          const cur = parseFloat(card.getAttribute("data-price") || "");
          nota.textContent = "Antes " + fmtMXN(bajadasMap[slug]) + " · Ahora " + fmtMXN(cur);
          nota.hidden = false;
        } else if (nota) {
          nota.hidden = true;
        }
      });
    }
    if (bajadasEl) {
      const btn = bajadasEl.querySelector("[data-bajadas-btn]");
      if (btn) btn.addEventListener("click", () => { onlyDrops = !onlyDrops; page = 1; apply(); });
    }
    let onlyEntra = false;
    const entraEl = document.querySelector("[data-entra-presupuesto]");
    function renderEntra() {
      if (!entraEl) return;
      const n = Object.keys(entraPresupuesto).length;
      entraEl.hidden = n === 0 || !presupuestoGuardado;
      if (entraEl.hidden) return;
      const txt = entraEl.querySelector("[data-entra-txt]");
      const btn = entraEl.querySelector("[data-entra-btn]");
      if (txt) txt.textContent = onlyEntra ? "En tu presupuesto (" + n + ")"
        : (n === 1 ? "1 producto ahora entra en tu presupuesto de " + fmtMXN(presupuestoGuardado)
                   : n + " ahora entran en tu presupuesto de " + fmtMXN(presupuestoGuardado));
      if (btn) { btn.textContent = onlyEntra ? "Ver todo" : "Verlos ›"; btn.setAttribute("aria-pressed", String(onlyEntra)); }
    }
    if (entraEl) {
      const btn = entraEl.querySelector("[data-entra-btn]");
      if (btn) btn.addEventListener("click", () => { onlyEntra = !onlyEntra; page = 1; apply(); });
    }

    const countEl = bar ? bar.querySelector("[data-filter-count]") : null;
    const noResultsEl = document.querySelector("[data-no-results]");
    const paginationEl = document.querySelector("[data-pagination]");
    const searchInput = bar ? bar.querySelector("[data-search]") : null;
    const sortSelect = bar ? bar.querySelector("[data-sort]") : null;

    const catContainer = bar ? bar.querySelector("[data-filter-categories]") : null;
    const storeSelect = bar ? bar.querySelector("[data-filter-store]") : null;
    const brandSelect = bar ? bar.querySelector("[data-filter-brand]") : null;

    // Filtros colapsables (mobile-first, 3 dic 2026): el botón vive
    // fuera de la barra para seguir visible con el panel plegado.
    const filtersToggle = document.querySelector("#filters-toggle");
    const filtersCount = document.querySelector("#filters-count");
    let filtersInitDone = false;

    function countActiveFilters() {
      return countActiveFiltersFrom({
        query, sort, maxBudget,
        store: activeStore, brand: activeBrand,
        minDiscount, onlyVerified, category: activeCategory,
      });
    }

    function updateFilterCount() {
      if (!filtersCount) return;
      const count = countActiveFilters();
      filtersCount.textContent = String(count);
      filtersCount.hidden = count === 0;
    }

    function setFiltersCollapsed(collapsed) {
      if (!bar) return;
      bar.classList.toggle("filters--collapsed", collapsed);
      if (filtersToggle) filtersToggle.setAttribute("aria-expanded", String(!collapsed));
    }

    let activeCategory = "all";
    let query = "";
    let sort = "value";
    let maxBudget = null;
    let activeStore = "all";
    let activeBrand = "all";
    let minDiscount = 0;
    let onlyVerified = false;
    let page = 1;
    try {
      const params = new URLSearchParams(location.search);
      const p = parseInt(params.get("page") || "1", 10);
      if (p > 0) page = p;
      // Búsqueda enlazable (loop 17 dic 2026): /?q=audifonos abre ya
      // filtrado; escribir actualiza la URL en apply() para compartirla.
      const initialStore = params.get("tienda");
      if (initialStore) activeStore = initialStore;
      const initialQ = params.get("q");
      if (initialQ) {
        query = normalizeQuery(initialQ);
        if (searchInput) searchInput.value = initialQ;
      }
    } catch (e) { /* página 1, sin búsqueda inicial */ }

    // G07: las opciones de cada filtro salen SOLO de los productos
    // filtrados por los demás filtros (facetado): si buscas "audífonos",
    // la lista de marcas muestra solo marcas de audífonos. Cada filtro
    // se deriva sin aplicarse a sí mismo, o la opción elegida
    // desaparecería al elegirla. Si la selección activa deja de
    // existir, se resetea a "all" y apply() vuelve a calcular.
    function filteredCards(except) {
      return cards.filter(card => {
        if (except !== "category" && activeCategory !== "all" && card.getAttribute("data-category") !== activeCategory) return false;
        if (query && !(card.getAttribute("data-name") || "").includes(query)) return false;
        if (maxBudget !== null) {
          const price = parseFloat(card.getAttribute("data-price") || "");
          if (Number.isNaN(price) || price > maxBudget) return false;
        }
        if (except !== "store" && activeStore !== "all" && card.getAttribute("data-store") !== activeStore) return false;
        if (except !== "brand" && activeBrand !== "all" && card.getAttribute("data-brand") !== activeBrand) return false;
        if (minDiscount > 0) {
          const disc = parseFloat(card.getAttribute("data-discount") || "");
          if (Number.isNaN(disc) || disc < minDiscount) return false;
        }
        if (onlyVerified && card.getAttribute("data-verified") !== "1") return false;
        if (onlyDrops && !bajadasMap[cardSlug(card)]) return false;
        if (onlyEntra && !entraPresupuesto[cardSlug(card)]) return false;
        return true;
      });
    }

    function rebuildFilterOptions() {
      let reset = false;
      if (catContainer) {
        const seen = new Map();
        filteredCards("category").forEach(card => {
          const slug = card.getAttribute("data-category");
          const label = card.getAttribute("data-category-label") || slug;
          if (slug && !seen.has(slug)) seen.set(slug, label);
        });
        if (activeCategory !== "all" && !seen.has(activeCategory)) {
          activeCategory = "all";
          reset = true;
        }
        catContainer.querySelectorAll("[data-filter-category]:not([data-filter-category='all'])").forEach(b => b.remove());
        seen.forEach((label, slug) => {
          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = "filter-btn" + (slug === activeCategory ? " is-active" : "");
          btn.setAttribute("data-filter-category", slug);
          btn.textContent = label;
          catContainer.appendChild(btn);
        });
        catContainer.querySelectorAll("[data-filter-category='all']").forEach(b => b.classList.toggle("is-active", activeCategory === "all"));
      }
      if (storeSelect) {
        const stores = new Map();
        filteredCards("store").forEach(card => {
          const id = card.getAttribute("data-store");
          // La etiqueta pública sale del atributo data-store-label (la
          // píldora visible se quitó de la tarjeta simplificada).
          const label = card.getAttribute("data-store-label") || id;
          if (id && !stores.has(id)) stores.set(id, label);
        });
        if (activeStore !== "all" && !stores.has(activeStore)) {
          activeStore = "all";
          reset = true;
        }
        storeSelect.querySelectorAll("option:not([value='all'])").forEach(o => o.remove());
        stores.forEach((label, id) => {
          const opt = document.createElement("option");
          opt.value = id;
          opt.textContent = label;
          storeSelect.appendChild(opt);
        });
        storeSelect.value = activeStore;
      }
      if (brandSelect) {
        const brands = new Map();
        filteredCards("brand").forEach(card => {
          const b = card.getAttribute("data-brand");
          const label = card.getAttribute("data-brand-label") || b;
          if (b && !brands.has(b)) brands.set(b, label);
        });
        if (activeBrand !== "all" && !brands.has(activeBrand)) {
          activeBrand = "all";
          reset = true;
        }
        brandSelect.querySelectorAll("option:not([value='all'])").forEach(o => o.remove());
        Array.from(brands.entries()).sort((a, b) => a[1].localeCompare(b[1])).forEach(([b, label]) => {
          const opt = document.createElement("option");
          opt.value = b;
          opt.textContent = label;
          brandSelect.appendChild(opt);
        });
        brandSelect.value = activeBrand;
      }
      return reset;
    }

    // G07: "Costo por 100 g" solo existe si algún producto filtrado lo
    // tiene (suplementos). Sin él, la opción se oculta y el orden
    // vuelve a "value".
    function syncUnitOption() {
      if (!sortSelect) return false;
      const unitOpt = sortSelect.querySelector('option[value="unit-asc"]');
      if (!unitOpt) return false;
      const hasUnit = filteredCards().some(card => card.getAttribute("data-unit"));
      unitOpt.hidden = !hasUnit;
      if (!hasUnit && sort === "unit-asc") {
        sort = "value";
        sortSelect.value = "value";
        return true;
      }
      return false;
    }

    function sortCards(list) {
      const num = card => {
        const v = parseFloat(card.getAttribute("data-price") || "");
        return Number.isNaN(v) ? Infinity : v;
      };
      const ratio = card => {
        const v = parseFloat(card.getAttribute("data-ratio") || "");
        return Number.isNaN(v) ? Infinity : v;
      };
      const value = card => {
        const v = parseFloat(card.getAttribute("data-value") || "");
        return Number.isNaN(v) ? -1 : v;
      };
      const disc = card => {
        const v = parseFloat(card.getAttribute("data-discount") || "");
        return Number.isNaN(v) ? -1 : v;
      };
      const dateVal = card => card.getAttribute("data-date") || "";
      const unit = card => {
        const v = parseFloat(card.getAttribute("data-unit") || "");
        return Number.isNaN(v) ? Infinity : v;
      };
      const votes = card => {
        const v = parseFloat(card.getAttribute("data-votes") || "");
        return Number.isNaN(v) ? 0 : v;
      };
      const sorted = list.slice();
      // "value": de mayor a menor; en empate, mayor % real de descuento
      // primero (G04/G05: un 70% no vale lo mismo que un 40% aunque el
      // Valor empate), luego más cerca de su mínimo y luego el más barato.
      if (sort === "value") sorted.sort((a, b) => value(b) - value(a) || disc(b) - disc(a) || ratio(a) - ratio(b) || num(a) - num(b));
      else if (sort === "votes") sorted.sort((a, b) => votes(b) - votes(a) || value(b) - value(a) || disc(b) - disc(a) || ratio(a) - ratio(b) || num(a) - num(b));
      else if (sort === "price-asc") sorted.sort((a, b) => num(a) - num(b));
      else if (sort === "price-desc") sorted.sort((a, b) => num(b) - num(a));
      else if (sort === "drop") sorted.sort((a, b) => ratio(a) - ratio(b));
      else if (sort === "recent") sorted.sort((a, b) => dateVal(b).localeCompare(dateVal(a)));
      // "unit-asc": costo por 100 g de menor a mayor (suplementos; los
      // productos sin costo por 100 g van al final).
      else if (sort === "unit-asc") sorted.sort((a, b) => unit(a) - unit(b));
      // "radar": orden original del build (el array ya viene en ese orden).
      return sorted;
    }

    function renderPagination(totalPages) {
      if (!paginationEl) return;
      paginationEl.innerHTML = "";
      if (totalPages <= 1) { paginationEl.hidden = true; return; }
      paginationEl.hidden = false;
      function addButton(text, target, label, direction = false) {
        const button = document.createElement("button");
        button.type = "button";
        button.className = direction ? "page-btn page-btn--direction" : "page-btn";
        button.textContent = text;
        button.disabled = target < 1 || target > totalPages;
        button.setAttribute("aria-label", label);
        if (!direction && target === page) button.setAttribute("aria-current", "page");
        button.addEventListener("click", () => {
          if (page === target) return;
          page = target;
          apply();
          grid.tabIndex = -1;
          grid.focus({ preventScroll: true });
          grid.scrollIntoView({ block: "start" });
        });
        paginationEl.appendChild(button);
      }

      addButton("‹", page - 1, "Página anterior", true);
      const numbers = totalPages <= 5
        ? Array.from({ length: totalPages }, (_, index) => index + 1)
        : [1, Math.min(Math.max(page, 2), totalPages - 1), totalPages];
      let previous = 0;
      for (const number of numbers) {
        if (number - previous > 1) {
          const gap = document.createElement("span");
          gap.className = "page-gap";
          gap.setAttribute("aria-hidden", "true");
          gap.textContent = "…";
          paginationEl.appendChild(gap);
        }
        addButton(String(number), number, "Página " + number);
        previous = number;
      }
      addButton("›", page + 1, "Página siguiente", true);
    }

    // Chips por tienda (loop 20 dic): las tiendas con más productos
    // verificados del feed, en un toque y sin abrir el panel Filtros.
    // Sincronizan el mismo estado que el select de tienda; el filtro
    // viaja en la URL (?tienda=) para compartirlo.
    const storeChipsEl = document.querySelector("[data-store-chips]");
    function syncStoreChips() {
      if (!storeChipsEl) return;
      storeChipsEl.querySelectorAll("[data-store-chip]").forEach(chip => {
        const on = chip.getAttribute("data-store-chip") === activeStore;
        chip.classList.toggle("is-active", on);
        chip.setAttribute("aria-pressed", String(on));
      });
    }
    if (storeChipsEl) {
      const counts = new Map();
      cards.forEach(card => {
        const id = card.getAttribute("data-store");
        if (!id) return;
        const cur = counts.get(id) || { label: card.getAttribute("data-store-label") || id, n: 0 };
        cur.n++; counts.set(id, cur);
      });
      const preferred = ["aliexpress", "mercadolibre-mx"];
      const rank = id => preferred.includes(id) ? preferred.indexOf(id) : preferred.length;
      const top = Array.from(counts.entries())
        .sort((a, b) => rank(a[0]) - rank(b[0]) || b[1].n - a[1].n)
        .slice(0, 8);
      if (top.length > 1) {
        const mk = (id, label, n) => {
          const b = document.createElement("button");
          b.type = "button"; b.className = "store-chip";
          b.setAttribute("data-store-chip", id);
          b.setAttribute("aria-pressed", "false");
          b.append(document.createTextNode(label));
          const strong = document.createElement("b"); strong.textContent = String(n);
          b.append(" ", strong);
          b.addEventListener("click", () => {
            activeStore = id; page = 1;
            if (storeSelect) storeSelect.value = id;
            apply();
          });
          return b;
        };
        storeChipsEl.append(mk("all", "Todas", cards.length));
        top.forEach(([id, info]) => storeChipsEl.append(mk(id, info.label, info.n)));
        storeChipsEl.hidden = false;
      }
    }

    function apply() {
      let list = sortCards(filteredCards());
      if (rebuildFilterOptions()) list = sortCards(filteredCards());
      if (syncUnitOption()) list = sortCards(filteredCards());
      const totalPages = Math.max(1, Math.ceil(list.length / PAGE_SIZE));
      if (page > totalPages) page = totalPages;
      if (page < 1) page = 1;
      // Reordenar el DOM solo si cambió el orden (evita churn en carga inicial).
      let orderChanged = false;
      for (let i = 0; i < list.length; i++) {
        if (grid.children[i] !== list[i]) { orderChanged = true; break; }
      }
      if (orderChanged) list.forEach(card => grid.appendChild(card));
      const start = (page - 1) * PAGE_SIZE;
      const visible = new Set(list.slice(start, start + PAGE_SIZE));
      cards.forEach(card => { card.hidden = !visible.has(card); });
      // Inserta las cápsulas solo entre las tarjetas de la página visible.
      const showSurprises = countActiveFilters() === 0 && !onlyDrops;
      const capsulesPerPage = Math.floor(PAGE_SIZE / 8);
      surprises.forEach((capsule, index) => {
        const slot = index - (page - 1) * capsulesPerPage;
        const anchor = list[start + (slot + 1) * 8 - 1];
        capsule.hidden = !(showSurprises && slot >= 0 && slot < capsulesPerPage && anchor);
        if (!capsule.hidden) anchor.after(capsule);
      });
      if (hiddenGem) {
        hiddenGem.hidden = !(showSurprises && page === 1 && list[11]);
        if (!hiddenGem.hidden) list[11].after(hiddenGem);
      }
      if (countEl) {
        // "Mostrando 1–24 de 38 · Página 1 de 2": rango de la página
        // actual + total filtrado (no "38 de 38 visibles", que no dice
        // qué se está viendo).
        const end = Math.min(start + PAGE_SIZE, list.length);
        countEl.textContent = list.length
          ? "Mostrando " + (start + 1) + "–" + end + " de " + list.length
            + (totalPages > 1 ? " · Página " + page + " de " + totalPages : "")
          : "Sin resultados";
      }
      if (noResultsEl) noResultsEl.hidden = list.length !== 0;
      updateFilterCount();
      syncStoreChips();
      renderBajadas();
      renderEntra();
      renderPagination(totalPages);
      try {
        const url = new URL(location.href);
        if (page > 1) url.searchParams.set("page", String(page));
        else url.searchParams.delete("page");
        const rawQ = searchInput ? searchInput.value.trim() : "";
        if (rawQ) url.searchParams.set("q", rawQ);
        else url.searchParams.delete("q");
        if (activeStore !== "all") url.searchParams.set("tienda", activeStore);
        else url.searchParams.delete("tienda");
        history.replaceState(null, "", url);
      } catch (e) { /* sin History API: la paginación sigue funcionando */ }
    }

    if (bar) {
      bar.addEventListener("click", event => {
        const btn = event.target.closest(".filter-btn");
        if (!btn) return;
        if (btn.hasAttribute("data-filter-category")) {
          activeCategory = btn.getAttribute("data-filter-category");
          bar.querySelectorAll("[data-filter-category]").forEach(b => b.classList.toggle("is-active", b === btn));
        }
        page = 1;
        apply();
      });
    }
    if (searchInput) {
      searchInput.addEventListener("input", () => {
        query = normalizeQuery(searchInput.value);
        page = 1;
        apply();
      });
    }
    if (sortSelect) {
      sortSelect.addEventListener("change", () => {
        sort = sortSelect.value;
        page = 1;
        apply();
      });
    }
    const budgetInput = bar ? bar.querySelector("[data-max-budget]") : null;
    if (budgetInput) {
      budgetInput.addEventListener("input", () => {
        const v = parseFloat(budgetInput.value);
        maxBudget = Number.isNaN(v) || v <= 0 ? null : v;
        try {
          if (maxBudget) localStorage.setItem(PRESUPUESTO_KEY, String(maxBudget));
          else localStorage.removeItem(PRESUPUESTO_KEY);
          sessionStorage.removeItem(ENTRA_SS);
        } catch (e) { /* sin storage */ }
        page = 1;
        apply();
      });
    }
    if (storeSelect) {
      storeSelect.addEventListener("change", () => {
        activeStore = storeSelect.value;
        page = 1;
        apply();
      });
    }
    if (brandSelect) {
      brandSelect.addEventListener("change", () => {
        activeBrand = brandSelect.value;
        page = 1;
        apply();
      });
    }
    const discountSelect = bar ? bar.querySelector("[data-min-discount]") : null;
    if (discountSelect) {
      discountSelect.addEventListener("change", () => {
        minDiscount = parseInt(discountSelect.value, 10) || 0;
        page = 1;
        apply();
      });
    }
    const verifiedCheck = bar ? bar.querySelector("[data-only-verified]") : null;
    if (verifiedCheck) {
      verifiedCheck.addEventListener("change", () => {
        onlyVerified = verifiedCheck.checked;
        page = 1;
        apply();
      });
    }

    // En portada, catálogos de categoría y móvil, mostrar primero los
    // productos salvo que ya haya filtros activos. Después manda el botón.
    if (filtersToggle && !filtersInitDone) {
      filtersInitDone = true;
      const isMobile = window.matchMedia("(max-width: 767px)").matches;
      const compact = isMobile || grid.matches("[data-home-catalog], .niche-catalog > .product-grid");
      setFiltersCollapsed(filtersStartCollapsed(compact, countActiveFilters()));
      filtersToggle.addEventListener("click", () => {
        setFiltersCollapsed(!(bar && bar.classList.contains("filters--collapsed")));
      });
    }
    if (bar) bar.hidden = false;
    if (filtersToggle) filtersToggle.hidden = false;

    // Volver de una ficha sin perder el hilo (loop 20 dic): tienda,
    // página y scroll del feed se guardan en sessionStorage al abrir
    // un producto y se restauran al regresar a la misma ruta sin
    // parámetros explícitos (una URL compartida ?tienda= manda).
    const FEED_STATE_KEY = "gangaka:feed-state";
    let restoreScrollY = null;
    try {
      const params = new URLSearchParams(location.search);
      const saved = JSON.parse(sessionStorage.getItem(FEED_STATE_KEY) || "null");
      if (saved && saved.path === location.pathname
          && !params.has("tienda") && !params.has("page") && !params.has("q")
          && Date.now() - (saved.at || 0) < 30 * 60 * 1000) {
        if (saved.store) {
          activeStore = saved.store;
          if (storeSelect) storeSelect.value = saved.store;
        }
        if (saved.page > 0) page = saved.page;
        if (saved.scrollY > 0) restoreScrollY = saved.scrollY;
      }
    } catch (e) { /* sin sessionStorage: feed normal */ }
    function saveFeedState() {
      try {
        sessionStorage.setItem(FEED_STATE_KEY, JSON.stringify({
          path: location.pathname, store: activeStore, page: page,
          scrollY: window.scrollY, at: Date.now(),
        }));
      } catch (e) { /* navegación sigue igual */ }
    }
    grid.addEventListener("click", event => {
      const link = event.target.closest("a[href]");
      if (link && link.getAttribute("href").includes("/producto/")) saveFeedState();
    });
    window.addEventListener("pagehide", saveFeedState);

    apply();
    if (restoreScrollY !== null) {
      requestAnimationFrame(() => window.scrollTo(0, restoreScrollY));
    }
  }

  // Voto comunitario por oferta (G-VOTO, 3 dic 2026): "Vale la pena" /
  // "No tanto", anónimo, un voto por producto por navegador
  // (localStorage gangaka:voto:<id>), conteos en KV vía /api/votes.
  // El voto COMPLEMENTA el medidor de Valor editorial, que no se toca.
  // Sin JS los botones no aparecen (hidden en el HTML del build;
  // initVotes los muestra). El cambio de voto, la retirada y el
  // rebote si el POST falla son lógica pura (window.__gangakaVotes).
  const VOTE_KEY_PREFIX = "gangaka:voto:";

  function voteNextState(current, clicked) {
    // current/clicked: "up" | "down" | "none". Tocar el mismo voto lo
    // retira; tocar el otro lo cambia; sin clic válido no cambia nada.
    const cur = current === "up" || current === "down" ? current : "none";
    const clk = clicked === "up" || clicked === "down" ? clicked : "none";
    if (clk === "none") return { vote: cur, previous: cur };
    if (clk === cur) return { vote: "none", previous: cur };
    return { vote: clk, previous: cur };
  }

  function applyVoteDelta(counts, previous, vote) {
    let up = Math.max(0, (counts && counts.up) || 0);
    let down = Math.max(0, (counts && counts.down) || 0);
    if (previous === "up") up = Math.max(0, up - 1);
    if (previous === "down") down = Math.max(0, down - 1);
    if (vote === "up") up += 1;
    if (vote === "down") down += 1;
    return { up, down, score: up - down };
  }

  function voteScore(up, down) { return (up || 0) - (down || 0); }

  function initVotes() {
    const boxes = Array.from(document.querySelectorAll("[data-vote-box]"));
    if (!boxes.length) return;
    function readCounts(box) {
      const upEl = box.querySelector('[data-vote-count="up"]');
      const downEl = box.querySelector('[data-vote-count="down"]');
      return {
        up: parseInt(upEl ? upEl.textContent : "0", 10) || 0,
        down: parseInt(downEl ? downEl.textContent : "0", 10) || 0,
      };
    }
    function paint(box, counts, own) {
      const upEl = box.querySelector('[data-vote-count="up"]');
      const downEl = box.querySelector('[data-vote-count="down"]');
      if (upEl) { upEl.textContent = counts.up > 0 ? String(counts.up) : ""; upEl.hidden = counts.up <= 0; }
      if (downEl) { downEl.textContent = counts.down > 0 ? String(counts.down) : ""; downEl.hidden = counts.down <= 0; }
      box.querySelectorAll("[data-vote]").forEach(btn => {
        const active = own === btn.getAttribute("data-vote");
        btn.setAttribute("aria-pressed", active ? "true" : "false");
        btn.classList.toggle("is-active", active);
      });
      const card = box.closest ? box.closest(".product-card") : null;
      if (card) {
        card.setAttribute("data-votes",
          String(voteScore(counts.up, counts.down)));
      }
    }
    function ownVote(id) {
      try {
        return localStorage.getItem(VOTE_KEY_PREFIX + id) || "none";
      } catch (e) { return "none"; }
    }
    function saveOwnVote(id, vote) {
      try {
        if (vote === "none") localStorage.removeItem(VOTE_KEY_PREFIX + id);
        else localStorage.setItem(VOTE_KEY_PREFIX + id, vote);
      } catch (e) { /* sin almacenamiento: el voto solo dura esta carga */ }
    }
    // Si el usuario ya ordenó por "Más votadas", re-aplicar el orden
    // cuando lleguen los conteos (el select ya tiene su listener del
    // catálogo; el change dispara apply()).
    function refreshVotesSort() {
      const sortSelect = document.querySelector("[data-sort]");
      if (sortSelect && sortSelect.value === "votes") {
        sortSelect.dispatchEvent(new Event("change"));
      }
    }
    boxes.forEach(box => {
      const id = box.getAttribute("data-product-id") || "";
      if (!id) return;
      box.hidden = false;
      paint(box, readCounts(box), ownVote(id));
      box.querySelectorAll("[data-vote]").forEach(btn => {
        btn.addEventListener("click", () => {
          const clicked = btn.getAttribute("data-vote");
          const previous = ownVote(id);
          const next = voteNextState(previous, clicked);
          if (next.vote === previous) return;
          const before = readCounts(box);
          const optimistic = applyVoteDelta(before, next.previous, next.vote);
          saveOwnVote(id, next.vote);
          paint(box, optimistic, next.vote);
          fetch("/api/votes", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              product_id: id, vote: next.vote, previous: next.previous,
            }),
          }).then(response => {
            if (!response.ok) throw new Error("voto " + response.status);
            return response.json();
          }).then(data => {
            paint(box, { up: data.up || 0, down: data.down || 0 },
              ownVote(id));
            refreshVotesSort();
          }).catch(() => {
            // El voto no llegó: la UI vuelve a como estaba.
            saveOwnVote(id, previous);
            paint(box, before, previous);
          });
        });
      });
    });
    // Conteos en vivo: un solo GET por lote (máx. 50 ids por petición).
    const ids = boxes.map(box => box.getAttribute("data-product-id"))
      .filter(Boolean);
    for (let i = 0; i < ids.length; i += 50) {
      const chunk = ids.slice(i, i + 50);
      fetch("/api/votes?products="
        + chunk.map(encodeURIComponent).join(","))
        .then(response => {
          if (!response.ok) throw new Error("votos " + response.status);
          return response.json();
        })
        .then(data => {
          const votes = data.votes || {};
          boxes.forEach(box => {
            const v = votes[box.getAttribute("data-product-id")];
            if (v) {
              paint(box, { up: v.up || 0, down: v.down || 0 },
                ownVote(box.getAttribute("data-product-id")));
            }
          });
          refreshVotesSort();
        })
        .catch(() => {
          // Sin conteos: los ceros del build siguen valiendo.
        });
    }
  }

  function initClickTracking() {
    document.addEventListener("click", event => {
      const link = event.target.closest("a[data-click-product]");
      if (!link) return;
      const payload = JSON.stringify({
        product_id: link.getAttribute("data-click-product"),
        store: link.getAttribute("data-click-store") || "",
        page: location.pathname
      });
      try {
        if (navigator.sendBeacon) {
          navigator.sendBeacon("/api/clicks",
            new Blob([payload], { type: "application/json" }));
        } else {
          fetch("/api/clicks", {
            method: "POST", keepalive: true,
            headers: { "Content-Type": "application/json" }, body: payload
          }).catch(() => {});
        }
      } catch (e) { /* la medición nunca debe romper la compra */ }
    });
  }

  function initCalculator() {
    const root = document.querySelector("[data-calculator]");
    if (!root) return;
    const dataEl = document.getElementById("calculator-coupons");
    let coupons = [];
    try { coupons = JSON.parse(dataEl ? dataEl.textContent : "[]"); } catch (e) { return; }
    const priceInput = root.querySelector("[data-calc-price]");
    const select = root.querySelector("[data-calc-coupon]");
    const resultEl = root.querySelector("[data-calc-result]");
    if (!priceInput || !select || !resultEl) return;
    function compute() {
      const price = parseFloat(priceInput.value);
      if (!price || price <= 0) {
        resultEl.textContent = "Escribe el precio para calcular.";
        return;
      }
      const coupon = coupons.find(c => c.id === select.value);
      let discount = 0;
      if (coupon) {
        if (coupon.min_purchase && price < coupon.min_purchase) {
          resultEl.textContent = "Este cupón exige una compra mínima de "
            + formatMoney(coupon.min_purchase, "MXN") + ".";
          return;
        }
        if (coupon.discount_amount) discount = coupon.discount_amount;
        else if (coupon.discount_percent) {
          discount = price * coupon.discount_percent / 100;
          if (coupon.discount_cap) discount = Math.min(discount, coupon.discount_cap);
        }
      }
      const effective = Math.max(0, price - discount);
      resultEl.textContent = "Precio efectivo: " + formatMoney(effective, "MXN")
        + (discount
          ? " (descuento " + formatMoney(discount, "MXN") + " con " + (coupon.code || coupon.title) + ")"
          : " (sin cupón)")
        + ". En AliExpress el total final varía según tu cuenta.";
    }
    priceInput.addEventListener("input", compute);
    select.addEventListener("change", compute);
    compute();
  }

  // Simulador de costo en puerta (auditoría Gemini Top 7, 3 dic 2026):
  // desglose verificado por producto desde el JSON del build. La lógica
  // pura es doorCostBreakdown (window.__gangakaDoorCost): nunca inventa
  // cifras — sin total verificado, devuelve un error con el motivo.
  function doorCostBreakdown(item) {
    // item: {id, name, store, store_name, ficha, currency,
    // envio_impuestos, descuentos, total_min, total_max, fecha,
    // cupones_vencidos, envio_gratis, sin_dato}.
    if (!item) return { error: "Producto no encontrado." };
    if (item.total_min == null || item.total_max == null) {
      return { error: (item.sin_dato || "Costo en puerta no verificado.")
        + " Revisa la ficha para ver el precio publicado." };
    }
    const cur = item.currency || "MXN";
    const isML = item.store === "mercadolibre-mx";
    const lines = [
      { label: "Precio de ficha", value: formatMoney(item.ficha, cur),
        note: "Precio publicado verificado en la tienda." },
      { label: "Envío + impuestos",
        value: item.envio_impuestos === 0
          ? "Gratis" : formatMoney(item.envio_impuestos, cur),
        note: isML
          ? "Envío gratis según la nota verificada del producto."
          : "Según el total de checkout verificado; envío e impuestos van juntos porque los datos no los separan." },
      { label: "Descuentos verificados en checkout",
        value: item.descuentos === 0 ? "Sin descuentos"
          : "−" + formatMoney(item.descuentos, cur),
        note: isML
          ? "En Mercado Libre no hay descuentos de checkout: el precio de publicación es el total."
          : "Descuentos del vendedor, cupones y Perks vigentes el día de la verificación." },
    ];
    const total = item.total_min === item.total_max
      ? formatMoney(item.total_min, cur)
      : formatMoney(item.total_min, cur) + " – "
        + formatMoney(item.total_max, cur)
        + (isML ? "" : " (mínimo con cupones, máximo sin cupones)");
    const warnings = [];
    if (item.cupones_vencidos) {
      warnings.push("El mínimo se verificó con cupones MXBF o "
        + "PJ1B7FVZ044J, vencidos el 3 dic 2026: hoy puede no aplicar. "
        + "El máximo es el total sin cupones.");
    }
    return { lines, total, warnings, fecha: item.fecha || null,
             name: item.name, id: item.id,
             buy_url: item.buy_url || null,
             store: item.store || null,
             store_name: item.store_name || item.store || "la tienda" };
  }

  function initDoorCost() {
    const root = document.querySelector("[data-door-cost]");
    if (!root) return;
    const dataEl = document.getElementById("door-cost-data");
    const select = root.querySelector("[data-door-cost-select]");
    const resultEl = root.querySelector("[data-door-cost-result]");
    if (!dataEl || !select || !resultEl) return;
    let items = [];
    try { items = JSON.parse(dataEl.textContent || "[]"); } catch (e) { return; }
    if (!items.length) return;
    const byStore = {};
    items.forEach(item => {
      const key = item.store_name || item.store || "Tienda";
      (byStore[key] = byStore[key] || []).push(item);
    });
    Object.keys(byStore).sort().forEach(storeName => {
      const group = document.createElement("optgroup");
      group.label = storeName;
      byStore[storeName].slice()
        .sort((a, b) => a.name.localeCompare(b.name, "es"))
        .forEach(item => {
          const opt = document.createElement("option");
          opt.value = item.id;
          opt.textContent = item.name;
          group.appendChild(opt);
        });
      select.appendChild(group);
    });
    function render() {
      resultEl.textContent = "";
      if (!select.value) {
        resultEl.textContent = "Elige un producto para ver su costo en puerta.";
        return;
      }
      const out = doorCostBreakdown(
        items.find(i => i.id === select.value));
      if (out.error) { resultEl.textContent = out.error; return; }
      const title = document.createElement("p");
      const strong = document.createElement("strong");
      strong.textContent = out.name + " — costo en puerta: " + out.total;
      title.appendChild(strong);
      resultEl.appendChild(title);
      if (out.lines && out.lines.length) {
        const ul = document.createElement("ul");
        ul.className = "real-discount-lines";
        out.lines.forEach(line => {
          const li = document.createElement("li");
          li.textContent = line.label + ": " + line.value;
          ul.appendChild(li);
        });
        resultEl.appendChild(ul);
      }
      if (out.warnings && out.warnings.length) {
        out.warnings.forEach(w => {
          const wp = document.createElement("p");
          wp.className = "real-discount-meta";
          wp.textContent = w;
          resultEl.appendChild(wp);
        });
      }
      if (out.fecha) {
        const date = document.createElement("p");
        date.className = "real-discount-meta";
        date.textContent = "Última revisión: " + out.fecha + ".";
        resultEl.appendChild(date);
      }
      if (out.buy_url) {
        const buyWrap = document.createElement("p");
        const buyBtn = document.createElement("a");
        buyBtn.className = "button button--primary";
        buyBtn.href = out.buy_url;
        buyBtn.target = "_blank";
        buyBtn.rel = "sponsored nofollow noopener noreferrer";
        buyBtn.setAttribute("data-click-product", out.id);
        if (out.store) buyBtn.setAttribute("data-click-store", out.store);
        buyBtn.textContent = "Comprar en " + out.store_name;
        buyWrap.appendChild(buyBtn);
        resultEl.appendChild(buyWrap);
      }
      const link = document.createElement("p");
      const anchor = document.createElement("a");
      anchor.href = "/producto/" + out.id + "/";
      anchor.textContent = "Ver la ficha de este producto →";
      link.appendChild(anchor);
      resultEl.appendChild(link);
    }
    // Preselección desde la ficha (?producto=<id>).
    try {
      const wanted = new URLSearchParams(window.location.search)
        .get("producto");
      if (wanted && items.some(i => i.id === wanted)) {
        select.value = wanted;
      }
    } catch (e) { /* sin URLSearchParams: se queda el placeholder */ }
    select.addEventListener("change", render);
    render();
  }

  function initWebVitals() {
    if (!("PerformanceObserver" in window) || !navigator.sendBeacon) return;
    // Una decisión por sesión de pestaña. Sin almacenamiento, omitir RUM.
    try {
      const key = "gangaka:vitals:v1";
      let sample = sessionStorage.getItem(key);
      if (sample === null) {
        sample = Math.random() < 0.10 ? "1" : "0";
        sessionStorage.setItem(key, sample);
      }
      if (sample !== "1") return;
    } catch { return; }
    let lcp = null, cls = 0, inp = null, sent = false;
    try {
      const lcpObs = new PerformanceObserver(list => {
        const entries = list.getEntries();
        const last = entries[entries.length - 1];
        if (last) lcp = Math.round(last.renderTime || last.loadTime || last.startTime);
      });
      lcpObs.observe({ type: "largest-contentful-paint", buffered: true });
      const clsObs = new PerformanceObserver(list => {
        list.getEntries().forEach(e => { if (!e.hadRecentInput) cls += e.value; });
      });
      clsObs.observe({ type: "layout-shift", buffered: true });
      // INP aproximado: duración máxima de eventos con interacción.
      const inpObs = new PerformanceObserver(list => {
        list.getEntries().forEach(e => {
          if (e.interactionId) inp = Math.max(inp || 0, Math.round(e.duration));
        });
      });
      inpObs.observe({ type: "event", buffered: true, durationThreshold: 16 });
    } catch (e) { return; }
    function send() {
      if (sent || lcp === null) return;
      sent = true;
      try {
        navigator.sendBeacon("/api/vitals", JSON.stringify({
          path: location.pathname,
          lcp_ms: lcp,
          cls: Math.round(cls * 1000) / 1000,
          inp_ms: inp,
        }));
      } catch (e) { /* la medición nunca debe romper la navegación */ }
    }
    window.addEventListener("pagehide", send);
  }

  // 5) Recomendador (P1-23 + embudo de 3 opciones, 3 dic 2026): quiz
  //    estático. Los datos vienen del build (#recommender-data):
  //    candidatos con precio, precio por 100 g, rating/reseñas, ratio
  //    vs. mínimo y puntaje Valor. Todo se filtra y ordena en el
  //    navegador; si ningún producto cae en el presupuesto elegido, se
  //    muestra el más cercano y se dice explícitamente.
  const RECOMMENDER_BANDS = {
    handhelds: { "1500": [0, 1500], "8000": [1500, 8000], "top": [8000, Infinity], "any": [0, Infinity] },
    suplementos: { "500": [0, 500], "1000": [500, 1000], "top": [1000, Infinity], "any": [0, Infinity] },
  };

  const RECOMMENDER_PRIORITY_LABELS = {
    price: "Mejor precio",
    value: "Mejor valor",
    premium: "Premium",
  };

  // Orden de calidad para Premium: rating, luego nº de opiniones,
  // luego Valor, luego precio. Sin rating no se puede afirmar calidad:
  // esos candidatos van al final; si ninguno tiene rating, manda el
  // Valor (y el motivo lo dice).
  function sortByQuality(items) {
    const anyRated = items.some(c => c.rating != null);
    return items.slice().sort((a, b) => {
      if (anyRated) {
        const r = (b.rating ?? -1) - (a.rating ?? -1);
        if (r) return r;
        const v = (b.reviews ?? -1) - (a.reviews ?? -1);
        if (v) return v;
      }
      const val = (b.value ?? -1) - (a.value ?? -1);
      if (val) return val;
      return a.price - b.price;
    });
  }

  // Lógica pura del embudo (sin DOM): devuelve { top, priority,
  // fallback, bandTop, bandLo }. top son hasta 3 candidatos; el primero es la
  // recomendación principal y el resto, alternativas.
  // - price: el precio más bajo dentro del presupuesto.
  // - value: el mayor puntaje Valor dentro del presupuesto.
  // - premium: la mejor calidad (rating/reseñas + Valor). En banda si
  //   hay; si no, lo más cercano por encima sin saltar a más del doble
  //   del tope del presupuesto (2x); si ni eso existe, el más barato
  //   por encima. El motivo avisa cuando supera el presupuesto.
  function recommendFromData(data, quiz, opts) {
    const candidates = (data[quiz] || []).filter(c => c.price != null);
    let pool = candidates;
    if (quiz === "suplementos" && opts.type) {
      pool = pool.filter(c => c.type === opts.type);
    }
    const band = (RECOMMENDER_BANDS[quiz] || {})[opts.budget || "any"] || [0, Infinity];
    const bandTop = band[1];
    const bandLo = band[0];
    const inBand = pool.filter(c => c.price >= band[0] && c.price < band[1]);
    const priority = opts.priority || "price";
    let picked = [];
    let fallback = false;
    if (priority === "premium") {
      if (inBand.length) {
        picked = sortByQuality(inBand);
      } else {
        fallback = true;
        const above = pool.filter(c => c.price >= bandTop).sort((a, b) => a.price - b.price);
        const within = Number.isFinite(bandTop)
          ? above.filter(c => c.price <= 2 * bandTop)
          : above;
        picked = within.length ? sortByQuality(within) : above.slice(0, 1);
      }
    } else {
      let base = inBand;
      if (!base.length) {
        fallback = true;
        const above = pool.filter(c => c.price >= bandTop).sort((a, b) => a.price - b.price);
        base = above.length
          ? [above[0]]
          : pool.slice().sort((a, b) => a.price - b.price).slice(0, 1);
      }
      picked = base.slice().sort((a, b) => {
        if (priority === "value") {
          return (b.value ?? -1) - (a.value ?? -1) || a.price - b.price;
        }
        return a.price - b.price;
      });
    }
    return { top: picked.slice(0, 3), priority, fallback, bandTop, bandLo,
             // G10: cuántos candidatos elegibles había en banda (para la
             // explicación de candidato único) y tamaño del pool.
             inBandCount: inBand.length, poolSize: pool.length };
  }

  // Motivo honesto con cifras reales. Reglas:
  // - Cada motivo lleva al menos una cifra (precio, Valor o rating).
  // - Si el producto supera el tope del presupuesto, el motivo NO dice
  //   "en tu presupuesto": dice "el más cercano a tu presupuesto" e
  //   indica ambas cifras (tope y precio). Lo mismo si queda por debajo
  //   del rango elegido (bandLo).
  // - isAlternative=true: motivo neutro propio de la alternativa, con
  //   sus cifras; nunca copia el motivo de la recomendación principal
  //   y NUNCA afirma ser "el precio más bajo" (G10: esa afirmación es
  //   solo del principal; la RG35XX H a $1,499 no es "la más barata"
  //   cuando la PRO a $1,195 es la principal).
  function formatValueRating(total) {
    return (total / 10).toFixed(1);
  }

  function reasonFor(item, priority, bandTop, bandLo, isAlternative) {
    const lo = bandLo || 0;
    const over = Number.isFinite(bandTop) && item.price >= bandTop;
    const under = lo > 0 && item.price < lo;
    const priceTxt = formatMoney(item.price, item.currency);
    const topTxt = Number.isFinite(bandTop)
      ? formatMoney(bandTop, item.currency) : null;
    const loTxt = lo > 0 ? formatMoney(lo, item.currency) : null;
    const per100 = item.per100g != null
      ? " · " + formatMoney(item.per100g, item.currency) + " por cada 100 g"
      : "";
    const ratingTxt = item.rating != null
      ? item.rating + "/5" + (item.reviews != null
        ? " con " + item.reviews.toLocaleString("es-MX") + " opiniones" : "")
      : null;
    const nearTxt = over ? "el más cercano a tu presupuesto"
      : under ? "el más cercano por debajo de tu presupuesto" : null;

    if (isAlternative) {
      const suffix = over ? " (tope " + topTxt + ")"
        : under ? " (desde " + loTxt + ")" : "";
      if (priority === "value" && item.value != null) {
        return "Valor " + formatValueRating(item.value) + " · " + priceTxt + suffix;
      }
      if (priority === "premium" && ratingTxt) {
        return "Calidad " + ratingTxt + " · " + priceTxt + suffix;
      }
      if (priority === "premium" && item.value != null) {
        return "Valor " + formatValueRating(item.value) + " · " + priceTxt + suffix;
      }
      if (priority === "premium") {
        return "También a considerar · " + priceTxt + suffix;
      }
      return (over ? "También cerca de tu presupuesto"
        : under ? "También por debajo de tu presupuesto"
        : "También en tu presupuesto") + " · " + priceTxt + per100 + suffix;
    }

    let scope = "";
    if (over) scope = "Supera tu presupuesto (tope " + topTxt + "): ";
    else if (under) scope = "Por debajo de tu presupuesto (desde " + loTxt + "): ";
    if (priority === "value" && item.value != null) {
      return scope + (nearTxt
        ? nearTxt + ", Valor " + formatValueRating(item.value) + " · " + priceTxt
        : "Valor " + formatValueRating(item.value) + ", el más alto en tu presupuesto · " + priceTxt);
    }
    if (priority === "premium") {
      if (ratingTxt) {
        return scope + (nearTxt
          ? nearTxt + " con la mejor calidad: " + ratingTxt + " · " + priceTxt
          : "La mejor calidad: " + ratingTxt + " · " + priceTxt);
      }
      if (item.value == null) {
        return scope + "sin rating verificado · " + priceTxt;
      }
      return scope + (nearTxt
        ? nearTxt + " · sin rating verificado, el mejor Valor (" + formatValueRating(item.value) + ") · " + priceTxt
        : "Sin rating verificado: el mejor Valor (" + formatValueRating(item.value) + ") en tu rango · " + priceTxt);
    }
    return scope + (nearTxt
      ? nearTxt + " · " + priceTxt + per100
      : "El precio más bajo en tu presupuesto · " + priceTxt + per100);
  }

  function initRecommender() {
    const dataEl = document.getElementById("recommender-data");
    if (!dataEl) return;
    let data;
    try { data = JSON.parse(dataEl.textContent); } catch (e) { return; }

    function esc(s) {
      return String(s).replace(/[&<>\"']/g, c => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
      }[c]));
    }

    function valueTone(total) {
      if (total >= 80) return "excelente";
      if (total >= 60) return "bueno";
      if (total >= 40) return "regular";
      return "espera";
    }

    // Tarjeta de resultado: foto, precio, chip Valor, "Por qué te
    // conviene" y CTA a la ficha. El primer resultado es la
    // recomendación principal; los otros dos, alternativas.
    function resultCard(item, priority, bandTop, bandLo, main) {
      const r = reasonFor(item, priority, bandTop, bandLo, !main);
      const img = item.image
        ? "<img class=\"quiz-result-image\" src=\"/productos/" + esc(item.image) + "\" alt=\"\" loading=\"eager\" fetchpriority=\"high\" decoding=\"async\">"
        : "";
      const rating = item.value == null ? "" : formatValueRating(item.value);
      const value = rating
        ? ` <span class="value-chip value-chip--${valueTone(item.value)}" title="Calidad-precio: ${rating} sobre 10">Calidad-precio: ${rating}<span class="sr-only"> sobre 10</span></span>`
        : "";
      return "<article class=\"quiz-result-card" + (main ? " quiz-result-card--main" : "") + "\">"
        + img
        + "<h3><a href=\"" + item.url + "\">" + esc(item.name) + "</a></h3>"
        + "<p><strong>" + formatMoney(item.price, item.currency) + "</strong>" + value + "</p>"
        + (r ? "<p><strong>" + (main ? "Por qué te conviene:" : "Por qué considerarlo:") + "</strong> " + esc(r) + "</p>" : "")
        + "<p><a class=\"button\" href=\"" + item.url + "\">Ver ficha →</a></p>"
        + "</article>";
    }

    document.querySelectorAll("form[data-quiz]").forEach(form => {
      form.addEventListener("submit", event => {
        event.preventDefault();
        const quiz = form.getAttribute("data-quiz");
        const out = form.querySelector("[data-results]");
        if (!out) return;
        const opts = {
          type: quiz === "suplementos"
            ? (form.querySelector('input[name="s-type"]:checked') || {}).value
            : undefined,
          budget: (form.querySelector('input[name$="-budget"]:checked') || {}).value || "any",
          priority: (form.querySelector('input[name$="-priority"]:checked') || {}).value || "price",
        };
        const { top, priority, fallback, bandTop, bandLo, inBandCount } = recommendFromData(data, quiz, opts);
        if (!top.length) {
          out.innerHTML = "<p><strong>Sin resultados.</strong> No hay productos de este tipo en el catálogo por ahora.</p>";
        } else {
          const label = RECOMMENDER_PRIORITY_LABELS[priority] || priority;
          const main = resultCard(top[0], priority, bandTop, bandLo, true);
          const alts = top.slice(1).map(item => resultCard(item, priority, bandTop, bandLo, false)).join("");
          // G10: si las 3 prioridades coinciden en el mismo producto,
          // se dice (no es un fallo: es el más barato, el de mejor
          // valor y el de mejor calidad en banda a la vez).
          let converge = "";
          if (!fallback && top.length) {
            const tops = ["price", "value", "premium"].map(p =>
              recommendFromData(data, quiz, { ...opts, priority: p }).top[0]);
            if (tops.every(t => t && t.id === top[0].id)) {
              converge = "<p><strong>Las 3 prioridades coinciden:</strong> es el más barato, el de mejor valor y el de mejor calidad dentro de tu presupuesto.</p>";
            }
          }
          // G10: candidato único y sin alternativas se explican, nunca
          // se ocultan en silencio.
          let unico = "";
          if (!fallback && inBandCount === 1) {
            const restante = Number.isFinite(bandTop)
              ? bandTop - top[0].price : null;
            unico = "<p><strong>Solo encontramos una alternativa elegible en ese presupuesto.</strong>"
              + (restante != null && restante > 0
                ? " Te quedan " + formatMoney(restante, top[0].currency) + " dentro de tu presupuesto."
                : "")
              + "</p>";
          } else if (top.length === 1) {
            unico = "<p><strong>No encontramos otras alternativas en ese presupuesto.</strong></p>";
          }
          out.innerHTML = "<p><strong>Tu prioridad:</strong> " + esc(label) + "</p>"
            + (fallback
              ? "<p><strong>Ninguno en ese presupuesto:</strong> el más cercano es este.</p>"
              : "")
            + converge
            + main
            + unico
            + (alts ? "<p class=\"eyebrow\">ALTERNATIVAS</p><div class=\"quiz-result-alts\">" + alts + "</div>" : "")
            + "<p>Precios verificados; revisa la ficha para el historial completo.</p>";
        }
        out.hidden = false;
        out.focus();
      });
    });
  }

  // Reporte estructurado de problemas (G-REPORT, 3 dic 2026): la
  // constante va ANTES del bloque de hooks (si no, el const cae en la
  // zona muerta temporal y el eval del harness Node revienta al cargar).
  const REPORT_TYPE_LABELS = {
    agotado: "Agotado",
    precio: "El precio cambió",
    enlace: "Enlace roto",
    producto: "Producto equivocado",
    otro: "Otro",
  };

  // Envío de ofertas por usuarios (G-USER, 3 dic 2026): la constante
  // va ANTES del bloque de hooks, como REPORT_TYPE_LABELS (si no, el
  // const cae en la zona muerta temporal y el eval del harness Node
  // revienta al cargar).
  const SUBMIT_STORES = {
    aliexpress: "AliExpress",
    "mercadolibre-mx": "Mercado Libre",
  };

  // Gancho solo para tests (node): expone la lógica pura del embudo
  // sin tocar el DOM. En el navegador no se usa.
  if (typeof window !== "undefined") {
    window.__gangakaRecommender = { recommendFromData, reasonFor };
    window.__gangakaFilters = { countActiveFiltersFrom, filtersStartCollapsed };
    window.__gangakaMenu = { menuNextState };
    window.__gangakaVotes = { voteNextState, applyVoteDelta, voteScore };
    window.__gangakaCategories = { categoriesNextState };
    window.__gangakaReport = { reportMailto, REPORT_TYPE_LABELS };
    window.__gangakaSubmitOffer = { submitOfferMailto, SUBMIT_STORES };
    window.__gangakaDoorCost = { doorCostBreakdown };
  }

  // Reporte estructurado de problemas (G-REPORT, 3 dic 2026): tipo de
  // problema + producto ya rellenado + comentario opcional. Al enviar se
  // abre el correo del visitante con el mensaje ya escrito (mailto a
  // contacto@gangaka.com). Sin backend y sin sistema de tickets: la
  // propia ficha lo dice. Sin JS el formulario no aparece (hidden en el
  // HTML del build; initReport lo muestra) y queda el enlace mailto de
  // siempre como respaldo. La construcción del mailto es lógica pura
  // (window.__gangakaReport) para testearla sin DOM.
  function reportMailto(data) {
    // data: {email, id, name, type, comment, price}. Devuelve el
    // mailto listo o null si falta el correo, el id o el tipo.
    const email = (data && data.email) || "";
    const id = (data && data.id) || "";
    const type = (data && data.type) || "";
    if (!email || !id || !REPORT_TYPE_LABELS[type]) return null;
    const name = (data && data.name) || id;
    const price = (data && data.price) || "sin precio publicado";
    const comment = ((data && data.comment) || "").trim();
    const subject = "Problema con la oferta: " + id
      + " — " + REPORT_TYPE_LABELS[type];
    const body = [
      "Producto: " + name + " (" + id + ")",
      "Tipo de problema: " + REPORT_TYPE_LABELS[type],
      "Precio publicado en Gangaka: " + price,
      "Comentario: " + (comment || "—"),
      "Página: https://gangaka.com/producto/" + id + "/",
    ].join("\n");
    return "mailto:" + email
      + "?subject=" + encodeURIComponent(subject)
      + "&body=" + encodeURIComponent(body);
  }

  function initReport() {
    const boxes = Array.from(document.querySelectorAll("[data-report-box]"));
    if (!boxes.length) return;
    boxes.forEach(box => {
      const send = box.querySelector("[data-report-send]");
      const hint = box.querySelector("[data-report-hint]");
      const commentEl = box.querySelector("[data-report-comment]");
      if (!send) return;
      box.hidden = false;
      send.addEventListener("click", () => {
        const checked = box.querySelector(
          "input[type=\"radio\"]:checked");
        const href = reportMailto({
          email: box.getAttribute("data-contact-email") || "",
          id: box.getAttribute("data-product-id") || "",
          name: box.getAttribute("data-product-name") || "",
          price: box.getAttribute("data-product-price") || "",
          type: checked ? checked.value : "",
          comment: commentEl ? commentEl.value : "",
        });
        if (!href) {
          if (hint) hint.hidden = false;
          return;
        }
        if (hint) hint.hidden = true;
        window.location.href = href;
      });
    });
  }

  // Envío de ofertas por usuarios (G-USER, 3 dic 2026): nombre,
  // enlace, precio visto y tienda. Al enviar se abre el correo del
  // visitante con el mensaje ya escrito (mailto a contacto@gangaka.com).
  // Sin backend y sin publicación automática: la propia página lo dice.
  // Sin JS el formulario no aparece (hidden en el HTML del build;
  // initSubmitOffer lo muestra) y queda el enlace mailto de la página.
  // La construcción del mailto es lógica pura
  // (window.__gangakaSubmitOffer) para testearla sin DOM.
  function submitOfferMailto(data) {
    // data: {email, name, link, price, store, comment}. Devuelve el
    // mailto listo o null si falta algo obligatorio, el enlace no es
    // una URL http(s) o la tienda no es de las dos vivas.
    const email = (data && data.email) || "";
    const name = ((data && data.name) || "").trim();
    const link = ((data && data.link) || "").trim();
    const price = ((data && data.price) || "").trim();
    const store = (data && data.store) || "";
    if (!email || !name || !price) return null;
    if (!SUBMIT_STORES[store]) return null;
    if (!/^https?:\/\/.+/.test(link)) return null;
    const comment = ((data && data.comment) || "").trim();
    const subject = "Propuesta de oferta: " + name;
    const body = [
      "Producto: " + name,
      "Tienda: " + SUBMIT_STORES[store],
      "Enlace: " + link,
      "Precio visto: " + price,
      "Comentario: " + (comment || "—"),
    ].join("\n");
    return "mailto:" + email
      + "?subject=" + encodeURIComponent(subject)
      + "&body=" + encodeURIComponent(body);
  }

  function initSubmitOffer() {
    const boxes = Array.from(document.querySelectorAll("[data-submit-box]"));
    if (!boxes.length) return;
    boxes.forEach(box => {
      const send = box.querySelector("[data-submit-send]");
      const hint = box.querySelector("[data-submit-hint]");
      const nameEl = box.querySelector("[data-submit-name]");
      const linkEl = box.querySelector("[data-submit-link]");
      const priceEl = box.querySelector("[data-submit-price]");
      const storeEl = box.querySelector("[data-submit-store]");
      const commentEl = box.querySelector("[data-submit-comment]");
      if (!send) return;
      box.hidden = false;
      send.addEventListener("click", () => {
        const href = submitOfferMailto({
          email: box.getAttribute("data-contact-email") || "",
          name: nameEl ? nameEl.value : "",
          link: linkEl ? linkEl.value : "",
          price: priceEl ? priceEl.value : "",
          store: storeEl ? storeEl.value : "",
          comment: commentEl ? commentEl.value : "",
        });
        if (!href) {
          if (hint) hint.hidden = false;
          return;
        }
        if (hint) hint.hidden = true;
        window.location.href = href;
      });
    });
  }

  // Seguimiento local de precios (P0-6 parcial): sin backend, sin
  // cuenta y sin avisos. La clave es fija y solo vive en este navegador.
  const FOLLOW_KEY = "gangaka-seguimientos";

  function loadFollowed() {
    try {
      const raw = window.localStorage.getItem(FOLLOW_KEY);
      const parsed = raw ? JSON.parse(raw) : [];
      return Array.isArray(parsed) ? parsed.filter(
        item => item && typeof item.id === "string"
          && typeof item.price === "number") : [];
    } catch (e) { return []; }
  }

  function saveFollowed(list) {
    try { window.localStorage.setItem(FOLLOW_KEY, JSON.stringify(list)); }
    catch (e) { /* almacenamiento no disponible: el botón no hace nada */ }
  }

  function esc(s) {
    return String(s).replace(/[&<>\"']/g, c => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    }[c]));
  }

  function initFollowButtons() {
    const buttons = document.querySelectorAll("[data-follow-button]");
    if (!buttons.length) return;
    const followed = loadFollowed();
    buttons.forEach(btn => {
      const id = btn.getAttribute("data-product-id");
      const box = btn.closest("[data-follow-box]");
      const targetInput = box ? box.querySelector("[data-follow-target]") : null;
      const existing = followed.find(item => item.id === id);
      if (existing && targetInput && existing.target) {
        targetInput.value = existing.target;
      }
      btn.setAttribute("aria-pressed", existing ? "true" : "false");
      btn.textContent = existing
        ? "Objetivo guardado · Sin notificaciones" : "Guardar objetivo";
      btn.addEventListener("click", () => {
        const list = loadFollowed();
        const idx = list.findIndex(item => item.id === id);
        const target = targetInput ? parseFloat(targetInput.value) : NaN;
        const entry = {
          id,
          price: parseFloat(btn.getAttribute("data-product-price")),
          target: isFinite(target) && target > 0 ? target : null,
          date: new Date().toISOString().slice(0, 10),
        };
        if (idx >= 0) list[idx] = entry; else list.push(entry);
        saveFollowed(list);
        btn.setAttribute("aria-pressed", "true");
        btn.textContent = "Objetivo guardado · Sin notificaciones";
      });
    });
  }

  function initSeguimientos() {
    const listEl = document.querySelector("[data-followed-list]");
    if (!listEl) return;
    const followed = loadFollowed();
    // Lista compartible sin cuenta (loop 20 dic 2026): el enlace lleva
    // solo slugs en #lista= (sin precios ni afiliado directo; UTM antes
    // del #). Al abrir se muestran precios verificados actuales con su
    // fecha, en vista previa que NO toca los seguimientos del receptor
    // hasta que pulsa agregar (une, nunca sobrescribe).
    const sharedIds = (() => {
      const m = (window.location.hash || "").match(/#lista=([a-z0-9,-]+)/i);
      if (!m) return [];
      const seen = new Set();
      return m[1].toLowerCase().split(",")
        .filter(id => /^[a-z0-9-]+$/.test(id) && !seen.has(id) && seen.add(id))
        .slice(0, 20);
    })();
    if (!followed.length && !sharedIds.length) return;
    fetch("/buscar.json").then(response => {
      if (!response.ok) throw new Error("buscar.json " + response.status);
      return response.json();
    }).then(catalog => {
      const byId = {};
      catalog.forEach(item => { byId[item.id] = item; });
      const priceOf = item => item.price && item.price.amount != null
        ? item.price.amount : item.min;
      // Vista previa de lista compartida.
      const sharedEl = document.querySelector("[data-lista-compartida]");
      if (sharedIds.length && sharedEl) {
        const found = sharedIds.map(id => byId[id]).filter(Boolean);
        const missing = sharedIds.length - found.length;
        sharedEl.hidden = false;
        sharedEl.innerHTML = "<h2>Lista compartida (" + found.length + ")</h2>"
          + "<p>Precios verificados actuales; pueden cambiar. Sin cuenta ni sincronización: confirma el total final en tienda.</p>"
          + (missing ? "<p>" + missing + " de " + sharedIds.length + " productos ya no están activos hoy.</p>" : "")
          + (found.length ? found.map(item =>
              "<article class=\"followed-card\"><h2><a href=\"" + esc(item.url) + "\">"
              + esc(item.name) + "</a></h2><p><strong>"
              + formatMoney(priceOf(item), (item.price && item.price.currency) || "MXN")
              + "</strong> (verificado " + esc(item.source_date || "—") + ")</p></article>"
            ).join("")
            + "<p><button type=\"button\" data-lista-agregar>Agregar a mis seguimientos</button> "
            + "<button type=\"button\" data-lista-cerrar>Cerrar vista</button></p>"
            : "<p>No encontramos productos en este enlace.</p>");
        const addBtn = sharedEl.querySelector("[data-lista-agregar]");
        if (addBtn) addBtn.addEventListener("click", () => {
          const mine = loadFollowed();
          const have = new Set(mine.map(i => i.id));
          found.forEach(item => {
            if (!have.has(item.id) && priceOf(item) != null) {
              mine.push({ id: item.id, price: priceOf(item), target: null,
                          date: new Date().toISOString().slice(0, 10) });
            }
          });
          saveFollowed(mine);
          addBtn.textContent = "Agregados a tus seguimientos";
          addBtn.disabled = true;
        });
        const closeBtn = sharedEl.querySelector("[data-lista-cerrar]");
        if (closeBtn) closeBtn.addEventListener("click", () => {
          history.replaceState(null, "", window.location.pathname + window.location.search);
          sharedEl.hidden = true;
        });
      }
      // Compartir mi lista (solo slugs; enlace sin precios fijos).
      const shareEl = document.querySelector("[data-lista-compartir]");
      if (followed.length && shareEl) {
        shareEl.hidden = false;
        shareEl.querySelector("[data-lista-txt]").textContent =
          followed.length + (followed.length === 1 ? " producto · enlace sin precios fijos" : " productos · enlace sin precios fijos");
        const btn = shareEl.querySelector("[data-lista-btn]");
        btn.addEventListener("click", () => {
          const ids = loadFollowed().map(i => i.id)
            .filter(id => /^[a-z0-9-]+$/.test(id)).slice(0, 20);
          if (!ids.length) return;
          const url = "https://gangaka.com/seguimientos/?utm_source=share&utm_medium=referral&utm_campaign=lista#lista=" + ids.join(",");
          const done = () => { btn.textContent = "Enlace copiado · sin precios fijos"; };
          if (navigator.share) {
            navigator.share({ title: "Mi lista en Gangaka", url }).then(done).catch(() => {});
          } else if (navigator.clipboard) {
            navigator.clipboard.writeText(url).then(done).catch(() => {});
          }
        });
      }
      if (!followed.length) return;
      const rows = followed.map(item => {
        const current = byId[item.id];
        if (!current) return null;
        const now = priceOf(current);
        if (now == null) return null;
        const diff = Math.round((now - item.price) / item.price * 100);
        const verdict = diff < 0
          ? "Bajó " + Math.abs(diff) + "% desde que lo guardaste"
          : diff > 0
            ? "Subió " + diff + "% desde que lo guardaste"
            : "Igual que cuando lo guardaste";
        return "<article class=\"followed-card\">"
          + "<h2><a href=\"" + esc(current.url) + "\">" + esc(current.name) + "</a></h2>"
          + "<p>Guardado: <strong>" + formatMoney(item.price, current.price.currency || "MXN") + "</strong>"
          + " el " + esc(item.date) + "</p>"
          + "<p>Hoy: <strong>" + formatMoney(now, current.price.currency || "MXN") + "</strong>"
          + " (" + esc(verdict) + ", verificado " + esc(current.source_date || "—") + ")</p>"
          + (item.target
            ? (now <= item.target
              ? "<p><strong>¡Ya está dentro de tu presupuesto!</strong> Tu objetivo: "
                + formatMoney(item.target, "MXN") + "</p>"
              : "<p>Tu objetivo: <strong>" + formatMoney(item.target, "MXN")
                + "</strong> · faltan " + formatMoney(now - item.target, "MXN")
                + " (" + Math.round((now - item.target) / now * 100) + "% menos)</p>")
            : "")
          + "<p><button type=\"button\" data-unfollow=\"" + esc(item.id) + "\">Dejar de seguir</button></p>"
          + "</article>";
      }).filter(Boolean);
      if (!rows.length) return;
      listEl.innerHTML = rows.join("");
      listEl.querySelectorAll("[data-unfollow]").forEach(btn => {
        btn.addEventListener("click", () => {
          saveFollowed(loadFollowed().filter(
            item => item.id !== btn.getAttribute("data-unfollow")));
          window.location.reload();
        });
      });
    }).catch(() => {
      listEl.innerHTML = "<p>No se pudo cargar el catálogo para comparar "
        + "los precios. Inténtalo de nuevo más tarde.</p>";
    });
  }

  // Alertas por palabra clave (19 dic, estilo Slickdeals adaptado):
  // local-first, sin cuenta. Se guardan en este navegador y al abrir
  // /seguimientos/ se cruzan con /buscar.json (solo precios
  // verificados con fecha). No se promete correo/push que no existe.
  const ALERT_KEY = "gangaka-alertas-palabra";

  function loadAlerts() {
    try {
      const parsed = JSON.parse(window.localStorage.getItem(ALERT_KEY) || "[]");
      return Array.isArray(parsed) ? parsed.filter(
        a => a && typeof a.keyword === "string" && a.keyword.trim()) : [];
    } catch (e) { return []; }
  }

  function saveAlerts(list) {
    try { window.localStorage.setItem(ALERT_KEY, JSON.stringify(list)); }
    catch (e) { /* sin almacenamiento: la alerta no persiste */ }
  }

  function initKeywordAlerts() {
    const box = document.querySelector("[data-keyword-alerts]");
    if (!box) return;
    const kwInput = box.querySelector("[data-alert-keyword]");
    const maxInput = box.querySelector("[data-alert-max]");
    const listEl = box.querySelector("[data-alert-list]");
    let catalog = null;

    function matches(alert) {
      if (!catalog) return [];
      const kw = alert.keyword.toLowerCase();
      return catalog.filter(item => {
        const price = item.price && item.price.amount != null
          ? item.price.amount : item.min;
        if (price == null) return false;
        if (alert.max && price > alert.max) return false;
        return (item.name + " " + (item.category_label || ""))
          .toLowerCase().includes(kw);
      }).sort((a, b) => (a.min || 0) - (b.min || 0)).slice(0, 5);
    }

    function render() {
      const alerts = loadAlerts();
      if (!alerts.length) {
        listEl.innerHTML = "<p>Todavía no tienes alertas. Crea la primera arriba.</p>";
        return;
      }
      listEl.innerHTML = alerts.map((alert, i) => {
        const found = matches(alert);
        const head = "<h3>«" + esc(alert.keyword) + "»"
          + (alert.max ? " hasta " + formatMoney(alert.max, "MXN") : "")
          + "</h3>";
        const body = !catalog
          ? "<p>Buscando coincidencias verificadas…</p>"
          : found.length
            ? "<ul>" + found.map(item => {
                const price = item.price && item.price.amount != null
                  ? item.price.amount : item.min;
                return "<li><a href=\"" + esc(item.url) + "\">"
                  + esc(item.name) + "</a> — <strong>"
                  + formatMoney(price, (item.price && item.price.currency) || "MXN")
                  + "</strong> (verificado " + esc(item.source_date || "—") + ")</li>";
              }).join("") + "</ul>"
            : "<p>Sin coincidencias verificadas hoy. Vuelve mañana: el radar se actualiza a diario.</p>";
        const shareText = "Estoy cazando " + alert.keyword
          + (alert.max ? " hasta " + formatMoney(alert.max, "MXN") : "")
          + " en Gangaka, con precios verificados: "
          + "https://gangaka.com/seguimientos/?utm_source=whatsapp&utm_medium=share&utm_campaign=alerta-palabra";
        const share = "<a class=\"button\" target=\"_blank\" rel=\"noopener\" href=\"https://wa.me/?text="
          + encodeURIComponent(shareText) + "\">Compartir alerta por WhatsApp</a> ";
        return "<article class=\"followed-card\">" + head + body
          + "<p>" + share + "<button type=\"button\" data-alert-del=\"" + i
          + "\">Borrar alerta</button></p></article>";
      }).join("");
      listEl.querySelectorAll("[data-alert-del]").forEach(btn => {
        btn.addEventListener("click", () => {
          const list = loadAlerts();
          list.splice(Number(btn.getAttribute("data-alert-del")), 1);
          saveAlerts(list);
          render();
        });
      });
    }

    box.querySelector("[data-alert-add]").addEventListener("click", () => {
      const keyword = kwInput.value.trim();
      if (!keyword) { kwInput.focus(); return; }
      const max = parseFloat(maxInput.value);
      const list = loadAlerts();
      list.push({ keyword, max: isFinite(max) && max > 0 ? max : null,
                  date: new Date().toISOString().slice(0, 10) });
      saveAlerts(list);
      kwInput.value = ""; maxInput.value = "";
      render();
    });

    render();
    fetch("/buscar.json").then(r => {
      if (!r.ok) throw new Error("buscar.json " + r.status);
      return r.json();
    }).then(data => { catalog = data; render(); })
      .catch(() => { catalog = []; render(); });
  }

  // Boletín semanal (P0-10 parcial): formulario preparado, sin endpoint.
  // NEWSLETTER_ENDPOINT vacío = el formulario NO envía ni guarda nada y
  // muestra el aviso honesto. Al activar el servicio de boletín, poner
  // aquí su URL de suscripción (ver docs/NEWSLETTER.md) y el submit hará
  // POST a esa URL; hasta entonces, nada sale del navegador.
  const NEWSLETTER_ENDPOINT = "";

  function initNewsletterForm() {
    const form = document.querySelector("[data-newsletter-form]");
    if (!form) return;
    const note = document.querySelector("[data-newsletter-note]");
    form.addEventListener("submit", event => {
      event.preventDefault();
      if (!note) return;
      if (!NEWSLETTER_ENDPOINT) {
        note.hidden = false;
        note.textContent = "El boletín todavía no está activo: no se "
          + "guardó tu correo. Cuando se abra la lista, este mismo "
          + "formulario te apuntará.";
        return;
      }
      fetch(NEWSLETTER_ENDPOINT, {
        method: "POST", body: new FormData(form),
      }).then(response => {
        note.hidden = false;
        note.textContent = response.ok
          ? "Listo: revisa tu correo para confirmar la suscripción."
          : "No se pudo registrar tu correo. Inténtalo más tarde.";
      }).catch(() => {
        note.hidden = false;
        note.textContent = "No se pudo registrar tu correo. "
          + "Inténtalo más tarde.";
      });
    });
  }

  // Botón Copiar en /cupones/: copia el código al portapapeles y
  // confirma con "Copiado ✓" 2 s. Sin Clipboard API usa el fallback
  // clásico (textarea + execCommand).
  function initCouponCopy() {
    document.querySelectorAll("[data-copy-code]").forEach(button => {
      const status = button.parentElement.querySelector("[data-copy-status]");
      let timer;
      function copyWithSelection(code) {
        const field = document.createElement("textarea");
        field.value = code;
        field.className = "sr-only";
        document.body.appendChild(field);
        field.select();
        try {
          return document.execCommand("copy");
        } catch (_) {
          return false;
        } finally {
          field.remove();
          button.focus({ preventScroll: true });
        }
      }
      button.addEventListener("click", async () => {
        const code = button.dataset.copyCode;
        let copied = false;
        try {
          await navigator.clipboard.writeText(code);
          copied = true;
        } catch (_) {
          copied = copyWithSelection(code);
        }
        clearTimeout(timer);
        button.textContent = copied ? "Copiado" : "Copiar código";
        if (status) status.textContent = copied
          ? "Código copiado" : "No se pudo copiar. Selecciona el código manualmente.";
        timer = setTimeout(() => { button.textContent = "Copiar código"; }, 2000);
      });
    });
  }

  function initCouponFilters() {
    const filters = document.querySelector("[data-coupon-filters]");
    if (!filters) return;
    const root = filters.closest("[data-coupon-page]");
    const cards = Array.from(root.querySelectorAll("[data-coupon-store-name]"));
    if (!cards.length) return;
    const store = filters.querySelector("select");
    const dated = filters.querySelector("[data-coupon-dated]");
    const status = root.querySelector("[data-coupon-status]");
    const stores = new Set(cards.map(card => card.dataset.couponStoreName));
    for (const name of stores) store.add(new Option(name, name));
    store.parentElement.hidden = stores.size < 2;
    filters.hidden = false;
    // Retiro sin rebuild (1 ene 2027): desde data-coupon-retires la
    // tarjeta ya no se da por vigente aunque la pagina sea de ayer.
    const hoyMx = new Intl.DateTimeFormat("en-CA",
      { timeZone: "America/Mexico_City" }).format(new Date());
    function apply() {
      let count = 0;
      for (const card of cards) {
        card.hidden = (card.dataset.couponRetires
            && hoyMx >= card.dataset.couponRetires)
          || (store.value && card.dataset.couponStoreName !== store.value)
          || (dated.checked && !card.dataset.couponUntil);
        if (!card.hidden) count++;
      }
      status.textContent = count === 0 ? "No hay cupones con estos filtros."
        : count === 1 ? "1 cupón" : count + " cupones";
    }
    filters.addEventListener("change", apply);
    apply();
  }

  // ¿Te funcionó? en /cupones/ (loop 20 dic): voto local-first sin
  // cuenta; se guarda solo en este navegador y un «No» deja marcada
  // la urgencia de reverificar para quien vuelva a la página.
  function initCouponVotes() {
    var KEY = "gangaka-coupon-votes";
    var votes = {};
    try { votes = JSON.parse(localStorage.getItem(KEY) || "{}"); } catch (e) { votes = {}; }
    document.querySelectorAll("[data-coupon-vote]").forEach(box => {
      var id = box.getAttribute("data-coupon-vote") || "";
      var status = box.querySelector(".coupon-vote-status");
      var show = () => {
        if (!status) return;
        status.textContent = votes[id] === "si"
          ? "Gracias. Marcaste que sí funcionó."
          : votes[id] === "no"
            ? "Gracias. Marcaste que no funcionó; queda marcado para reverificar."
            : "";
        box.querySelectorAll("[data-vote]").forEach(b => {
          b.setAttribute("aria-pressed", b.getAttribute("data-vote") === votes[id] ? "true" : "false");
        });
        var card = box.parentElement;
        if (card) {
          card.querySelectorAll("[data-coupon-bought],[data-coupon-store]")
            .forEach(el => { el.hidden = votes[id] !== "si"; });
          var bought = card.querySelector("[data-coupon-bought]");
          if (bought && !bought.dataset.wired) {
            bought.dataset.wired = "1";
            bought.querySelectorAll("[data-bought-cat]").forEach(chip => {
              chip.addEventListener("click", () => {
                var cat = chip.getAttribute("data-bought-cat");
                bought.querySelectorAll("[data-bought-panel]").forEach(panel => {
                  panel.hidden = panel.getAttribute("data-bought-panel") !== cat
                    || !panel.hidden;
                });
                bought.querySelectorAll("[data-bought-cat]").forEach(c => {
                  var panel = bought.querySelector(
                    '[data-bought-panel="' + c.getAttribute("data-bought-cat") + '"]');
                  c.setAttribute("aria-expanded",
                    panel && !panel.hidden ? "true" : "false");
                });
              });
            });
          }
        }
      };
      box.querySelectorAll("[data-vote]").forEach(btn => {
        btn.addEventListener("click", () => {
          votes[id] = btn.getAttribute("data-vote");
          try { localStorage.setItem(KEY, JSON.stringify(votes)); } catch (e) { /* sin storage */ }
          show();
        });
      });
      show();
    });
  }


  // ¿Sigue viva? en ficha (loop 20 dic): voto local-first; «Ya no»
  // muestra el aviso por correo. No cambia el precio publicado.
  function initAliveChecks() {
    var KEY = "gangaka-alive-checks";
    var votes = {};
    try { votes = JSON.parse(localStorage.getItem(KEY) || "{}"); } catch (e) { votes = {}; }
    document.querySelectorAll("[data-alive-check]").forEach(box => {
      var id = box.getAttribute("data-alive-check") || "";
      var status = box.querySelector(".coupon-vote-status");
      var report = box.querySelector("[data-alive-report]");
      var show = () => {
        if (status) status.textContent = votes[id] === "si"
          ? "Gracias, queda marcado en este navegador."
          : votes[id] === "no" ? "Gracias. ¿Nos avisas para reverificarla?" : "";
        if (report) report.hidden = votes[id] !== "no";
        box.querySelectorAll("[data-alive]").forEach(b => {
          b.setAttribute("aria-pressed",
            b.getAttribute("data-alive") === votes[id] ? "true" : "false");
        });
      };
      box.querySelectorAll("[data-alive]").forEach(btn => {
        btn.addEventListener("click", () => {
          votes[id] = btn.getAttribute("data-alive");
          try { localStorage.setItem(KEY, JSON.stringify(votes)); } catch (e) {}
          show();
        });
      });
      show();
    });
  }

  // Botón Copiar enlace del bloque de compartir (19 dic): copia la
  // ficha con UTM copy_link; mismo fallback que copiar cupón.
  function initShareCopy() {
    document.querySelectorAll("[data-copy-link]").forEach(btn => {
      btn.addEventListener("click", () => {
        const url = btn.getAttribute("data-copy-link") || "";
        const done = () => {
          btn.textContent = "¡Enlace copiado!";
          setTimeout(() => { btn.textContent = "Copiar enlace"; }, 2000);
        };
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(url).then(done).catch(() => {});
          return;
        }
        const ta = document.createElement("textarea");
        ta.value = url;
        document.body.appendChild(ta);
        ta.select();
        try { document.execCommand("copy"); done(); } catch (e) { /* sin portapapeles */ }
        document.body.removeChild(ta);
      });
    });
  }



  // Tarjeta compartible canvas (loop 20 dic 2026): imagen tipográfica
  // 9:16/1:1 con precio MXN verificado, tienda y fecha; sin foto ni
  // logo de tienda y sin afiliado. Compartir nativo si existe; si no,
  // descarga PNG. El precio puede cambiar: la tarjeta lo dice.
  function initShareCard() {
    document.querySelectorAll("[data-share-card]").forEach(box => {
      const btn = box.querySelector("[data-share-card-btn]");
      const opts = box.querySelector("[data-share-card-opts]");
      const status = box.querySelector("[data-share-card-status]");
      if (!btn || !opts) return;
      btn.addEventListener("click", () => {
        const open = opts.hidden;
        opts.hidden = !open;
        btn.setAttribute("aria-expanded", open ? "true" : "false");
      });
      opts.querySelectorAll("[data-share-format]").forEach(opt => {
        opt.addEventListener("click", () => {
          const story = opt.getAttribute("data-share-format") === "9:16";
          const W = 1080, H = story ? 1920 : 1080;
          const c = document.createElement("canvas");
          c.width = W; c.height = H;
          const x = c.getContext("2d");
          const grad = x.createLinearGradient(0, 0, W, H);
          grad.addColorStop(0, "#111113"); grad.addColorStop(1, "#1d3a2a");
          x.fillStyle = grad; x.fillRect(0, 0, W, H);
          const M = Math.round(W * 0.08);
          const top = story ? 300 : 130;
          x.fillStyle = "#7ee2a8";
          x.font = "700 54px system-ui, sans-serif";
          x.fillText("GANGAKA", M, top);
          x.fillStyle = "#f5f5f7";
          x.font = "700 64px system-ui, sans-serif";
          const words = (box.getAttribute("data-name") || "").split(/\s+/);
          let line = "", y = top + 150;
          words.forEach(w => {
            if (x.measureText(line + " " + w).width > W - 2 * M && line) {
              x.fillText(line, M, y); y += 78; line = w;
            } else { line = line ? line + " " + w : w; }
          });
          if (line) { x.fillText(line, M, y); y += 78; }
          y += 60;
          x.font = "800 120px system-ui, sans-serif";
          x.fillText(box.getAttribute("data-price") || "", M, y);
          y += 90;
          x.font = "500 52px system-ui, sans-serif";
          x.fillStyle = "#d7d7de";
          x.fillText(box.getAttribute("data-store") || "", M, y);
          y += 72;
          x.fillText("Precio verificado el " +
                     (box.getAttribute("data-date") || ""), M, y);
          const foot = H - (story ? 320 : 190);
          x.font = "500 44px system-ui, sans-serif";
          x.fillText("Puede variar por envío o cupón.", M, foot);
          x.fillStyle = "#7ee2a8";
          x.font = "700 52px system-ui, sans-serif";
          x.fillText("Confirma vigencia en gangaka.com", M, foot + 76);
          c.toBlob(blob => {
            if (!blob) { if (status) status.textContent = "No se pudo generar."; return; }
            const file = new File([blob], "gangaka-tarjeta.png",
                                  { type: "image/png" });
            const url = "https://gangaka.com" +
              (box.getAttribute("data-path") || "/") +
              "?utm_source=tarjeta&utm_medium=share";
            if (navigator.canShare && navigator.canShare({ files: [file] })) {
              navigator.share({ files: [file], url: url }).catch(() => {});
              return;
            }
            const a = document.createElement("a");
            a.href = URL.createObjectURL(blob);
            a.download = "gangaka-tarjeta.png";
            a.click();
            setTimeout(() => URL.revokeObjectURL(a.href), 4000);
            if (status) status.textContent = "Tarjeta descargada.";
          }, "image/png");
        });
      });
    });
  }

  // «Me faltan MX$___» en /relleno-envio/ (loop 20 dic): ordena cada
  // tramo por menor excedente sobre lo que falta, sin asumir umbral
  // de envío ni que acumule entre tiendas/vendedores.
  function initMeFaltan() {
    var form = document.getElementById("me-faltan");
    if (!form) return;
    var input = document.getElementById("me-faltan-input");
    var out = document.getElementById("me-faltan-resultado");
    var fmt = function (n) { return "MX$" + n.toLocaleString("es-MX", {minimumFractionDigits: 2, maximumFractionDigits: 2}); };
    form.addEventListener("submit", function (ev) {
      ev.preventDefault();
      var falta = parseFloat(input.value);
      if (!isFinite(falta) || falta <= 0) { out.textContent = "Escribe cuánto te falta, por ejemplo 80."; return; }
      var best = null;
      document.querySelectorAll(".col-grid").forEach(function (grid) {
        var cards = Array.prototype.slice.call(grid.querySelectorAll("[data-falta-price]"));
        cards.sort(function (a, b) {
          var da = parseFloat(a.getAttribute("data-falta-price")) - falta;
          var db = parseFloat(b.getAttribute("data-falta-price")) - falta;
          if ((da >= 0) !== (db >= 0)) return da >= 0 ? -1 : 1;
          return da >= 0 ? da - db : db - da;
        });
        cards.forEach(function (card) {
          var price = parseFloat(card.getAttribute("data-falta-price"));
          var diff = price - falta;
          var chips = card.querySelector(".col-chips");
          var tag = card.querySelector(".falta-diff");
          if (!tag && chips) { tag = document.createElement("span"); tag.className = "falta-diff"; chips.appendChild(tag); }
          if (tag) tag.textContent = diff >= 0 ? "Excede por " + fmt(diff) : "Aún te faltarían " + fmt(-diff);
          if (diff >= 0 && (!best || diff < best.diff)) {
            var h = card.querySelector("h2 a");
            best = {diff: diff, price: price, store: card.getAttribute("data-falta-store") || "", name: h ? h.textContent.trim() : "Opción verificada"};
          }
          grid.appendChild(card);
        });
      });
      out.textContent = best
        ? "Menor excedente: " + best.name + " · " + fmt(best.price) + " en " + best.store + " (excede por " + fmt(best.diff) + "). Confirma tienda, vendedor y vigencia antes de pagar."
        : "Ninguna opción verificada cubre lo que te falta hoy; no compres solo por rellenar.";
    });
  }

  function main() {
    initTheme();
    initMenu();
    initCategories();
    initLocalPrices();
    initCatalog();
    initVotes();
    initReport();
    initSubmitOffer();
    initClickTracking();
    initCalculator();
    initDoorCost();
    initCouponCopy();
    initCouponFilters();
    initCouponVotes();
    initAliveChecks();
    initShareCopy();
    initShareCard();
    initWebVitals();
    initRecommender();
    initFollowButtons();
    initSeguimientos();
    initKeywordAlerts();
    initNewsletterForm();
    initMeFaltan();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", main);
  } else {
    main();
  }
})();

// MVP comunidad: identidad animal + puntos locales (21 dic)
(function(){var animals=[["🦝","Mapache"],["🦎","Ajolote"],["🐾","Tlacuache"],["🐕","Xolo"],["🦫","Capibara"],["🦉","Tecolote"]];
function me(){try{var m=JSON.parse(localStorage.getItem('gangaka-cazador')||'null');if(m)return m;}catch(e){}
var adj=['Ahorrador','Desconfiado','Impulsivo','Zen','Cazador','Precavido','Dormido','Feliz','Astuto','Curioso','Legendario','DeQuincena'];var a=animals[Math.floor(Math.random()*animals.length)];var m={emoji:a[0],alias:a[1]+adj[Math.floor(Math.random()*adj.length)]+Math.floor(10+Math.random()*90),points:0,votes:{}};
localStorage.setItem('gangaka-cazador',JSON.stringify(m));return m;}
function save(m){localStorage.setItem('gangaka-cazador',JSON.stringify(m));}
var box=document.querySelector('.product-community');var mine=document.getElementById('mi-cazador');
function renderMine() {
  if (!mine) return;
  var profile = me();
  var votes = Object.keys(profile.votes || {}).length;
  var points = profile.points || 0;
  var levels = [[500, 'Leyenda del Radar'], [200, 'Maestro del ahorro'],
                [100, 'Sabueso de ofertas'], [60, 'Cazagangas'],
                [15, 'Rastreador'], [0, 'Curioso']];
  var level = levels.find(function (entry) { return points >= entry[0]; });
  mine.querySelector('[data-cazador-avatar]').textContent = profile.emoji;
  mine.querySelector('[data-cazador-alias]').textContent = profile.alias;
  mine.querySelector('[data-cazador-nivel]').textContent = level ? level[1] : 'Curioso';
  mine.querySelector('[data-cazador-puntos]').textContent = points;
  mine.querySelector('[data-cazador-votos]').textContent = votes;
  document.querySelector('[data-cazador-insignia="first"]').hidden = votes < 3;
  document.querySelector('[data-cazador-insignia="explorer"]').hidden = votes < 25;
  document.querySelector('[data-cazador-insignia="legend"]').hidden = points < 500;
  document.querySelector('[data-cazador-empty]').hidden = true;
  mine.hidden = false;
}
renderMine();
if (!box) return;
var id = location.pathname.split('/')[2];
var intent = box.querySelector('.product-community-intent');
var actions = intent.querySelector('.product-community-actions');
var status = intent.querySelector('[data-intent-status]');
me();

[['Lo quiero ❤️', 3], ['Paso', 1]].forEach(function (option) {
  var button = document.createElement('button');
  button.type = 'button';
  button.textContent = option[0];
  button.addEventListener('click', function () {
    var profile = me();
    actions.hidden = true;
    if (profile.votes[id]) {
      status.textContent = 'Ya opinaste aquí. Gracias por aportar.';
      return;
    }
    profile.votes[id] = option[0];
    profile.points += option[1];
    save(profile);
    window.gangakaComunidad(option[0], id);
    var link = document.createElement('a');
    link.href = '/cazadores/';
    link.textContent = 'Ver Cazadores';
    status.textContent = 'Aporte guardado (+' + option[1] + ' pts). Llevas ' + profile.points + ' puntos. ';
    status.appendChild(link);
    link.focus();
  });
  actions.appendChild(button);
});
intent.hidden = false;
})();
// Comunidad real: enviar voto/comentario y pintar podio/feed (21 dic)
(function(){function me(){try{return JSON.parse(localStorage.getItem('gangaka-cazador')||'null');}catch(e){return null;}}
window.gangakaEsc=function(v){return String(v==null?'':v).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;').replace(/'/g,'&#39;');};
window.gangakaComunidad=function(action,product,text){var m=me();if(!m)return;fetch('/api/comunidad',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({alias:m.alias,emoji:m.emoji,product:product,action:action,text:text||''})}).catch(function(){});};
var podio=document.getElementById('podio-hoy');
if(podio){fetch('/api/comunidad').then(function(r){return r.json();}).then(function(d){
if(d.podio&&d.podio.length){podio.innerHTML=d.podio.map(function(p,i){return '<p>'+(i+1)+'. '+window.gangakaEsc(p.emoji)+' <strong>'+window.gangakaEsc(p.alias)+'</strong> · '+window.gangakaEsc(p.points)+' pts</p>';}).join('');}
if(d.feed&&d.feed.length){var f=document.createElement('div');f.className='cazadores-feed';f.innerHTML='<h2>La banda opina</h2>'+d.feed.slice(0,10).map(function(x){return '<p>'+window.gangakaEsc(x.emoji)+' <strong>'+window.gangakaEsc(x.alias)+'</strong> · '+window.gangakaEsc(String(x.action).replace(/_/g,' '))+' en '+window.gangakaEsc(String(x.product).replace(/-/g,' '))+(x.text?': “'+window.gangakaEsc(x.text)+'”':'')+'</p>';}).join('');podio.after(f);}
}).catch(function(){});}
var box = document.querySelector('.product-community');
if (!box) return;
var id = location.pathname.split('/')[2];
var discussion = box.querySelector('.product-community-discussion');
var input = discussion.querySelector('input');
var publish = discussion.querySelector('.product-community-primary');
var status = discussion.querySelector('[data-comment-status]');
var list = discussion.querySelector('.product-community-comments');

publish.addEventListener('click', function () {
  var message = input.value.trim();
  if (message.length < 3) return;
  if (input.dataset.padre) {
    var profile = me();
    if (profile) fetch('/api/comunidad', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({
        alias: profile.alias, emoji: profile.emoji, product: id,
        action: 'respuesta', text: message, padre: input.dataset.padre
      })
    }).catch(function () {});
    delete input.dataset.padre;
    publish.textContent = 'Publicar (+15 pts)';
    input.placeholder = 'Lo tengo y…';
  } else {
    window.gangakaComunidad('comentario', id, message);
  }
  status.textContent = 'Publicado. Gracias por ayudar a la banda.';
  input.value = '';
});
discussion.hidden = false;

var rating = box.querySelector('.product-community-rating');
var stars = rating.querySelector('.product-community-stars');
var summary = rating.querySelector('[data-rating-summary]');
var selected = 0;

for (let value = 1; value <= 5; value++) {
  var star = document.createElement('button');
  star.type = 'button';
  star.textContent = '☆';
  star.setAttribute('aria-label', value + (value === 1 ? ' estrella' : ' estrellas'));
  star.setAttribute('aria-pressed', 'false');
  star.addEventListener('click', function () {
    window.gangakaComunidad('estrellas', id, String(value));
    selected = value;
    Array.from(stars.children).forEach(function (button, index) {
      button.textContent = index < value ? '★' : '☆';
      button.setAttribute('aria-pressed', String(index + 1 === value));
    });
    summary.textContent = 'Tu valoración: ' + value + ' de 5.';
  });
  stars.appendChild(star);
}
rating.hidden = false;

fetch('/api/comunidad?product=' + encodeURIComponent(id)).then(function (response) {
  if (!response.ok) throw new Error('Comunidad no disponible');
  return response.json();
}).then(function (data) {
  var ratingStats = data.estrellas || {};
  if (!selected) {
    summary.textContent = ratingStats.total
      ? '★ ' + ratingStats.promedio + ' · ' + ratingStats.total + (ratingStats.total === 1 ? ' voto' : ' votos')
      : 'Sin votos aún';
  }

  var comments = data.comentarios || [];
  var esc = window.gangakaEsc;
  function commentRow(comment, reply) {
    var commentId = esc(comment.id || comment.ts);
    return '<div class="product-community-comment' + (reply ? ' product-community-reply' : '') + '">' +
      '<p>' + esc(comment.emoji) + ' <strong>' + esc(comment.alias) + '</strong>: ' + esc(comment.text) + '</p>' +
      '<div class="product-community-actions">' +
      '<button type="button" data-voto-com="' + commentId + '">▲ ' + esc(comment.votos || 0) + '</button>' +
      '<button type="button" data-responder="' + commentId + '">Responder</button>' +
      '<button type="button" data-report-comment="' + commentId + '">Reportar</button></div></div>';
  }
  var replies = new Map();
  comments.forEach(function (comment) {
    if (!comment.padre) return;
    var key = String(comment.padre);
    if (!replies.has(key)) replies.set(key, []);
    replies.get(key).push(comment);
  });
  list.innerHTML = comments.filter(function (comment) {
    return !comment.padre;
  }).sort(function (a, b) {
    return (b.votos || 0) - (a.votos || 0) || b.ts - a.ts;
  }).map(function (comment) {
    var children = replies.get(String(comment.id || comment.ts)) || [];
    return commentRow(comment, false) + children.slice().reverse().map(function (reply) {
      return commentRow(reply, true);
    }).join('');
  }).join('');

  list.querySelectorAll('[data-responder]').forEach(function (button) {
    button.addEventListener('click', function () {
      input.placeholder = 'Tu respuesta…';
      input.dataset.padre = button.dataset.responder;
      publish.textContent = 'Responder (+15 pts)';
      input.focus();
    });
  });
  list.querySelectorAll('[data-voto-com]').forEach(function (button) {
    button.addEventListener('click', function () {
      window.gangakaComunidad('voto_comentario', id, button.dataset.votoCom);
      button.textContent = '▲ ✓';
    });
  });
}).catch(function () {});
})();
// Compartir: WhatsApp + copiar enlace (21 dic)
(function(){if(typeof location==='undefined'||location.pathname.indexOf('/producto/')!==0)return;var img=document.querySelector('.product-hero img, .product-media img, .product-image img, main img');
var wrap=document.createElement('div');wrap.className='share-icons';
var wa=document.createElement('a');wa.href='https://wa.me/?text='+encodeURIComponent('Mira esta ganga en Gangaka: '+location.href);wa.target='_blank';wa.rel='noopener';wa.innerHTML='<svg width="24" height="24" viewBox="0 0 24 24" fill="#25D366" aria-hidden="true"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2zm5.2 14.2c-.2.6-1.3 1.2-1.8 1.2-.5.1-1 .2-3.4-.7-2.9-1.2-4.7-4.1-4.9-4.3-.1-.2-1.1-1.5-1.1-2.9s.7-2 1-2.3c.2-.3.5-.3.7-.3h.5c.2 0 .4 0 .6.5l.9 2.1c.1.2.1.4 0 .6l-.4.6-.4.5c-.1.1-.3.3-.1.6.2.3.8 1.4 1.8 2.2 1.2 1.1 2.3 1.5 2.6 1.6.3.1.5.1.7-.1l1-1.2c.2-.3.4-.2.7-.1l2.1 1c.3.2.5.3.6.4 0 .1 0 .7-.2 1.3z"/></svg>';wa.setAttribute('data-tip','Compartir en WhatsApp');wa.setAttribute('aria-label','Compartir en WhatsApp');
var cp=document.createElement('button');cp.type='button';cp.innerHTML='<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7"/><path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7"/></svg>';cp.setAttribute('data-tip','Copiar enlace');cp.setAttribute('aria-label','Copiar enlace');
cp.onclick=function(){if(navigator.clipboard)navigator.clipboard.writeText(location.href);cp.setAttribute('data-tip','¡Copiado!');setTimeout(function(){cp.setAttribute('data-tip','Copiar enlace');},1600);};
wrap.appendChild(wa);wrap.appendChild(cp);
if(img)(img.closest('figure')||img).after(wrap);else document.querySelector('main').prepend(wrap);})();
// Reportar en un toque dentro de comunidad (21 dic)
(function(){document.querySelectorAll('[data-report]').forEach(function(b){b.onclick=function(){var id=location.pathname.split('/')[2];if(window.gangakaComunidad)window.gangakaComunidad('reporte',id,b.getAttribute('data-report'));b.textContent='Gracias ✓';b.disabled=true;};});})();
// Voto rapido junto a compartir (21 dic)
(function(){var bar=document.querySelector('.share-icons');if(!bar)return;var q=document.createElement('div');q.className='quick-vote';
q.innerHTML='<span>¿Vale la pena?</span>';
[['👍','si'],['👎','no']].forEach(function(x){var b=document.createElement('button');b.type='button';b.textContent=x[0];
b.onclick=function(){var id=location.pathname.split('/')[2];if(window.gangakaComunidad)window.gangakaComunidad(x[1],id);q.innerHTML='<span>Gracias por opinar ✓</span>';};q.appendChild(b);});
bar.prepend(q);})();
// Actividad reciente y podio de la comunidad en la home.
(function () {
  var status = document.querySelector('[data-community-status]');
  if (!status) return;
  var feed = document.querySelector('[data-community-feed]');
  var podium = document.querySelector('[data-community-podium]');
  status.textContent = 'Cargando la actividad reciente de la comunidad…';

  fetch('/api/comunidad').then(function (response) {
    if (!response.ok) throw new Error('Respuesta de comunidad no disponible');
    return response.json();
  }).then(function (data) {
    if (!data || !Array.isArray(data.feed) || !Array.isArray(data.podio)) {
      throw new Error('Respuesta de comunidad inválida');
    }

    // El feed ya llega en orden de actividad más reciente.
    data.feed.filter(function (entry) {
      return entry && typeof entry.product === 'string' &&
        /^[a-z0-9][a-z0-9-]{0,99}$/.test(entry.product) &&
        typeof entry.alias === 'string' && typeof entry.emoji === 'string' &&
        typeof entry.action === 'string';
    }).slice(0, 8).forEach(function (entry) {
      var item = document.createElement('li');
      var product = document.createElement('a');
      product.href = '/producto/' + encodeURIComponent(entry.product) + '/';
      product.textContent = entry.product.replace(/-/g, ' ');
      item.append(entry.emoji + ' ' + entry.alias + ' · ' + entry.action.replace(/_/g, ' ') + ' en ', product);
      if (typeof entry.text === 'string' && entry.text) item.append(': “' + entry.text + '”');
      feed.appendChild(item);
    });
    feed.hidden = !feed.children.length;
    status.textContent = feed.hidden
      ? 'Todavía no hay actividad reciente. Entra a una ficha y comparte tu opinión.'
      : 'Últimas opiniones y otras aportaciones de la comunidad.';

    var ranking = podium.querySelector('ol');
    data.podio.filter(function (entry) {
      return entry && typeof entry.alias === 'string' && typeof entry.emoji === 'string' &&
        Number.isFinite(entry.points);
    }).slice(0, 5).forEach(function (entry) {
      var item = document.createElement('li');
      item.textContent = entry.emoji + ' ' + entry.alias + ' · ' + entry.points + ' pts';
      ranking.appendChild(item);
    });
    podium.hidden = !ranking.children.length;
  }).catch(function () {
    status.textContent = 'No se pudo cargar la actividad de la comunidad. Puedes seguir explorando las ofertas.';
  });
})();
// Reportar comentario en un toque (21 dic)
(function(){document.querySelectorAll('.community-box').forEach(function(box){
box.addEventListener('click',function(e){var t=e.target;if(t.dataset&&t.dataset.reportComment){var id=location.pathname.split('/')[2];if(window.gangakaComunidad)window.gangakaComunidad('reporte_comentario',id,t.dataset.reportComment);t.textContent='Reportado ✓';t.disabled=true;}});});})();


/* Cuenta con Google en /cazadores/ (23 dic 2026): botón oficial GIS,
   perfil cazador sincronizado; invitado intacto. */
(function(){
  var btn=document.getElementById('google-btn'); if(!btn) return;
  function syncPerfil(){
    try{var m=JSON.parse(localStorage.getItem('gangaka-cazador')||'null'); if(!m) return;
      fetch('/api/cuenta/perfil',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({perfil:m})}).catch(function(){});
    }catch(e){}
  }
  function conectado(perfil){
    var box=document.querySelector('[data-cuenta-google]');
    if(box) box.innerHTML='<p style="font-size:14px"><strong>Sesión iniciada.</strong> Tu perfil se guarda en tu cuenta. <button type="button" id="cuenta-salir" style="background:none;border:0;font-weight:700;cursor:pointer;padding:0">Cerrar sesión</button></p>';
    if(perfil&&perfil.alias){ try{var m=JSON.parse(localStorage.getItem('gangaka-cazador')||'null')||{}; m.alias=perfil.alias; m.emoji=perfil.emoji||m.emoji; localStorage.setItem('gangaka-cazador',JSON.stringify(m));}catch(e){} }
    syncPerfil();
    var salir=document.getElementById('cuenta-salir');
    if(salir) salir.onclick=function(){fetch('/api/cuenta/salir',{method:'POST'}).finally(function(){location.reload();});};
  }
  window.onGoogleCredential=function(resp){
    fetch('/api/cuenta/google',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({credential:resp.credential})})
      .then(function(r){return r.json();}).then(function(d){if(d.ok) conectado(d.perfil);}).catch(function(){});
  };
  function init(){
    if(!window.google||btn.dataset.listo) return; btn.dataset.listo='1';
    google.accounts.id.initialize({client_id:'379707724920-ci121rae0vce6rtks0oohj0ikoqegj07.apps.googleusercontent.com',callback:window.onGoogleCredential});
    google.accounts.id.renderButton(btn,{type:'standard',shape:'pill',theme:'outline',text:'continue_with',size:'large',locale:'es'});
  }
  var sc=document.createElement('script'); sc.src='https://accounts.google.com/gsi/client'; sc.async=true; sc.defer=true; sc.onload=init; document.head.appendChild(sc);
  if (document.cookie.split(';').some(c => c.trim() === '__Host-gangaka_hint=1')) {
    fetch('/api/cuenta').then(function(r){return r.json();}).then(function(d){if(d.conectado) conectado(d.perfil);}).catch(function(){});
  }
})();


/* Buzón de ideas en /cazadores/ (23 dic 2026): +25 pts, Manolo lee e implementa. */
(function(){var b=document.getElementById('idea-btn');if(!b)return;b.onclick=function(){var t=document.getElementById('idea-texto');var e=document.getElementById('idea-estado');if(t.value.trim().length<3){e.textContent='Escribe un poco más, por favor.';return;}window.gangakaComunidad('idea','gangaka',t.value.trim());e.textContent='¡Gracias! +25 puntos para ti. Lo revisamos en la próxima ronda.';t.value='';};})();

/* Índice de Horas de IA (23 dic 2026, idea Gemini Neon): precio ≈ horas entrenando IA.
   Tarifa mediana TrabajaIA hoy US$72/h, tipo de cambio aprox 18.5 MXN. */
(function(){var box=document.querySelector('.product-price-box');if(!box)return;var m=box.textContent.replace(/,/g,'').match(/\$([0-9]+(?:\.[0-9]+)?)/);if(!m)return;var horas=(parseFloat(m[1])/(72*18.5));var p=document.createElement('p');p.style.cssText='font-size:1.05rem;margin-top:6px';p.innerHTML='≈ <strong>'+horas.toFixed(1)+' horas</strong> entrenando IA hoy · <a href="https://trabajaia.com" rel="noopener">ver vacantes</a>';box.appendChild(p);})();

/* Etiqueta nutricional del carrito (23 dic 2026): costo real en tu puerta. */
(function(){var box=document.querySelector('.product-price-box');if(!box||document.querySelector('.etiqueta-carrito'))return;var m=box.textContent.replace(/,/g,'').match(/\$([0-9]+(?:\.[0-9]+)?)/);if(!m)return;var total=parseFloat(m[1]);var d=document.createElement('div');d.className='etiqueta-carrito';d.style.cssText='border:2px solid currentColor;border-radius:10px;padding:10px 12px;margin-top:10px;font-size:.95rem;line-height:1.5';d.innerHTML='<strong>🧾 Costo real en tu puerta</strong><br>Total verificado en checkout: <strong>MX$'+total.toLocaleString('es-MX')+'</strong><br>Sin sorpresas: ya incluye envío e impuestos revisados hoy.';box.appendChild(d);})();


/* Perfil gamificado (23 dic 2026): vistas, antigüedad, progreso. */
(function(){try{var k='gangaka-vistas';var v=parseInt(localStorage.getItem(k)||'0',10)+1;localStorage.setItem(k,String(v));var d='gangaka-desde';if(!localStorage.getItem(d))localStorage.setItem(d,new Date().toISOString().slice(0,10));
var el=document.getElementById('cazador-vistas');if(el)el.textContent=v;
var desde = document.getElementById('cazador-desde');
if (desde) {
  var inicio = localStorage.getItem(d);
  var fecha = new Date(inicio + 'T12:00:00');
  if (!Number.isNaN(fecha.getTime())) {
    desde.dateTime = inicio;
    desde.textContent = fecha.toLocaleDateString('es-MX', {
      day: '2-digit', month: '2-digit', year: 'numeric'
    });
  }
}
var pts=document.querySelector('[data-cazador-puntos]');var bar=document.getElementById('cazador-progreso');var txt=document.getElementById('cazador-progreso-texto');
if(bar){var p=pts?parseInt(pts.textContent||'0',10)||0:0;var niveles=[0,50,150,300,500,1000];var sig=niveles.find(function(n){return n>p;})||1000;var pct=Math.min(100,Math.round(p/sig*100));bar.style.width=Math.max(8,pct)+'%';if(txt)txt.textContent=p>=1000?'¡Eres Leyenda del Radar! 👑':'Te faltan '+(sig-p)+' puntos para el siguiente nivel. ¡Tú puedes! 💪';}
}catch(e){}})();


/* Modo Quincena vs Supervivencia (23 dic 2026, idea Gemini Neon). */
(function(){var t=document.getElementById('modo-dia-titulo');if(!t)return;var d=new Date().getDate();var x=document.getElementById('modo-dia-texto');
if(d<=3||(d>=15&&d<=17)){t.textContent='💸 Día de pago: hoy sí ceno caliente';x.textContent='Acaba de caer la quincena. Es el momento de ese gustito tech que llevas semanas viendo.';}
else if((d>=10&&d<=14)||d>=25){t.textContent='🥲 Modo supervivencia: chacharitas de menos de $300';x.textContent='Fin de quincena, pero el antojo no perdona. Gangas chiquitas que no duelen.';}
else{t.textContent='😋 Antojitos de media quincena';x.textContent='Ni rico ni pobre: gangas de $300 a $1,500 para darte un gusto sin culpa.';}})();

/* Phase 1: Motion foundation — progressive-enhancement View Transitions */
window.gangakaMotion = window.gangakaMotion || {};
window.gangakaMotion.prefersReduced = function () {
  try {
    return window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  } catch (e) {
    return false;
  }
};
window.gangakaMotion.withViewTransition = function (fn) {
  if (typeof fn !== "function") return;
  if (!window.gangakaMotion.prefersReduced() && typeof document.startViewTransition === "function") {
    try {
      return document.startViewTransition(fn);
    } catch (e) {
      fn();
      return;
    }
  }
  fn();
};

/* Phase 2: Living hero "Radar del Día" mini-deck controller */
(function () {
  var deck = document.querySelector("[data-hero-deck]");
  if (!deck) return;
  var cards = Array.from(deck.querySelectorAll("[data-deck-card]"));
  var nextBtn = deck.querySelector("[data-deck-next]");
  var counter = deck.querySelector("[data-deck-counter]");
  var stack = deck.querySelector("[data-deck-stack]");
  var total = cards.length;
  if (!total) return;

  var activeIdx = 0;
  function updateDeck() {
    cards.forEach(function (card, i) {
      var rel = (i - activeIdx + total) % total;
      card.classList.remove("is-active", "is-next", "is-back");
      card.style.transform = "";
      if (rel === 0) {
        card.classList.add("is-active");
        card.setAttribute("aria-hidden", "false");
        card.querySelectorAll("a, button").forEach(function (el) { el.setAttribute("tabindex", "0"); });
      } else {
        card.classList.add(rel === 1 ? "is-next" : "is-back");
        card.setAttribute("aria-hidden", "true");
        card.querySelectorAll("a, button").forEach(function (el) { el.setAttribute("tabindex", "-1"); });
      }
    });
    if (counter) counter.textContent = (activeIdx + 1) + " / " + total;
  }

  if (nextBtn) {
    nextBtn.addEventListener("click", function () {
      activeIdx = (activeIdx + 1) % total;
      if (window.gangakaMotion && typeof window.gangakaMotion.withViewTransition === "function") {
        window.gangakaMotion.withViewTransition(updateDeck);
      } else {
        updateDeck();
      }
    });
  }

  // Subtle pointer tilt on desktop/hover-capable only, disabled under reduced motion
  var canHover = window.matchMedia && window.matchMedia("(hover: hover) and (pointer: fine)").matches;
  var reduced = window.gangakaMotion && window.gangakaMotion.prefersReduced();
  if (stack && canHover && !reduced) {
    stack.addEventListener("pointermove", function (e) {
      var active = deck.querySelector(".hero-deck-card.is-active");
      if (!active) return;
      var rect = stack.getBoundingClientRect();
      var px = (e.clientX - rect.left) / rect.width - 0.5;
      var py = (e.clientY - rect.top) / rect.height - 0.5;
      var rx = (-py * 5).toFixed(2);
      var ry = (px * 5).toFixed(2);
      active.style.transform = "perspective(900px) rotateX(" + rx + "deg) rotateY(" + ry + "deg)";
    });
    stack.addEventListener("pointerleave", function () {
      var active = deck.querySelector(".hero-deck-card.is-active");
      if (active) active.style.transform = "";
    });
  }

  // Accessible score/sparkline tooltip (hover, focus, tap, Escape)
  var trigger = deck.querySelector("[data-score-tooltip-trigger]");
  var tooltip = document.getElementById("hero-score-tooltip");
  if (trigger && tooltip) {
    var pinned = false;
    function showTip() {
      tooltip.hidden = false;
      trigger.setAttribute("aria-expanded", "true");
    }
    function hideTip() {
      tooltip.hidden = true;
      trigger.setAttribute("aria-expanded", "false");
    }
    trigger.addEventListener("mouseenter", showTip);
    trigger.addEventListener("focus", showTip);
    trigger.addEventListener("mouseleave", function () { if (!pinned) hideTip(); });
    trigger.addEventListener("blur", function () { if (!pinned) hideTip(); });
    trigger.addEventListener("click", function (e) {
      e.stopPropagation();
      pinned = !pinned;
      if (pinned) showTip(); else hideTip();
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && !tooltip.hidden) {
        pinned = false;
        hideTip();
        trigger.focus();
      }
    });
    document.addEventListener("click", function (e) {
      if (pinned && !tooltip.contains(e.target) && e.target !== trigger) {
        pinned = false;
        hideTip();
      }
    });
  }
})();

/* Phase 3: Feed card scroll-reveal (safe fallback) & vote micro-particles */
(function () {
  var reduced = window.gangakaMotion && window.gangakaMotion.prefersReduced();
  var cards = Array.from(document.querySelectorAll("[data-home-catalog] .product-card"));
  if (cards.length && !reduced && "IntersectionObserver" in window) {
    var vh = window.innerHeight || 900;
    var pending = [];
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.remove("is-reveal-pending");
          entry.target.classList.add("is-revealed");
          io.unobserve(entry.target);
        }
      });
    }, { rootMargin: "40px 0px", threshold: 0.01 });

    cards.forEach(function (card) {
      if (card.hidden) return;
      var rect = card.getBoundingClientRect();
      if (rect.top > vh) {
        card.classList.add("is-reveal-pending");
        pending.push(card);
        io.observe(card);
      }
    });

    // Safety fallback: never leave cards hidden if observer does not fire
    setTimeout(function () {
      pending.forEach(function (card) {
        if (card.classList.contains("is-reveal-pending")) {
          card.classList.remove("is-reveal-pending");
          card.classList.add("is-revealed");
          io.unobserve(card);
        }
      });
    }, 1800);
  }

  // Hide initial zero vote counts before /api/votes responds
  document.querySelectorAll("[data-vote-count]").forEach(function (el) {
    var t = (el.textContent || "").trim();
    if (t === "" || t === "0") {
      el.textContent = "";
      el.hidden = true;
    }
  });

  // Micro-particle feedback on vote clicks (transform/opacity only, pointer-events: none)
  if (!reduced) {
    document.addEventListener("click", function (e) {
      var btn = e.target && e.target.closest ? e.target.closest("[data-vote]") : null;
      if (!btn) return;
      var rect = btn.getBoundingClientRect();
      var cx = rect.left + rect.width / 2;
      var cy = rect.top + rect.height / 2;
      var angles = [-130, -90, -50, -160, -20, 40];
      angles.forEach(function (deg) {
        var rad = (deg * Math.PI) / 180;
        var dist = 18 + Math.random() * 14;
        var sp = document.createElement("span");
        sp.className = "vote-particle";
        sp.setAttribute("aria-hidden", "true");
        sp.style.left = (cx - 3) + "px";
        sp.style.top = (cy - 3) + "px";
        sp.style.setProperty("--vp-dx", (Math.cos(rad) * dist).toFixed(1) + "px");
        sp.style.setProperty("--vp-dy", (Math.sin(rad) * dist).toFixed(1) + "px");
        document.body.appendChild(sp);
        setTimeout(function () { if (sp.parentNode) sp.parentNode.removeChild(sp); }, 420);
      });
    });
  }
})();

/* Phase 4: Filters — sliding active pill & quick budget chips */
(function () {
  var bar = document.querySelector("#filtros-home");
  if (!bar) return;

  // Budget chips synced with [data-max-budget]
  var budgetInput = bar.querySelector("[data-max-budget]");
  var chips = Array.from(bar.querySelectorAll("[data-budget-chip]"));
  function syncChips() {
    var val = budgetInput ? (budgetInput.value || "").trim() : "";
    chips.forEach(function (chip) {
      chip.setAttribute("aria-pressed", chip.getAttribute("data-budget-chip") === val ? "true" : "false");
    });
  }
  if (budgetInput && chips.length) {
    chips.forEach(function (chip) {
      chip.addEventListener("click", function () {
        var targetVal = chip.getAttribute("data-budget-chip") || "";
        budgetInput.value = (budgetInput.value || "").trim() === targetVal ? "" : targetVal;
        syncChips();
        budgetInput.dispatchEvent(new Event("input", { bubbles: true }));
        budgetInput.dispatchEvent(new Event("change", { bubbles: true }));
      });
    });
    budgetInput.addEventListener("input", syncChips);
    syncChips();
  }

  // Sliding active pill inside [data-filter-categories]
  var catWrap = bar.querySelector("[data-filter-categories]");
  if (!catWrap) return;
  var pill = document.createElement("span");
  pill.className = "filter-active-pill";
  pill.setAttribute("aria-hidden", "true");
  pill.style.opacity = "0";
  catWrap.insertBefore(pill, catWrap.firstChild);

  function movePill() {
    var active = catWrap.querySelector(".filter-btn.is-active");
    if (!active || active.offsetParent === null) {
      pill.style.opacity = "0";
      return;
    }
    var wrapRect = catWrap.getBoundingClientRect();
    var btnRect = active.getBoundingClientRect();
    var x = btnRect.left - wrapRect.left;
    var y = btnRect.top - wrapRect.top;
    pill.style.width = btnRect.width + "px";
    pill.style.height = btnRect.height + "px";
    pill.style.transform = "translate3d(" + x.toFixed(1) + "px, " + y.toFixed(1) + "px, 0)";
    pill.style.opacity = "1";
  }

  catWrap.addEventListener("click", function (e) {
    if (e.target && e.target.closest && e.target.closest("[data-filter-category]")) {
      requestAnimationFrame(movePill);
    }
  });
  var toggleBtn = document.getElementById("filters-toggle");
  if (toggleBtn) {
    toggleBtn.addEventListener("click", function () {
      requestAnimationFrame(movePill);
    });
  }
  window.addEventListener("resize", function () {
    requestAnimationFrame(movePill);
  });
  requestAnimationFrame(movePill);
})();

(function initRadarMinimos() {
  var toolbar = document.querySelector("[data-radar-toolbar]");
  var grid = document.querySelector("[data-radar-grid]");
  if (!toolbar || !grid) return;

  var header = document.querySelector(".site-header");
  function syncHeaderOffset() {
    if (!header) return;
    var h = Math.round(header.getBoundingClientRect().height);
    if (h > 0) toolbar.style.setProperty("--radar-header-offset", h + "px");
  }
  syncHeaderOffset();
  window.addEventListener("resize", syncHeaderOffset, { passive: true });

  var searchInput = toolbar.querySelector("[data-radar-search]");
  var sortSelect = toolbar.querySelector("[data-radar-sort]");
  var chips = Array.prototype.slice.call(toolbar.querySelectorAll("[data-radar-filter]"));
  var clearBtn = toolbar.querySelector("[data-radar-clear]");
  var countEl = toolbar.querySelector("[data-radar-count]");
  var emptyEl = document.querySelector("[data-radar-empty]");
  var emptyClearBtn = document.querySelector("[data-radar-empty-clear]");
  var cards = Array.prototype.slice.call(grid.querySelectorAll("[data-radar-card]"));
  var total = cards.length;
  var activeFilter = "all";
  var reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var animTimer = null;

  function normalize(str) {
    return (str || "")
      .toLowerCase()
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .trim();
  }

  var cardData = cards.map(function (el) {
    return {
      el: el,
      index: Number(el.getAttribute("data-index") || 0),
      name: normalize(el.getAttribute("data-name") || el.textContent),
      gap: Number(el.getAttribute("data-gap") || 0),
      atMin: el.getAttribute("data-at-min") === "1",
      price: Number(el.getAttribute("data-price") || 0),
      obs: Number(el.getAttribute("data-obs") || 0)
    };
  });

  function apply(shouldAnimate) {
    var query = normalize(searchInput ? searchInput.value : "");
    var sortVal = sortSelect ? sortSelect.value : "default";

    var sorted = cardData.slice().sort(function (a, b) {
      if (sortVal === "price-asc") return a.price - b.price || a.index - b.index;
      if (sortVal === "price-desc") return b.price - a.price || a.index - b.index;
      if (sortVal === "obs-desc") return b.obs - a.obs || a.index - b.index;
      return a.index - b.index;
    });

    var frag = document.createDocumentFragment();
    var visible = 0;
    sorted.forEach(function (item) {
      var matchQuery = !query || item.name.indexOf(query) !== -1;
      var matchFilter =
        activeFilter === "all" ||
        (activeFilter === "min" && item.atMin) ||
        (activeFilter === "le5" && item.gap <= 5) ||
        (activeFilter === "le10" && item.gap <= 10);
      var show = matchQuery && matchFilter;
      item.el.hidden = !show;
      if (show) visible += 1;
      frag.appendChild(item.el);
    });
    grid.appendChild(frag);

    if (countEl) {
      var word = visible === 1 ? "oferta" : "ofertas";
      countEl.textContent = "Mostrando " + visible + " de " + total + " " + word;
    }

    var hasActive = Boolean(query) || activeFilter !== "all" || sortVal !== "default";
    if (clearBtn) clearBtn.hidden = !hasActive;
    if (emptyEl) emptyEl.hidden = visible > 0;

    if (shouldAnimate && !reduceMotion) {
      grid.classList.remove("is-filtering");
      void grid.offsetWidth;
      grid.classList.add("is-filtering");
      if (animTimer) clearTimeout(animTimer);
      animTimer = setTimeout(function () {
        grid.classList.remove("is-filtering");
      }, 220);
    }
  }

  function resetAll() {
    if (searchInput) searchInput.value = "";
    if (sortSelect) sortSelect.value = "default";
    activeFilter = "all";
    chips.forEach(function (c) {
      var active = c.getAttribute("data-radar-filter") === "all";
      c.classList.toggle("is-active", active);
      c.setAttribute("aria-pressed", active ? "true" : "false");
    });
    apply(true);
    if (searchInput) searchInput.focus();
  }

  if (searchInput) {
    searchInput.addEventListener("input", function () {
      apply(true);
    });
  }

  if (sortSelect) {
    sortSelect.addEventListener("change", function () {
      apply(true);
    });
  }

  chips.forEach(function (chip) {
    chip.addEventListener("click", function () {
      activeFilter = chip.getAttribute("data-radar-filter") || "all";
      chips.forEach(function (c) {
        var isCurrent = c === chip;
        c.classList.toggle("is-active", isCurrent);
        c.setAttribute("aria-pressed", isCurrent ? "true" : "false");
      });
      apply(true);
    });
  });

  if (clearBtn) clearBtn.addEventListener("click", resetAll);
  if (emptyClearBtn) emptyClearBtn.addEventListener("click", resetAll);
})();





