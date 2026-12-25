/**
 * script.js
 * ---------
 * Handles all frontend interactions:
 *   - URL submission and result rendering
 *   - Sidebar navigation
 *   - History fetching and display
 *   - Sidebar statistics
 */

const API_BASE = "/api";

// ── Element references ─────────────────────────────────────────────────────

const urlInput     = document.getElementById("url-input");
const scanBtn      = document.getElementById("scan-btn");
const btnLabel     = scanBtn.querySelector(".btn-label");
const btnSpinner   = document.getElementById("btn-spinner");
const resultArea   = document.getElementById("result-area");
const resultBanner = document.getElementById("result-banner");
const resultIcon   = document.getElementById("result-icon");
const resultVerdict  = document.getElementById("result-verdict");
const resultUrl    = document.getElementById("result-url");
const resultConf   = document.getElementById("result-confidence");
const featuresGrid = document.getElementById("features-grid");
const historyBody  = document.getElementById("history-body");
const totalScans   = document.getElementById("total-scans");
const threatsFound = document.getElementById("threats-found");

// ── Navigation ─────────────────────────────────────────────────────────────

document.querySelectorAll(".nav-item").forEach(btn => {
  btn.addEventListener("click", () => {
    const target = btn.dataset.panel;

    // Update active nav button
    document.querySelectorAll(".nav-item").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");

    // Show target panel
    document.querySelectorAll(".panel").forEach(p => p.classList.remove("active"));
    document.getElementById(`panel-${target}`).classList.add("active");

    // Lazy-load history when that tab is opened
    if (target === "history") loadHistory();
  });
});

// ── Scan ───────────────────────────────────────────────────────────────────

scanBtn.addEventListener("click", handleScan);

urlInput.addEventListener("keydown", e => {
  if (e.key === "Enter") handleScan();
});

const sampleButtons = document.querySelectorAll(".sample-url");
sampleButtons.forEach(button => {
  button.addEventListener("click", () => {
    urlInput.value = button.textContent.trim();
    handleScan();
  });
});

async function handleScan() {
  if (scanBtn.disabled) return;
  const url = urlInput.value.trim();

  if (!url) {
    shakeInput();
    return;
  }

  setLoading(true);
  resultArea.classList.add("hidden");

  try {
    const res = await fetch(`${API_BASE}/predict`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url })
    });

    if (!res.ok) {
      const err = await res.json();
      alert(`Error: ${err.error || "Unknown error"}`);
      return;
    }

    const data = await res.json();
    renderResult(data);
    refreshStats();

  } catch (err) {
    alert("The scanner could not connect. Please try again.");
    console.error(err);
  } finally {
    setLoading(false);
  }
}

function renderResult(data) {
  const isPhishing = data.label === "Phishing";

  // Banner class
  resultBanner.className = `result-banner ${isPhishing ? "phishing" : "safe"}`;

  // Icon, verdict, URL, confidence
  resultIcon.textContent    = isPhishing ? "!" : "✓";
  resultVerdict.textContent = isPhishing ? "Phishing Detected" : "URL Appears Safe";
  resultUrl.textContent     = data.url;
  resultConf.textContent    = `${data.confidence}%`;

  // Feature grid
  featuresGrid.innerHTML = "";
  const features = data.features || {};

  const labelMap = {
    url_length:              "URL Length",
    has_at_symbol:           "@ Symbol",
    dot_count:               "Dot Count",
    uses_https:              "HTTPS",
    has_hyphen_in_domain:    "Hyphen in Domain",
    suspicious_keyword_count:"Suspicious Keywords",
    subdomain_count:         "Subdomains",
    has_ip_address:          "IP Address Used",
    path_depth:              "Path Depth",
    has_suspicious_tld:      "Suspicious TLD",
    digit_count_in_domain:   "Digits in Domain",
    special_char_count:      "Special Chars",
  };

  // Determine which features are suspicious (non-zero for binary, high for counts)
  const suspiciousKeys = new Set([
    "has_at_symbol", "has_hyphen_in_domain", "has_ip_address", "has_suspicious_tld"
  ]);

  for (const [key, val] of Object.entries(features)) {
    const item = document.createElement("div");
    item.className = "feat-item";

    const isSuspicious = suspiciousKeys.has(key) ? val === 1
      : key === "suspicious_keyword_count" ? val > 0
      : false;

    item.innerHTML = `
      <div class="feat-name">${labelMap[key] || key}</div>
      <div class="feat-val ${isSuspicious ? "highlight" : ""}">${
        typeof val === "number" && (key === "uses_https" || key === "has_at_symbol" || key === "has_hyphen_in_domain" || key === "has_ip_address" || key === "has_suspicious_tld")
          ? (val === 1 ? "Yes" : "No")
          : val
      }</div>
    `;

    item.style.animationDelay = `${featuresGrid.childElementCount * 25}ms`;
    featuresGrid.appendChild(item);
  }

  resultArea.classList.remove("hidden");

  // Smooth scroll to result
  resultArea.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth", block: "nearest" });
}

// ── History ────────────────────────────────────────────────────────────────

document.getElementById("refresh-btn").addEventListener("click", loadHistory);

async function loadHistory() {
  try {
    const res = await fetch(`${API_BASE}/history?limit=50`);
    const data = await res.json();
    renderHistory(data.history || []);
  } catch (err) {
    console.error("History fetch failed:", err);
  }
}

function renderHistory(records) {
  if (!records.length) {
    historyBody.innerHTML = `
      <tr class="empty-row">
        <td colspan="5">No history yet. Run a scan first.</td>
      </tr>`;
    return;
  }

  historyBody.innerHTML = records.map((r, i) => `
    <tr>
      <td>${r.id}</td>
      <td class="url-cell" title="${escapeHtml(r.url)}">${escapeHtml(r.url)}</td>
      <td><span class="badge ${r.label === "Phishing" ? "phishing" : "safe"}">${r.label}</span></td>
      <td>${r.confidence !== null ? r.confidence + "%" : "—"}</td>
      <td>${r.timestamp}</td>
    </tr>
  `).join("");
}

// ── Sidebar stats ──────────────────────────────────────────────────────────

async function refreshStats() {
  try {
    const res = await fetch(`${API_BASE}/history?limit=200`);
    const data = await res.json();
    const records = data.history || [];
    totalScans.textContent = records.length;
    threatsFound.textContent = records.filter(r => r.label === "Phishing").length;
  } catch {
    // silently fail
  }
}

// Load stats on initial page load
refreshStats();

// ── Helpers ────────────────────────────────────────────────────────────────

function setLoading(active) {
  scanBtn.disabled = active;
  document.getElementById("panel-scan").classList.toggle("scanning", active);
  document.querySelector(".input-group").setAttribute("aria-busy", String(active));
  sampleButtons.forEach(button => { button.disabled = active; });
  btnLabel.textContent = active ? "Analyzing..." : "Analyze";
  btnSpinner.classList.toggle("hidden", !active);
}

function shakeInput() {
  urlInput.style.borderColor = "var(--red)";
  if (!matchMedia("(prefers-reduced-motion: reduce)").matches) urlInput.animate([
    { transform: "translateX(-4px)" },
    { transform: "translateX(4px)" },
    { transform: "translateX(-3px)" },
    { transform: "translateX(3px)" },
    { transform: "translateX(0)" }
  ], { duration: 300 });
  setTimeout(() => { urlInput.style.borderColor = ""; }, 1000);
}

function escapeHtml(str) {
  return str
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}
