import React, { useCallback, useEffect, useState } from "react";
import { Database, Save, Sliders } from "lucide-react";
import { fraudApi, healthApi } from "../api/endpoints";
import { useAuth } from "../context/AuthContext";
import type { FraudRule } from "../types";

export const SettingsPage: React.FC = () => {
  const { hasRole } = useAuth();
  const isAdmin = hasRole("admin");
  const [rules, setRules] = useState<FraudRule[]>([]);
  const [health, setHealth] = useState<any>(null);
  const [savingId, setSavingId] = useState<string | null>(null);
  const [edits, setEdits] = useState<Record<string, { threshold_value: number; weight: number; is_enabled: boolean }>>({});

  const loadSettings = useCallback(async () => {
    const [rList, h] = await Promise.all([fraudApi.listRules(), healthApi.get()]);
    setRules(rList);
    setHealth(h);
    const map: Record<string, { threshold_value: number; weight: number; is_enabled: boolean }> = {};
    for (const r of rList) {
      map[r.id] = {
        threshold_value: r.threshold_value,
        weight: r.weight,
        is_enabled: r.is_enabled,
      };
    }
    setEdits(map);
  }, []);

  useEffect(() => {
    loadSettings();
  }, [loadSettings]);

  const handleSaveRule = async (ruleId: string) => {
    setSavingId(ruleId);
    try {
      await fraudApi.updateRule(ruleId, edits[ruleId]);
      await loadSettings();
    } finally {
      setSavingId(null);
    }
  };

  return (
    <div className="space-y-5 sm:space-y-6">
      <div>
        <h1 className="fs-page-title">Platform Settings</h1>
        <p className="fs-page-subtitle">
          Configurable rule-based fraud thresholds, scoring weights, and database pool telemetry
        </p>
      </div>

      {/* System & Connection Pool Status */}
      {health && (
        <div className="fs-card p-4 sm:p-5 space-y-3">
          <div className="flex items-center gap-2">
            <Database className="h-4 w-4 text-cyan-400 shrink-0" />
            <h2 className="text-sm font-semibold text-white">Database Connection Pool &amp; Engine Health</h2>
          </div>
          <div className="grid grid-cols-1 xs:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
            <div className="rounded-lg bg-slate-950/70 border border-slate-800 p-3">
              <div className="text-slate-400">Database Dialect</div>
              <div className="mt-1 font-mono text-white font-semibold uppercase">
                {health.database?.pool?.dialect}
              </div>
            </div>
            <div className="rounded-lg bg-slate-950/70 border border-slate-800 p-3">
              <div className="text-slate-400">Pool Class</div>
              <div className="mt-1 font-mono text-cyan-300 font-semibold truncate">
                {health.database?.pool?.pool_class}
              </div>
            </div>
            <div className="rounded-lg bg-slate-950/70 border border-slate-800 p-3">
              <div className="text-slate-400">Pool Size / Checked Out</div>
              <div className="mt-1 font-mono text-white font-semibold">
                {health.database?.pool?.pool_size ?? "N/A"} / {health.database?.pool?.checked_out ?? 0}
              </div>
            </div>
            <div className="rounded-lg bg-slate-950/70 border border-slate-800 p-3">
              <div className="text-slate-400">Active ML Model</div>
              <div className="mt-1 font-mono text-emerald-300 font-semibold truncate">
                {health.ml_model?.active_version || "None"}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Configurable Fraud Rules */}
      <div className="fs-card overflow-hidden">
        <div className="px-4 sm:px-5 py-3.5 sm:py-4 border-b border-slate-800 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Sliders className="h-4 w-4 text-cyan-400 shrink-0" />
            <h2 className="text-sm font-semibold text-white">Configurable Fraud Detection Rules</h2>
          </div>
          {!isAdmin && (
            <span className="text-xs text-slate-400">Read-only (Administrator role required to edit)</span>
          )}
        </div>

        <div className="divide-y divide-slate-800/70">
          {rules.map((rule) => {
            const draft = edits[rule.id] || {
              threshold_value: rule.threshold_value,
              weight: rule.weight,
              is_enabled: rule.is_enabled,
            };
            return (
              <div key={rule.id} className="p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-12 gap-3 sm:gap-4 items-center">
                <div className="sm:col-span-2 lg:col-span-5 min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-medium text-white text-sm">{rule.name}</span>
                    <span className="font-mono text-[10px] text-cyan-400 bg-cyan-500/10 px-1.5 py-0.5 rounded">
                      {rule.rule_key}
                    </span>
                  </div>
                  <p className="text-xs text-slate-400 mt-1">{rule.description}</p>
                </div>

                <div className="lg:col-span-2">
                  <label className="block text-[10px] uppercase text-slate-400 mb-1">Threshold</label>
                  <input
                    type="number"
                    step="0.5"
                    disabled={!isAdmin}
                    value={draft.threshold_value}
                    onChange={(e) =>
                      setEdits({
                        ...edits,
                        [rule.id]: { ...draft, threshold_value: parseFloat(e.target.value) || 0 },
                      })
                    }
                    className="fs-input text-xs font-mono"
                  />
                </div>

                <div className="lg:col-span-2">
                  <label className="block text-[10px] uppercase text-slate-400 mb-1">Score Weight</label>
                  <input
                    type="number"
                    step="1"
                    min="0"
                    max="100"
                    disabled={!isAdmin}
                    value={draft.weight}
                    onChange={(e) =>
                      setEdits({
                        ...edits,
                        [rule.id]: { ...draft, weight: parseFloat(e.target.value) || 0 },
                      })
                    }
                    className="fs-input text-xs font-mono"
                  />
                </div>

                <div className="lg:col-span-2 flex items-center gap-2 pt-1 sm:pt-4 lg:pt-0">
                  <input
                    id={`rule-${rule.id}`}
                    type="checkbox"
                    disabled={!isAdmin}
                    checked={draft.is_enabled}
                    onChange={(e) =>
                      setEdits({
                        ...edits,
                        [rule.id]: { ...draft, is_enabled: e.target.checked },
                      })
                    }
                    className="h-4 w-4 rounded border-slate-600 bg-slate-900 text-cyan-500"
                  />
                  <label htmlFor={`rule-${rule.id}`} className="text-xs text-slate-200">
                    Enabled
                  </label>
                </div>

                <div className="lg:col-span-1 flex justify-end">
                  {isAdmin && (
                    <button
                      type="button"
                      disabled={savingId === rule.id}
                      onClick={() => handleSaveRule(rule.id)}
                      className="fs-btn-primary px-3 py-1.5 text-xs w-full sm:w-auto"
                    >
                      <Save className="h-3.5 w-3.5" />
                      {savingId === rule.id ? "..." : "Save"}
                    </button>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
