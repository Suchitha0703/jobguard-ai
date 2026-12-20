(function () {
  var canvas = document.getElementById("riskChart");
  if (!canvas || typeof Chart === "undefined") { return; }

  var chart = null;
  var LEVELS = ["Low", "Medium", "High"];

  function textColor() { return getComputedStyle(document.body).color; }
  function values(stats) {
    return LEVELS.map(function (level) { return stats.by_level[level]; });
  }
  function load() {
    return fetch(canvas.dataset.url, { headers: { "Accept": "application/json" } })
      .then(function (response) {
        if (!response.ok) { throw new Error("bad response"); }
        return response.json();
      });
  }

  load()
    .then(function (stats) {
      chart = new Chart(canvas, {
        type: "doughnut",
        data: {
          labels: ["Low risk", "Medium risk", "High risk"],
          datasets: [{ data: values(stats), backgroundColor: ["#198754", "#ffc107", "#dc3545"] }]
        },
        options: { plugins: { legend: { position: "bottom", labels: { color: textColor() } } } }
      });
    })
    .catch(function () {
      var note = document.getElementById("chartNote");
      if (note) { note.textContent = "The chart could not be loaded."; }
    });

  function refresh() {
    if (document.hidden || !chart) { return; }
    load()
      .then(function (stats) {
        chart.data.datasets[0].data = values(stats);
        chart.update();
        LEVELS.forEach(function (level) {
          var el = document.querySelector('[data-level="' + level + '"]');
          if (el) { el.textContent = String(stats.by_level[level]); }
        });
        var total = document.getElementById("totalLine");
        if (total) { total.textContent = "Total analyses: " + stats.total; }
      })
      .catch(function () {});
  }
  window.setInterval(refresh, 10000);

  document.addEventListener("themechange", function () {
    if (chart) {
      chart.options.plugins.legend.labels.color = textColor();
      chart.update();
    }
  });
})();
