
import axios from "axios";

const api = axios.create({
  baseURL: "http://localhost:5000/api",
  headers: {
    "Content-Type": "application/json",
  },
});

export const getPortfolios = async () => {
  const response = await api.get("/portfolios");
  return response.data;
};

export const createPortfolio = async (portfolio) => {
  const response = await api.post("/portfolios", portfolio);
  return response.data;
};

export const getPortfolioById = async (id) => {
  const response = await api.get(`/portfolios/${id}`);
  return response.data;
};

export const updatePortfolio = async (id, portfolio) => {
  const response = await api.put(`/portfolios/${id}`, portfolio);
  return response.data;
};

export const deletePortfolio = async (id) => {
  const response = await api.delete(`/portfolios/${id}`);
  return response.data;
};

export const analyzeRisk = async (portfolio) => {
  const response = await api.post("/analysis/risk", portfolio);
  return response.data;
};

export const getRecommendations = async (portfolio) => {
  const response = await api.post("/analysis/recommend", portfolio);
  return response.data;
};

export const runStressTest = async (payload) => {
  const response = await api.post("/analysis/stress-test", payload);
  return response.data;
};

export const runBacktest = async (portfolio) => {
  const response = await api.post("/analysis/backtest", portfolio);
  return response.data;
};
