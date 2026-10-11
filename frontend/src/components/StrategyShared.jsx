// StrategyShared.jsx (Member 3) - small helpers shared by StrategyLab and CrashLab.
import { useEffect, useState } from "react";
import { getAssets } from "../api/strategyApi";

export const COLORS = {
  original: "#b8650a",
  recommended: "#0f766e",
  equal_weight: "#5b52a6",
  benchmark: "#7b8494",
  loss: "#b42318",
  gain: "#1a7f4b",
  ink: "#1b2330",
};
export const LABELS = {
  original: "Your portfolio",
  recommended: "Recommended",
  equal_weight: "Equal weight",
  benchmark: "Benchmark",
};

export const fmtPct = (x, d = 1) => (x == null ? "–" : `${(x * 100).toFixed(d)}%`);
export const fmtNum = (x, d = 2) => (x == null ? "–" : Number(x).toFixed(d));
export const fmtINR = (x) =>
  x == null ? "–" : `${x < 0 ? "-" : ""}₹${Math.round(Math.abs(x)).toLocaleString("en-IN")}`;
export const signClass = (x) => (x == null ? "" : x < 0 ? "rl-neg" : "rl-pos");

export function parseHoldings(text) {
  return text
    .split("\n")
    .map((line) => line.trim().split(/[\s,]+/))
    .filter((p) => p.length >= 2 && p[0] && Number(p[1]) > 0)
    .map((p) => ({ symbol: p[0], quantity: Number(p[1]) }));
}

const CSS = `
.rl{--ink:#1b2330;--muted:#5d6676;--line:#dde1e8;--paper:#fff;--wash:#f5f6f8;font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:var(--ink);line-height:1.5;max-width:1040px;margin:0 auto;padding:16px}
.rl *{box-sizing:border-box}
.rl h2{font-size:22px;margin:0 0 4px;letter-spacing:-.01em}
.rl h3{font-size:16px;margin:0 0 10px}
.rl .rl-sub{color:var(--muted);margin:0 0 18px;max-width:68ch}
.rl .rl-panel{background:var(--wash);border:1px solid var(--line);border-radius:8px;padding:14px;margin-bottom:18px}
.rl .rl-section{margin:22px 0}
.rl .rl-row{display:flex;gap:12px;flex-wrap:wrap;align-items:flex-end}
.rl label{display:flex;flex-direction:column;font-size:13px;color:var(--muted);gap:4px}
.rl textarea,.rl input,.rl select{font:inherit;color:var(--ink);padding:8px;border:1px solid var(--line);border-radius:6px;background:#fff}
.rl textarea{width:260px;min-height:96px;font-family:ui-monospace,Menlo,Consolas,monospace;font-size:13px}
.rl button{font:inherit;padding:9px 16px;border-radius:6px;border:1px solid var(--ink);background:var(--ink);color:#fff;cursor:pointer}
.rl button.rl-ghost{background:#fff;color:var(--ink)}
.rl button:disabled{opacity:.5;cursor:not-allowed}
.rl button:focus-visible,.rl input:focus-visible,.rl select:focus-visible,.rl textarea:focus-visible{outline:2px solid #0f766e;outline-offset:2px}
.rl table{width:100%;border-collapse:collapse;font-size:14px;font-variant-numeric:tabular-nums}
.rl th,.rl td{padding:8px 10px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}
.rl th:first-child,.rl td:first-child{text-align:left}
.rl th{font-weight:600;color:var(--muted);font-size:13px}
.rl .rl-scroll{overflow-x:auto}
.rl .rl-best{font-weight:700;color:#0f766e}
.rl .rl-neg{color:#b42318}.rl .rl-pos{color:#1a7f4b}
.rl .rl-err{background:#fdecea;border:1px solid #f3b7b0;color:#7a1c14;border-radius:6px;padding:10px 12px;margin:12px 0}
.rl .rl-note{background:#eef6f5;border:1px solid #bfdcd8;border-radius:6px;padding:10px 12px;margin:12px 0;font-size:14px}
.rl .rl-warn{background:#fff6e5;border-color:#ecd29a}
.rl .rl-cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px}
.rl .rl-card{border:1px solid var(--line);border-radius:8px;padding:12px 14px;background:#fff;border-top-width:4px}
.rl .rl-card .rl-big{font-size:26px;font-weight:700;font-variant-numeric:tabular-nums}
.rl .rl-card .rl-small{font-size:13px;color:var(--muted)}
.rl ul.rl-list{padding-left:18px;margin:6px 0}.rl ul.rl-list li{margin:5px 0}
.rl .rl-chips{display:flex;gap:8px;flex-wrap:wrap}
.rl .rl-chip{border:1px solid var(--line);background:#fff;color:var(--ink);padding:7px 12px;border-radius:999px;cursor:pointer;font-size:14px}
.rl .rl-chip[aria-pressed=true]{background:var(--ink);color:#fff;border-color:var(--ink)}
.rl .rl-chip:disabled{opacity:.45;cursor:not-allowed}
.rl .rl-two{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px}
@media (max-width:600px){.rl{padding:10px}.rl textarea{width:100%}}
`;

export const Styles = () => <style>{CSS}</style>;

export const ErrorBox = ({ error }) =>
  error ? (
    <div className="rl-err" role="alert">
      {error.message}
      {error.available && error.available.length > 0 && (
        <div style={{ marginTop: 6, fontSize: 13 }}>Tickers in the dataset: {error.available.join(", ")}</div>
      )}
    </div>
  ) : null;

export const Notice = ({ children, warn }) => <div className={`rl-note${warn ? " rl-warn" : ""}`}>{children}</div>;

export function ControlsPanel({ text, setText, amount, setAmount, risk, setRisk }) {
  return (
    <div className="rl-panel">
      <div className="rl-row">
        <label>
          Holdings (one per line: symbol, quantity)
          <textarea value={text} onChange={(e) => setText(e.target.value)} spellCheck={false} />
        </label>
        <label>
          Investment amount (₹, optional)
          <input type="number" min="0" value={amount} onChange={(e) => setAmount(e.target.value)} placeholder="Current value" />
        </label>
        <label>
          Risk preference
          <select value={risk} onChange={(e) => setRisk(e.target.value)}>
            <option value="low">Low: protect capital</option>
            <option value="medium">Medium: balanced</option>
            <option value="high">High: growth</option>
          </select>
        </label>
      </div>
    </div>
  );
}

// If the parent (Member 1's page) passes holdings, we use them and hide our own inputs.
// Otherwise we show a small editor, pre-filled from the dataset's first tickers.
export function useControls(props) {
  const controlled = Array.isArray(props.holdings) && props.holdings.length > 0;
  const [text, setText] = useState("");
  const [amount, setAmount] = useState("");
  const [risk, setRisk] = useState("medium");

  useEffect(() => {
    if (controlled) return;
    getAssets()
      .then((a) => setText(a.tickers.slice(0, 4).map((t) => `${t} 10`).join("\n")))
      .catch(() => setText("RELIANCE.NS 10\nTCS.NS 5\nHDFCBANK.NS 20"));
  }, [controlled]);

  const holdings = controlled ? props.holdings : parseHoldings(text);
  const investmentAmount = controlled ? props.investmentAmount : amount ? Number(amount) : undefined;
  const riskPreference = controlled ? props.riskPreference || "medium" : risk;
  const panel = controlled ? null : (
    <ControlsPanel text={text} setText={setText} amount={amount} setAmount={setAmount} risk={risk} setRisk={setRisk} />
  );
  return { holdings, investmentAmount, riskPreference, panel };
}
