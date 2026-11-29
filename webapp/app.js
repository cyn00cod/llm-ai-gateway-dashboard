/* LLM Gateway - billing logic and page rendering */
"use strict";

/* Gateway catalogue: exactly 8 models from 5 providers.
   price = illustrative USD price per 1M tokens. */
const MODELS = [
  { name: "GPT-5.1",            provider: "OpenAI",    price: 1.25 },
  { name: "GPT-5.1 mini",       provider: "OpenAI",    price: 0.25 },
  { name: "Claude Sonnet 4.5",  provider: "Anthropic", price: 3.00 },
  { name: "Claude Haiku 4.5",   provider: "Anthropic", price: 1.00 },
  { name: "Gemini 2.5 Pro",     provider: "Google",    price: 1.25 },
  { name: "Gemini 2.5 Flash",   provider: "Google",    price: 0.30 },
  { name: "DeepSeek-V3.2",      provider: "DeepSeek",  price: 0.28 },
  { name: "Llama 4 Maverick",   provider: "Meta",      price: 0.20 }
];

/* Pure billing calculation shared by the UI and the CI report generator.
   usages: array of 8 numbers (millions of tokens).
   batchFlags: array of 8 booleans, one per model. A ticked row's charge is
   discounted by 50% BEFORE the subtotal, SST and total are computed. */
function computeBill(usages, batchFlags) {
  let subtotal = 0;        // sum of all discounted model costs
  let discountTotal = 0;   // sum of the amounts saved through batch API
  const rows = MODELS.map(function (m, i) {
    const u = usages[i];
    const cost = u * m.price;
    const batch = !!batchFlags[i];
    const discount = batch ? cost * 0.5 : 0;
    const net = cost - discount;
    subtotal += net;
    discountTotal += discount;
    return { name: m.name, provider: m.provider, price: m.price,
             usage: u, cost: cost, batch: batch, net: net };
  });
  const sst = subtotal * 0.06;
  const total = subtotal + sst;
  return { rows: rows, subtotal: subtotal, discountTotal: discountTotal,
           sst: sst, total: total };
}

/* ---------- UI rendering ---------- */
function buildModelRows() {
  const tbody = document.getElementById("modelBody");
  let html = "";
  for (let i = 0; i < MODELS.length; i++) {
    const m = MODELS[i];
    html += "<tr>" +
              "<td>" + (i + 1) + "</td>" +
              '<td class="model-name">' + m.name + "</td>" +
              "<td>" + m.provider + "</td>" +
              '<td class="num price">' + m.price.toFixed(2) + "</td>" +
              '<td><input type="number" id="usage' + i + '" name="usage' + i + '" ' +
                     'min="0" step="0.01" placeholder="0" aria-label="Usage for ' + m.name + '"></td>' +
              '<td class="center"><input type="checkbox" id="batch' + i + '" name="batch' + i + '" ' +
                     'aria-label="Batch API for ' + m.name + '"></td>' +
              '<td class="cost num" id="cost' + i + '">$0.00</td>' +
            "</tr>";
  }
  tbody.innerHTML = html;
}

function parseUsage(raw) {
  const u = raw === "" ? 0 : Number(raw);
  return Number.isNaN(u) ? 0 : u;   // guard against non-numeric residue
}

function readUsages() {
  const usages = [];
  for (let i = 0; i < MODELS.length; i++) {
    usages.push(parseUsage(document.getElementById("usage" + i).value.trim()));
  }
  return usages;
}

function readBatchFlags() {
  const flags = [];
  for (let i = 0; i < MODELS.length; i++) {
    flags.push(document.getElementById("batch" + i).checked);
  }
  return flags;
}

function money(x) { return "$" + x.toFixed(2); }

/* Live per-row estimated cost while the user types. */
function updateRowCost(i) {
  const u = parseUsage(document.getElementById("usage" + i).value.trim());
  const cost = u * MODELS[i].price;
  document.getElementById("cost" + i).textContent =
    Number.isFinite(cost) ? money(cost) : "$0.00";
}

function renderSummary(bill) {
  const body = document.getElementById("summaryBody");
  const used = bill.rows.filter(function (r) { return r.usage > 0; });
  const batched = used.filter(function (r) { return r.batch; });

  if (used.length === 0) {
    body.innerHTML = '<tr><td colspan="5">No model usage recorded in this period.</td></tr>';
  } else {
    let html = "";
    for (let i = 0; i < used.length; i++) {
      const r = used[i];
      html += "<tr>" +
                '<td class="model-name">' + r.name + "</td>" +
                "<td>" + r.provider + "</td>" +
                '<td class="num price">' + r.usage + "</td>" +
                '<td class="num price">$' + r.price.toFixed(2) + "</td>" +
                '<td class="num price">' + money(r.net) + "</td>" +
              "</tr>";
    }
    body.innerHTML = html;
  }

  document.getElementById("subtotalVal").textContent = money(bill.subtotal);
  document.getElementById("discountVal").textContent = "-" + money(bill.discountTotal);
  document.getElementById("discountRow").style.display = bill.discountTotal > 0 ? "" : "none";
  document.getElementById("sstVal").textContent = money(bill.sst);
  document.getElementById("totalVal").textContent = money(bill.total);
  document.getElementById("statUsed").textContent = String(used.length);
  document.getElementById("statTotal").textContent = money(bill.total);

  let meta;
  if (used.length === 0) {
    meta = "No usage entered - enter usage for at least one model, then calculate again.";
  } else if (batched.length > 0) {
    meta = "Batch API discount applied to " + batched.length + " model(s) - " +
           used.length + " of " + MODELS.length + " models used.";
  } else {
    meta = "Standard (non-batch) pricing - " +
           used.length + " of " + MODELS.length + " models used.";
  }
  document.getElementById("summaryMeta").textContent = meta;
}

function calculateBill() {
  const bill = computeBill(readUsages(), readBatchFlags());
  renderSummary(bill);
  const panel = document.getElementById("summaryPanel");
  panel.hidden = false;
  panel.scrollIntoView({ behavior: "smooth", block: "start" });
}

function resetForm() {
  for (let i = 0; i < MODELS.length; i++) {
    document.getElementById("usage" + i).value = "";
    document.getElementById("batch" + i).checked = false;
    document.getElementById("cost" + i).textContent = "$0.00";
  }
  document.getElementById("statUsed").textContent = "0";
  document.getElementById("statTotal").textContent = "$0.00";
  document.getElementById("summaryPanel").hidden = true;
  document.getElementById("summaryMeta").textContent = "";
  window.scrollTo({ top: 0, behavior: "smooth" });
}

if (typeof document !== "undefined") {
  document.addEventListener("DOMContentLoaded", function () {
    buildModelRows();
    document.getElementById("calculateBtn").addEventListener("click", calculateBill);
    document.getElementById("resetBtn").addEventListener("click", resetForm);
    const tbody = document.getElementById("modelBody");
    tbody.addEventListener("input", function (e) {
      if (e.target && e.target.id && e.target.id.indexOf("usage") === 0) {
        updateRowCost(Number(e.target.id.slice(5)));
      }
    });
  });
}
