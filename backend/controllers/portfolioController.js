
const mongoose = require("mongoose");
const Portfolio = require("../models/Portfolio");

async function createPortfolio(req, res) {
  try {
    const portfolio = await Portfolio.create(req.body);
    return res.status(201).json(portfolio);
  } catch (error) {
    if (error.name === "ValidationError") {
      return res.status(400).json({ error: error.message });
    }
    console.error("Create portfolio error:", error.message);
    return res.status(500).json({ error: "Could not create portfolio" });
  }
}

async function getPortfolios(req, res) {
  try {
    const portfolios = await Portfolio.find().sort({ updatedAt: -1 });
    return res.json(portfolios);
  } catch (error) {
    console.error("Get portfolios error:", error.message);
    return res.status(500).json({ error: "Could not fetch portfolios" });
  }
}

async function getPortfolioById(req, res) {
  try {
    if (!mongoose.isValidObjectId(req.params.id)) {
      return res.status(400).json({ error: "Invalid portfolio ID" });
    }

    const portfolio = await Portfolio.findById(req.params.id);

    if (!portfolio) {
      return res.status(404).json({ error: "Portfolio not found" });
    }

    return res.json(portfolio);
  } catch (error) {
    return res.status(500).json({ error: "Could not fetch portfolio" });
  }
}

async function updatePortfolio(req, res) {
  try {
    if (!mongoose.isValidObjectId(req.params.id)) {
      return res.status(400).json({ error: "Invalid portfolio ID" });
    }

    const portfolio = await Portfolio.findByIdAndUpdate(
      req.params.id,
      req.body,
      {
        new: true,
        runValidators: true,
      }
    );

    if (!portfolio) {
      return res.status(404).json({ error: "Portfolio not found" });
    }

    return res.json(portfolio);
  } catch (error) {
    if (error.name === "ValidationError") {
      return res.status(400).json({ error: error.message });
    }
    return res.status(500).json({ error: "Could not update portfolio" });
  }
}

async function deletePortfolio(req, res) {
  try {
    if (!mongoose.isValidObjectId(req.params.id)) {
      return res.status(400).json({ error: "Invalid portfolio ID" });
    }

    const portfolio = await Portfolio.findByIdAndDelete(req.params.id);

    if (!portfolio) {
      return res.status(404).json({ error: "Portfolio not found" });
    }

    return res.json({ message: "Portfolio deleted successfully" });
  } catch (error) {
    return res.status(500).json({ error: "Could not delete portfolio" });
  }
}

module.exports = {
  createPortfolio,
  getPortfolios,
  getPortfolioById,
  updatePortfolio,
  deletePortfolio,
};
