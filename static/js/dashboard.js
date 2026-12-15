
async function updateDashboard() {

    try {

        const response = await fetch("/api/status");

        if (!response.ok) {
            throw new Error("Unable to fetch system status");
        }

        const data = await response.json();

        const moisture = Number(data.moisture);
        const pumpOn = data.pump_on;
        const autoMode = data.auto_mode;

        // Update overview cards
        document.getElementById("dashboard-moisture").textContent =
            moisture + "%";

        const pumpCard = document.getElementById("dashboard-pump");

        pumpCard.textContent = pumpOn ? "ON" : "OFF";
        pumpCard.style.color = pumpOn ? "#16a34a" : "#dc2626";

        document.getElementById("dashboard-mode").textContent =
            autoMode ? "Automatic irrigation" : "Manual irrigation";

        // Update moisture display
        document.getElementById("plant-moisture").textContent =
            moisture + "%";

        document.getElementById("dashboard-range").textContent =
            data.minimum + "–" + data.maximum + "%";

        document.getElementById("minimum-range").textContent =
            "Minimum: " + data.minimum + "%";

        document.getElementById("maximum-range").textContent =
            "Maximum: " + data.maximum + "%";

        // Update moisture progress bar
        const fill = document.getElementById("moisture-fill");

        fill.style.width = Math.min(100, Math.max(0, moisture)) + "%";

        // Update pump indicator
        const pumpLabel = document.getElementById("pump-label");
        const pumpDot = document.getElementById("pump-dot");

        pumpLabel.textContent = pumpOn ? "PUMP ON" : "PUMP OFF";

        pumpDot.style.backgroundColor =
            pumpOn ? "#16a34a" : "#dc2626";

        // Update irrigation message
        const pumpMessage = document.getElementById("pump-message");
        const irrigationMessage =
            document.getElementById("irrigation-message");

        if (pumpOn) {

            pumpMessage.textContent =
                autoMode
                ? "Moisture is below the required level or irrigation is in progress."
                : "Pump is running in manual mode.";

            irrigationMessage.textContent = "Irrigation Active";

        } else {

            pumpMessage.textContent =
                autoMode
                ? "Moisture is sufficient. Automatic irrigation is stopped."
                : "Pump is currently stopped in manual mode.";

            irrigationMessage.textContent =
                moisture >= data.maximum
                ? "Required Moisture Reached"
                : "Irrigation Stopped";
        }

        // Update timestamp
        document.getElementById("last-updated").textContent =
            "Last updated: " + data.updated_at;

    }

    catch (error) {

        console.error("Dashboard error:", error);

        document.getElementById("last-updated").textContent =
            "Unable to connect to the simulation.";
    }
}

// Fetch immediately when dashboard opens
updateDashboard();

// Refresh every 3 seconds
setInterval(updateDashboard, 3000);
