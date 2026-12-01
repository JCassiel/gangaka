// src/templates/main.js
// Muestra el equivalente en moneda local junto a cada precio.
// Detección por zona horaria + idioma del navegador (misma técnica que
// TrabajaIA). Sin IP, sin backend, sin cookies: solo USD de base y las
// tasas de #rates-data. Sin JS, solo se ve el precio en su moneda original.
(() => {
  "use strict";

  // Zonas horarias IANA -> moneda local (Latinoamérica + principales).
  const TIMEZONE_TO_CURRENCY = {
    // México
    "America/Mexico_City": "MXN", "America/Cancun": "MXN",
    "America/Merida": "MXN", "America/Monterrey": "MXN",
    "America/Matamoros": "MXN", "America/Mazatlan": "MXN",
    "America/Chihuahua": "MXN", "America/Ojinaga": "MXN",
    "America/Hermosillo": "MXN", "America/Tijuana": "MXN",
    "America/Bahia_Banderas": "MXN", "America/Ciudad_Juarez": "MXN",
    "Mexico/General": "MXN",
    // Brasil
    "America/Sao_Paulo": "BRL", "America/Fortaleza": "BRL",
    "America/Recife": "BRL", "America/Bahia": "BRL",
    "America/Belem": "BRL", "America/Manaus": "BRL",
    "America/Cuiaba": "BRL", "America/Campo_Grande": "BRL",
    "America/Porto_Velho": "BRL", "America/Rio_Branco": "BRL",
    "America/Maceio": "BRL", "America/Araguaina": "BRL",
    "America/Santarem": "BRL", "America/Boa_Vista": "BRL",
    "America/Noronha": "BRL", "Brazil/East": "BRL",
    // Colombia, Argentina, Chile, Perú, Uruguay, Paraguay, Bolivia, Ecuador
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
    // Centroamérica y Caribe
    "America/Guatemala": "GTQ", "America/Tegucigalpa": "HNL",
    "America/El_Salvador": "USD", "America/Managua": "NIO",
    "America/Costa_Rica": "CRC", "America/Panama": "USD",
    "America/Santo_Domingo": "DOP", "America/Havana": "USD",
    "America/Puerto_Rico": "USD",
    // Estados Unidos y resto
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
      return new Intl.NumberFormat("es-MX", {
        style: "currency", currency, maximumFractionDigits: 2
      }).format(amount);
    } catch (e) {
      return currency + " " + amount.toFixed(2);
    }
  }

  function main() {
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
    const targetRate = rates.rates[target];
    if (!targetRate) return;

    document.querySelectorAll("[data-price-amount][data-price-currency]").forEach(el => {
      const amount = parseFloat(el.getAttribute("data-price-amount"));
      const source = el.getAttribute("data-price-currency");
      if (!amount || !rates.rates[source] || source === target) return;
      const usd = amount / rates.rates[source];
      const local = usd * targetRate;
      const span = document.createElement("span");
      span.className = "local-price";
      span.textContent = "≈ " + formatMoney(local, target);
      el.appendChild(span);
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", main);
  } else {
    main();
  }
})();
