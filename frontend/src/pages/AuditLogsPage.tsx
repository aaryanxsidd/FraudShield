import React, { useCallback, useEffect, useState } from "react";
import { Search } from "lucide-react";
import { auditApi } from "../api/endpoints";
import { Pagination } from "../components/Pagination";
import type { AuditLogItem } from "../types";
import { formatDateTime } from "../utils/format";

export const AuditLogsPage: React.FC = () => {
  const [items, setItems] = useState<AuditLogItem[]>([]);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(0);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [entityType, setEntityType] = useState("");

  const loadLogs = useCallback(async () => {
    const res = await auditApi.list({
      search: search || undefined,
      entity_type: entityType || undefined,
      page,
      page_size: 20,
    });
    setItems(res.items);
    setTotal(res.total);
    setTotalPages(res.total_pages);
  }, [search, entityType, page]);

  useEffect(() => {
    loadLogs();
  }, [loadLogs]);

  return (
    <div className="space-y-5 sm:space-y-6">
      <div>
        <h1 className="fs-page-title">Audit Logs</h1>
        <p className="fs-page-subtitle">
          Immutable compliance ledger of authentication, fraud policy changes, and case dispositions
        </p>
      </div>

      <div className="fs-card p-3 sm:p-4 grid grid-cols-1 sm:grid-cols-3 gap-3">
        <div className="relative sm:col-span-2">
          <Search className="h-4 w-4 text-slate-500 absolute left-3 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => {
              setPage(1);
              setSearch(e.target.value);
            }}
            placeholder="Search action, entity ID, or IP address..."
            className="fs-input pl-9"
          />
        </div>
        <select
          value={entityType}
          onChange={(e) => {
            setPage(1);
            setEntityType(e.target.value);
          }}
          className="fs-input"
        >
          <option value="">All Entities</option>
          <option value="user">User</option>
          <option value="customer">Customer</option>
          <option value="account">Account</option>
          <option value="transaction">Transaction</option>
          <option value="investigation">Investigation</option>
          <option value="fraud_rule">Fraud Rule</option>
          <option value="model_version">ML Model</option>
        </select>
      </div>

      <div className="fs-card overflow-hidden">
        {/* Mobile Card View (< md) */}
        <div className="md:hidden divide-y divide-slate-800/70">
          {items.map((row) => (
            <div key={row.id} className="p-4 space-y-2 text-xs">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-mono font-semibold text-cyan-300">{row.action}</span>
                <span className="font-mono text-slate-400">{formatDateTime(row.created_at)}</span>
              </div>
              <div className="flex flex-wrap items-center justify-between gap-2 text-slate-300">
                <span className="truncate">{row.user_email}</span>
                <span className="font-mono text-slate-400">{row.ip_address}</span>
              </div>
              <div className="text-slate-400 break-all bg-slate-950/70 rounded p-2 font-mono text-[11px]">
                <span className="uppercase text-slate-300 mr-1.5">[{row.entity_type}]</span>
                {JSON.stringify(row.details)}
              </div>
            </div>
          ))}
        </div>

        {/* Desktop Table View (md+) */}
        <div className="hidden md:block overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-950/70 border-b border-slate-800 uppercase text-slate-400">
              <tr>
                <th className="px-4 py-3">Timestamp</th>
                <th className="px-4 py-3">Actor</th>
                <th className="px-4 py-3">Action</th>
                <th className="px-4 py-3">Entity</th>
                <th className="px-4 py-3">Details</th>
                <th className="px-4 py-3">IP</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {items.map((row) => (
                <tr key={row.id} className="hover:bg-slate-800/30">
                  <td className="px-4 py-3 font-mono text-slate-400 whitespace-nowrap">
                    {formatDateTime(row.created_at)}
                  </td>
                  <td className="px-4 py-3 text-slate-200">{row.user_email}</td>
                  <td className="px-4 py-3 font-mono font-semibold text-cyan-300 whitespace-nowrap">{row.action}</td>
                  <td className="px-4 py-3 text-slate-300 whitespace-nowrap">
                    <span className="uppercase text-[10px] bg-slate-800 px-1.5 py-0.5 rounded mr-1.5">
                      {row.entity_type}
                    </span>
                    <span className="font-mono text-slate-400">{row.entity_id.slice(0, 8)}</span>
                  </td>
                  <td className="px-4 py-3 font-mono text-slate-400 max-w-xs truncate">
                    {JSON.stringify(row.details)}
                  </td>
                  <td className="px-4 py-3 font-mono text-slate-400 whitespace-nowrap">{row.ip_address}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <Pagination page={page} totalPages={totalPages} total={total} onPageChange={setPage} />
      </div>
    </div>
  );
};
