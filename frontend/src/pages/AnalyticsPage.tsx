import React, { useCallback, useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { analyticsApi } from "../api/endpoints";
import type {
  AnalyticsDistribution,
  ExecutiveKPIs,
  MerchantRiskRank,
  TrendPoint,
} from "../types";
import { formatCurrency } from "../utils/format";

export const AnalyticsPage: React.FC = () => {
  const [txType, setTxType] = useState("");
  const [riskCategory, setRiskCategory] = useState("");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");

  const [kpis, setKpis] = useState<ExecutiveKPIs | null>(null);
  const [trends, setTrends] = useState<TrendPoint[]>([]);
  const [dist, setDist] = useState<AnalyticsDistribution | null>(null);
  const [merchants, setMerchants] = useState<MerchantRiskRank[]>([]);

  const loadAnalytics = useCallback(async () => {
    const params: Record<string, unknown> = {
      transaction_type: txType || undefined,
      risk_category: riskCategory || undefined,
      start_date: startDate ? new Date(startDate).toISOString() : undefined,
      end_date: endDate ? new Date(`${endDate}T23:59:59`).toISOString() : undefined,
    };
    const [k, t, d, m] = await Promise.all([
      analyticsApi.overview(params),
      analyticsApi.trends(params),
      analyticsApi.distribution(params),
      analyticsApi.merchants(params),
    ]);
    setKpis(k);
    setTrends(t);
    setDist(d);
    setMerchants(m);
  }, [txType, riskCategory, startDate, endDate]);

  useEffect(() => {
    loadAnalytics();
  }, [loadAnalytics]);

  return (
    <div className="space-y-5 sm:space-y-6">
      <div>
        <h1 className="fs-page-title">Analytics &amp; SQL Reports</h1>
        <p className="fs-page-subtitle">
          PostgreSQL CTE &amp; Window-Function analytics across geography, merchants, and payment channels
        </p>
      </div>

      {/* Filters */}
      <div className="fs-card p-3 sm:p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        <div>
          <label className="block text-[11px] text-slate-400 mb-1">Start Date</label>
          <input type="date" value={startDate} onChange={(e) => setStartDate(e.target.value)} className="fs-input text-xs" />
        </div>
        <div>
          <label className="block text-[11px] text-slate-400 mb-1">End Date</label>
          <input type="date" value={endDate} onChange={(e) => setEndDate(e.target.value)} className="fs-input text-xs" />
        </div>
        <div>
          <label className="block text-[11px] text-slate-400 mb-1">Transaction Type</label>
          <select value={txType} onChange={(e) => setTxType(e.target.value)} className="fs-input text-xs">
            <option value="">All Channels</option>
            <option value="card_payment">Card Payment</option>
            <option value="bank_transfer">Bank Transfer</option>
            <option value="withdrawal">Withdrawal</option>
            <option value="deposit">Deposit</option>
          </select>
        </div>
        <div>
          <label className="block text-[11px] text-slate-400 mb-1">Risk Category</label>
          <select value={riskCategory} onChange={(e) => setRiskCategory(e.target.value)} className="fs-input text-xs">
            <option value="">All Risk Tiers</option>
            <option value="low">Low</option>
            <option value="medium">Medium</option>
            <option value="high">High</option>
            <option value="critical">Critical</option>
          </select>
        </div>
      </div>

      {kpis && (
        <div className="grid grid-cols-1 xs:grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4 text-xs">
          <div className="fs-card p-4">
            <span className="text-slate-400">Filtered Transactions</span>
            <p className="mt-1 text-lg sm:text-xl font-bold font-mono text-white">
              {kpis.total_transactions}
            </p>
          </div>
          <div className="fs-card p-4">
            <span className="text-slate-400">Total Value</span>
            <p className="mt-1 text-lg sm:text-xl font-bold font-mono text-cyan-300 break-words">
              {formatCurrency(kpis.total_transaction_value)}
            </p>
          </div>
          <div className="fs-card p-4">
            <span className="text-slate-400">Suspicious Count</span>
            <p className="mt-1 text-lg sm:text-xl font-bold font-mono text-amber-300">
              {kpis.suspicious_transaction_count}
            </p>
          </div>
          <div className="fs-card p-4">
            <span className="text-slate-400">Avg Ticket Size</span>
            <p className="mt-1 text-lg sm:text-xl font-bold font-mono text-emerald-300 break-words">
              {formatCurrency(kpis.avg_transaction_value)}
            </p>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4 sm:gap-6">
        <div className="fs-card p-4 sm:p-5">
          <h2 className="text-sm font-semibold text-white mb-4">Fraud Rate Trend Over Time (%)</h2>
          <div className="h-56 sm:h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={trends} margin={{ top: 5, right: 8, left: -16, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="period" stroke="#64748b" tick={{ fontSize: 10 }} />
                <YAxis stroke="#64748b" tick={{ fontSize: 10 }} />
                <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155", borderRadius: 8 }} />
                <Line type="monotone" dataKey="fraud_rate_pct" name="Suspicious Rate (%)" stroke="#f43f5e" strokeWidth={2} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="fs-card p-4 sm:p-5">
          <h2 className="text-sm font-semibold text-white mb-4">Geographic Fraud Distribution (Suspicious Count)</h2>
          <div className="h-56 sm:h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={dist?.by_country || []} margin={{ top: 5, right: 8, left: -16, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="country" stroke="#64748b" tick={{ fontSize: 10 }} />
                <YAxis stroke="#64748b" tick={{ fontSize: 10 }} />
                <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155", borderRadius: 8 }} />
                <Bar dataKey="suspicious_count" name="Suspicious Tx" fill="#f97316" radius={[4, 4, 0, 0]} />
                <Bar dataKey="total_count" name="Total Tx" fill="#0ea5e9" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Merchant Risk Ranking (SQL RANK() Window Function) */}
      <div className="fs-card overflow-hidden">
        <div className="px-4 sm:px-5 py-3.5 sm:py-4 border-b border-slate-800">
          <h2 className="text-sm font-semibold text-white">Merchant Risk Ranking (SQL Window Ranking)</h2>
        </div>

        <div className="md:hidden divide-y divide-slate-800/70">
          {merchants.map((m) => (
            <div key={m.merchant} className="p-4 space-y-1.5">
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-xs text-cyan-400 font-semibold">#{m.rank}</span>
                <span className="font-mono text-xs text-slate-200">{formatCurrency(m.total_volume)}</span>
              </div>
              <div className="text-sm font-medium text-white">{m.merchant}</div>
              <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-400">
                <span className="capitalize">{m.merchant_category} • {m.total_count} tx</span>
                <span className="font-mono text-amber-300">
                  {m.suspicious_count} susp ({m.suspicious_rate_pct}%) • Risk {m.avg_risk_score.toFixed(1)}
                </span>
              </div>
            </div>
          ))}
        </div>

        <div className="hidden md:block overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-950/70 border-b border-slate-800 text-xs uppercase text-slate-400">
              <tr>
                <th className="px-4 py-3">Rank</th>
                <th className="px-4 py-3">Merchant</th>
                <th className="px-4 py-3">Category</th>
                <th className="px-4 py-3">Tx Count</th>
                <th className="px-4 py-3">Suspicious</th>
                <th className="px-4 py-3">Avg Risk Score</th>
                <th className="px-4 py-3">Volume</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {merchants.map((m) => (
                <tr key={m.merchant} className="hover:bg-slate-800/30">
                  <td className="px-4 py-3 font-mono text-cyan-400 font-semibold">#{m.rank}</td>
                  <td className="px-4 py-3 font-medium text-white">{m.merchant}</td>
                  <td className="px-4 py-3 text-xs capitalize text-slate-300">{m.merchant_category}</td>
                  <td className="px-4 py-3 font-mono text-slate-200">{m.total_count}</td>
                  <td className="px-4 py-3 font-mono text-amber-300 whitespace-nowrap">
                    {m.suspicious_count} ({m.suspicious_rate_pct}%)
                  </td>
                  <td className="px-4 py-3 font-mono text-white">{m.avg_risk_score.toFixed(1)}</td>
                  <td className="px-4 py-3 font-mono text-slate-200 whitespace-nowrap">{formatCurrency(m.total_volume)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
