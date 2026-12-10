import React, { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, MessageSquarePlus, ShieldAlert, UserCheck } from "lucide-react";
import { investigationsApi, transactionsApi, usersApi } from "../api/endpoints";
import { RiskBadge, StatusBadge } from "../components/Badges";
import { Pagination } from "../components/Pagination";
import { useAuth } from "../context/AuthContext";
import { useStream } from "../context/StreamContext";
import type { InvestigationDetail, InvestigationItem, TransactionDetail, User } from "../types";
import { formatCurrency, formatDateTime } from "../utils/format";

export const InvestigationsPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { hasRole } = useAuth();
  const { latestEvent } = useStream();

  const [items, setItems] = useState<InvestigationItem[]>([]);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(0);
  const [page, setPage] = useState(1);
  const [statusFilter, setStatusFilter] = useState("");
  const [priorityFilter, setPriorityFilter] = useState("");

  const [selectedDetail, setSelectedDetail] = useState<InvestigationDetail | null>(null);
  const [txDetail, setTxDetail] = useState<TransactionDetail | null>(null);
  const [analysts, setAnalysts] = useState<User[]>([]);
  const [noteText, setNoteText] = useState("");
  const [resolutionSummary, setResolutionSummary] = useState("");
  const [nextStatus, setNextStatus] = useState("under_investigation");
  // Mobile/Tablet (< xl) focus toggle between Queue and Case Detail
  const [mobilePanel, setMobilePanel] = useState<"queue" | "detail">(id ? "detail" : "queue");

  const loadQueue = useCallback(async () => {
    const res = await investigationsApi.list({
      status: statusFilter || undefined,
      priority: priorityFilter || undefined,
      page,
      page_size: 12,
    });
    setItems(res.items);
    setTotal(res.total);
    setTotalPages(res.total_pages);
  }, [statusFilter, priorityFilter, page]);

  const loadCase = useCallback(async (caseId: string) => {
    const d = await investigationsApi.get(caseId);
    setSelectedDetail(d);
    setNextStatus(d.case.status);
    setResolutionSummary(d.resolution_summary || "");
    const td = await transactionsApi.get(d.case.transaction_id);
    setTxDetail(td);
  }, []);

  useEffect(() => {
    loadQueue();
  }, [loadQueue]);

  useEffect(() => {
    if (hasRole("admin", "fraud_analyst")) {
      usersApi.list({ page: 1, page_size: 50 }).then((r) => {
        setAnalysts(r.items.filter((u) => u.role.name !== "viewer" && u.is_active));
      });
    }
  }, [hasRole]);

  useEffect(() => {
    if (id) {
      setMobilePanel("detail");
      loadCase(id);
    } else if (items.length > 0 && !selectedDetail) {
      loadCase(items[0].id);
    }
  }, [id, items, selectedDetail, loadCase]);

  useEffect(() => {
    if (latestEvent?.event?.startsWith("investigation")) {
      loadQueue();
      if (selectedDetail) loadCase(selectedDetail.case.id);
    }
  }, [latestEvent, loadQueue, loadCase, selectedDetail]);

  const handleAssign = async (analystId: string) => {
    if (!selectedDetail) return;
    await investigationsApi.assign(selectedDetail.case.id, analystId || null);
    await loadQueue();
    await loadCase(selectedDetail.case.id);
  };

  const handleStatusSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedDetail) return;
    await investigationsApi.updateStatus(selectedDetail.case.id, nextStatus, resolutionSummary || undefined);
    await loadQueue();
    await loadCase(selectedDetail.case.id);
  };

  const handleAddNote = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedDetail || !noteText.trim()) return;
    await investigationsApi.addNote(selectedDetail.case.id, noteText.trim());
    setNoteText("");
    await loadCase(selectedDetail.case.id);
  };

  return (
    <div className="space-y-5 sm:space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="fs-page-title">Fraud Investigation Workbench</h1>
          <p className="fs-page-subtitle">
            Risk-prioritized suspicious transaction queue, analyst assignment, and full audit timeline
          </p>
        </div>

        {/* Mobile/Tablet switcher (< xl) */}
        <div className="xl:hidden grid grid-cols-2 rounded-lg bg-slate-950 p-1 border border-slate-800 w-full sm:w-64">
          <button
            type="button"
            onClick={() => setMobilePanel("queue")}
            className={`rounded-md py-1.5 text-xs font-medium transition ${
              mobilePanel === "queue" ? "bg-cyan-600 text-white" : "text-slate-400 hover:text-white"
            }`}
          >
            Case Queue ({total})
          </button>
          <button
            type="button"
            onClick={() => setMobilePanel("detail")}
            className={`rounded-md py-1.5 text-xs font-medium transition ${
              mobilePanel === "detail" ? "bg-cyan-600 text-white" : "text-slate-400 hover:text-white"
            }`}
          >
            Case Workbench
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-4 sm:gap-6">
        {/* Left Queue */}
        <div
          className={`xl:col-span-5 fs-card overflow-hidden flex-col ${
            mobilePanel === "queue" ? "flex" : "hidden xl:flex"
          }`}
        >
          <div className="p-3 sm:p-4 border-b border-slate-800 grid grid-cols-1 xs:grid-cols-2 gap-2">
            <select
              value={statusFilter}
              onChange={(e) => {
                setPage(1);
                setStatusFilter(e.target.value);
              }}
              className="fs-input text-xs"
            >
              <option value="">All Statuses</option>
              <option value="open">Open</option>
              <option value="under_investigation">Under Investigation</option>
              <option value="confirmed_fraud">Confirmed Fraud</option>
              <option value="false_positive">False Positive</option>
              <option value="resolved">Resolved</option>
            </select>
            <select
              value={priorityFilter}
              onChange={(e) => {
                setPage(1);
                setPriorityFilter(e.target.value);
              }}
              className="fs-input text-xs"
            >
              <option value="">All Priorities</option>
              <option value="critical">Critical</option>
              <option value="high">High</option>
              <option value="medium">Medium</option>
            </select>
          </div>

          <div className="divide-y divide-slate-800/70 flex-1">
            {items.length === 0 ? (
              <p className="p-8 text-xs text-slate-400 text-center">No investigation cases found.</p>
            ) : (
              items.map((inv) => {
                const active = selectedDetail?.case.id === inv.id;
                return (
                  <button
                    key={inv.id}
                    type="button"
                    onClick={() => {
                      setMobilePanel("detail");
                      navigate(`/investigations/${inv.id}`);
                      loadCase(inv.id);
                    }}
                    className={`w-full text-left p-3.5 sm:p-4 transition hover:bg-slate-800/40 ${
                      active ? "bg-cyan-500/10 border-l-2 border-cyan-400" : ""
                    }`}
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="font-mono text-xs font-semibold text-cyan-300">
                        {inv.case_number}
                      </span>
                      <RiskBadge category={inv.priority} score={inv.risk_score} />
                    </div>
                    <div className="mt-1.5 flex items-center justify-between gap-2 text-sm">
                      <span className="font-medium text-white truncate">{inv.customer_name}</span>
                      <span className="font-mono text-slate-200 font-semibold shrink-0">
                        {formatCurrency(inv.amount)}
                      </span>
                    </div>
                    <div className="mt-2 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-400">
                      <StatusBadge status={inv.status} />
                      <span className="truncate">{inv.assigned_analyst_name || "Unassigned"}</span>
                    </div>
                  </button>
                );
              })
            )}
          </div>
          <Pagination page={page} totalPages={totalPages} total={total} onPageChange={setPage} />
        </div>

        {/* Right Case Detail Workbench */}
        <div
          className={`xl:col-span-7 space-y-4 sm:space-y-5 ${
            mobilePanel === "detail" ? "block" : "hidden xl:block"
          }`}
        >
          <button
            type="button"
            onClick={() => setMobilePanel("queue")}
            className="xl:hidden inline-flex items-center gap-1.5 text-xs text-cyan-400 hover:text-cyan-300"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Investigation Queue
          </button>

          {!selectedDetail ? (
            <div className="fs-card p-8 sm:p-10 text-center text-sm text-slate-400">
              Select a case from the queue to inspect evidence and manage workflow.
            </div>
          ) : (
            <>
              <div className="fs-card p-4 sm:p-5 space-y-4">
                <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <ShieldAlert className="h-5 w-5 text-orange-400 shrink-0" />
                      <h2 className="text-base sm:text-lg font-bold text-white font-mono">
                        {selectedDetail.case.case_number}
                      </h2>
                      <StatusBadge status={selectedDetail.case.status} />
                    </div>
                    <p className="mt-1 text-xs text-slate-400 break-words">
                      Tx{" "}
                      <Link
                        to={`/transactions/${selectedDetail.case.transaction_id}`}
                        className="text-cyan-400 hover:underline font-mono"
                      >
                        {selectedDetail.case.transaction_ref}
                      </Link>{" "}
                      • Customer{" "}
                      <Link
                        to={`/customers/${selectedDetail.case.customer_id}`}
                        className="text-cyan-400 hover:underline"
                      >
                        {selectedDetail.case.customer_name}
                      </Link>
                    </p>
                  </div>
                  <div className="shrink-0">
                    <RiskBadge category={selectedDetail.case.priority} score={selectedDetail.case.risk_score} />
                  </div>
                </div>

                {/* Detection Reasons Preview */}
                {txDetail?.fraud_prediction && (
                  <div className="rounded-lg bg-slate-950/70 border border-slate-800 p-3 sm:p-3.5 space-y-2">
                    <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                      Triggered Signals
                    </div>
                    {txDetail.fraud_prediction.detection_reasons.map((r, idx) => (
                      <div key={idx} className="text-xs text-slate-200 flex flex-col sm:flex-row sm:items-start gap-1 sm:gap-2">
                        <span className="font-mono text-cyan-400 shrink-0">[{r.code}]</span>
                        <span>{r.description}</span>
                      </div>
                    ))}
                  </div>
                )}

                {hasRole("admin", "fraud_analyst") && (
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2 border-t border-slate-800">
                    <div>
                      <label className="block text-xs text-slate-400 mb-1.5 flex items-center gap-1.5">
                        <UserCheck className="h-3.5 w-3.5" /> Assigned Analyst
                      </label>
                      <select
                        value={selectedDetail.case.assigned_analyst_id || ""}
                        onChange={(e) => handleAssign(e.target.value)}
                        className="fs-input text-xs"
                      >
                        <option value="">Unassigned</option>
                        {analysts.map((a) => (
                          <option key={a.id} value={a.id}>
                            {a.full_name} ({a.role.name.replace("_", " ")})
                          </option>
                        ))}
                      </select>
                    </div>

                    <form onSubmit={handleStatusSave} className="space-y-2">
                      <label className="block text-xs text-slate-400">Case Disposition</label>
                      <div className="flex flex-col xs:flex-row gap-2">
                        <select
                          value={nextStatus}
                          onChange={(e) => setNextStatus(e.target.value)}
                          className="fs-input text-xs"
                        >
                          <option value="open">Open</option>
                          <option value="under_investigation">Under Investigation</option>
                          <option value="confirmed_fraud">Confirmed Fraud</option>
                          <option value="false_positive">False Positive</option>
                          <option value="resolved">Resolved</option>
                        </select>
                        <button type="submit" className="fs-btn-primary text-xs shrink-0">
                          Update
                        </button>
                      </div>
                      <input
                        type="text"
                        value={resolutionSummary}
                        onChange={(e) => setResolutionSummary(e.target.value)}
                        placeholder="Resolution summary (optional)..."
                        className="fs-input text-xs"
                      />
                    </form>
                  </div>
                )}
              </div>

              {/* Investigation Timeline & Notes */}
              <div className="fs-card p-4 sm:p-5 space-y-4">
                <h3 className="text-sm font-semibold text-white">Investigation Timeline &amp; Notes</h3>
                <div className="space-y-3 max-h-72 overflow-y-auto pr-1">
                  {selectedDetail.notes.map((n) => (
                    <div key={n.id} className="rounded-lg bg-slate-950/60 border border-slate-800/90 p-3 text-xs">
                      <div className="flex flex-wrap items-center justify-between gap-2 text-slate-400 mb-1">
                        <span className="font-semibold text-cyan-300">{n.author_name || "System"}</span>
                        <span className="font-mono">{formatDateTime(n.created_at)}</span>
                      </div>
                      <p className="text-slate-200 break-words">{n.content}</p>
                    </div>
                  ))}
                </div>

                {hasRole("admin", "fraud_analyst") && (
                  <form onSubmit={handleAddNote} className="flex flex-col sm:flex-row gap-2 pt-2 border-t border-slate-800">
                    <input
                      type="text"
                      value={noteText}
                      onChange={(e) => setNoteText(e.target.value)}
                      placeholder="Add analyst investigation note or callback outcome..."
                      className="fs-input text-xs"
                    />
                    <button type="submit" className="fs-btn-primary text-xs shrink-0">
                      <MessageSquarePlus className="h-3.5 w-3.5" />
                      Add Note
                    </button>
                  </form>
                )}
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
};
