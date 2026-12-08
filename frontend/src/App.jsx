
import { useEffect, useState } from "react";

import {
  Activity,
  BrainCircuit,
  LayoutDashboard,
  Cpu,
  Coins,
  Zap,
  RefreshCw,
  Database,
  CircleCheck,
  CircleAlert,
  MessageSquare,
  Clock,
} from "lucide-react";

import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  PieChart,
  Pie,
  Cell,
} from "recharts";

import { getAnalytics } from "./services/api";
import Playground from "./components/Playground";

import "./App.css";

function App() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [activePage, setActivePage] = useState("overview");

  const loadAnalytics = async () => {
    try {
      setError("");
      const result = await getAnalytics();
      setData(result);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.message ||
          "Unable to load analytics."
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAnalytics();

    const interval = setInterval(loadAnalytics, 10000);

    return () => clearInterval(interval);
  }, []);

  if (loading) {
    return (
      <div className="loading-screen">
        <BrainCircuit size={36} />
        <h2>MindPilot</h2>
        <p>Loading your gateway dashboard...</p>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="loading-screen">
        <CircleAlert size={36} />
        <h2>Unable to connect</h2>
        <p>{error || "No analytics data available."}</p>
        <button onClick={loadAnalytics}>
          <RefreshCw size={16} />
          Retry
        </button>
      </div>
    );
  }

  const stats = data.overall;

  const modelData = data.model_performance.map((model) => ({
    name: model.model.replace(":1.5b", "").replace(":3b", ""),
    requests: model.requests,
    successes: model.successes,
    latency: Number((model.avg_latency_ms / 1000).toFixed(2)),
    cost: model.total_cost,
  }));

  const COLORS = ["#9b87ff", "#39d99a", "#ffbd73", "#62dce6"];

  return (
    <div className="dashboard">

      {/* SIDEBAR */}
      <aside className="sidebar">

        <div className="brand">
          <div className="brand-icon">
            <BrainCircuit size={25} />
          </div>

          <div>
            <h2>MindPilot</h2>
            <span>LLM Gateway</span>
          </div>
        </div>

        <div className="sidebar-section">
          <p className="sidebar-label">WORKSPACE</p>

          <button
            className={`nav-item ${
              activePage === "overview" ? "active" : ""
            }`}
            onClick={() => setActivePage("overview")}
          >
            <LayoutDashboard size={19} />
            Overview
          </button>

          <button
            className={`nav-item ${
              activePage === "playground" ? "active" : ""
            }`}
            onClick={() => setActivePage("playground")}
          >
            <MessageSquare size={19} />
            AI Playground
          </button>
        </div>

        <div className="sidebar-section">
          <p className="sidebar-label">SYSTEM</p>

          <div className="nav-item">
            <Cpu size={19} />
            Models
          </div>

          <div className="nav-item">
            <Activity size={19} />
            Analytics
          </div>

          <div className="nav-item">
            <Database size={19} />
            Cache
          </div>
        </div>

        <div className="sidebar-bottom">
          <div className="system-status">
            <span className="status-dot"></span>
            <span>Gateway Operational</span>
          </div>
          <p>MindPilot v1.0.0</p>
        </div>

      </aside>

      {/* MAIN CONTENT */}
      <main className="main-content">

        {activePage === "playground" ? (

          <Playground />

        ) : (

          <>

            {/* TOP BAR */}
            <header className="topbar">

              <div>
                <span className="eyebrow">CONTROL CENTER</span>
                <h1>Gateway Overview</h1>
              </div>

              <div className="topbar-right">
                <div className="live-status">
                  <span className="status-dot"></span>
                  System Live
                </div>

                <button
                  className="refresh-button"
                  onClick={loadAnalytics}
                  title="Refresh analytics"
                >
                  <RefreshCw size={17} />
                </button>
              </div>

            </header>

            {/* METRIC CARDS */}
            <section className="metrics-grid">

              <div className="metric-card">
                <div className="metric-top">
                  <span>Total Requests</span>
                  <div className="metric-icon purple">
                    <Activity size={19} />
                  </div>
                </div>

                <h2>{stats.total_requests}</h2>
                <p>Requests processed</p>
              </div>

              <div className="metric-card">
                <div className="metric-top">
                  <span>Successful Requests</span>
                  <div className="metric-icon green">
                    <CircleCheck size={19} />
                  </div>
                </div>

                <h2>{stats.successful_requests}</h2>
                <p>Successfully completed</p>
              </div>

              <div className="metric-card">
                <div className="metric-top">
                  <span>Average Latency</span>
                  <div className="metric-icon blue">
                    <Zap size={19} />
                  </div>
                </div>

                <h2>
                  {(stats.avg_latency_ms / 1000).toFixed(2)}
                  <small> sec</small>
                </h2>
                <p>Average response time</p>
              </div>

              <div className="metric-card">
                <div className="metric-top">
                  <span>Simulated Cost</span>
                  <div className="metric-icon orange">
                    <Coins size={19} />
                  </div>
                </div>

                <h2>
                  ${Number(stats.total_cost || 0).toFixed(5)}
                </h2>
                <p>Estimated inference cost</p>
              </div>

            </section>

            {/* SECONDARY METRICS */}
            <section className="metrics-grid secondary-grid">

              <div className="metric-card compact">
                <div className="metric-top">
                  <span>Total Tokens</span>
                  <BrainCircuit size={18} />
                </div>

                <h2>{stats.total_tokens}</h2>
              </div>

              <div className="metric-card compact">
                <div className="metric-top">
                  <span>Cache Hit Rate</span>
                  <Database size={18} />
                </div>

                <h2>
                  {Number(stats.cache_hit_rate || 0).toFixed(1)}%
                </h2>
              </div>

              <div className="metric-card compact">
                <div className="metric-top">
                  <span>Failed Requests</span>
                  <CircleAlert size={18} />
                </div>

                <h2>{stats.failed_requests}</h2>
              </div>

            </section>

            {/* MODEL PERFORMANCE */}
            <section className="section-block">

              <div className="section-heading">
                <div>
                  <span className="eyebrow">MODEL INTELLIGENCE</span>
                  <h2>Model Performance</h2>
                </div>

                <span className="section-caption">
                  Live gateway statistics
                </span>
              </div>

              <div className="model-grid">

                {data.model_performance.map((model) => (

                  <div className="model-card" key={model.model}>

                    <div className="model-card-top">
                      <div className="model-icon">
                        <Cpu size={21} />
                      </div>

                      <span className="model-status">
                        <span className="status-dot"></span>
                        Available
                      </span>
                    </div>

                    <h3>{model.model}</h3>

                    <div className="model-stats">

                      <div>
                        <span>Requests</span>
                        <strong>{model.requests}</strong>
                      </div>

                      <div>
                        <span>Successes</span>
                        <strong>{model.successes}</strong>
                      </div>

                      <div>
                        <span>Avg Latency</span>
                        <strong>
                          {(model.avg_latency_ms / 1000).toFixed(2)}s
                        </strong>
                      </div>

                      <div>
                        <span>Total Cost</span>
                        <strong>
                          ${Number(model.total_cost || 0).toFixed(5)}
                        </strong>
                      </div>

                    </div>

                  </div>

                ))}

              </div>

            </section>

            {/* CHARTS */}
            <section className="charts-grid">

              <div className="chart-card">

                <div className="chart-heading">
                  <div>
                    <span className="eyebrow">PERFORMANCE</span>
                    <h3>Model Request Analysis</h3>
                  </div>
                </div>

                <ResponsiveContainer width="100%" height={280}>
                  <BarChart data={modelData}>

                    <CartesianGrid
                      strokeDasharray="3 3"
                      stroke="#292a3d"
                    />

                    <XAxis
                      dataKey="name"
                      stroke="#9293a8"
                    />

                    <YAxis stroke="#9293a8" />

                    <Tooltip
                      contentStyle={{
                        background: "#191a2b",
                        border: "1px solid #33344b",
                        borderRadius: "10px",
                        color: "#fff",
                      }}
                    />

                    <Legend />

                    <Bar
                      dataKey="requests"
                      fill="#9b87ff"
                      radius={[5, 5, 0, 0]}
                    />

                    <Bar
                      dataKey="successes"
                      fill="#39d99a"
                      radius={[5, 5, 0, 0]}
                    />

                  </BarChart>
                </ResponsiveContainer>

              </div>

              <div className="chart-card">

                <div className="chart-heading">
                  <div>
                    <span className="eyebrow">DISTRIBUTION</span>
                    <h3>Model Usage</h3>
                  </div>
                </div>

                <ResponsiveContainer width="100%" height={280}>
                  <PieChart>

                    <Pie
                      data={modelData}
                      dataKey="requests"
                      nameKey="name"
                      cx="50%"
                      cy="50%"
                      outerRadius={90}
                      innerRadius={55}
                      paddingAngle={4}
                    >

                      {modelData.map((entry, index) => (
                        <Cell
                          key={`cell-${entry.name}`}
                          fill={COLORS[index % COLORS.length]}
                        />
                      ))}

                    </Pie>

                    <Tooltip
                      contentStyle={{
                        background: "#191a2b",
                        border: "1px solid #33344b",
                        borderRadius: "10px",
                        color: "#fff",
                      }}
                    />

                    <Legend />

                  </PieChart>
                </ResponsiveContainer>

              </div>

            </section>

            {/* BOTTOM INFORMATION */}
            <section className="bottom-grid">

              <div className="info-card">

                <div className="info-card-heading">
                  <Zap size={19} />
                  <h3>Gateway Optimization</h3>
                </div>

                <p>
                  MindPilot automatically classifies incoming prompts,
                  selects suitable models, uses cached responses,
                  and attempts fallback models when needed.
                </p>

                <div className="optimization-list">
                  <div>
                    <CircleCheck size={16} />
                    Automatic model routing
                  </div>

                  <div>
                    <CircleCheck size={16} />
                    Exact-match response caching
                  </div>

                  <div>
                    <CircleCheck size={16} />
                    Automatic model fallback
                  </div>

                  <div>
                    <CircleCheck size={16} />
                    Budget-aware model ordering
                  </div>
                </div>

              </div>

              <div className="info-card">

                <div className="info-card-heading">
                  <Coins size={19} />
                  <h3>Budget Monitor</h3>
                </div>

                <div className="budget-value">
                  <h2>
                    ${Number(data.daily_spend || 0).toFixed(5)}
                  </h2>

                  <span>
                    of ${Number(data.daily_budget || 0).toFixed(5)}
                  </span>
                </div>

                <div className="budget-track">
                  <div
                    className="budget-fill"
                    style={{
                      width: `${Math.min(
                        (data.daily_spend / data.daily_budget) * 100,
                        100
                      )}%`,
                    }}
                  ></div>
                </div>

                <p>
                  {data.daily_budget > 0
                    ? `${(
                        (data.daily_spend / data.daily_budget) *
                        100
                      ).toFixed(1)}% of daily budget used`
                    : "Budget not configured"}
                </p>

              </div>

            </section>

            <footer className="dashboard-footer">
              <span>MindPilot LLM Gateway</span>
              <span>
                <Clock size={14} />
                Analytics refresh every 10 seconds
              </span>
            </footer>

          </>
        )}

      </main>

    </div>
  );
}

export default App;
