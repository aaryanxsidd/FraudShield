import React, { useCallback, useEffect, useState } from "react";
import { AlertCircle, BrainCircuit, RefreshCw } from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { mlApi } from "../api/endpoints";
import { StatusBadge } from "../components/Badges";
import { useAuth } from "../context/AuthContext";
import type { MLMetricsResponse, ModelVersion } from "../types";
import { formatDateTime } from "../utils/format";

export const MLPerformancePage: React.FC = () => {
  const { hasRole } = useAuth();
  const [data, setData] = useState<MLMetricsResponse | null>(null);
  const [models, setModels] = useState<ModelVersion[]>([]);
  const [training, setTraining] = useState(false);

  const loadML = useCallback(async () => {
    const [mRes, listRes] = await Promise.all([mlApi.metrics(), mlApi.models()]);
    setData(mRes);
    setModels(listRes);
  }, []);

  useEffect(() => {
    loadML();
  }, [loadML]);

  const handleRetrain = async () => {
    setTraining(true);
    try {
      await mlApi.train();
      await loadML();
    } finally {
      setTraining(false);
    }
  };

  if (!data) {
    return <div className="text-sm text-slate-400 py-12 text-center">Loading ML evaluation metrics...</div>;
  }

  const m = data.active_model.metrics;
  const cm = m.confusion_matrix;

  return (
    <div className="space-y-5 sm:space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 sm:gap-4">
        <div className="min-w-0">
          <h1 className="fs-page-title">ML Model Performance</h1>
          <p className="fs-page-subtitle break-words">
            {data.active_model.algorithm_summary} • Active Version{" "}
            <span className="font-mono text-cyan-300">{data.active_model.version}</span>
          </p>
        </div>

        {hasRole("admin") && (
          <button
            type="button"
            disabled={training}
            onClick={handleRetrain}
            className="fs-btn-primary text-xs self-start sm:self-auto"
          >
            <RefreshCw className={`h-4 w-4 shrink-0 ${training ? "animate-spin" : ""}`} />
            {training ? "Retraining Ensemble..." : "Retrain Models"}
          </button>
        )}
      </div>

      {/* Mandatory Synthetic Data Disclaimer */}
      <div className="rounded-xl bg-amber-500/10 border border-amber-500/30 p-3.5 sm:p-4 flex items-start gap-3 text-xs text-amber-200">
        <AlertCircle className="h-4 w-4 text-amber-400 shrink-0 mt-0.5" />
        <div>
          <span className="font-semibold">Synthetic Evaluation Notice: </span>
          {data.disclaimer}
        </div>
      </div>

      {/* Metrics Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-3 xl:grid-cols-6 gap-3 sm:gap-4">
        {[
          { label: "Recall", val: `${(m.recall * 100).toFixed(1)}%`, tone: "text-emerald-400" },
          { label: "Precision", val: `${(m.precision * 100).toFixed(1)}%`, tone: "text-cyan-300" },
          { label: "F1-Score", val: `${(m.f1_score * 100).toFixed(1)}%`, tone: "text-white" },
          { label: "ROC-AUC", val: m.roc_auc.toFixed(4), tone: "text-cyan-400" },
          { label: "Accuracy", val: `${(m.accuracy * 100).toFixed(1)}%`, tone: "text-slate-200" },
          { label: "FP Rate", val: `${(m.false_positive_rate * 100).toFixed(2)}%`, tone: "text-amber-300" },
        ].map((card) => (
          <div key={card.label} className="fs-card p-3.5 sm:p-4">
            <p className="text-[11px] uppercase tracking-wider text-slate-400 truncate">{card.label}</p>
            <p className={`mt-1.5 text-xl sm:text-2xl font-bold font-mono ${card.tone}`}>{card.val}</p>
          </div>
        ))}
      </div>

      {/* Confusion Matrix & Precision-Recall Curve */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4 sm:gap-6">
        <div className="fs-card p-4 sm:p-5 space-y-4">
          <div className="flex items-center gap-2">
            <BrainCircuit className="h-4 w-4 text-cyan-400 shrink-0" />
            <h2 className="text-sm font-semibold text-white">Holdout Confusion Matrix</h2>
          </div>
          <p className="text-xs text-slate-400">
            Test split: {m.test_samples} transactions ({m.test_fraud_count} fraudulent) at threshold {m.threshold}
          </p>
          <div className="grid grid-cols-1 xs:grid-cols-2 gap-3 text-center">
            <div className="rounded-lg bg-emerald-500/10 border border-emerald-500/25 p-3.5 sm:p-4">
              <div className="text-xs text-emerald-300">True Negative (Legit)</div>
              <div className="mt-1 text-xl sm:text-2xl font-bold font-mono text-white">{cm.tn}</div>
            </div>
            <div className="rounded-lg bg-amber-500/10 border border-amber-500/25 p-3.5 sm:p-4">
              <div className="text-xs text-amber-300">False Positive (Flagged Legit)</div>
              <div className="mt-1 text-xl sm:text-2xl font-bold font-mono text-white">{cm.fp}</div>
            </div>
            <div className="rounded-lg bg-rose-500/10 border border-rose-500/25 p-3.5 sm:p-4">
              <div className="text-xs text-rose-300">False Negative (Missed Fraud)</div>
              <div className="mt-1 text-xl sm:text-2xl font-bold font-mono text-white">{cm.fn}</div>
            </div>
            <div className="rounded-lg bg-cyan-500/15 border border-cyan-500/30 p-3.5 sm:p-4">
              <div className="text-xs text-cyan-300">True Positive (Caught Fraud)</div>
              <div className="mt-1 text-xl sm:text-2xl font-bold font-mono text-white">{cm.tp}</div>
            </div>
          </div>
        </div>

        <div className="fs-card p-4 sm:p-5">
          <h2 className="text-sm font-semibold text-white mb-4">Precision-Recall Curve</h2>
          <div className="h-56 sm:h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={m.precision_recall_curve} margin={{ top: 5, right: 8, left: -16, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="recall" name="Recall" stroke="#64748b" tick={{ fontSize: 10 }} />
                <YAxis domain={[0, 1]} stroke="#64748b" tick={{ fontSize: 10 }} />
                <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155", borderRadius: 8 }} />
                <Area type="monotone" dataKey="precision" stroke="#06b6d4" fill="#06b6d4" fillOpacity={0.2} strokeWidth={2} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Feature Importances */}
      <div className="fs-card p-4 sm:p-5">
        <h2 className="text-sm font-semibold text-white mb-4">Random Forest Feature Importances</h2>
        <div className="h-64 sm:h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={data.active_model.feature_importances.slice(0, 10)}
              layout="vertical"
              margin={{ top: 0, right: 12, left: 6, bottom: 0 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis type="number" stroke="#64748b" tick={{ fontSize: 10 }} />
              <YAxis dataKey="feature" type="category" stroke="#94a3b8" tick={{ fontSize: 10 }} width={115} />
              <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155", borderRadius: 8 }} />
              <Bar dataKey="importance" fill="#10b981" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Model Versions History */}
      <div className="fs-card overflow-hidden">
        <div className="px-4 sm:px-5 py-3.5 sm:py-4 border-b border-slate-800">
          <h2 className="text-sm font-semibold text-white">Model Registry &amp; Version History</h2>
        </div>

        <div className="md:hidden divide-y divide-slate-800/70">
          {models.map((mv) => (
            <div key={mv.id} className="p-4 space-y-1.5">
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-xs text-cyan-300">{mv.version}</span>
                <StatusBadge status={mv.is_active ? "active" : "closed"} />
              </div>
              <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-300">
                <span className="font-mono">Recall {(mv.metrics.recall * 100).toFixed(1)}% • AUC {mv.metrics.roc_auc.toFixed(4)}</span>
                <span className="text-slate-400 font-mono">{formatDateTime(mv.trained_at)}</span>
              </div>
            </div>
          ))}
        </div>

        <div className="hidden md:block overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-950/70 border-b border-slate-800 text-xs uppercase text-slate-400">
              <tr>
                <th className="px-4 py-3">Version</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Recall</th>
                <th className="px-4 py-3">ROC-AUC</th>
                <th className="px-4 py-3">Training Samples</th>
                <th className="px-4 py-3">Trained At</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {models.map((mv) => (
                <tr key={mv.id}>
                  <td className="px-4 py-3 font-mono text-cyan-300 whitespace-nowrap">{mv.version}</td>
                  <td className="px-4 py-3 whitespace-nowrap">
                    <StatusBadge status={mv.is_active ? "active" : "closed"} />
                  </td>
                  <td className="px-4 py-3 font-mono text-white">
                    {(mv.metrics.recall * 100).toFixed(1)}%
                  </td>
                  <td className="px-4 py-3 font-mono text-white">{mv.metrics.roc_auc.toFixed(4)}</td>
                  <td className="px-4 py-3 font-mono text-slate-300">{mv.training_samples}</td>
                  <td className="px-4 py-3 text-xs text-slate-400 font-mono whitespace-nowrap">
                    {formatDateTime(mv.trained_at)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
