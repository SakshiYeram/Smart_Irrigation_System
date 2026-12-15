
let moistureChart;

function initializeMoistureChart() {

    const canvas = document.getElementById("moistureChart");

    moistureChart = new Chart(canvas, {
        type: "line",

        data: {
            labels: [],
            datasets: [{
                label: "Soil Moisture (%)",
                data: [],
                borderColor: "#218653",
                backgroundColor: "rgba(33,134,83,0.12)",
                fill: true,
                tension: 0.35,
                pointRadius: 3
            }]
        },

        options: {
            responsive: true,
            maintainAspectRatio: false,

            scales: {
                y: {
                    min: 0,
                    max: 100,
                    title: {
                        display: true,
                        text: "Moisture (%)"
                    }
                }
            }
        }
    });
}


async function updateMonitoring() {

    try {

        const response = await fetch("/api/status");

        if (!response.ok) {
            throw new Error("Unable to get moisture data");
        }

        const data = await response.json();

        document.getElementById("moistureValue").textContent =
            data.moisture + "%";

        document.getElementById("moistureBar").style.width =
            data.moisture + "%";

        let message = "";

        if (data.moisture < data.minimum) {

            message = "Low moisture – Irrigation required.";

        }
        else if (data.moisture >= data.maximum) {

            message = "Required moisture reached – Irrigation stopped.";

        }
        else {

            message = "Moisture is within the desired range.";

        }

        document.getElementById("moistureMessage").textContent =
            message;

        document.getElementById("lastUpdated").textContent =
            "Last updated: " + data.updated_at;

        const time = new Date().toLocaleTimeString();

        moistureChart.data.labels.push(time);

        moistureChart.data.datasets[0].data.push(data.moisture);

        if (moistureChart.data.labels.length > 20) {

            moistureChart.data.labels.shift();

            moistureChart.data.datasets[0].data.shift();

        }

        moistureChart.update("none");

    }

    catch (error) {

        document.getElementById("moistureMessage").textContent =
            "Unable to connect to the system.";

        console.error(error);

    }
}


document.addEventListener("DOMContentLoaded", function () {

    initializeMoistureChart();

    updateMonitoring();

    setInterval(updateMonitoring, 3000);

});
