// ===== Korner Tahmin — Ana JS =====
// Tahminler data/predictions.json dosyasından yüklenir.
// Güncellemek için: scripts/fetch_data.py + analyze.py çalıştır, GitHub'a push et.

let predictions = [];
let bestPick = null;
let stats = { total: 0, hit: 0 };
const TR = ["Pazar", "Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi"];

const CONF_CLASS = { "Yüksek": "conf-high", "Orta": "conf-mid", "Düşük": "conf-low" };

async function loadPredictions() {
  try {
    const res = await fetch("data/predictions.json");
    if (!res.ok) throw new Error("veri yok");
    const data = await res.json();
    predictions = data.top3 || [];
    bestPick = data.best_pick || (predictions[0] || null);
    // istatistik: güvenli tahmin sayısı + model sayaçları
    stats.total = data.counts?.confident ?? predictions.length;
    stats.hit = null; // isabet sonradan işaretlenecek
    document.getElementById("generated-at") &&
      (document.getElementById("generated-at").textContent =
        "Son analiz: " + new Date(data.generated_at).toLocaleString("tr-TR"));
  } catch (e) {
    console.warn("Tahmin verisi yüklenemedi:", e);
    predictions = [];
    bestPick = null;
  }
}

function confBadge(c) {
  const cls = CONF_CLASS[c] || "conf-low";
  return `<span class="conf-badge ${cls}">Güven: ${c}</span>`;
}

function renderBestPick() {
  const el = document.getElementById("best-pick");
  if (!el) return;
  if (!bestPick) {
    el.innerHTML = `<p class="empty-note">Bu gün için yeterli güvene sahip korner üst tahmini bulunamadı.</p>`;
    return;
  }
  const p = bestPick;
  el.innerHTML = `
    <article class="pred-card pred-card--best">
      <div class="best-tag">⭐ GÜNÜN TEK MAÇ SEÇİMİ</div>
      <div class="pred-card__league">${p.league}</div>
      <div class="pred-card__match">${p.home} vs ${p.away}</div>
      <div class="pred-card__time">⏱ ${p.kickoff_ist} (TSI)</div>
      <div class="pred-card__pick">
        <span class="pred-card__label">En güçlü seçenek</span>
        <span class="pred-card__value">${p.pick} ÜST</span>
      </div>
      <div class="prob-row">
        <span>%${p.probs["8.5"]} <small>8.5Ü</small></span>
        <span>%${p.probs["9.5"]} <small>9.5Ü</small></span>
        <span>%${p.probs["10.5"]} <small>10.5Ü</small></span>
        <span>%${p.probs["11.5"]} <small>11.5Ü</small></span>
      </div>
      <div class="pred-card__meta">Beklenen toplam: <strong>${p.expected_range} korner</strong> (orta: ${p.expected_total})</div>
      ${confBadge(p.confidence)}
      ${p.injury_report ? `<details class="inj"><summary>Sakat/cezalı etkisi</summary>
        <p><strong>Eksikler:</strong> ${p.injury_report.injuries}</p>
        <p><strong>Etki:</strong> ${p.injury_report.impact}</p></details>` : ""}
      ${p.injury_report ? `<div class="src">${p.injury_report.sources.map(u => `<a href="${u}" target="_blank" rel="noopener">kaynak</a>`).join(" ")}</div>` : ""}
      <a class="pred-card__link" href="${p.url}" target="_blank" rel="noopener">ESPN maç sayfası →</a>
    </article>`;
}

function renderPredictions() {
  const list = document.getElementById("predictions-list");
  const emptyNote = document.getElementById("empty-note");
  if (!list) return;

  const rest = predictions.filter(p => !bestPick || p.id !== bestPick.id);

  if (!rest.length && !bestPick) {
    list.hidden = true;
    emptyNote.hidden = false;
    return;
  }
  list.hidden = false;
  emptyNote.hidden = true;

  list.innerHTML = rest.map(p => `
    <article class="pred-card">
      <div class="pred-card__league">${p.league}</div>
      <div class="pred-card__match">${p.home} vs ${p.away}</div>
      <div class="pred-card__time">⏱ ${p.kickoff_ist} (TSI)</div>
      <div class="pred-card__pick">
        <span class="pred-card__label">Tahmin</span>
        <span class="pred-card__value">${p.pick} ÜST</span>
      </div>
      <div class="prob-row">
        <span>%${p.probs["8.5"]} <small>8.5Ü</small></span>
        <span>%${p.probs["9.5"]} <small>9.5Ü</small></span>
        <span>%${p.probs["10.5"]} <small>10.5Ü</small></span>
        <span>%${p.probs["11.5"]} <small>11.5Ü</small></span>
      </div>
      <div class="pred-card__meta">Beklenen: <strong>${p.expected_range} korner</strong></div>
      ${confBadge(p.confidence)}
      ${p.injury_report ? `<details class="inj"><summary>Sakat/cezalı etkisi</summary>
        <p><strong>Eksikler:</strong> ${p.injury_report.injuries}</p>
        <p><strong>Etki:</strong> ${p.injury_report.impact}</p></details>` : ""}
      <a class="pred-card__link" href="${p.url}" target="_blank" rel="noopener">Maç sayfası →</a>
    </article>`).join("");
}

function renderStats() {
  document.getElementById("stat-total").textContent = stats.total ?? 0;
  document.getElementById("stat-hit").textContent = stats.hit ?? "—";
  const rateEl = document.getElementById("stat-rate");
  rateEl.textContent = stats.hit == null ? "—" : `%${stats.total ? Math.round((stats.hit / stats.total) * 100) : 0}`;
}

function setYear() {
  document.getElementById("year").textContent = new Date().getFullYear();
}

document.addEventListener("DOMContentLoaded", async () => {
  setYear();
  await loadPredictions();
  renderBestPick();
  renderPredictions();
  renderStats();
});
