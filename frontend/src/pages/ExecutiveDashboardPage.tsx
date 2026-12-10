import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  DollarSign,
  Play,
  ShieldAlert,
  TrendingUp,
} from "lucide-react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { analyticsApi, fraudApi, transactionsApi } from "../api/endpoints";
import { RiskBadge, StatusBadge } from "../components/Badges";
import { StatCard } from "../components/StatCard";
import { useAuth } from "../context/AuthContext";
import { useStream } from "../context/StreamContext";
import type {
  AlertItem,
  AnalyticsDistribution,
  ExecutiveKPIs,
  TransactionItem,
  TrendPoint,
} from "../types";
import { formatCurrency, formatDateTime, formatNumber } from "../utils/format";

const RISK_COLORS: Record<string, string> = {
  low: "#10b981",
  medium: "#f59e0b",
  high: "#f97316",
  critical: "#f43f5e",
};

export const ExecutiveDashboardPage: React.FC = () => {
  const { hasRole } = useAuth();
  const { latestEvent, events } = useStream();
  const [kpis, setKpis] = useState<ExecutiveKPIs | null>(null);
  const [trends, setTrends] = useState<TrendPoint[]>([]);
  const [dist, setDist] = useState<AnalyticsDistribution | null>(null);
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const [recentTx, setRecentTx] = useState<TransactionItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [simulating, setSimulating] = useState(false);

  const loadDashboard = useCallback(async () => {
    try {
      const [k, t, d, a, tx] = await Promise.all([
        analyticsApi.overview(),
        analyticsApi.trends(),
        analyticsApi.distribution(),
        fraudApi.listAlerts({ page: 1, page_size: 6 }),
        transactionsApi.list({ page: 1, page_size: 6, sort_by: "timestamp", sort_dir: "desc" }),
      ]);
      setKpis(k);
      setTrends(t);
      setDist(d);
      setAlerts(a.items);
      setRecentTx(tx.items);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  useEffect(() => {
    if (latestEvent) {
      loadDashboard();
    }
  }, [latestEvent, loadDashboard]);

  const handleSimulate = async (profile: "legitimate" | "suspicious") => {
    setSimulating(true);
    try {
      await transactionsApi.simulate(profile);
      await loadDashboard();
    } finally {
      setSimulating(false);
    }
  };

  const handleAcknowledgeAlert = async (id: string) => {
    await fraudApi.updateAlert(id, "acknowledged");
    await loadDashboard();
  };

  if (loading) {
    return <div className="text-slate-400 text-sm py-12 text-center">Loading executive telemetry...</div>;
  }

  return (
    <div className="space-y-5 sm:space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 sm:gap-4">
        <div className="min-w-0">
          <h1 className="fs-page-title">Executive Risk Dashboard</h1>
          <p className="fs-page-subtitle">
            Real-time fraud surveillance, exposure metrics, and active investigation posture
          </p>
        </div>

        {hasRole("admin", "fraud_analyst") && (
          <div className="grid grid-cols-2 sm:flex items-center gap-2 w-full sm:w-auto">
            <button
              type="button"
              disabled={simulating}
              onClick={() => handleSimulate("legitimate")}
              className="fs-btn-secondary text-xs"
            >
              <Play className="h-3.5 w-3.5 text-emerald-400 shrink-0" />
              <span>Simulate Legit</span>
            </button>
            <button
              type="button"
              disabled={simulating}
              onClick={() => handleSimulate("suspicious")}
              className="fs-btn-primary text-xs bg-rose-600 hover:bg-rose-500"
            >
              <Play className="h-3.5 w-3.5 shrink-0" />
              <span>Simulate Suspicious</span>
            </button>
          </div>
        )}
      </div>

      {/* KPI Grid */}
      {kpis && (
        <div className="grid grid-cols-1 xs:grid-cols-2 xl:grid-cols-4 gap-3 sm:gap-4">
          <StatCard
            title="Total Volume"
            value={formatCurrency(kpis.total_transaction_value)}
            subtitle={`${formatNumber(kpis.total_transactions)} tx • Avg ${formatCurrency(kpis.avg_transaction_value)}`}
            icon={DollarSign}
            tone="cyan"
          />
          <StatCard
            title="Suspicious Flagged"
            value={formatNumber(kpis.suspicious_transaction_count)}
            subtitle={`${kpis.open_investigations} open investigation cases`}
            icon={AlertTriangle}
            tone="amber"
          />
          <StatCard
            title="Confirmed Fraud Rate"
            value={`${kpis.fraud_rate_pct}%`}
            subtitle={`${kpis.confirmed_fraud_cases} confirmed • ${kpis.false_positive_rate_pct}% FP rate`}
            icon={ShieldAlert}
            tone="rose"
          />
          <StatCard
            title="Prevented Exposure"
            value={formatCurrency(kpis.prevented_fraud_value)}
            subtitle={`Confirmed losses: ${formatCurrency(kpis.estimated_fraud_losses)}`}
            icon={TrendingUp}
            tone="emerald"
          />
        </div>
      )}

      {/* Charts Row */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4 sm:gap-6">
        <div className="fs-card p-4 sm:p-5 xl:col-span-2">
          <div className="mb-4">
            <h2 className="text-sm font-semibold text-white">Transaction Volume &amp; Suspicious Trend</h2>
            <p className="text-xs text-slate-400">Daily total volume vs. 7-period rolling average</p>
          </div>
          <div className="h-56 sm:h-64 lg:h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={trends} margin={{ top: 5, right: 8, left: -12, bottom: 0 }}>
                <defs>
                  <linearGradient id="volGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#06b6d4" stopOpacity={0.35} />
                    <stop offset="95%" stopColor="#06b6d4" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="period" stroke="#64748b" tick={{ fontSize: 10 }} />
                <YAxis stroke="#64748b" tick={{ fontSize: 10 }} />
                <Tooltip
                  contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155", borderRadius: 8 }}
                />
                <Area
                  type="monotone"
                  dataKey="total_volume"
                  name="Volume ($)"
                  stroke="#06b6d4"
                  fill="url(#volGrad)"
                  strokeWidth={2}
                />
                <Area
                  type="monotone"
                  dataKey="rolling_avg_volume"
                  name="Rolling Avg ($)"
                  stroke="#f59e0b"
                  fill="none"
                  strokeDasharray="4 4"
                  strokeWidth={2}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="fs-card p-4 sm:p-5">
          <h2 className="text-sm font-semibold text-white">Customer Risk Segmentation</h2>
          <p className="text-xs text-slate-400 mb-3">Distribution across risk categories</p>
          <div className="h-48 sm:h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={dist?.by_risk_segment || []}
                  dataKey="customer_count"
                  nameKey="risk_category"
                  cx="50%"
                  cy="50%"
                  innerRadius="52%"
                  outerRadius="82%"
                  paddingAngle={4}
                >
                  {(dist?.by_risk_segment || []).map((entry) => (
                    <Cell
                      key={entry.risk_category}
                      fill={RISK_COLORS[entry.risk_category] || "#64748b"}
                    />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155", borderRadius: 8 }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="grid grid-cols-2 gap-2 mt-2">
            {(dist?.by_risk_segment || []).map((s) => (
              <div key={s.risk_category} className="flex items-center justify-between text-xs bg-slate-950/60 px-2.5 py-1.5 rounded">
                <span className="capitalize text-slate-300 truncate">{s.risk_category}</span>
                <span className="font-mono text-white font-semibold ml-1">{s.customer_count}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Bottom Panels */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4 sm:gap-6">
        <div className="fs-card overflow-hidden">
          <div className="px-4 sm:px-5 py-3.5 sm:py-4 border-b border-slate-800/80 flex items-center justify-between gap-2">
            <h2 className="text-sm font-semibold text-white">Recent High-Risk Alerts</h2>
            <Link to="/investigations" className="text-xs text-cyan-400 hover:text-cyan-300 shrink-0">
              Open Queue →
            </Link>
          </div>
          <div className="divide-y divide-slate-800/70">
            {alerts.length === 0 ? (
              <p className="p-6 text-xs text-slate-400 text-center">No alerts triggered yet.</p>
            ) : (
              alerts.map((al) => (
                <div key={al.id} className="p-3.5 sm:p-4 flex flex-col sm:flex-row sm:items-start justify-between gap-2.5 hover:bg-slate-800/30">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <RiskBadge category={al.severity} score={al.risk_score} />
                      <StatusBadge status={al.status} />
                    </div>
                    <Link
                      to={`/transactions/${al.transaction_id}`}
                      className="mt-1.5 block text-sm font-medium text-white hover:text-cyan-300 break-words"
                    >
                      {al.title}
                    </Link>
                    <p className="mt-0.5 text-xs text-slate-400 line-clamp-2">{al.description}</p>
                  </div>
                  {al.status === "unread" && hasRole("admin", "fraud_analyst") && (
                    <button
                      type="button"
                      onClick={() => handleAcknowledgeAlert(al.id)}
                      className="fs-btn-secondary px-2.5 py-1 text-xs shrink-0 self-start"
                    >
                      <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
                      Ack
                    </button>
                  )}
                </div>
              ))
            )}
          </div>
        </div>

        <div className="fs-card overflow-hidden">
          <div className="px-4 sm:px-5 py-3.5 sm:py-4 border-b border-slate-800/80 flex items-center justify-between gap-2">
            <div className="flex items-center gap-2 min-w-0">
              <Activity className="h-4 w-4 text-cyan-400 shrink-0" />
              <h2 className="text-sm font-semibold text-white truncate">Latest Monitored Transactions</h2>
            </div>
            <Link to="/transactions" className="text-xs text-cyan-400 hover:text-cyan-300 shrink-0">
              View All →
            </Link>
          </div>
          <div className="divide-y divide-slate-800/70">
            {events.slice(0, 2).map((ev, idx) => (
              <div key={idx} className="px-4 py-2.5 bg-cyan-500/5 border-l-2 border-cyan-400 text-xs flex flex-wrap items-center justify-between gap-2">
                <span className="text-cyan-300 font-medium">
                  LIVE EVENT: {ev.event.replace("_", " ")}
                </span>
                <span className="text-slate-400 font-mono">{formatDateTime(ev.timestamp)}</span>
              </div>
            ))}
            {recentTx.map((tx) => (
              <Link
                key={tx.id}
                to={`/transactions/${tx.id}`}
                className="p-3.5 sm:p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-2 hover:bg-slate-800/30 transition"
              >
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-xs text-cyan-300">{tx.transaction_ref}</span>
                    <StatusBadge status={tx.status} />
                  </div>
                  <p className="mt-1 text-sm font-medium text-white truncate">
                    {tx.merchant} • <span className="text-slate-400">{tx.customer_name}</span>
                  </p>
                  <p className="text-xs text-slate-400">
                    {tx.location_city}, {tx.location_country} • {formatDateTime(tx.timestamp)}
                  </p>
                </div>
                <div className="flex sm:flex-col items-center sm:items-end justify-between sm:justify-center gap-1 shrink-0">
                  <div className="font-mono text-sm font-semibold text-white">
                    {formatCurrency(tx.amount, tx.currency)}
                  </div>
                  <RiskBadge category={tx.risk_category} score={tx.risk_score} />
                </div>
              </Link>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
