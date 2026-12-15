
let historyChart;


function createHistoryChart(labels, values) {

    const canvas = document.getElementById("historyChart");

    if (historyChart) {
        historyChart.destroy();
    }

    historyChart = new Chart(canvas, {

        type: "line",

        data: {
            labels: labels,

            datasets: [{
                label: "Moisture Level (%)",
                data: values,
                borderColor: "#218653",
                backgroundColor: "rgba(33,134,83,0.12)",
                fill: true,
                tension: 0.3,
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


async function filterHistory() {

    const start = document.getElementById("startDate").value;
    const end = document.getElementById("endDate").value;

    if (start && end && start > end) {
        alert("From Date cannot be later than To Date.");
        return;
    }

    try {

        const params = new URLSearchParams();

        if (start) params.append("start", start);
        if (end) params.append("end", end);

        const response = await fetch(
            "/api/history?" + params.toString()
        );

        if (!response.ok) {
            throw new Error("Unable to load history");
        }

        const records = await response.json();

        const tbody = document.getElementById("readingTable");

        tbody.innerHTML = "";

        if (records.length === 0) {

            tbody.innerHTML = `
                <tr>
                    <td colspan="3">No records found for selected dates.</td>
                </tr>
            `;

        } else {

            records.slice().reverse().forEach((item, index) => {

                const row = document.createElement("tr");

                const values = [
                    index + 1,
                    Number(item.moisture).toFixed(1) + "%",
                    item.time
                ];

                values.forEach(value => {
                    const cell = document.createElement("td");
                    cell.textContent = value;
                    row.appendChild(cell);
                });

                tbody.appendChild(row);

            });

        }

        const labels = records.map(item => item.time);
        const values = records.map(item => item.moisture);

        createHistoryChart(labels, values);

    } catch (error) {
        alert(error.message);
    }
}


function resetHistory() {

    document.getElementById("startDate").value = "";
    document.getElementById("endDate").value = "";

    filterHistory();
}


document.addEventListener("DOMContentLoaded", function () {
    filterHistory();
});
