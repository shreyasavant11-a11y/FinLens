import React, { useState } from "react";
import { analyzeRisk } from "../api/riskApi";
import RiskCharts from "./RiskCharts";



function formatCurrency(value) {
    if (value === null || value === undefined || isNaN(value)) {
        return "₹0";
    }

    return `₹${Number(value).toLocaleString("en-IN", {
        maximumFractionDigits: 2,
    })}`;
}

function formatPercentage(value) {
    if (value === null || value === undefined || isNaN(value)) {
        return "0.00%";
    }

    return `${(Number(value) * 100).toFixed(2)}%`;
}

function formatNumber(value) {
    if (value === null || value === undefined || isNaN(value)) {
        return "0.00";
    }

    return Number(value).toFixed(2);
}

function getRiskClass(level) {
    if (!level) {
        return "risk-medium";
    }

    const normalized = level.toLowerCase();

    if (normalized === "low") {
        return "risk-low";
    }

    if (normalized === "high") {
        return "risk-high";
    }

    return "risk-medium";
}

function normalizeExplanation(explanation) {
    if (!explanation) {
        return [];
    }

    if (Array.isArray(explanation)) {
        return explanation;
    }

    return [String(explanation)];
}

export default function RiskDashboard({
    portfolio = null,
    autoAnalyze = false,
}) {
    const [riskData, setRiskData] = useState(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");

    const riskPreferenceMap = {
        low: "conservative",
        medium: "moderate",
        high: "aggressive",
    };

    const normalizedPreference = String(
        portfolio?.risk_preference || "moderate"
    ).trim().toLowerCase();

    const portfolioToAnalyze = portfolio
        ? {
              ...portfolio,
              risk_preference:
                  riskPreferenceMap[normalizedPreference] ||
                  (["conservative", "moderate", "aggressive"].includes(
                      normalizedPreference
                  )
                      ? normalizedPreference
                      : "moderate"),
          }
        : null;

    const handleAnalyzeRisk = async () => {
        if (!portfolioToAnalyze?.holdings?.length) {
    setError("No saved portfolio found. Please save your holdings first.");
    return;
}
        setLoading(true);
        setError("");

        try {
            const result = await analyzeRisk(portfolioToAnalyze);

            console.log("Risk analysis result:", result);

            setRiskData(result);
        } catch (err) {
            console.error(err);

            setError(
                err.message ||
                "Unable to analyze the portfolio."
            );
        } finally {
            setLoading(false);
        }
    };

    const explanation = normalizeExplanation(
        riskData?.explanation
    );

    return (
        <div className="risk-dashboard">

            {/* Header */}
            <div className="risk-dashboard-header">
                <div>
                    <p className="dashboard-eyebrow">
                        • RISK INTELLIGENCE
                    </p>

                    <h1>Portfolio Risk Analysis</h1>

                    <p className="dashboard-description">
                        Understand your portfolio risk, identify the
                        assets contributing most to risk, and review
                        key risk metrics.
                    </p>
                </div>

                <button
                    className="analyze-risk-button"
                    onClick={handleAnalyzeRisk}
                    disabled={loading}
                >
                    {loading
                        ? "Analyzing..."
                        : "Analyze Portfolio"}
                </button>
            </div>

            {/* Error */}
            {error && (
                <div className="risk-error">
                    <strong>Analysis failed</strong>
                    <p>{error}</p>
                </div>
            )}

            {/* Before analysis */}
            {!riskData && !loading && !error && (
                <div className="risk-empty-state">
                    <div className="empty-icon">📊</div>

                    <h2>Ready to analyze your portfolio?</h2>

                    <p>
                        Click "Analyze Portfolio" to calculate
                        portfolio risk metrics.
                    </p>
                </div>
            )}

            {/* Loading */}
            {loading && (
                <div className="risk-loading">
                    <div className="spinner"></div>

                    <p>
                        Analyzing portfolio risk...
                    </p>
                </div>
            )}

            {/* Results */}
            {riskData && !loading && (
                <div className="risk-results">

                    {/* Risk level */}
                    <section className="risk-summary-card">

                        <div>
                            <p className="metric-label">
                                Overall Portfolio Risk
                            </p>

                            <h2
                                className={`risk-level ${getRiskClass(
                                    riskData.risk_level
                                )}`}
                            >
                                {riskData.risk_level || "Unknown"}
                            </h2>

                            <p className="risk-summary-text">
                                Based on the analyzed portfolio
                                holdings and historical market data.
                            </p>
                        </div>

                        <div className="risk-score-circle">
                            <span>RISK</span>
                            <strong>
                                {riskData.risk_level
                                    ? riskData.risk_level
                                          .charAt(0)
                                          .toUpperCase()
                                    : "-"}
                            </strong>
                        </div>

                    </section>

                    {/* Metrics */}
                    <section className="metric-grid">

                        <div className="metric-card">
                            <span className="metric-label">
                                Portfolio Value
                            </span>

                            <strong className="metric-value">
                                {formatCurrency(
                                    riskData.portfolio_value
                                )}
                            </strong>

                            <span className="metric-description">
                                Estimated current value
                            </span>
                        </div>

                        <div className="metric-card">
                            <span className="metric-label">
                                Annualized Volatility
                            </span>

                            <strong className="metric-value">
                                {formatPercentage(
                                    riskData.annualized_volatility
                                )}
                            </strong>

                            <span className="metric-description">
                                Portfolio return variability
                            </span>
                        </div>

                        <div className="metric-card">
                            <span className="metric-label">
                                Maximum Drawdown
                            </span>

                            <strong className="metric-value">
                                {formatPercentage(
                                    riskData.max_drawdown
                                )}
                            </strong>

                            <span className="metric-description">
                                Largest historical decline
                            </span>
                        </div>

                        <div className="metric-card">
                            <span className="metric-label">
                                Sharpe Ratio
                            </span>

                            <strong className="metric-value">
                                {formatNumber(
                                    riskData.sharpe_ratio
                                )}
                            </strong>

                            <span className="metric-description">
                                Risk-adjusted return
                            </span>
                        </div>

                    </section>

                    {/* Charts */}
                    <RiskCharts
                        riskContributors={
                            riskData.risk_contributors
                        }
                        volatility={
                            riskData.annualized_volatility
                        }
                        maxDrawdown={
                            riskData.max_drawdown
                        }
                        sharpeRatio={
                            riskData.sharpe_ratio
                        }
                    />

                    {/* Explanation */}
                    <section className="explanation-card">

                        <div className="section-header">
                            <div>
                                <h3>
                                    Why is this portfolio
                                    considered{" "}
                                    {riskData.risk_level} risk?
                                </h3>

                                <p>
                                    Risk intelligence generated
                                    from your portfolio analysis.
                                </p>
                            </div>
                        </div>

                        {explanation.length === 0 ? (
                            <p className="no-explanation">
                                No explanation was returned by
                                the risk engine.
                            </p>
                        ) : (
                            <ul className="explanation-list">
                                {explanation.map(
                                    (reason, index) => (
                                        <li key={index}>
                                            <span className="reason-number">
                                                {index + 1}
                                            </span>

                                            <span>
                                                {reason}
                                            </span>
                                        </li>
                                    )
                                )}
                            </ul>
                        )}

                    </section>

                </div>
            )}
        </div>
    );
}