// strategyApi.js (Member 3)
// Talks to the FastAPI Strategy service. Standalone: points straight at FastAPI (port 8001).
// At integration time set VITE_STRATEGY_API to Member 1's Express base (e.g. http://localhost:5000/api)
// as long as Express forwards /strategy/* to FastAPI unchanged.
const BASE =
  (typeof import.meta !== "undefined" && import.meta.env && import.meta.env.VITE_STRATEGY_API) ||
  "http://localhost:8001";

async function request(path, options) {
  let res;
  try {
    res = await fetch(`${BASE}${path}`, { headers: { "Content-Type": "application/json" }, ...options });
  } catch {
    throw new Error(`Cannot reach the strategy service at ${BASE}. Start it with: uvicorn strategy_app:app --port 8001`);
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const d = data.detail;
    const err = new Error(typeof d === "string" ? d : (d && d.message) || `Request failed (${res.status})`);
    err.available = d && d.available;
    throw err;
  }
  return data;
}

const post = (path, body) => request(path, { method: "POST", body: JSON.stringify(body) });

// payload = { holdings: [{symbol, quantity}], investmentAmount?, riskPreference?, start?, end?, maxWeight? }
export const getAssets = () => request("/strategy/assets");
export const getLive = (payload) => post("/strategy/live", payload);
export const getRecommendation = (payload) => post("/strategy/recommend", payload);
export const compareStrategies = (payload) => post("/strategy/compare", payload);
export const runCrash = (payload) => post("/strategy/crash", payload);
export const runShock = (payload) => post("/strategy/shock", payload);
export const getDualRisk = (payload) => post("/strategy/dual-risk", payload);
