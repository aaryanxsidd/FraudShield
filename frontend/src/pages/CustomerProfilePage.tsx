import React, { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, CreditCard, Plus } from "lucide-react";
import { customersApi } from "../api/endpoints";
import { RiskBadge, StatusBadge } from "../components/Badges";
import { Pagination } from "../components/Pagination";
import { useAuth } from "../context/AuthContext";
import type { CustomerSummary, TransactionItem } from "../types";
import { formatCurrency, formatDateTime } from "../utils/format";

export const CustomerProfilePage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const { hasRole } = useAuth();
  const [summary, setSummary] = useState<CustomerSummary | null>(null);
  const [txs, setTxs] = useState<TransactionItem[]>([]);
  const [txPage, setTxPage] = useState(1);
  const [txTotal, setTxTotal] = useState(0);
  const [txPages, setTxPages] = useState(0);

  const [showAddAcc, setShowAddAcc] = useState(false);
  const [accType, setAccType] = useState("checking");
  const [initBal, setInitBal] = useState("5000.00");

  const loadData = useCallback(async () => {
    if (!id) return;
    const [sumRes, txRes] = await Promise.all([
      customersApi.get(id),
      customersApi.transactions(id, { page: txPage, page_size: 10 }),
    ]);
    setSummary(sumRes);
    setTxs(txRes.items);
    setTxTotal(txRes.total);
    setTxPages(txRes.total_pages);
  }, [id, txPage]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  if (!summary) {
    return <div className="text-sm text-slate-400 py-12 text-center">Loading customer profile...</div>;
  }

  const { customer } = summary;

  const handleRiskChange = async (risk_category: string) => {
    await customersApi.update(customer.id, { risk_category });
    await loadData();
  };

  const handleAccountStatus = async (accountId: string, status: string) => {
    await customersApi.updateAccount(accountId, status);
    await loadData();
  };

  const handleOpenAccount = async (e: React.FormEvent) => {
    e.preventDefault();
    await customersApi.createAccount({
      customer_id: customer.id,
      account_type: accType,
      currency: "USD",
      initial_balance: initBal,
    });
    setShowAddAcc(false);
    await loadData();
  };

  return (
    <div className="space-y-5 sm:space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 sm:gap-4">
        <div className="min-w-0">
          <Link to="/customers" className="inline-flex items-center gap-1.5 text-xs text-cyan-400 hover:text-cyan-300">
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Customer Directory
          </Link>
          <div className="mt-1 flex flex-wrap items-center gap-2.5">
            <h1 className="fs-page-title">{customer.full_name}</h1>
            <RiskBadge category={customer.risk_category} />
            <StatusBadge status={customer.account_status} />
          </div>
          <p className="text-xs text-slate-400 font-mono mt-0.5 break-all">
            {customer.customer_code} • {customer.email} • {customer.phone}
          </p>
        </div>

        {hasRole("admin", "fraud_analyst") && (
          <div className="w-full sm:w-44">
            <select
              value={customer.risk_category}
              onChange={(e) => handleRiskChange(e.target.value)}
              className="fs-input text-xs"
            >
              <option value="low">Risk: Low</option>
              <option value="medium">Risk: Medium</option>
              <option value="high">Risk: High</option>
              <option value="critical">Risk: Critical</option>
            </select>
          </div>
        )}
      </div>

      {/* Metrics */}
      <div className="grid grid-cols-1 xs:grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
        <div className="fs-card p-4">
          <p className="text-xs text-slate-400">Combined Balance</p>
          <p className="mt-1 text-lg sm:text-xl font-bold font-mono text-white break-words">
            {formatCurrency(summary.total_balance)}
          </p>
        </div>
        <div className="fs-card p-4">
          <p className="text-xs text-slate-400">Total Transactions</p>
          <p className="mt-1 text-lg sm:text-xl font-bold font-mono text-white">
            {summary.total_transactions}
          </p>
        </div>
        <div className="fs-card p-4">
          <p className="text-xs text-slate-400">High/Critical Flagged</p>
          <p className="mt-1 text-lg sm:text-xl font-bold font-mono text-rose-400">
            {summary.flagged_transactions}
          </p>
        </div>
        <div className="fs-card p-4">
          <p className="text-xs text-slate-400">Avg Transaction Value</p>
          <p className="mt-1 text-lg sm:text-xl font-bold font-mono text-cyan-300 break-words">
            {formatCurrency(summary.avg_transaction_amount)}
          </p>
        </div>
      </div>

      {/* Accounts Section */}
      <div className="fs-card p-4 sm:p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <CreditCard className="h-4 w-4 text-cyan-400" />
            <h2 className="text-sm font-semibold text-white">Bank Accounts</h2>
          </div>
          {hasRole("admin", "fraud_analyst") && (
            <button type="button" onClick={() => setShowAddAcc(!showAddAcc)} className="fs-btn-secondary text-xs">
              <Plus className="h-3.5 w-3.5" />
              Open Account
            </button>
          )}
        </div>

        {showAddAcc && (
          <form onSubmit={handleOpenAccount} className="rounded-lg bg-slate-950/70 border border-slate-800 p-4 grid grid-cols-1 sm:grid-cols-3 items-end gap-3">
            <div>
              <label className="block text-xs text-slate-400 mb-1">Account Type</label>
              <select value={accType} onChange={(e) => setAccType(e.target.value)} className="fs-input text-xs">
                <option value="checking">Checking</option>
                <option value="savings">Savings</option>
                <option value="credit">Credit</option>
                <option value="business">Business</option>
              </select>
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Initial Deposit</label>
              <input
                type="number"
                step="0.01"
                min="0"
                value={initBal}
                onChange={(e) => setInitBal(e.target.value)}
                className="fs-input text-xs"
              />
            </div>
            <button type="submit" className="fs-btn-primary text-xs w-full sm:w-auto">
              Create Account
            </button>
          </form>
        )}

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 sm:gap-4">
          {customer.accounts.map((acc) => (
            <div key={acc.id} className="rounded-lg bg-slate-950/70 border border-slate-800 p-4 space-y-2">
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-xs text-cyan-300 truncate">{acc.account_number}</span>
                <StatusBadge status={acc.status} />
              </div>
              <div className="text-lg sm:text-xl font-bold font-mono text-white break-words">
                {formatCurrency(acc.current_balance, acc.currency)}
              </div>
              <div className="flex items-center justify-between text-xs text-slate-400 pt-1">
                <span className="capitalize">{acc.account_type}</span>
                {hasRole("admin", "fraud_analyst") && (
                  <div className="flex gap-2">
                    {acc.status === "active" ? (
                      <button
                        type="button"
                        onClick={() => handleAccountStatus(acc.id, "frozen")}
                        className="text-sky-400 hover:underline"
                      >
                        Freeze
                      </button>
                    ) : (
                      <button
                        type="button"
                        onClick={() => handleAccountStatus(acc.id, "active")}
                        className="text-emerald-400 hover:underline"
                      >
                        Activate
                      </button>
                    )}
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Transaction History */}
      <div className="fs-card overflow-hidden">
        <div className="px-4 sm:px-5 py-3.5 sm:py-4 border-b border-slate-800">
          <h2 className="text-sm font-semibold text-white">Customer Transaction History</h2>
        </div>

        <div className="md:hidden divide-y divide-slate-800/70">
          {txs.map((t) => (
            <Link key={t.id} to={`/transactions/${t.id}`} className="block p-4 space-y-2 hover:bg-slate-800/30">
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-xs text-cyan-400">{t.transaction_ref}</span>
                <span className="font-mono text-sm font-semibold text-white">
                  {formatCurrency(t.amount, t.currency)}
                </span>
              </div>
              <div className="text-sm text-slate-200">{t.merchant}</div>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <RiskBadge category={t.risk_category} score={t.risk_score} />
                  <StatusBadge status={t.status} />
                </div>
                <span className="text-[11px] font-mono text-slate-400">{formatDateTime(t.timestamp)}</span>
              </div>
            </Link>
          ))}
        </div>

        <div className="hidden md:block overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-950/70 border-b border-slate-800 text-xs uppercase text-slate-400">
              <tr>
                <th className="px-4 py-3">Ref</th>
                <th className="px-4 py-3">Merchant</th>
                <th className="px-4 py-3">Amount</th>
                <th className="px-4 py-3">Risk</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Timestamp</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {txs.map((t) => (
                <tr key={t.id} className="hover:bg-slate-800/30">
                  <td className="px-4 py-3 font-mono text-xs whitespace-nowrap">
                    <Link to={`/transactions/${t.id}`} className="text-cyan-400 hover:underline">
                      {t.transaction_ref}
                    </Link>
                  </td>
                  <td className="px-4 py-3 text-slate-200">{t.merchant}</td>
                  <td className="px-4 py-3 font-mono text-white font-semibold whitespace-nowrap">
                    {formatCurrency(t.amount, t.currency)}
                  </td>
                  <td className="px-4 py-3 whitespace-nowrap">
                    <RiskBadge category={t.risk_category} score={t.risk_score} />
                  </td>
                  <td className="px-4 py-3 whitespace-nowrap">
                    <StatusBadge status={t.status} />
                  </td>
                  <td className="px-4 py-3 text-xs text-slate-400 font-mono whitespace-nowrap">
                    {formatDateTime(t.timestamp)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <Pagination page={txPage} totalPages={txPages} total={txTotal} onPageChange={setTxPage} />
      </div>
    </div>
  );
};
