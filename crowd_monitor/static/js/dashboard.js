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
    const status = document.getElementById("peopleChartStatus");
    if (!window.Chart) {
        if (status) {
            status.textContent = "Chart.js is unavailable, using built-in chart rendering.";
        }
        drawFallbackLine(ctx, labels, values);
        return;
    }
    if (status) {
        status.textContent = values.some((value) => value > 0) ? "" : "No detection data in the last 24 hours yet.";
    }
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
    const status = document.getElementById("densityChartStatus");
    if (!window.Chart) {
        if (status) {
            status.textContent = "Chart.js is unavailable, using built-in chart rendering.";
        }
        drawFallbackPie(ctx, labels, values);
        return;
    }
    if (status) {
        status.textContent = values.some((value) => value > 0) ? "" : "No density data today yet.";
    }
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

function drawFallbackLine(canvas, labels, values) {
    const context = canvas.getContext("2d");
    const width = canvas.clientWidth || 720;
    const height = 270;
    canvas.width = width;
    canvas.height = height;
    context.clearRect(0, 0, width, height);
    const left = 42;
    const bottom = height - 34;
    const usableWidth = width - left - 18;
    const usableHeight = height - 56;
    const maxValue = Math.max(...values, 1);
    context.strokeStyle = "#d7dde8";
    context.beginPath();
    context.moveTo(left, 16);
    context.lineTo(left, bottom);
    context.lineTo(width - 12, bottom);
    context.stroke();
    context.strokeStyle = "#2563eb";
    context.lineWidth = 2;
    context.beginPath();
    values.forEach((value, index) => {
        const x = left + (index / Math.max(values.length - 1, 1)) * usableWidth;
        const y = bottom - (value / maxValue) * usableHeight;
        if (index === 0) {
            context.moveTo(x, y);
        } else {
            context.lineTo(x, y);
        }
    });
    context.stroke();
    context.fillStyle = "#2563eb";
    values.forEach((value, index) => {
        const x = left + (index / Math.max(values.length - 1, 1)) * usableWidth;
        const y = bottom - (value / maxValue) * usableHeight;
        context.beginPath();
        context.arc(x, y, 3, 0, Math.PI * 2);
        context.fill();
    });
    context.fillStyle = "#6b7280";
    context.font = "11px system-ui";
    labels.forEach((label, index) => {
        if (index % 4 === 0) {
            const x = left + (index / Math.max(labels.length - 1, 1)) * usableWidth - 10;
            context.fillText(label, x, height - 12);
        }
    });
}

function drawFallbackPie(canvas, labels, values) {
    const context = canvas.getContext("2d");
    const width = canvas.clientWidth || 320;
    const height = 270;
    canvas.width = width;
    canvas.height = height;
    context.clearRect(0, 0, width, height);
    const total = values.reduce((sum, value) => sum + value, 0);
    const colors = ["#16a34a", "#f59e0b", "#dc2626"];
    if (!total) {
        context.fillStyle = "#6b7280";
        context.font = "14px system-ui";
        context.fillText("No density data today", 30, 80);
        return;
    }
    const centerX = width / 2;
    const centerY = 112;
    const radius = Math.min(width, height) / 3.5;
    let start = -Math.PI / 2;
    values.forEach((value, index) => {
        const angle = (value / total) * Math.PI * 2;
        context.beginPath();
        context.moveTo(centerX, centerY);
        context.arc(centerX, centerY, radius, start, start + angle);
        context.closePath();
        context.fillStyle = colors[index];
        context.fill();
        start += angle;
    });
    context.font = "12px system-ui";
    labels.forEach((label, index) => {
        context.fillStyle = colors[index];
        context.fillRect(22, 206 + index * 20, 12, 12);
        context.fillStyle = "#172033";
        context.fillText(`${label}: ${values[index]}`, 42, 217 + index * 20);
    });
}

fetchDashboardStats().catch(() => {
    const peopleStatus = document.getElementById("peopleChartStatus");
    const densityStatus = document.getElementById("densityChartStatus");
    if (peopleStatus) {
        peopleStatus.textContent = "Dashboard stats could not be loaded.";
    }
    if (densityStatus) {
        densityStatus.textContent = "Dashboard stats could not be loaded.";
    }
});
setInterval(fetchDashboardStats, 30000);
