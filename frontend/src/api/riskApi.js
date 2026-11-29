import axios from "axios";

const api = axios.create({
    baseURL: "http://localhost:5000/api",
    headers: {
        "Content-Type": "application/json",
    },
});

/**
 * Analyze portfolio risk.
 *
 * React
 *   -> Express /api/analysis/risk
 *   -> FastAPI /risk/analyze
 */
export async function analyzeRisk(data) {
    try {
        const response = await api.post("/analysis/risk", data);
        return response.data;
    } catch (error) {
        console.error("Risk analysis API error:", error);
if (error.response) {
    const detail = error.response.data?.detail;

    const message = Array.isArray(detail)
        ? detail.map(item =>
            `${item.loc?.join(".")}: ${item.msg}`
          ).join("; ")
        : typeof detail === "string"
            ? detail
            : JSON.stringify(detail || error.response.data);

    throw new Error(message || "Risk analysis failed.");
}

        throw new Error(
            "Unable to connect to the backend. Make sure Express is running."
        );
    }
}

export default api;