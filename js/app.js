// ===== Korner Tahmin — Ana JS =====

// Örnek tahmin verisi (ileride sunucudan/API'den gelecek)
const predictions = [
  // Boş bırakıldı: tahminler buraya eklenecek veya API'den yüklenecek
];

// İstatistik verisi
const stats = {
  total: 0,
  hit: 0,
};

function renderPredictions() {
  const list = document.getElementById("predictions-list");
  const emptyNote = document.getElementById("empty-note");

  if (!predictions.length) {
    list.hidden = true;
    emptyNote.hidden = false;
    return;
  }

  list.hidden = false;
  emptyNote.hidden = true;

  list.innerHTML = predictions
    .map(
      (p) => `
    <article class="pred-card">
      <div class="pred-card__league">${p.league}</div>
      <div class="pred-card__match">${p.home} vs ${p.away}</div>
      <div class="pred-card__time">⏱ ${p.time}</div>
      <div class="pred-card__pick">
        <span class="pred-card__label">Tahmin</span>
        <span class="pred-card__value">${p.pick}</span>
      </div>
      <span class="pred-card__badge">${p.confidence} güven</span>
    </article>`
    )
    .join("");
}

function renderStats() {
  document.getElementById("stat-total").textContent = stats.total;
  document.getElementById("stat-hit").textContent = stats.hit;
  const rate = stats.total ? Math.round((stats.hit / stats.total) * 100) : 0;
  document.getElementById("stat-rate").textContent = `%${rate}`;
}

function setYear() {
  document.getElementById("year").textContent = new Date().getFullYear();
}

// Başlat
document.addEventListener("DOMContentLoaded", () => {
  setYear();
  renderPredictions();
  renderStats();
});
