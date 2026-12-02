// src/templates/main.js
// 1) Equivalente en moneda local junto a cada precio (zona horaria + idioma,
//    sin IP, sin backend, sin cookies).
// 2) Filtros progresivos por categoría y estado de precio en páginas de nicho
//    (los controles empiezan hidden y solo se muestran cuando hay tarjetas).
// 3) Medición de clics salientes: cada clic en un botón de compra envía un
//    beacon POST a /api/clicks (Pages Function), sin bloquear la navegación
//    ni usar cookies.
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

  function initNicheFilters() {
    const bar = document.querySelector("[data-filter-bar]");
    const grid = document.querySelector("[data-product-grid]");
    if (!bar || !grid) return;
    const cards = Array.from(grid.querySelectorAll(".product-card"));
    if (!cards.length) return;

    const catContainer = bar.querySelector("[data-filter-categories]");
    const countEl = bar.querySelector("[data-filter-count]");
    const seen = new Map();
    cards.forEach(card => {
      const slug = card.getAttribute("data-category");
      const label = card.getAttribute("data-category-label") || slug;
      if (slug && !seen.has(slug)) seen.set(slug, label);
    });

    seen.forEach((label, slug) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "filter-btn";
      btn.setAttribute("data-filter-category", slug);
      btn.textContent = label;
      catContainer.appendChild(btn);
    });

    let activeStatus = "all";
    let activeCategory = "all";

    function applyFilters() {
      let visible = 0;
      cards.forEach(card => {
        const matchStatus = activeStatus === "all" || card.getAttribute("data-status") === activeStatus;
        const matchCat = activeCategory === "all" || card.getAttribute("data-category") === activeCategory;
        const show = matchStatus && matchCat;
        card.hidden = !show;
        if (show) visible += 1;
      });
      if (countEl) {
        countEl.textContent = visible + " de " + cards.length + " visibles";
      }
    }

    bar.addEventListener("click", event => {
      const btn = event.target.closest(".filter-btn");
      if (!btn) return;
      if (btn.hasAttribute("data-filter-status")) {
        activeStatus = btn.getAttribute("data-filter-status");
        bar.querySelectorAll("[data-filter-status]").forEach(b => b.classList.toggle("is-active", b === btn));
      } else if (btn.hasAttribute("data-filter-category")) {
        activeCategory = btn.getAttribute("data-filter-category");
        bar.querySelectorAll("[data-filter-category]").forEach(b => b.classList.toggle("is-active", b === btn));
      }
      applyFilters();
    });

    bar.hidden = false;
    applyFilters();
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

  function main() {
    initLocalPrices();
    initNicheFilters();
    initClickTracking();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", main);
  } else {
    main();
  }
})();