import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowUpDown, Play, Plus, Search, X } from "lucide-react";
import { customersApi, transactionsApi } from "../api/endpoints";
import { RiskBadge, StatusBadge } from "../components/Badges";
import { Pagination } from "../components/Pagination";
import { useAuth } from "../context/AuthContext";
import { useStream } from "../context/StreamContext";
import type { Customer, TransactionItem } from "../types";
import { formatCurrency, formatDateTime } from "../utils/format";

export const TransactionMonitoringPage: React.FC = () => {
  const { hasRole } = useAuth();
  const { latestEvent } = useStream();
  const [items, setItems] = useState<TransactionItem[]>([]);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(0);
  const [page, setPage] = useState(1);

  const [search, setSearch] = useState("");
  const [txType, setTxType] = useState("");
  const [status, setStatus] = useState("");
  const [riskCategory, setRiskCategory] = useState("");
  const [sortBy, setSortBy] = useState("timestamp");
  const [sortDir, setSortDir] = useState<"asc" | "desc">("desc");
  const [loading, setLoading] = useState(true);

  const [showCreate, setShowCreate] = useState(false);
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [form, setForm] = useState({
    customer_id: "",
    account_id: "",
    amount: "450.00",
    transaction_type: "card_payment",
    merchant: "Amazon Marketplace",
    merchant_category: "retail",
    location_country: "US",
    location_city: "New York",
    device_info: "Web Banking Chrome/130",
    ip_address: "198.51.100.42",
    simulate_failure: false,
  });
  const [formError, setFormError] = useState<string | null>(null);

  const loadTransactions = useCallback(async () => {
    setLoading(true);
    try {
      const res = await transactionsApi.list({
        search: search || undefined,
        transaction_type: txType || undefined,
        status: status || undefined,
        risk_category: riskCategory || undefined,
        sort_by: sortBy,
        sort_dir: sortDir,
        page,
        page_size: 15,
      });
      setItems(res.items);
      setTotal(res.total);
      setTotalPages(res.total_pages);
    } finally {
      setLoading(false);
    }
  }, [search, txType, status, riskCategory, sortBy, sortDir, page]);

  useEffect(() => {
    loadTransactions();
  }, [loadTransactions]);

  useEffect(() => {
    if (latestEvent?.event === "transaction_created") {
      loadTransactions();
    }
  }, [latestEvent, loadTransactions]);

  const openCreateModal = async () => {
    setShowCreate(true);
    setFormError(null);
    const res = await customersApi.list({ page: 1, page_size: 50, account_status: "active" });
    setCustomers(res.items);
    if (res.items.length > 0 && res.items[0].accounts.length > 0) {
      setForm((f) => ({
        ...f,
        customer_id: res.items[0].id,
        account_id: res.items[0].accounts[0].id,
      }));
    }
  };

  const selectedCustomer = customers.find((c) => c.id === form.customer_id);

  const handleCreateSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);
    try {
      await transactionsApi.create(form);
      setShowCreate(false);
      await loadTransactions();
    } catch (err: any) {
      setFormError(err?.response?.data?.detail || "Failed to process transaction");
    }
  };

  const toggleSort = (col: string) => {
    if (sortBy === col) {
      setSortDir((d) => (d === "desc" ? "asc" : "desc"));
    } else {
      setSortBy(col);
      setSortDir("desc");
    }
  };

  return (
    <div className="space-y-5 sm:space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 sm:gap-4">
        <div className="min-w-0">
          <h1 className="fs-page-title">Transaction Monitoring</h1>
          <p className="fs-page-subtitle">
            Real-time payment ledger with hybrid rule-based &amp; ML fraud risk scoring
          </p>
        </div>

        {hasRole("admin", "fraud_analyst") && (
          <div className="grid grid-cols-2 sm:flex items-center gap-2 w-full sm:w-auto">
            <button
              type="button"
              onClick={async () => {
                await transactionsApi.simulate("random");
                await loadTransactions();
              }}
              className="fs-btn-secondary text-xs"
            >
              <Play className="h-3.5 w-3.5 text-cyan-400 shrink-0" />
              Simulate Tx
            </button>
            <button type="button" onClick={openCreateModal} className="fs-btn-primary text-xs">
              <Plus className="h-4 w-4 shrink-0" />
              New Transaction
            </button>
          </div>
        )}
      </div>

      {/* Filters */}
      <div className="fs-card p-3 sm:p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
        <div className="relative sm:col-span-2">
          <Search className="h-4 w-4 text-slate-500 absolute left-3 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => {
              setPage(1);
              setSearch(e.target.value);
            }}
            placeholder="Search ref, merchant, city, IP, customer..."
            className="fs-input pl-9"
          />
        </div>
        <select
          value={txType}
          onChange={(e) => {
            setPage(1);
            setTxType(e.target.value);
          }}
          className="fs-input"
        >
          <option value="">All Types</option>
          <option value="card_payment">Card Payment</option>
          <option value="bank_transfer">Bank Transfer</option>
          <option value="withdrawal">Withdrawal</option>
          <option value="deposit">Deposit</option>
        </select>
        <select
          value={status}
          onChange={(e) => {
            setPage(1);
            setStatus(e.target.value);
          }}
          className="fs-input"
        >
          <option value="">All Statuses</option>
          <option value="completed">Completed</option>
          <option value="flagged">Flagged</option>
          <option value="failed">Failed</option>
          <option value="blocked">Blocked</option>
        </select>
        <select
          value={riskCategory}
          onChange={(e) => {
            setPage(1);
            setRiskCategory(e.target.value);
          }}
          className="fs-input"
        >
          <option value="">All Risk Tiers</option>
          <option value="low">Low</option>
          <option value="medium">Medium</option>
          <option value="high">High</option>
          <option value="critical">Critical</option>
        </select>
      </div>

      {/* Responsive Container: Mobile Cards + Desktop Table */}
      <div className="fs-card overflow-hidden">
        {/* Mobile Card View (< md) */}
        <div className="md:hidden divide-y divide-slate-800/70">
          {loading ? (
            <div className="p-8 text-center text-sm text-slate-400">Loading transactions...</div>
          ) : items.length === 0 ? (
            <div className="p-8 text-center text-sm text-slate-400">
              No transactions match your active filters.
            </div>
          ) : (
            items.map((tx) => (
              <Link
                key={tx.id}
                to={`/transactions/${tx.id}`}
                className="block p-4 space-y-2.5 hover:bg-slate-800/30 transition"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-xs text-cyan-400 font-semibold">
                    {tx.transaction_ref}
                  </span>
                  <span className="font-mono text-sm font-bold text-white">
                    {formatCurrency(tx.amount, tx.currency)}
                  </span>
                </div>
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <div className="text-sm font-medium text-white truncate">{tx.merchant}</div>
                    <div className="text-xs text-slate-400 truncate">
                      {tx.customer_name} • {tx.location_city}, {tx.location_country}
                    </div>
                  </div>
                  <StatusBadge status={tx.status} />
                </div>
                <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                  <RiskBadge category={tx.risk_category} score={tx.risk_score} />
                  <span className="text-[11px] font-mono text-slate-400">
                    {formatDateTime(tx.timestamp)}
                  </span>
                </div>
              </Link>
            ))
          )}
        </div>

        {/* Desktop / Tablet Table View (md+) */}
        <div className="hidden md:block overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-950/70 border-b border-slate-800 text-xs uppercase tracking-wider text-slate-400">
              <tr>
                <th className="px-4 py-3">Reference</th>
                <th className="px-4 py-3">Customer / Merchant</th>
                <th className="px-4 py-3">Type</th>
                <th className="px-4 py-3">
                  <button type="button" onClick={() => toggleSort("amount")} className="inline-flex items-center gap-1 hover:text-white">
                    Amount <ArrowUpDown className="h-3 w-3" />
                  </button>
                </th>
                <th className="px-4 py-3">Location</th>
                <th className="px-4 py-3">
                  <button type="button" onClick={() => toggleSort("risk_score")} className="inline-flex items-center gap-1 hover:text-white">
                    Risk Score <ArrowUpDown className="h-3 w-3" />
                  </button>
                </th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">
                  <button type="button" onClick={() => toggleSort("timestamp")} className="inline-flex items-center gap-1 hover:text-white">
                    Timestamp <ArrowUpDown className="h-3 w-3" />
                  </button>
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {loading ? (
                <tr>
                  <td colSpan={8} className="px-4 py-10 text-center text-slate-400">
                    Loading transactions...
                  </td>
                </tr>
              ) : items.length === 0 ? (
                <tr>
                  <td colSpan={8} className="px-4 py-10 text-center text-slate-400">
                    No transactions match your active filters.
                  </td>
                </tr>
              ) : (
                items.map((tx) => (
                  <tr key={tx.id} className="hover:bg-slate-800/30 transition">
                    <td className="px-4 py-3 font-mono text-xs whitespace-nowrap">
                      <Link to={`/transactions/${tx.id}`} className="text-cyan-400 hover:text-cyan-300 font-medium">
                        {tx.transaction_ref}
                      </Link>
                    </td>
                    <td className="px-4 py-3">
                      <div className="font-medium text-white">{tx.merchant}</div>
                      <div className="text-xs text-slate-400">
                        <Link to={`/customers/${tx.customer_id}`} className="hover:text-cyan-300">
                          {tx.customer_name}
                        </Link>{" "}
                        • {tx.account_number}
                      </div>
                    </td>
                    <td className="px-4 py-3 text-xs capitalize text-slate-300 whitespace-nowrap">
                      {tx.transaction_type.replace("_", " ")}
                    </td>
                    <td className="px-4 py-3 font-mono font-semibold text-white whitespace-nowrap">
                      {formatCurrency(tx.amount, tx.currency)}
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-300 whitespace-nowrap">
                      {tx.location_city}, {tx.location_country}
                    </td>
                    <td className="px-4 py-3 whitespace-nowrap">
                      <RiskBadge category={tx.risk_category} score={tx.risk_score} />
                    </td>
                    <td className="px-4 py-3 whitespace-nowrap">
                      <StatusBadge status={tx.status} />
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-400 font-mono whitespace-nowrap">
                      {formatDateTime(tx.timestamp)}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
        <Pagination page={page} totalPages={totalPages} total={total} onPageChange={setPage} />
      </div>

      {/* Create Transaction Modal */}
      {showCreate && (
        <div className="fixed inset-0 z-50 bg-black/70 flex items-center justify-center p-3 sm:p-4">
          <div className="fs-card w-full max-w-lg p-4 sm:p-6 space-y-4 max-h-[92vh] overflow-y-auto">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold text-white">Submit New Transaction</h2>
              <button type="button" onClick={() => setShowCreate(false)} className="text-slate-400 hover:text-white p-1">
                <X className="h-5 w-5" />
              </button>
            </div>
            {formError && (
              <div className="rounded-lg bg-rose-500/15 border border-rose-500/30 p-3 text-xs text-rose-300">
                {formError}
              </div>
            )}
            <form onSubmit={handleCreateSubmit} className="space-y-3">
              <div>
                <label className="block text-xs text-slate-300 mb-1">Customer</label>
                <select
                  value={form.customer_id}
                  onChange={(e) => {
                    const cust = customers.find((c) => c.id === e.target.value);
                    setForm({
                      ...form,
                      customer_id: e.target.value,
                      account_id: cust?.accounts[0]?.id || "",
                    });
                  }}
                  className="fs-input"
                  required
                >
                  {customers.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.full_name} ({c.customer_code})
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs text-slate-300 mb-1">Account</label>
                <select
                  value={form.account_id}
                  onChange={(e) => setForm({ ...form, account_id: e.target.value })}
                  className="fs-input"
                  required
                >
                  {(selectedCustomer?.accounts || []).map((a) => (
                    <option key={a.id} value={a.id}>
                      {a.account_number} ({a.account_type}) — {formatCurrency(a.current_balance)}
                    </option>
                  ))}
                </select>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs text-slate-300 mb-1">Amount (USD)</label>
                  <input
                    type="number"
                    step="0.01"
                    min="1"
                    required
                    value={form.amount}
                    onChange={(e) => setForm({ ...form, amount: e.target.value })}
                    className="fs-input"
                  />
                </div>
                <div>
                  <label className="block text-xs text-slate-300 mb-1">Type</label>
                  <select
                    value={form.transaction_type}
                    onChange={(e) => setForm({ ...form, transaction_type: e.target.value })}
                    className="fs-input"
                  >
                    <option value="card_payment">Card Payment</option>
                    <option value="bank_transfer">Bank Transfer</option>
                    <option value="withdrawal">Withdrawal</option>
                    <option value="deposit">Deposit</option>
                  </select>
                </div>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs text-slate-300 mb-1">Merchant</label>
                  <input
                    type="text"
                    required
                    value={form.merchant}
                    onChange={(e) => setForm({ ...form, merchant: e.target.value })}
                    className="fs-input"
                  />
                </div>
                <div>
                  <label className="block text-xs text-slate-300 mb-1">Category</label>
                  <select
                    value={form.merchant_category}
                    onChange={(e) => setForm({ ...form, merchant_category: e.target.value })}
                    className="fs-input"
                  >
                    <option value="retail">Retail</option>
                    <option value="groceries">Groceries</option>
                    <option value="travel">Travel</option>
                    <option value="crypto">Crypto (High Risk)</option>
                    <option value="wire_transfer">Wire Transfer (High Risk)</option>
                    <option value="gambling">Gambling (High Risk)</option>
                  </select>
                </div>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs text-slate-300 mb-1">Country Code</label>
                  <input
                    type="text"
                    required
                    maxLength={4}
                    value={form.location_country}
                    onChange={(e) => setForm({ ...form, location_country: e.target.value })}
                    className="fs-input"
                  />
                </div>
                <div>
                  <label className="block text-xs text-slate-300 mb-1">City</label>
                  <input
                    type="text"
                    required
                    value={form.location_city}
                    onChange={(e) => setForm({ ...form, location_city: e.target.value })}
                    className="fs-input"
                  />
                </div>
              </div>
              <div className="flex flex-col-reverse sm:flex-row justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowCreate(false)} className="fs-btn-secondary">
                  Cancel
                </button>
                <button type="submit" className="fs-btn-primary">
                  Process &amp; Score
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
