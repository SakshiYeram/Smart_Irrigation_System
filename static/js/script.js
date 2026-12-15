
async function updateIrrigationStatus() {

    try {

        const response = await fetch("/api/status");

        if (!response.ok) {
            throw new Error("Status unavailable");
        }

        const data = await response.json();

        document.getElementById("currentMoisture").textContent =
            data.moisture + "%";

        const pumpStatus = document.getElementById("pumpStatus");
        const pumpCircle = document.getElementById("pumpCircle");

        pumpStatus.textContent = data.pump_on ? "ON" : "OFF";

        pumpCircle.classList.toggle("pump-running", data.pump_on);

        document.getElementById("pumpMessage").textContent =
            data.pump_on
            ? "Water pump is running."
            : "Water pump is stopped.";

        document.getElementById("autoButton").classList.toggle(
            "selected-mode", data.auto_mode
        );

        document.getElementById("manualButton").classList.toggle(
            "selected-mode", !data.auto_mode
        );

        document.getElementById("onButton").disabled =
            data.auto_mode || data.pump_on;

        document.getElementById("offButton").disabled =
            data.auto_mode || !data.pump_on;

        document.getElementById("manualHint").textContent =
            data.auto_mode
            ? "Switch to Manual Mode to enable pump controls."
            : "Manual Mode is active. You can control the pump.";

    } catch (error) {
        document.getElementById("pumpMessage").textContent =
            "Unable to connect to irrigation system.";
        console.error(error);
    }
}


async function sendControl(action) {

    try {

        const response = await fetch("/api/control", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ action: action })
        });

        const result = await response.json();

        document.getElementById("controlMessage").textContent =
            result.message;

        if (!response.ok) {
            throw new Error(result.message);
        }

        await updateIrrigationStatus();

    } catch (error) {

        document.getElementById("controlMessage").textContent =
            error.message;

    }
}


function setMode(mode) {
    sendControl(mode);
}


function controlPump(action) {
    sendControl(action);
}


document.addEventListener("DOMContentLoaded", function () {

    updateIrrigationStatus();

    setInterval(updateIrrigationStatus, 3000);

});
