(function () {
  var canvas = document.getElementById("riskChart");
  if (!canvas || typeof Chart === "undefined") { return; }

  fetch(canvas.dataset.url, { headers: { "Accept": "application/json" } })
    .then(function (response) {
      if (!response.ok) { throw new Error("bad response"); }
      return response.json();
    })
    .then(function (stats) {
      var counts = stats.by_level;
      new Chart(canvas, {
        type: "doughnut",
        data: {
          labels: ["Low risk", "Medium risk", "High risk"],
          datasets: [{
            data: [counts.Low, counts.Medium, counts.High],
            backgroundColor: ["#198754", "#ffc107", "#dc3545"]
          }]
        },
        options: { plugins: { legend: { position: "bottom" } } }
      });
    })
    .catch(function () {
      var note = document.getElementById("chartNote");
      if (note) { note.textContent = "The chart could not be loaded."; }
    });
})();
