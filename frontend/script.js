async function checkBackend() {
    const status = document.getElementById("status");

    try {
        const response = await fetch("http://127.0.0.1:8000/health");
        const data = await response.json();

        status.textContent = "Backend connected: " + data.status;
    } catch (error) {
        status.textContent = "Could not connect to backend.";
    }
}