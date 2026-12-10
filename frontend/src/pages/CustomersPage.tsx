import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Plus, Search, X } from "lucide-react";
import { customersApi } from "../api/endpoints";
import { RiskBadge, StatusBadge } from "../components/Badges";
import { Pagination } from "../components/Pagination";
import { useAuth } from "../context/AuthContext";
import type { Customer } from "../types";
import { formatCurrency, formatDateTime } from "../utils/format";

export const CustomersPage: React.FC = () => {
  const { hasRole } = useAuth();
  const [items, setItems] = useState<Customer[]>([]);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(0);
  const [page, setPage] = useState(1);

  const [search, setSearch] = useState("");
  const [riskCategory, setRiskCategory] = useState("");
  const [status, setStatus] = useState("");
  const [loading, setLoading] = useState(true);

  const [showCreate, setShowCreate] = useState(false);
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    phone: "",
    address: "",
    risk_category: "low",
  });
  const [formError, setFormError] = useState<string | null>(null);

  const loadCustomers = useCallback(async () => {
    setLoading(true);
    try {
      const res = await customersApi.list({
        search: search || undefined,
        risk_category: riskCategory || undefined,
        account_status: status || undefined,
        page,
        page_size: 12,
      });
      setItems(res.items);
      setTotal(res.total);
      setTotalPages(res.total_pages);
    } finally {
      setLoading(false);
    }
  }, [search, riskCategory, status, page]);

  useEffect(() => {
    loadCustomers();
  }, [loadCustomers]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);
    try {
      await customersApi.create(form);
      setShowCreate(false);
      setForm({ full_name: "", email: "", phone: "", address: "", risk_category: "low" });
      await loadCustomers();
    } catch (err: any) {
      setFormError(err?.response?.data?.detail || "Failed to create customer");
    }
  };

  return (
    <div className="space-y-5 sm:space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 sm:gap-4">
        <div>
          <h1 className="fs-page-title">Customer Management</h1>
          <p className="fs-page-subtitle">
            Banking client directory, KYC risk classification, and multi-account exposure
          </p>
        </div>

        {hasRole("admin", "fraud_analyst") && (
          <button type="button" onClick={() => setShowCreate(true)} className="fs-btn-primary text-xs self-start sm:self-auto">
            <Plus className="h-4 w-4 shrink-0" />
            New Customer
          </button>
        )}
      </div>

      <div className="fs-card p-3 sm:p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        <div className="relative sm:col-span-2">
          <Search className="h-4 w-4 text-slate-500 absolute left-3 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => {
              setPage(1);
              setSearch(e.target.value);
            }}
            placeholder="Search by name, code, email, or phone..."
            className="fs-input pl-9"
          />
        </div>
        <select
          value={riskCategory}
          onChange={(e) => {
            setPage(1);
            setRiskCategory(e.target.value);
          }}
          className="fs-input"
        >
          <option value="">All Risk Categories</option>
          <option value="low">Low</option>
          <option value="medium">Medium</option>
          <option value="high">High</option>
          <option value="critical">Critical</option>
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
          <option value="active">Active</option>
          <option value="suspended">Suspended</option>
          <option value="closed">Closed</option>
        </select>
      </div>

      <div className="fs-card overflow-hidden">
        {/* Mobile Card View (< md) */}
        <div className="md:hidden divide-y divide-slate-800/70">
          {loading ? (
            <div className="p-8 text-center text-sm text-slate-400">Loading customers...</div>
          ) : items.length === 0 ? (
            <div className="p-8 text-center text-sm text-slate-400">No customers found.</div>
          ) : (
            items.map((c) => {
              const totalBal = c.accounts.reduce(
                (acc, a) => acc + parseFloat(a.current_balance || "0"),
                0
              );
              return (
                <Link
                  key={c.id}
                  to={`/customers/${c.id}`}
                  className="block p-4 space-y-2 hover:bg-slate-800/30 transition"
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      <div className="font-medium text-cyan-400 truncate">{c.full_name}</div>
                      <div className="font-mono text-xs text-slate-400">{c.customer_code}</div>
                    </div>
                    <span className="font-mono text-sm font-semibold text-white shrink-0">
                      {formatCurrency(totalBal)}
                    </span>
                  </div>
                  <div className="text-xs text-slate-300 truncate">{c.email} • {c.phone}</div>
                  <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                    <div className="flex items-center gap-2">
                      <RiskBadge category={c.risk_category} />
                      <StatusBadge status={c.account_status} />
                    </div>
                    <span className="text-[11px] font-mono text-slate-400">
                      {c.accounts.length} acct{c.accounts.length === 1 ? "" : "s"}
                    </span>
                  </div>
                </Link>
              );
            })
          )}
        </div>

        {/* Desktop Table View (md+) */}
        <div className="hidden md:block overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-950/70 border-b border-slate-800 text-xs uppercase tracking-wider text-slate-400">
              <tr>
                <th className="px-4 py-3">Customer</th>
                <th className="px-4 py-3">Contact</th>
                <th className="px-4 py-3">Accounts</th>
                <th className="px-4 py-3">Total Balance</th>
                <th className="px-4 py-3">Risk Category</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Registered</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {loading ? (
                <tr>
                  <td colSpan={7} className="px-4 py-10 text-center text-slate-400">
                    Loading customers...
                  </td>
                </tr>
              ) : items.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-4 py-10 text-center text-slate-400">
                    No customers found.
                  </td>
                </tr>
              ) : (
                items.map((c) => {
                  const totalBal = c.accounts.reduce(
                    (acc, a) => acc + parseFloat(a.current_balance || "0"),
                    0
                  );
                  return (
                    <tr key={c.id} className="hover:bg-slate-800/30 transition">
                      <td className="px-4 py-3">
                        <Link
                          to={`/customers/${c.id}`}
                          className="font-medium text-cyan-400 hover:text-cyan-300"
                        >
                          {c.full_name}
                        </Link>
                        <div className="font-mono text-xs text-slate-400">{c.customer_code}</div>
                      </td>
                      <td className="px-4 py-3 text-xs">
                        <div className="text-slate-200">{c.email}</div>
                        <div className="text-slate-400">{c.phone}</div>
                      </td>
                      <td className="px-4 py-3 font-mono text-xs text-slate-300 whitespace-nowrap">
                        {c.accounts.length} account{c.accounts.length === 1 ? "" : "s"}
                      </td>
                      <td className="px-4 py-3 font-mono font-semibold text-white whitespace-nowrap">
                        {formatCurrency(totalBal)}
                      </td>
                      <td className="px-4 py-3 whitespace-nowrap">
                        <RiskBadge category={c.risk_category} />
                      </td>
                      <td className="px-4 py-3 whitespace-nowrap">
                        <StatusBadge status={c.account_status} />
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-400 font-mono whitespace-nowrap">
                        {formatDateTime(c.registration_date)}
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
        <Pagination page={page} totalPages={totalPages} total={total} onPageChange={setPage} />
      </div>

      {showCreate && (
        <div className="fixed inset-0 z-50 bg-black/70 flex items-center justify-center p-3 sm:p-4">
          <div className="fs-card w-full max-w-md p-4 sm:p-6 space-y-4 max-h-[92vh] overflow-y-auto">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold text-white">Onboard Banking Customer</h2>
              <button type="button" onClick={() => setShowCreate(false)} className="text-slate-400 hover:text-white p-1">
                <X className="h-5 w-5" />
              </button>
            </div>
            {formError && (
              <div className="rounded-lg bg-rose-500/15 border border-rose-500/30 p-3 text-xs text-rose-300">
                {formError}
              </div>
            )}
            <form onSubmit={handleCreate} className="space-y-3">
              <div>
                <label className="block text-xs text-slate-300 mb-1">Full Name</label>
                <input
                  type="text"
                  required
                  value={form.full_name}
                  onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                  className="fs-input"
                />
              </div>
              <div>
                <label className="block text-xs text-slate-300 mb-1">Email</label>
                <input
                  type="email"
                  required
                  value={form.email}
                  onChange={(e) => setForm({ ...form, email: e.target.value })}
                  className="fs-input"
                />
              </div>
              <div>
                <label className="block text-xs text-slate-300 mb-1">Phone</label>
                <input
                  type="text"
                  required
                  value={form.phone}
                  onChange={(e) => setForm({ ...form, phone: e.target.value })}
                  className="fs-input"
                />
              </div>
              <div>
                <label className="block text-xs text-slate-300 mb-1">Address</label>
                <input
                  type="text"
                  required
                  value={form.address}
                  onChange={(e) => setForm({ ...form, address: e.target.value })}
                  className="fs-input"
                />
              </div>
              <div>
                <label className="block text-xs text-slate-300 mb-1">Initial Risk Category</label>
                <select
                  value={form.risk_category}
                  onChange={(e) => setForm({ ...form, risk_category: e.target.value })}
                  className="fs-input"
                >
                  <option value="low">Low</option>
                  <option value="medium">Medium</option>
                  <option value="high">High</option>
                  <option value="critical">Critical</option>
                </select>
              </div>
              <div className="flex flex-col-reverse sm:flex-row justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowCreate(false)} className="fs-btn-secondary">
                  Cancel
                </button>
                <button type="submit" className="fs-btn-primary">
                  Create Customer
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
