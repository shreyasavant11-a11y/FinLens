
require("dotenv").config();

const express = require("express");
const cors = require("cors");
const connectDB = require("./config/db");

const portfolioRoutes = require("./routes/portfolioRoutes");
const analysisRoutes = require("./routes/analysisRoutes");

const app = express();


app.use(cors({
  origin: [
    "http://localhost:5173",
    "http://localhost:5174"
  ]
}));

app.use(express.json({ limit: "1mb" }));

app.get("/api/health", (req, res) => {
  res.json({
    status: "ok",
    service: "FinLens Express API",
  });
});

app.use("/api/portfolios", portfolioRoutes);
app.use("/api/analysis", analysisRoutes);

const PORT = process.env.PORT || 5000;

async function startServer() {
  try {
    await connectDB();

    app.listen(PORT, () => {
      console.log(`Express running at http://localhost:${PORT}`);
    });
  } catch (error) {
    console.error("Failed to start Express:", error.message);
    process.exit(1);
  }
}

startServer();
