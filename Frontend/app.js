// Change this to your deployed backend URL later (e.g. https://my-app.onrender.com)
const API_BASE = "http://localhost:8000";

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const FIELDS = [
  ["vendor", "Vendor", "text"], ["invoice_number", "Invoice number", "text"],
  ["invoice_date", "Invoice date (YYYY-MM-DD)", "text"], ["due_date", "Due date (YYYY-MM-DD)", "text"],
  ["currency", "Currency", "text"], ["subtotal", "Subtotal", "number"],
  ["tax", "Tax", "number"], ["total", "Total", "number"],
];
let current = null;

async function api(path, opts) {
  if (window.demoApi) return window.demoApi(path, opts);
  const res = await fetch(API_BASE + path, opts);
  const body = await res.json().catch(() => ({}));
  return { ok: res.ok, status: res.status, body };
}

function show(el, on) { el.hidden = !on; }
function flagFor(field) {
  const hits = (current?.issues || []).filter((i) => i.field === field);
  return hits.some((i) => i.level === "red") ? "flag-red" : hits.some((i) => i.level === "yellow") ? "flag-yellow" : "";
}

function render() {
  const { status, issues, data } = current;
  const text = { green: "Safe to approve. Everything is present and the maths works.",
    yellow: "Needs a human look. Check the highlighted items.",
    red: "Stop. Do not pay until this is checked." }[status];
  $("banner").className = status; $("banner").textContent = text;
  $("issues").innerHTML = issues.map((i) => `<li class="${i.level}">${esc(i.msg)}</li>`).join("");
  $("fields").innerHTML = FIELDS.map(([k, label, type]) =>
    `<label class="f">${label}<input type="${type}" step="any" data-k="${k}" class="${flagFor(k)}" value="${esc(data[k])}"></label>`).join("");
  const items = data.line_items || [];
  $("items").innerHTML = `<tr><th>Description</th><th>Qty</th><th>Unit price</th><th>Amount</th></tr>` +
    items.map((it, n) => `<tr>${["description", "quantity", "unit_price", "amount"].map((k) =>
      `<td><input type="${k === "description" ? "text" : "number"}" step="any" data-i="${n}" data-k="${k}" value="${esc(it[k])}"></td>`).join("")}</tr>`).join("");
  show($("force"), false); show($("saved"), false);
  show($("result"), true);
}

function collect() {
  const d = { ...current.data };
  document.querySelectorAll("#fields input").forEach((el) => {
    const v = el.value.trim();
    d[el.dataset.k] = v === "" ? null : el.type === "number" ? Number(v) : v;
  });
  d.line_items = (current.data.line_items || []).map((it, n) => {
    const row = { ...it };
    document.querySelectorAll(`#items input[data-i="${n}"]`).forEach((el) => {
      const v = el.value.trim();
      row[el.dataset.k] = v === "" ? null : el.type === "number" ? Number(v) : v;
    });
    return row;
  });
  return d;
}

async function upload(file) {
  show($("error"), false); show($("result"), false); show($("loading"), true);
  const form = new FormData(); form.append("file", file);
  try {
    const r = await api("/api/extract", { method: "POST", body: form });
    if (!r.ok) throw new Error(r.body.detail || "Something went wrong. Try again.");
    current = r.body; render();
  } catch (e) {
    $("error").textContent = e.message.includes("fetch") ? "Cannot reach the server. Is the backend running?" : e.message;
    show($("error"), true);
  }
  show($("loading"), false);
}

async function approve(override) {
  const r = await api("/api/approve", { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ data: collect(), override }) });
  if (r.status === 409) {                      // red result after edits: show reasons, allow override
    current = { ...current, data: collect(), status: r.body.status, issues: r.body.issues };
    render(); show($("force"), true); return;
  }
  if (!r.ok) { $("error").textContent = "Could not save. Try again."; show($("error"), true); return; }
  $("saved").textContent = `Approved and saved as record #${r.body.id}.`; show($("saved"), true);
  show($("force"), false); loadHistory();
}

async function loadHistory() {
  const r = await api("/api/invoices");
  const rows = r.body || [];
  $("history").innerHTML = rows.length
    ? `<tr><th>#</th><th>Vendor</th><th>Invoice no.</th><th>Date</th><th>Total</th><th>Status</th></tr>` +
      rows.map((x) => `<tr><td>${x.id}</td><td>${esc(x.vendor)}</td><td>${esc(x.invoice_number)}</td><td>${esc(x.invoice_date)}</td><td>${esc(x.total)}</td><td><span class="pill ${x.status}">${x.status}</span></td></tr>`).join("")
    : `<tr><td>No approved invoices yet. Upload one to get started.</td></tr>`;
}

$("file").addEventListener("change", (e) => e.target.files[0] && upload(e.target.files[0]));
["dragover", "dragenter"].forEach((ev) => $("drop").addEventListener(ev, (e) => { e.preventDefault(); $("drop").classList.add("over"); }));
["dragleave", "drop"].forEach((ev) => $("drop").addEventListener(ev, (e) => { e.preventDefault(); $("drop").classList.remove("over"); }));
$("drop").addEventListener("drop", (e) => e.dataTransfer.files[0] && upload(e.dataTransfer.files[0]));
$("approve").addEventListener("click", () => approve(false));
$("force").addEventListener("click", () => approve(true));
$("cancel").addEventListener("click", () => { show($("result"), false); $("file").value = ""; });
loadHistory();