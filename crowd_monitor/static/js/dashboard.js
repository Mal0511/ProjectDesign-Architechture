let peopleChart;
let densityChart;

async function fetchDashboardStats() {
    const response = await fetch(window.dashboardStatsUrl);
    if (!response.ok) {
        return;
    }
    const data = await response.json();
    document.getElementById("total-detections").textContent = data.totals.detections_today;
    document.getElementById("active-cameras").textContent = data.totals.active_cameras;
    document.getElementById("alerts-today").textContent = data.totals.alerts_today;
    renderPeopleChart(data.hourly_labels, data.hourly_people_counts);
    renderDensityChart(data.density_labels, data.density_counts);
}

function renderPeopleChart(labels, values) {
    const ctx = document.getElementById("peopleChart");
    if (!peopleChart) {
        peopleChart = new Chart(ctx, {
            type: "line",
            data: {
                labels,
                datasets: [{
                    label: "Average people",
                    data: values,
                    borderColor: "#2563eb",
                    backgroundColor: "rgba(37, 99, 235, 0.16)",
                    fill: true,
                    tension: 0.25
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {y: {beginAtZero: true, ticks: {precision: 0}}},
                plugins: {legend: {display: false}}
            }
        });
        return;
    }
    peopleChart.data.labels = labels;
    peopleChart.data.datasets[0].data = values;
    peopleChart.update();
}

function renderDensityChart(labels, values) {
    const ctx = document.getElementById("densityChart");
    if (!densityChart) {
        densityChart = new Chart(ctx, {
            type: "pie",
            data: {
                labels,
                datasets: [{
                    data: values,
                    backgroundColor: ["#16a34a", "#f59e0b", "#dc2626"]
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false
            }
        });
        return;
    }
    densityChart.data.labels = labels;
    densityChart.data.datasets[0].data = values;
    densityChart.update();
}

fetchDashboardStats();
setInterval(fetchDashboardStats, 30000);
