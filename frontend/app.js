
const API = "/api";

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[char]);
}

async function apiRequest(url, options = {}) {
    const response = await fetch(url, options);

    if (!response.ok) {
        const error = await response.json().catch(() => ({}));
        throw new Error(error.detail || "Request failed");
    }

    return response.json();
}

function formatTime(value) {
    return value ? new Date(value).toLocaleString() : "Never";
}

function statusBadge(status) {

    if (status === "Online") {
        return '<span class="badge online">Online</span>';
    }

    if (status === "Offline") {
        return '<span class="badge offline">Offline</span>';
    }

    return '<span class="badge pending">Not Checked</span>';
}


async function loadDashboard() {

    try {

        const [targets, stats, results] = await Promise.all([
            apiRequest(`${API}/targets`),
            apiRequest(`${API}/stats`),
            apiRequest(`${API}/results?limit=20`)
        ]);

        document.getElementById("totalTargets").textContent =
            stats.total;

        document.getElementById("onlineTargets").textContent =
            stats.online;

        document.getElementById("offlineTargets").textContent =
            stats.offline;

        document.getElementById("uncheckedTargets").textContent =
            stats.unchecked;


        const targetsTable = document.getElementById("targetsTable");

        if (targets.length === 0) {

            targetsTable.innerHTML = `
                <tr>
                    <td colspan="7">No monitoring targets added.</td>
                </tr>
            `;

        } else {

            targetsTable.innerHTML = targets.map(target => {

                const latest = target.latest_result;

                const status = target.is_active
                    ? (latest?.status || "Not Checked")
                    : "Disabled";

                const responseTime = latest?.response_time != null
                    ? `${latest.response_time} ms`
                    : "—";

                return `
                    <tr>
                        <td>${escapeHTML(target.name)}</td>
                        <td>${escapeHTML(target.address)}</td>
                        <td>${escapeHTML(target.target_type)}</td>
                        <td>${escapeHTML(target.monitoring_method)}</td>
                        <td>${status === "Disabled"
                            ? '<span class="badge pending">Disabled</span>'
                            : statusBadge(status)}
                        </td>
                        <td>${responseTime}</td>
                        <td>
                            <button onclick="checkTarget(${target.id})">
                                Check
                            </button>

                            <button class="secondary"
                                onclick="toggleTarget(${target.id})">
                                ${target.is_active ? "Pause" : "Resume"}
                            </button>

                            <button class="danger"
                                onclick="deleteTarget(${target.id})">
                                Delete
                            </button>
                        </td>
                    </tr>
                `;

            }).join("");

        }


        const resultsTable = document.getElementById("resultsTable");

        if (results.length === 0) {

            resultsTable.innerHTML = `
                <tr>
                    <td colspan="5">No monitoring history available.</td>
                </tr>
            `;

        } else {

            resultsTable.innerHTML = results.map(result => `

                <tr>
                    <td>${escapeHTML(result.target_name)}</td>
                    <td>${statusBadge(result.status)}</td>
                    <td>${result.response_time != null
                        ? `${result.response_time} ms`
                        : "—"}
                    </td>
                    <td>${result.status_code ?? "—"}</td>
                    <td>${formatTime(result.checked_at)}</td>
                </tr>

            `).join("");

        }

    } catch (error) {

        console.error(error);

    }

}


async function checkTarget(id) {

    try {

        await apiRequest(`${API}/targets/${id}/check`, {
            method: "POST"
        });

        await loadDashboard();

    } catch (error) {

        alert(error.message);

    }

}


async function deleteTarget(id) {

    if (!confirm("Delete this monitoring target and its history?")) {
        return;
    }

    try {

        await apiRequest(`${API}/targets/${id}`, {
            method: "DELETE"
        });

        await loadDashboard();

    } catch (error) {

        alert(error.message);

    }

}


async function toggleTarget(id) {

    try {

        await apiRequest(`${API}/targets/${id}/toggle`, {
            method: "PATCH"
        });

        await loadDashboard();

    } catch (error) {

        alert(error.message);

    }

}


document.getElementById("targetForm").addEventListener(
    "submit",
    async function(event) {

        event.preventDefault();

        const message = document.getElementById("formMessage");

        const payload = {
            name: document.getElementById("targetName").value.trim(),
            address: document.getElementById("targetAddress").value.trim(),
            target_type: document.getElementById("targetType").value,
            monitoring_method: document.getElementById("monitoringMethod").value
        };

        message.textContent = "Adding target...";

        try {

            await apiRequest(`${API}/targets`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify(payload)
            });

            message.textContent = "Target added successfully.";

            this.reset();

            await loadDashboard();

        } catch (error) {

            message.textContent = error.message;

        }

    }
);


// Refresh dashboard every 30 seconds.
// Actual monitoring checks run every 300 seconds.

loadDashboard();

setInterval(loadDashboard, 30000);
