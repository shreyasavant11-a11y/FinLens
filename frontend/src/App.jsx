
import { useEffect, useMemo, useState } from "react";
import {
  Activity,
  ArrowDownRight,
  ArrowUpRight,
  BriefcaseBusiness,
  ChartNoAxesCombined,
  ChevronDown,
  CircleHelp,
  LayoutDashboard,
  LoaderCircle,
  Plus,
  RefreshCw,
  Search,
  ShieldCheck,
  Trash2,
  Wallet,
  X,
  Pencil,
} from "lucide-react";
import {
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Tooltip,
} from "recharts";

import {
  getPortfolios,
  createPortfolio,
  updatePortfolio,
  deletePortfolio,
} from "./api/portfolioApi";

import "./App.css";
import RiskDashboard from "./components/RiskDashboard";
import StrategyLab from "./components/StrategyLab";
import CrashLab from "./components/CrashLab";
const CHART_COLORS = [
  "#38bdf8",
  "#2dd4bf",
  "#818cf8",
  "#fbbf24",
  "#f472b6",
  "#a3e635",
];

const EMPTY_FORM = {
  name: "",
  holdings: "RELIANCE.NS:10, TCS.NS:5",
  investment_amount: "100000",
  risk_preference: "moderate",
  period: "1y",
  benchmark: "^NSEI",
};

function money(value) {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(value || 0);
}

function parseHoldings(value) {
  return value.split(",").map((item) => {
    const parts = item.trim().split(":");
    if (parts.length !== 2) {
      throw new Error(
        "Enter holdings like RELIANCE.NS:10, TCS.NS:5"
      );
    }

    const symbol = parts[0].trim().toUpperCase();
    const quantity = Number(parts[1]);

    if (
      !symbol ||
      !Number.isFinite(quantity) ||
      quantity <= 0
    ) {
      throw new Error(
        "Each holding needs a symbol and a quantity greater than zero."
      );
    }

    return { symbol, quantity };
  });
}

function App() {
  const [portfolios, setPortfolios] = useState([]);
  const [form, setForm] = useState(EMPTY_FORM);
  const [editingId, setEditingId] = useState(null);
  const [showForm, setShowForm] = useState(false);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function loadPortfolios() {
    setLoading(true);
    setError("");

    try {
      const data = await getPortfolios();
      setPortfolios(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(
        err.response?.data?.message ||
        "Unable to load portfolios. Check whether the backend is running."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadPortfolios();
  }, []);

  const totalInvested = useMemo(
    () =>
      portfolios.reduce(
        (total, portfolio) =>
          total + Number(portfolio.investment_amount || 0),
        0
      ),
    [portfolios]
  );

  const totalHoldings = useMemo(
    () =>
      portfolios.reduce(
        (total, portfolio) =>
          total + (portfolio.holdings?.length || 0),
        0
      ),
    [portfolios]
  );

  const holdingsMix = useMemo(() => {
    const totals = {};

    portfolios.forEach((portfolio) => {
      (portfolio.holdings || []).forEach((holding) => {
        const symbol = holding.symbol;
        totals[symbol] =
          (totals[symbol] || 0) + Number(holding.quantity || 0);
      });
    });

    return Object.entries(totals).map(([name, quantity]) => ({
      name,
      quantity,
    }));
  }, [portfolios]);

  const filteredPortfolios = portfolios.filter((portfolio) => {
    const term = search.toLowerCase();

    return (
      portfolio.name?.toLowerCase().includes(term) ||
      portfolio.holdings?.some((holding) =>
        holding.symbol?.toLowerCase().includes(term)
      )
    );
  });

  function openCreateForm() {
    setEditingId(null);
    setForm({ ...EMPTY_FORM });
    setError("");
    setNotice("");
    setShowForm(true);
  }

  function openEditForm(portfolio) {
    setEditingId(portfolio._id);
    setForm({
      name: portfolio.name || "",
      holdings: (portfolio.holdings || [])
        .map((holding) => `${holding.symbol}:${holding.quantity}`)
        .join(", "),
      investment_amount: String(portfolio.investment_amount || ""),
      risk_preference: portfolio.risk_preference || "moderate",
      period: portfolio.period || "1y",
      benchmark: portfolio.benchmark || "^NSEI",
    });
    setError("");
    setNotice("");
    setShowForm(true);
  }

  function closeForm() {
    setShowForm(false);
    setEditingId(null);
    setForm({ ...EMPTY_FORM });
  }

  function changeField(event) {
    const { name, value } = event.target;
    setForm((previous) => ({ ...previous, [name]: value }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setSaving(true);
    setError("");
    setNotice("");

    try {
      const amount = Number(form.investment_amount);

      if (!form.name.trim()) {
        throw new Error("Please enter a portfolio name.");
      }

      if (!Number.isFinite(amount) || amount <= 0) {
        throw new Error("Investment amount must be greater than zero.");
      }

      const payload = {
        name: form.name.trim(),
        holdings: parseHoldings(form.holdings),
        investment_amount: amount,
        risk_preference: form.risk_preference,
        period: form.period,
        benchmark: form.benchmark.trim() || "^NSEI",
      };

      if (editingId) {
        await updatePortfolio(editingId, payload);
        setNotice("Portfolio updated successfully.");
      } else {
        await createPortfolio(payload);
        setNotice("Portfolio saved successfully.");
      }

      closeForm();
      await loadPortfolios();
    } catch (err) {
      setError(
        err.response?.data?.message ||
        err.message ||
        "Could not save this portfolio."
      );
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(portfolio) {
    const confirmed = window.confirm(
      `Delete "${portfolio.name}"? This cannot be undone.`
    );

    if (!confirmed) return;

    setError("");
    setNotice("");

    try {
      await deletePortfolio(portfolio._id);
      setNotice("Portfolio deleted successfully.");
      await loadPortfolios();
    } catch (err) {
      setError(
        err.response?.data?.message ||
        "Could not delete this portfolio."
      );
    }
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="#dashboard">
          <span className="brand-mark">
            <ChartNoAxesCombined size={23} />
          </span>
          <span className="brand-copy">
            <strong>FinLens</strong>
            <small>PORTFOLIO MANAGER</small>
          </span>
        </a>

        <nav className="top-nav" aria-label="Main navigation">
          <a className="nav-link active" href="#dashboard">
            <LayoutDashboard size={17} />
            Dashboard
          </a>
          <a className="nav-link" href="#portfolios">
            <BriefcaseBusiness size={17} />
            Portfolios
          </a>
          
<a className="nav-link" href="#risk-intelligence">
  Risk Intelligence
</a>
<a className="nav-link" href="#strategy-lab">
  Strategy Lab
</a>
<a className="nav-link" href="#crash-lab">
  Crash Lab
</a>

        </nav>

        <div className="topbar-right">
          <span className="connection-status">
            <span className="status-dot" />
            Portfolio API
          </span>
          <div className="avatar">FL</div>
        </div>
      </header>

      <main className="main-content" id="dashboard">
        <section className="welcome-row">
          <div>
            <div className="eyebrow">
              <span className="eyebrow-line" />
              YOUR FINANCIAL WORKSPACE
            </div>
            <h1>Portfolio overview<span>.</span></h1>
            <p className="subtitle">
              Manage your investments in one place.
            </p>
          </div>

          <div className="welcome-actions">
            <button
              className="button secondary-button"
              onClick={loadPortfolios}
              disabled={loading}
            >
              <RefreshCw
                size={16}
                className={loading ? "spin" : ""}
              />
              Refresh
            </button>
            <button
              className="button primary-button"
              onClick={openCreateForm}
            >
              <Plus size={18} />
              New portfolio
            </button>
          </div>
        </section>

        {error && !showForm && (
          <div className="alert error-alert" role="alert">
            <CircleHelp size={18} />
            <span>{error}</span>
            <button
              className="icon-button"
              onClick={() => setError("")}
              aria-label="Dismiss error"
            >
              <X size={17} />
            </button>
          </div>
        )}

        {notice && (
          <div className="alert success-alert" role="status">
            <ShieldCheck size={18} />
            <span>{notice}</span>
            <button
              className="icon-button"
              onClick={() => setNotice("")}
              aria-label="Dismiss message"
            >
              <X size={17} />
            </button>
          </div>
        )}

        <section className="stats-grid">
          <article className="stat-card featured-stat">
            <div className="stat-top">
              <span className="stat-label">TOTAL INVESTED</span>
              <span className="stat-icon cyan-icon">
                <Wallet size={19} />
              </span>
            </div>
            <div className="stat-value">{money(totalInvested)}</div>
            <div className="stat-bottom">
              <span className="stat-indicator">
                <Activity size={14} />
                Saved portfolio amounts
              </span>
            </div>
          </article>

          <article className="stat-card">
            <div className="stat-top">
              <span className="stat-label">PORTFOLIOS</span>
              <span className="stat-icon teal-icon">
                <BriefcaseBusiness size={19} />
              </span>
            </div>
            <div className="stat-value">{portfolios.length}</div>
            <div className="stat-bottom">
              <span className="stat-muted">Saved in your account database</span>
            </div>
          </article>

          <article className="stat-card">
            <div className="stat-top">
              <span className="stat-label">HOLDING ENTRIES</span>
              <span className="stat-icon violet-icon">
                <ChartNoAxesCombined size={19} />
              </span>
            </div>
            <div className="stat-value">{totalHoldings}</div>
            <div className="stat-bottom">
              <span className="stat-muted">Across all saved portfolios</span>
            </div>
          </article>

          <article className="stat-card">
            <div className="stat-top">
              <span className="stat-label">RISK PREFERENCE</span>
              <span className="stat-icon amber-icon">
                <ShieldCheck size={19} />
              </span>
            </div>
            <div className="stat-value stat-value-text">
              {portfolios.length === 0
                ? "—"
                : portfolios.length === 1
                ? portfolios[0].risk_preference
                : "Multiple"}
            </div>
            <div className="stat-bottom">
              <span className="stat-muted">
                User-selected preferences
              </span>
            </div>
          </article>
        </section>

        <section className="dashboard-grid">
          <article className="panel allocation-panel">
            <div className="panel-heading">
              <div>
                <h2>Holdings breakdown</h2>
                <p>Quantity mix across your saved portfolios</p>
              </div>
              <span className="panel-icon">
                <ChartNoAxesCombined size={18} />
              </span>
            </div>

            {holdingsMix.length > 0 ? (
              <div className="chart-layout">
                <div className="donut-wrap">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie
                        data={holdingsMix}
                        dataKey="quantity"
                        nameKey="name"
                        innerRadius="66%"
                        outerRadius="88%"
                        paddingAngle={4}
                        stroke="none"
                      >
                        {holdingsMix.map((item, index) => (
                          <Cell
                            key={item.name}
                            fill={
                              CHART_COLORS[
                                index % CHART_COLORS.length
                              ]
                            }
                          />
                        ))}
                      </Pie>
                      <Tooltip
                        contentStyle={{
                          background: "#111d30",
                          border: "1px solid #2a3b52",
                          borderRadius: 10,
                          color: "#f1f5f9",
                        }}
                        formatter={(value) => [
                          value,
                          "Quantity",
                        ]}
                      />
                    </PieChart>
                  </ResponsiveContainer>
                  <div className="donut-center">
                    <strong>{holdingsMix.length}</strong>
                    <span>Symbols</span>
                  </div>
                </div>

                <div className="legend-list">
                  {holdingsMix.map((item, index) => (
                    <div className="legend-item" key={item.name}>
                      <span
                        className="legend-dot"
                        style={{
                          background:
                            CHART_COLORS[
                              index % CHART_COLORS.length
                            ],
                        }}
                      />
                      <span className="legend-name">{item.name}</span>
                      <strong>{item.quantity}</strong>
                    </div>
                  ))}
                  <p className="chart-note">
                    Quantities only; this is not market-value allocation.
                  </p>
                </div>
              </div>
            ) : (
              <div className="empty-chart">
                <span className="empty-icon">
                  <ChartNoAxesCombined size={25} />
                </span>
                <strong>No holdings to display</strong>
                <p>Create a portfolio to see your holdings breakdown.</p>
                <button
                  className="text-button"
                  onClick={openCreateForm}
                >
                  Add your first portfolio <ArrowUpRight size={15} />
                </button>
              </div>
            )}
          </article>

          <article className="panel insights-panel">
            <div className="panel-heading">
              <div>
                <h2>Portfolio snapshot</h2>
                <p>A quick look at your saved data</p>
              </div>
              <span className="panel-icon">
                <Activity size={18} />
              </span>
            </div>

            <div className="snapshot-row">
              <span className="snapshot-icon cyan-icon">
                <Wallet size={18} />
              </span>
              <div className="snapshot-copy">
                <span>Total invested</span>
                <strong>{money(totalInvested)}</strong>
              </div>
              <ArrowUpRight className="snapshot-arrow" size={17} />
            </div>

            <div className="snapshot-row">
              <span className="snapshot-icon teal-icon">
                <BriefcaseBusiness size={18} />
              </span>
              <div className="snapshot-copy">
                <span>Saved portfolios</span>
                <strong>{portfolios.length}</strong>
              </div>
              <ArrowUpRight className="snapshot-arrow" size={17} />
            </div>

            <div className="snapshot-row">
              <span className="snapshot-icon violet-icon">
                <ChartNoAxesCombined size={18} />
              </span>
              <div className="snapshot-copy">
                <span>Unique symbols</span>
                <strong>{holdingsMix.length}</strong>
              </div>
              <ArrowUpRight className="snapshot-arrow" size={17} />
            </div>

            <div className="snapshot-note">
              <ShieldCheck size={17} />
              <p>
                Portfolio records are loaded from your connected database.
                Market returns and live prices are not included yet.
              </p>
            </div>
          </article>
        </section>

        <section className="panel portfolios-panel" id="portfolios">
          <div className="panel-heading portfolio-heading">
            <div>
              <h2>Your portfolios</h2>
              <p>Manage the portfolios you have created</p>
            </div>
            <div className="table-actions">
              <label className="search-box">
                <Search size={17} />
                <input
                  value={search}
                  onChange={(event) => setSearch(event.target.value)}
                  placeholder="Search portfolios..."
                  aria-label="Search portfolios"
                />
              </label>
              <button
                className="button secondary-button small-button"
                onClick={openCreateForm}
              >
                <Plus size={16} />
                Add new
              </button>
            </div>
          </div>

          {loading ? (
            <div className="loading-state">
              <LoaderCircle className="spin" size={25} />
              <span>Loading your portfolios...</span>
            </div>
          ) : filteredPortfolios.length === 0 ? (
            <div className="empty-table">
              <div className="empty-icon">
                <BriefcaseBusiness size={25} />
              </div>
              <h3>
                {search ? "No matching portfolios" : "Your portfolio space starts here"}
              </h3>
              <p>
                {search
                  ? "Try a different portfolio name or stock symbol."
                  : "Create a portfolio to organize your investment holdings."}
              </p>
              {!search && (
                <button
                  className="button primary-button"
                  onClick={openCreateForm}
                >
                  <Plus size={17} />
                  Create portfolio
                </button>
              )}
            </div>
          ) : (
            <div className="table-scroll">
              <table className="portfolio-table">
                <thead>
                  <tr>
                    <th>PORTFOLIO</th>
                    <th>HOLDINGS</th>
                    <th>INVESTED AMOUNT</th>
                    <th>RISK PROFILE</th>
                    <th>PERIOD</th>
                    <th>ACTIONS</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredPortfolios.map((portfolio) => (
                    <tr key={portfolio._id}>
                      <td>
                        <div className="portfolio-name-cell">
                          <span className="portfolio-symbol">
                            <BriefcaseBusiness size={17} />
                          </span>
                          <div>
                            <strong>{portfolio.name}</strong>
                            <small>
                              {portfolio.benchmark || "^NSEI"}
                            </small>
                          </div>
                        </div>
                      </td>
                      <td>
                        <div className="holding-chips">
                          {(portfolio.holdings || [])
                            .slice(0, 2)
                            .map((holding) => (
                              <span
                                className="holding-chip"
                                key={holding.symbol}
                              >
                                {holding.symbol}
                              </span>
                            ))}
                          {(portfolio.holdings || []).length > 2 && (
                            <span className="more-chip">
                              +{portfolio.holdings.length - 2}
                            </span>
                          )}
                        </div>
                      </td>
                      <td className="amount-cell">
                        {money(portfolio.investment_amount)}
                      </td>
                      <td>
                        <span
                          className={`risk-badge ${(
                            portfolio.risk_preference || "moderate"
                          ).toLowerCase()}`}
                        >
                          <span />
                          {portfolio.risk_preference || "moderate"}
                        </span>
                      </td>
                      <td className="period-cell">
                        {portfolio.period || "1y"}
                      </td>
                      <td>
                        <div className="row-actions">
                          <button
                            className="icon-button edit-button"
                            onClick={() => openEditForm(portfolio)}
                            title="Edit portfolio"
                            aria-label={`Edit ${portfolio.name}`}
                          >
                            <Pencil size={16} />
                          </button>
                          <button
                            className="icon-button delete-button"
                            onClick={() => handleDelete(portfolio)}
                            title="Delete portfolio"
                            aria-label={`Delete ${portfolio.name}`}
                          >
                            <Trash2 size={16} />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          <div className="table-footer">
            <span>
              Showing {filteredPortfolios.length} of {portfolios.length} portfolios
            </span>
            <button
              className="text-button"
              onClick={loadPortfolios}
              disabled={loading}
            >
              Refresh list <RefreshCw size={14} />
            </button>
          </div>
        </section>

        
<section
  id="risk-intelligence"
  style={{ scrollMarginTop: 90, marginTop: 40 }}
>
<RiskDashboard portfolio={portfolios[0] || null} />

</section>

<section
  id="strategy-lab"
  style={{ scrollMarginTop: 90, marginTop: 40 }}
>
  <StrategyLab />
</section>

<section
  id="crash-lab"
  style={{ scrollMarginTop: 90, marginTop: 40 }}
>
  <CrashLab />
</section>


        <footer className="app-footer">
          <span>
            <span className="footer-dot" />
            FinLens Portfolio Manager
          </span>
          <span>Built for smarter portfolio organization</span>
        </footer>
      </main>

      {showForm && (
        <div
          className="modal-backdrop"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) closeForm();
          }}
        >
          <section
            className="portfolio-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="form-title"
          >
            <div className="modal-heading">
              <div>
                <span className="eyebrow">PORTFOLIO SETTINGS</span>
                <h2 id="form-title">
                  {editingId ? "Edit portfolio" : "Create portfolio"}
                </h2>
                <p>Enter your portfolio details below.</p>
              </div>
              <button
                className="icon-button"
                onClick={closeForm}
                aria-label="Close form"
              >
                <X size={20} />
              </button>
            </div>

            <form className="portfolio-form" onSubmit={handleSubmit}>
              <label>
                Portfolio name
                <input
                  name="name"
                  value={form.name}
                  onChange={changeField}
                  placeholder="e.g. Long-term investments"
                  maxLength={100}
                  required
                />
              </label>

              <label>
                Stock holdings
                <textarea
                  name="holdings"
                  value={form.holdings}
                  onChange={changeField}
                  placeholder="RELIANCE.NS:10, TCS.NS:5"
                  rows={3}
                  required
                />
                <small>
                  Format: SYMBOL:quantity, separated by commas.
                </small>
              </label>

              <label>
                Total investment amount (₹)
                <input
                  name="investment_amount"
                  type="number"
                  min="1"
                  step="any"
                  value={form.investment_amount}
                  onChange={changeField}
                  required
                />
              </label>

              <div className="form-two-columns">
                <label>
                  Risk preference
                  <select
                    name="risk_preference"
                    value={form.risk_preference}
                    onChange={changeField}
                  >
                    <option value="low">Low</option>
                    <option value="moderate">Moderate</option>
                    <option value="high">High</option>
                  </select>
                </label>

                <label>
                  Investment period
                  <select
                    name="period"
                    value={form.period}
                    onChange={changeField}
                  >
                    <option value="1y">1 year</option>
                    <option value="2y">2 years</option>
                    <option value="5y">5 years</option>
                  </select>
                </label>
              </div>

              <label>
                Benchmark symbol
                <input
                  name="benchmark"
                  value={form.benchmark}
                  onChange={changeField}
                  placeholder="^NSEI"
                />
              </label>

              {error && (
                <div className="alert error-alert" role="alert">
                  <CircleHelp size={17} />
                  {error}
                </div>
              )}

              <div className="modal-actions">
                <button
                  type="button"
                  className="button secondary-button"
                  onClick={closeForm}
                  disabled={saving}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="button primary-button"
                  disabled={saving}
                >
                  {saving ? (
                    <LoaderCircle className="spin" size={17} />
                  ) : (
                    <Plus size={17} />
                  )}
                  {saving
                    ? "Saving..."
                    : editingId
                    ? "Save changes"
                    : "Save portfolio"}
                </button>
              </div>
            </form>
          </section>
        </div>
      )}
    </div>
  );
}

export default App;
