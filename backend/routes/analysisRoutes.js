
const express = require("express");
const axios = require("axios");

const router = express.Router();

const mlClient = axios.create({
  baseURL: process.env.ML_SERVICE_URL || "http://127.0.0.1:8000",
  timeout: 120000,
  headers: { "Content-Type": "application/json" },
});

async function forwardRequest(path, req, res) {
  try {
    const response = await mlClient.post(path, req.body);
    return res.status(response.status).json(response.data);
  } catch (error) {
    if (error.response) {
      return res.status(error.response.status).json(error.response.data);
    }

    console.error("Analysis service error:", error.message);
    return res.status(503).json({
      error: "Analysis service unavailable",
      message: "Check that FastAPI is running on port 8000.",
    });
  }
}

router.post("/risk", (req, res) =>
  forwardRequest("/risk/analyze", req, res)
);

router.post("/recommend", (req, res) =>
  forwardRequest("/strategy/recommend", req, res)
);

router.post("/stress-test", (req, res) =>
  forwardRequest("/strategy/stress-test", req, res)
);

router.post("/backtest", (req, res) =>
  forwardRequest("/strategy/backtest", req, res)
);

module.exports = router;
