import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, Cpu, Globe, ShieldAlert, Smartphone } from "lucide-react";
import { transactionsApi } from "../api/endpoints";
import { RiskBadge, StatusBadge } from "../components/Badges";
import type { TransactionDetail } from "../types";
import { formatCurrency, formatDateTime } from "../utils/format";

export const TransactionDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [detail, setDetail] = useState<TransactionDetail | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!id) return;
    transactionsApi
      .get(id)
      .then(setDetail)
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) {
    return <div className="text-sm text-slate-400 py-12 text-center">Loading transaction intelligence...</div>;
  }
  if (!detail) {
    return <div className="text-sm text-rose-400 py-12 text-center">Transaction not found.</div>;
  }

  const { transaction: tx, fraud_prediction: pred } = detail;

  return (
    <div className="space-y-5 sm:space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 sm:gap-4">
        <div className="space-y-1.5 min-w-0">
          <Link to="/transactions" className="inline-flex items-center gap-1.5 text-xs text-cyan-400 hover:text-cyan-300">
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Transaction Monitoring
          </Link>
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="text-xl sm:text-2xl font-bold text-white font-mono break-all">
              {tx.transaction_ref}
            </h1>
            <StatusBadge status={tx.status} />
            <RiskBadge category={pred?.risk_category} score={pred?.risk_score} />
          </div>
        </div>

        {detail.investigation_id && (
          <Link to={`/investigations/${detail.investigation_id}`} className="fs-btn-primary text-xs self-start sm:self-auto">
            <ShieldAlert className="h-4 w-4 shrink-0" />
            Open Investigation ({detail.investigation_case_number})
          </Link>
        )}
      </div>

      {/* Overview & Score Breakdown */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 sm:gap-6">
        <div className="fs-card p-4 sm:p-5 space-y-4">
          <h2 className="text-sm font-semibold text-white">Payment Summary</h2>
          <div className="text-2xl sm:text-3xl font-bold font-mono text-white break-words">
            {formatCurrency(tx.amount, tx.currency)}
          </div>
          <dl className="space-y-2.5 text-xs border-t border-slate-800 pt-3">
            <div className="flex justify-between gap-2">
              <dt className="text-slate-400">Customer</dt>
              <dd className="text-right">
                <Link to={`/customers/${tx.customer_id}`} className="text-cyan-400 hover:underline font-medium">
                  {tx.customer_name}
                </Link>
              </dd>
            </div>
            <div className="flex justify-between gap-2">
              <dt className="text-slate-400">Account</dt>
              <dd className="font-mono text-slate-200">{tx.account_number}</dd>
            </div>
            <div className="flex justify-between gap-2">
              <dt className="text-slate-400">Transaction Type</dt>
              <dd className="capitalize text-slate-200">{tx.transaction_type.replace("_", " ")}</dd>
            </div>
            <div className="flex justify-between gap-2">
              <dt className="text-slate-400">Merchant</dt>
              <dd className="text-slate-200 text-right">
                {tx.merchant} ({tx.merchant_category})
              </dd>
            </div>
            <div className="flex justify-between gap-2">
              <dt className="text-slate-400">Timestamp</dt>
              <dd className="font-mono text-slate-200 text-right">{formatDateTime(tx.timestamp)}</dd>
            </div>
          </dl>

          <div className="border-t border-slate-800 pt-3 space-y-2 text-xs">
            <div className="flex items-start gap-2 text-slate-300">
              <Globe className="h-3.5 w-3.5 text-cyan-400 shrink-0 mt-0.5" />
              <span>
                {tx.location_city}, {tx.location_country} ({detail.latitude.toFixed(2)}, {detail.longitude.toFixed(2)})
              </span>
            </div>
            <div className="flex items-start gap-2 text-slate-300 break-all">
              <Smartphone className="h-3.5 w-3.5 text-cyan-400 shrink-0 mt-0.5" />
              <span>{tx.device_info} • IP {tx.ip_address}</span>
            </div>
          </div>
        </div>

        {/* Fraud Engine Scoring Breakdown */}
        <div className="fs-card p-4 sm:p-5 lg:col-span-2 space-y-5">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <Cpu className="h-4 w-4 text-cyan-400 shrink-0" />
              <h2 className="text-sm font-semibold text-white">Explainable Hybrid Risk Scoring</h2>
            </div>
            {pred?.model_version_label && (
              <span className="text-xs font-mono text-slate-400">
                Model {pred.model_version_label} • Scored {formatDateTime(pred.predicted_at)}
              </span>
            )}
          </div>

          {pred && (
            <>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                <div className="rounded-lg bg-slate-950/70 border border-slate-800 p-3">
                  <div className="text-[11px] text-slate-400">Composite Risk Score</div>
                  <div className="mt-1 text-xl sm:text-2xl font-bold font-mono text-white">
                    {pred.risk_score}/100
                  </div>
                </div>
                <div className="rounded-lg bg-slate-950/70 border border-slate-800 p-3">
                  <div className="text-[11px] text-slate-400">Random Forest Prob</div>
                  <div className="mt-1 text-xl sm:text-2xl font-bold font-mono text-cyan-300">
                    {(pred.fraud_probability * 100).toFixed(1)}%
                  </div>
                </div>
                <div className="rounded-lg bg-slate-950/70 border border-slate-800 p-3">
                  <div className="text-[11px] text-slate-400">Isolation Anomaly</div>
                  <div className="mt-1 text-xl sm:text-2xl font-bold font-mono text-amber-300">
                    {(pred.anomaly_score * 100).toFixed(0)}/100
                  </div>
                </div>
                <div className="rounded-lg bg-slate-950/70 border border-slate-800 p-3">
                  <div className="text-[11px] text-slate-400">Rule Engine Score</div>
                  <div className="mt-1 text-xl sm:text-2xl font-bold font-mono text-orange-300">
                    {pred.rule_score.toFixed(0)}/100
                  </div>
                </div>
              </div>

              <div className="space-y-2.5">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                  Detection Reasons &amp; Evidence
                </h3>
                {pred.detection_reasons.map((r, idx) => (
                  <div
                    key={idx}
                    className="rounded-lg bg-slate-950/60 border border-slate-800 p-3 flex flex-col sm:flex-row sm:items-start justify-between gap-2.5"
                  >
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono text-xs font-semibold text-cyan-300">{r.code}</span>
                        <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] uppercase text-slate-400">
                          {r.source}
                        </span>
                      </div>
                      <p className="mt-1 text-xs text-slate-200">{r.description}</p>
                    </div>
                    <div className="shrink-0">
                      <RiskBadge category={r.severity} />
                    </div>
                  </div>
                ))}
              </div>

              <div>
                <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">
                  Engineered Feature Snapshot
                </h3>
                <div className="grid grid-cols-1 xs:grid-cols-2 md:grid-cols-4 gap-2 text-xs">
                  {Object.entries(pred.feature_snapshot).map(([k, v]) => (
                    <div key={k} className="rounded bg-slate-950/80 border border-slate-800/80 px-2.5 py-1.5 flex justify-between gap-2">
                      <span className="text-slate-400 truncate">{k}</span>
                      <span className="font-mono text-slate-200 shrink-0">{Number(v).toFixed(2)}</span>
                    </div>
                  ))}
                </div>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
};
