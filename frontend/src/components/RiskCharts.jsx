import React from "react";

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

function getContributorName(item) {
    return (
        item.symbol ||
        item.asset ||
        item.ticker ||
        item.name ||
        "Unknown"
    );
}

function getContributorValue(item) {
    return Number(
        item.contribution ??
        item.risk_contribution ??
        item.value ??
        item.percentage ??
        0
    );
}

export default function RiskCharts({
    riskContributors = [],
    volatility = 0,
    maxDrawdown = 0,
    sharpeRatio = 0,
}) {
    const contributors = Array.isArray(riskContributors)
        ? riskContributors
        : [];

    const maxContribution = Math.max(
        ...contributors.map(getContributorValue),
        1
    );

    return (
        <div className="risk-charts">

            {/* Risk Contribution */}
            <section className="risk-chart-card">
                <div className="section-header">
                    <div>
                        <h3>Risk Contribution</h3>
                        <p>
                            Assets contributing most to overall portfolio risk
                        </p>
                    </div>
                </div>

                {contributors.length === 0 ? (
                    <div className="empty-chart">
                        No risk contribution data available.
                    </div>
                ) : (
                    <div className="contribution-list">
                        {contributors.map((item, index) => {
                            const name = getContributorName(item);
                            const value = getContributorValue(item);

                            const width = Math.max(
                                4,
                                (Math.abs(value) / maxContribution) * 100
                            );

                            return (
                                <div
                                    className="contribution-row"
                                    key={`${name}-${index}`}
                                >
                                    <div className="contribution-label">
                                        <span>{name}</span>
                                        <strong>
                                            {value.toFixed(2)}
                                        </strong>
                                    </div>

                                    <div className="bar-background">
                                        <div
                                            className="bar-fill"
                                            style={{
                                                width: `${width}%`,
                                            }}
                                        />
                                    </div>
                                </div>
                            );
                        })}
                    </div>
                )}
            </section>

            {/* Risk Metrics */}
            <section className="risk-chart-card">
                <div className="section-header">
                    <div>
                        <h3>Risk Metrics</h3>
                        <p>Key indicators used for portfolio assessment</p>
                    </div>
                </div>

                <div className="metric-visual-grid">

                    <div className="visual-metric">
                        <div className="visual-metric-title">
                            Volatility
                        </div>

                        <div className="visual-metric-value">
                            {formatPercentage(volatility)}
                        </div>

                        <div className="metric-track">
                            <div
                                className="metric-progress"
                                style={{
                                    width: `${Math.min(
                                        Math.abs(Number(volatility)) * 100,
                                        100
                                    )}%`,
                                }}
                            />
                        </div>
                    </div>

                    <div className="visual-metric">
                        <div className="visual-metric-title">
                            Maximum Drawdown
                        </div>

                        <div className="visual-metric-value">
                            {formatPercentage(maxDrawdown)}
                        </div>

                        <div className="metric-track">
                            <div
                                className="metric-progress"
                                style={{
                                    width: `${Math.min(
                                        Math.abs(Number(maxDrawdown)) * 100,
                                        100
                                    )}%`,
                                }}
                            />
                        </div>
                    </div>

                    <div className="visual-metric">
                        <div className="visual-metric-title">
                            Sharpe Ratio
                        </div>

                        <div className="visual-metric-value">
                            {formatNumber(sharpeRatio)}
                        </div>

                        <div className="metric-track">
                            <div
                                className="metric-progress"
                                style={{
                                    width: `${Math.min(
                                        Math.max(Number(sharpeRatio), 0) *
                                            25,
                                        0
                                    )}%`,
                                }}
                            />
                        </div>
                    </div>

                </div>
            </section>
        </div>
    );
}