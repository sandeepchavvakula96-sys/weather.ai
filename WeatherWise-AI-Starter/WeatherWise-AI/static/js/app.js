function createTemperatureChart(labels, maxTemps, minTemps, unit) {
  const canvas = document.getElementById("temperatureChart");
  if (!canvas || typeof Chart === "undefined") return;
  new Chart(canvas, {
    type: "line",
    data: {
      labels,
      datasets: [
        { label: "High " + unit, data: maxTemps, borderColor: "#a78bfa", backgroundColor: "rgba(167,139,250,.15)", fill: true, tension: .4, pointRadius: 3 },
        { label: "Low " + unit, data: minTemps, borderColor: "#60a5fa", backgroundColor: "rgba(96,165,250,.08)", fill: true, tension: .4, pointRadius: 3 }
      ]
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { labels: { color: "#d9d5f5" } } },
      scales: {
        x: { ticks: { color: "#aaaac8" }, grid: { color: "rgba(174,164,255,.08)" } },
        y: { ticks: { color: "#aaaac8", callback: value => value + unit }, grid: { color: "rgba(174,164,255,.08)" } }
      }
    }
  });
}
