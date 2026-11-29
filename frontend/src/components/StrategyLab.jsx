// StrategyLab.jsx (Member 3)
// Original vs Recommended vs Equal-weight vs Benchmark, plus recommended allocation.
// Props (all optional): holdings [{symbol, quantity}], investmentAmount, riskPreference
import { useState } from "react";
import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { compareStrategies, getRecommendation } from "../api/strategyApi";
import { COLORS, ErrorBox, LABELS, Notice, Styles, fmtINR, fmtNum, fmtPct, signClass, useControls } from "./StrategyShared";

const METRIC_ROWS = [
  ["total_return", "Total return", fmtPct, "high"],
  ["cagr", "Annualised return", fmtPct, "high"],
  ["volatility", "Volatility (annual)", fmtPct, "low"],
  ["max_drawdown", "Max drawdown", fmtPct, "high"], // closer to 0 is better
  ["sharpe", "Sharpe ratio", fmtNum, "high"],
  ["worst_day", "Worst day", fmtPct, "high"],
];

function bestKey(metrics, key, better) {
  let best = null;
  Object.entries(metrics).forEach(([name, m]) => {
    const v = m[key];
    if (v == null) return;
    if (best == null || (better === "high" ? v > best.v : v < best.v)) best = { name, v };
  });
  return best && best.name;
}

export default function StrategyLab(props) {
  const { holdings, investmentAmount, riskPreference, panel } = useControls(props);
  const [data, setData] = useState(null);
  const [reco, setReco] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);

  async function run() {
    setLoading(true);
    setError(null);
    try {
      const payload = { holdings, investmentAmount, riskPreference };
      const [r, c] = await Promise.all([getRecommendation(payload), compareStrategies(payload)]);
      setReco(r);
      setData(c);
    } catch (e) {
      setError(e);
      setData(null);
      setReco(null);
    } finally {
      setLoading(false);
    }
  }

  const order = ["original", "recommended", "equal_weight", "benchmark"];
  const present = data ? order.filter((k) => data.metrics[k]) : [];
  const liveSources = reco ? [...new Set(reco.allocation.map((a) => a.price_source))] : [];

  return (
    <div className="rl">
      <Styles />
      <h2>Strategy lab</h2>
      <p className="rl-sub">
        See how your portfolio compares with a recommended allocation, an equal-weight split and the market benchmark,
        all measured over the same period.
      </p>
      {panel}
      <button onClick={run} disabled={loading || holdings.length === 0}>
        {loading ? "Analysing…" : "Compare strategies"}
      </button>
      <ErrorBox error={error} />

      {data && reco && (
        <>
          <Notice warn={!data.out_of_sample}>{data.note}</Notice>
          <p className="rl-sub">
            Current prices from {liveSources.join(" and ")}. Evaluated {data.period.start} to {data.period.end} (
            {data.period.trading_days} trading days).
          </p>

          <div className="rl-section">
            <h3>Growth of {fmtINR(data.investment_amount)}</h3>
            <div style={{ width: "100%", height: 340 }}>
              <ResponsiveContainer>
                <LineChart data={data.curves} margin={{ top: 8, right: 16, bottom: 0, left: 8 }}>
                  <CartesianGrid stroke="#e6e9ef" vertical={false} />
                  <XAxis dataKey="date" tick={{ fontSize: 12 }} minTickGap={48} />
                  <YAxis tick={{ fontSize: 12 }} tickFormatter={(v) => fmtINR(v)} width={78} domain={["auto", "auto"]} />
                  <Tooltip formatter={(v, n) => [fmtINR(v), LABELS[n] || n]} />
                  <Legend formatter={(n) => LABELS[n] || n} />
                  {present.map((k) => (
                    <Line key={k} type="monotone" dataKey={k} stroke={COLORS[k]} dot={false} strokeWidth={k === "recommended" ? 3 : 2}
                      strokeDasharray={k === "benchmark" ? "5 4" : undefined} />
                  ))}
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="rl-section">
            <h3>Performance, side by side</h3>
            <div className="rl-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Metric</th>
                    {present.map((k) => <th key={k}>{k === "benchmark" ? data.benchmark_name || "Benchmark" : LABELS[k]}</th>)}
                  </tr>
                </thead>
                <tbody>
                  {METRIC_ROWS.map(([key, label, fmt, better]) => {
                    const best = bestKey(data.metrics, key, better);
                    return (
                      <tr key={key}>
                        <td>{label}</td>
                        {present.map((k) => (
                          <td key={k} className={k === best ? "rl-best" : ""}>{fmt(data.metrics[k][key])}</td>
                        ))}
                      </tr>
                    );
                  })}
                  <tr>
                    <td>Ending value</td>
                    {present.map((k) => <td key={k}>{fmtINR(data.final_values[k])}</td>)}
                  </tr>
                </tbody>
              </table>
            </div>
            <p className="rl-sub" style={{ marginTop: 8 }}>Best value in each row is highlighted. Past performance does not predict future returns.</p>
          </div>

          <div className="rl-section">
            <h3>Recommended allocation ({reco.risk_preference} risk)</h3>
            <div className="rl-scroll">
              <table>
                <thead>
                  <tr><th>Stock</th><th>Price</th><th>Now</th><th>Recommended</th><th>Change</th><th>Shares</th></tr>
                </thead>
                <tbody>
                  {reco.allocation.map((a) => (
                    <tr key={a.symbol}>
                      <td>{a.symbol}</td>
                      <td>{fmtINR(a.price)}</td>
                      <td>{fmtPct(a.current_weight)}</td>
                      <td><strong>{fmtPct(a.recommended_weight)}</strong></td>
                      <td className={signClass(a.change_amount)}>{fmtINR(a.change_amount)}</td>
                      <td>{a.recommended_shares}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="rl-sub" style={{ marginTop: 8 }}>
              Fitted on {reco.fit_period.start} to {reco.fit_period.end}. In that history the recommended mix had volatility{" "}
              {fmtPct(reco.recommended.expected_vol)} versus {fmtPct(reco.current.expected_vol)} for your current mix.
              {" "}{reco.note}
            </p>
          </div>
        </>
      )}
    </div>
  );
}
