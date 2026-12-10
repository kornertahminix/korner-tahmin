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

    // Tarama çubuğu (kaç maç tarandı)
    const c = data.counts || {};
    const setTxt = (id, v) => {
      const el = document.getElementById(id);
      if (el) el.textContent = v;
    };
    setTxt("scan-today-date", data.today
      ? new Date(data.today + "T12:00:00").toLocaleDateString("tr-TR", { weekday: "long", day: "numeric", month: "long", year: "numeric" })
      : "—");
    setTxt("scan-today", c.today_scanned ?? "—");
    setTxt("scan-analyzed", `${c.today_analyzed ?? "—"} / ${c.analyzed ?? "—"}`);
    setTxt("scan-confident", `${c.today_confident ?? "—"} / ${c.confident ?? "—"}`);
    setTxt("generated-at", data.generated_at
      ? "Son analiz: " + new Date(data.generated_at).toLocaleTimeString("tr-TR", { hour: "2-digit", minute: "2-digit" })
      : "");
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
      ${crossBadge(p)}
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
      ${crossBadge(p)}
      ${p.injury_report ? `<details class="inj"><summary>Sakat/cezalı etkisi</summary>
        <p><strong>Eksikler:</strong> ${p.injury_report.injuries}</p>
        <p><strong>Etki:</strong> ${p.injury_report.impact}</p></details>` : ""}
      <a class="pred-card__link" href="${p.url}" target="_blank" rel="noopener">Maç sayfası →</a>
    </article>`).join("");
}

async function loadHistory() {
  try {
    const res = await fetch("data/history.json");
    if (!res.ok) throw new Error("yok");
    return await res.json();
  } catch {
    return null;
  }
}

let vcross = null;
async function loadVcross() {
  try {
    const res = await fetch("data/vcross.json");
    if (!res.ok) return null;
    return await res.json();
  } catch {
    return null;
  }
}

function crossBadge(p) {
  // p: prediction kartı; vcross'tan eşleşmeyi bul
  if (!vcross) return "";
  const m = (vcross.matches || []).find(x => x.id === p.id);
  if (!m || !m.cross) return "";
  if (m.cross.double_approved) {
    return `<span class="cross-badge cross-yes">✅ ÇİFTE ONAYLI (Biz + VectaScore)</span>`;
  }
  if (m.cross.agrees) {
    return `<span class="cross-badge cross-mid">🤝 VectaScore da üst diyor</span>`;
  }
  return `<span class="cross-badge cross-no">⚠️ VectaScore farklı düşünüyor</span>`;
}

function renderStats(hist) {
  if (!hist || !hist.stats) return;
  const st = hist.stats;
  document.getElementById("stat-total").textContent = st.total ?? 0;
  document.getElementById("stat-hit").textContent = st.won ?? 0;
  document.getElementById("stat-rate").textContent = st.rate != null ? `%${st.rate}` : "—";
  // bekleyen = benzersiz yayınlanan tahmin - biten
  const all = (hist.published || []).flatMap(y => y.picks || []);
  const doneKeys = new Set((hist.results || []).map(r => r.id || `${r.home}-${r.away}`));
  const pending = all.filter(p => !doneKeys.has(p.id || `${p.home}-${p.away}`)).length;
  document.getElementById("stat-pending").textContent = pending;
  const up = document.getElementById("stats-updated");
  if (up && st.updated_at) {
    up.textContent = "Son kontrol: " + new Date(st.updated_at).toLocaleString("tr-TR");
  }

  // sonuç listesi
  const list = document.getElementById("results-list");
  if (!list) return;
  const results = [...(hist.results || [])].reverse();
  if (!results.length) {
    list.innerHTML = `<p class="empty-note">Henüz biten tahmin yok — maçlar oynandıkça buraya eklenecek.</p>`;
    return;
  }
  list.innerHTML = results.map(r => `
    <div class="result-row ${r.won ? "result-won" : "result-lost"}">
      <span class="result-icon">${r.won ? "✅" : "❌"}</span>
      <div class="result-info">
        <strong>${r.home} - ${r.away}</strong>
        <small>${r.score ? `Skor ${r.score} · ` : ""}Toplam korner: ${r.total} (${Object.entries(r.final_corners).map(([k,v]) => `${k.split(" ")[0]} ${v}`).join(", ")})</small>
      </div>
      <div class="result-pick">
        <strong>${r.pick} ÜST</strong>
        <small>${r.won ? "Kazandı" : "Kaybetti"}${r.pick_prob ? ` · tahmin %${r.pick_prob}` : ""}</small>
      </div>
    </div>`).join("");
}

function setYear() {
  document.getElementById("year").textContent = new Date().getFullYear();
}

// ===== Şimdi Güncelle butonu =====
function setupUpdateButton() {
  const btn = document.getElementById("btn-update");
  const hint = document.getElementById("update-hint");
  const close = document.getElementById("hint-close");
  if (!btn) return;
  btn.addEventListener("click", () => {
    // GitHub Actions sayfasını aç (Run workflow ile tetiklenir)
    window.open(
      "https://github.com/kornertahminix/korner-tahmin/actions/workflows/daily-update.yml",
      "_blank", "noopener"
    );
    if (hint) hint.hidden = false;
    btn.disabled = true;
    btn.textContent = "⏳ Çalışma başlatıldı…";
    // 60 sn sonra butonu geri aç
    setTimeout(() => {
      btn.disabled = false;
      btn.textContent = "🔄 Şimdi Güncelle";
    }, 60000);
  });
  if (close) close.addEventListener("click", () => { if (hint) hint.hidden = true; });
}

document.addEventListener("DOMContentLoaded", async () => {
  setYear();
  setupUpdateButton();
  const [hist, vc] = await Promise.all([loadHistory(), loadVcross(), loadPredictions()]);
  vcross = vc;
  // çapraz kontrol özetini sayfaya yaz
  const cc = document.getElementById("cross-summary");
  if (cc && vc) {
    cc.textContent = `Çapraz kontrol: VectaScore ${vc.vectascore_count} tahmin havuzu · ${vc.matched} eşleşme · ✅ ${vc.double_approved} çifte onaylı`;
  }
  renderBestPick();
  renderPredictions();
  renderStats(hist);
});
