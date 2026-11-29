// CrashLab.jsx (Member 3)
// Historical crisis replay + recent-vs-crisis-aware risk + hypothetical market-fall estimate.
// Props (all optional): holdings [{symbol, quantity}], investmentAmount, riskPreference
import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { getAssets, getDualRisk, runCrash, runShock } from "../api/strategyApi";
import { COLORS, ErrorBox, LABELS, Notice, Styles, fmtINR, fmtNum, fmtPct, signClass, useControls } from "./StrategyShared";

function SummaryCard({ title, color, stats, note }) {
  if (!stats) return null;
  return (
    <div className="rl-card" style={{ borderTopColor: color }}>
      <div className="rl-small">{title}</div>
      <div className={`rl-big ${signClass(stats.return)}`}>{fmtPct(stats.return)}</div>
      <div className="rl-small">{fmtINR(stats.loss_amount)} · worst drawdown {fmtPct(stats.max_drawdown)}</div>
      {note && <div className="rl-small">{note}</div>}
    </div>
  );
}

function RegimeColumn({ title, r }) {
  return (
    <div className="rl-card" style={{ borderTopColor: COLORS.ink }}>
      <div className="rl-small">{title}</div>
      <div className="rl-big">{fmtPct(r.annual_volatility)}</div>
      <div className="rl-small">annual volatility</div>
      <table style={{ marginTop: 8 }}>
        <tbody>
          <tr><td>Max drawdown</td><td className="rl-neg">{fmtPct(r.max_drawdown)}</td></tr>
          <tr><td>Daily loss (1 day in 20)</td><td className="rl-neg">{fmtPct(r.var_95_daily, 2)}</td></tr>
          <tr><td>Worst day</td><td className="rl-neg">{fmtPct(r.worst_day, 2)}</td></tr>
          <tr><td>Period</td><td>{r.start} to {r.end}</td></tr>
        </tbody>
      </table>
    </div>
  );
}

export default function CrashLab(props) {
  const { holdings, investmentAmount, riskPreference, panel } = useControls(props);
  const [catalog, setCatalog] = useState([]);
  const [selected, setSelected] = useState("covid_crash");
  const [customStart, setCustomStart] = useState("2022-01-03");
  const [customEnd, setCustomEnd] = useState("2022-06-17");
  const [result, setResult] = useState(null);
  const [dual, setDual] = useState(null);
  const [shockPct, setShockPct] = useState(20);
  const [shock, setShock] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    getAssets().then((a) => {
      setCatalog(a.scenarios);
      const firstOk = a.scenarios.find((s) => s.available);
      if (firstOk && !a.scenarios.find((s) => s.key === "covid_crash" && s.available)) setSelected(firstOk.key);
    }).catch((e) => setError(e));
  }, []);

  const payload = { holdings, investmentAmount, riskPreference };

  async function replay() {
    setLoading(true);
    setError(null);
    setShock(null);
    try {
      const custom = selected === "custom";
      const body = custom
        ? { ...payload, scenarios: [], customStart, customEnd }
        : { ...payload, scenarios: [selected] };
      const [c, d] = await Promise.all([runCrash(body), getDualRisk(payload)]);
      setResult(c.scenarios[0]);
      setDual(d);
    } catch (e) {
      setError(e);
      setResult(null);
      setDual(null);
    } finally {
      setLoading(false);
    }
  }

  async function estimateShock() {
    setError(null);
    try {
      setShock(await runShock({ ...payload, marketDrop: -shockPct / 100 }));
    } catch (e) {
      setError(e);
    }
  }

  const lossBars = result && result.status === "ok"
    ? result.assets.map((a) => ({ symbol: a.symbol, loss: a.loss_amount })) : [];
  const curveKeys = ["original", "recommended", "equal_weight", "benchmark"];

  return (
    <div className="rl">
      <Styles />
      <h2>Crash lab</h2>
      <p className="rl-sub">
        Replay a real market crash against the stocks you hold today. This shows what happened in the past, not what will happen next.
      </p>
      {panel}

      <div className="rl-section" style={{ marginTop: 0 }}>
        <h3>Choose a period</h3>
        <div className="rl-chips" role="group" aria-label="Crisis scenarios">
          {catalog.map((s) => (
            <button key={s.key} className="rl-chip" aria-pressed={selected === s.key} disabled={!s.available}
              title={s.available ? s.description : "Your dataset does not cover this period"} onClick={() => setSelected(s.key)}>
              {s.name}
            </button>
          ))}
          <button className="rl-chip" aria-pressed={selected === "custom"} onClick={() => setSelected("custom")}>Custom dates</button>
        </div>
        {selected === "custom" && (
          <div className="rl-row" style={{ marginTop: 10 }}>
            <label>From<input type="date" value={customStart} onChange={(e) => setCustomStart(e.target.value)} /></label>
            <label>To<input type="date" value={customEnd} onChange={(e) => setCustomEnd(e.target.value)} /></label>
          </div>
        )}
        <div style={{ marginTop: 12 }}>
          <button onClick={replay} disabled={loading || holdings.length === 0}>{loading ? "Replaying…" : "Replay this period"}</button>
        </div>
      </div>

      <ErrorBox error={error} />

      {result && result.status === "no_data" && <Notice warn>{result.message}</Notice>}

      {result && result.status === "ok" && (
        <>
          <div className="rl-section">
            <h3>{result.name}: {result.start} to {result.end}</h3>
            <div className="rl-cards">
              <SummaryCard title={LABELS.original} color={COLORS.original} stats={result.original} />
              <SummaryCard title={LABELS.recommended} color={COLORS.recommended} stats={result.recommended}
                note={result.recommended_out_of_sample ? "Weights fitted on pre-crisis data only" : "Weights fitted on full history (optimistic)"} />
              <SummaryCard title={LABELS.equal_weight} color={COLORS.equal_weight} stats={result.equal_weight} />
              <SummaryCard title="Benchmark index" color={COLORS.benchmark} stats={result.benchmark} />
            </div>
            {result.excluded_assets.length > 0 && (
              <Notice warn>Not included, no price history yet: {result.excluded_assets.join(", ")}. Amounts cover {fmtPct(result.coverage_pct, 0)} of your portfolio.</Notice>
            )}
          </div>

          <div className="rl-section">
            <h3>What happened, in plain words</h3>
            <ul className="rl-list">{result.insights.map((t, i) => <li key={i}>{t}</li>)}</ul>
          </div>

          <div className="rl-section">
            <h3>Value through the crash</h3>
            <div style={{ width: "100%", height: 320 }}>
              <ResponsiveContainer>
                <LineChart data={result.curves} margin={{ top: 8, right: 16, bottom: 0, left: 8 }}>
                  <CartesianGrid stroke="#e6e9ef" vertical={false} />
                  <XAxis dataKey="date" tick={{ fontSize: 12 }} minTickGap={40} />
                  <YAxis tick={{ fontSize: 12 }} tickFormatter={(v) => fmtINR(v)} width={78} domain={["auto", "auto"]} />
                  <Tooltip formatter={(v, n) => [fmtINR(v), LABELS[n] || n]} />
                  <Legend formatter={(n) => LABELS[n] || n} />
                  {curveKeys.filter((k) => result.curves[0] && result.curves[0][k] != null).map((k) => (
                    <Line key={k} type="monotone" dataKey={k} stroke={COLORS[k]} dot={false} strokeWidth={k === "original" ? 3 : 2}
                      strokeDasharray={k === "benchmark" ? "5 4" : undefined} />
                  ))}
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="rl-section">
            <h3>Loss by stock</h3>
            <div style={{ width: "100%", height: Math.max(180, lossBars.length * 44) }}>
              <ResponsiveContainer>
                <BarChart data={lossBars} layout="vertical" margin={{ left: 20, right: 24 }}>
                  <CartesianGrid stroke="#e6e9ef" horizontal={false} />
                  <XAxis type="number" tick={{ fontSize: 12 }} tickFormatter={(v) => fmtINR(v)} />
                  <YAxis type="category" dataKey="symbol" tick={{ fontSize: 12 }} width={110} />
                  <Tooltip formatter={(v) => fmtINR(v)} />
                  <Bar dataKey="loss" fill={COLORS.loss} name="Loss" />
                </BarChart>
              </ResponsiveContainer>
            </div>
            <div className="rl-scroll">
              <table>
                <thead><tr><th>Stock</th><th>Weight</th><th>Return</th><th>Worst drawdown</th><th>Amount</th></tr></thead>
                <tbody>
                  {result.assets.map((a) => (
                    <tr key={a.symbol}>
                      <td>{a.symbol}</td><td>{fmtPct(a.weight_original)}</td>
                      <td className={signClass(a.return)}>{fmtPct(a.return)}</td>
                      <td>{fmtPct(a.max_drawdown)}</td>
                      <td className={signClass(a.loss_amount)}>{fmtINR(a.loss_amount)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}

      {dual && (
        <div className="rl-section">
          <h3>Recent risk versus crisis-aware risk</h3>
          <div className="rl-two">
            <RegimeColumn title={dual.recent.label} r={dual.recent} />
            <RegimeColumn title={dual.crisis_aware.label} r={dual.crisis_aware} />
          </div>
          <Notice warn={dual.volatility_ratio > 1.25}>{dual.message}</Notice>
          {dual.crises_in_window.length > 0 && (
            <p className="rl-sub">Stress periods inside the full history: {dual.crises_in_window.join(", ")}.</p>
          )}
        </div>
      )}

      <div className="rl-section">
        <h3>What if the market fell by…</h3>
        <div className="rl-row">
          <label>
            Market fall: {shockPct}%
            <input type="range" min="5" max="60" step="5" value={shockPct} onChange={(e) => setShockPct(Number(e.target.value))} />
          </label>
          <button className="rl-ghost" onClick={estimateShock} disabled={holdings.length === 0}>Estimate impact</button>
        </div>
        {shock && (
          <>
            <Notice>
              Estimated portfolio move: <strong className={signClass(shock.portfolio_estimated_return)}>{fmtPct(shock.portfolio_estimated_return)}</strong>{" "}
              ({fmtINR(shock.portfolio_estimated_loss_amount)}). Market proxy: {shock.market_proxy}. {shock.note}
            </Notice>
            <div className="rl-scroll">
              <table>
                <thead><tr><th>Stock</th><th>Beta</th><th>Estimated move</th><th>Estimated amount</th></tr></thead>
                <tbody>
                  {shock.assets.map((a) => (
                    <tr key={a.symbol}>
                      <td>{a.symbol}</td><td>{fmtNum(a.beta)}</td>
                      <td className={signClass(a.estimated_return)}>{fmtPct(a.estimated_return)}</td>
                      <td className={signClass(a.estimated_loss_amount)}>{fmtINR(a.estimated_loss_amount)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </div>

      {result && <p className="rl-sub">Historical replay applied to your current holdings. It does not predict that the same event will recur, and it is not investment advice.</p>}
    </div>
  );
}
