import React, { useCallback, useEffect, useState } from "react";
import { Plus, Search, X } from "lucide-react";
import { usersApi } from "../api/endpoints";
import { StatusBadge } from "../components/Badges";
import { Pagination } from "../components/Pagination";
import type { User } from "../types";
import { formatDateTime } from "../utils/format";

export const UserManagementPage: React.FC = () => {
  const [items, setItems] = useState<User[]>([]);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(0);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");

  const [showCreate, setShowCreate] = useState(false);
  const [form, setForm] = useState({
    email: "",
    full_name: "",
    password: "",
    role_name: "fraud_analyst",
  });
  const [formError, setFormError] = useState<string | null>(null);

  const loadUsers = useCallback(async () => {
    const res = await usersApi.list({ search: search || undefined, page, page_size: 15 });
    setItems(res.items);
    setTotal(res.total);
    setTotalPages(res.total_pages);
  }, [search, page]);

  useEffect(() => {
    loadUsers();
  }, [loadUsers]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);
    try {
      await usersApi.create(form);
      setShowCreate(false);
      setForm({ email: "", full_name: "", password: "", role_name: "fraud_analyst" });
      await loadUsers();
    } catch (err: any) {
      setFormError(err?.response?.data?.detail || "Failed to create user");
    }
  };

  const handleRoleChange = async (id: string, role_name: string) => {
    await usersApi.update(id, { role_name });
    await loadUsers();
  };

  const handleToggleActive = async (u: User) => {
    await usersApi.update(u.id, { is_active: !u.is_active });
    await loadUsers();
  };

  return (
    <div className="space-y-5 sm:space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 sm:gap-4">
        <div>
          <h1 className="fs-page-title">User Management</h1>
          <p className="fs-page-subtitle">
            Role-based access control across Administrators, Fraud Analysts, and Viewers
          </p>
        </div>
        <button type="button" onClick={() => setShowCreate(true)} className="fs-btn-primary text-xs self-start sm:self-auto">
          <Plus className="h-4 w-4 shrink-0" />
          Provision User
        </button>
      </div>

      <div className="fs-card p-3 sm:p-4">
        <div className="relative max-w-md">
          <Search className="h-4 w-4 text-slate-500 absolute left-3 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => {
              setPage(1);
              setSearch(e.target.value);
            }}
            placeholder="Search users by name or email..."
            className="fs-input pl-9"
          />
        </div>
      </div>

      <div className="fs-card overflow-hidden">
        {/* Mobile Card View (< md) */}
        <div className="md:hidden divide-y divide-slate-800/70">
          {items.map((u) => (
            <div key={u.id} className="p-4 space-y-3">
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <div className="font-medium text-white truncate">{u.full_name}</div>
                  <div className="text-xs text-slate-400 font-mono truncate">{u.email}</div>
                </div>
                <StatusBadge status={u.is_active ? "active" : "closed"} />
              </div>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <select
                  value={u.role.name}
                  onChange={(e) => handleRoleChange(u.id, e.target.value)}
                  className="fs-input text-xs w-44 py-1.5"
                >
                  <option value="admin">Administrator</option>
                  <option value="fraud_analyst">Fraud Analyst</option>
                  <option value="viewer">Viewer</option>
                </select>
                <button
                  type="button"
                  onClick={() => handleToggleActive(u)}
                  className="text-xs text-cyan-400 hover:underline font-medium"
                >
                  {u.is_active ? "Deactivate" : "Reactivate"}
                </button>
              </div>
            </div>
          ))}
        </div>

        {/* Desktop Table View (md+) */}
        <div className="hidden md:block overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-950/70 border-b border-slate-800 text-xs uppercase text-slate-400">
              <tr>
                <th className="px-4 py-3">User</th>
                <th className="px-4 py-3">Role</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Last Login</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {items.map((u) => (
                <tr key={u.id} className="hover:bg-slate-800/30">
                  <td className="px-4 py-3">
                    <div className="font-medium text-white">{u.full_name}</div>
                    <div className="text-xs text-slate-400 font-mono">{u.email}</div>
                  </td>
                  <td className="px-4 py-3">
                    <select
                      value={u.role.name}
                      onChange={(e) => handleRoleChange(u.id, e.target.value)}
                      className="fs-input text-xs w-40 py-1.5"
                    >
                      <option value="admin">Administrator</option>
                      <option value="fraud_analyst">Fraud Analyst</option>
                      <option value="viewer">Viewer</option>
                    </select>
                  </td>
                  <td className="px-4 py-3 whitespace-nowrap">
                    <StatusBadge status={u.is_active ? "active" : "closed"} />
                  </td>
                  <td className="px-4 py-3 text-xs text-slate-400 font-mono whitespace-nowrap">
                    {formatDateTime(u.last_login_at)}
                  </td>
                  <td className="px-4 py-3 text-right whitespace-nowrap">
                    <button
                      type="button"
                      onClick={() => handleToggleActive(u)}
                      className="text-xs text-cyan-400 hover:underline"
                    >
                      {u.is_active ? "Deactivate" : "Reactivate"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <Pagination page={page} totalPages={totalPages} total={total} onPageChange={setPage} />
      </div>

      {showCreate && (
        <div className="fixed inset-0 z-50 bg-black/70 flex items-center justify-center p-3 sm:p-4">
          <div className="fs-card w-full max-w-md p-4 sm:p-6 space-y-4 max-h-[92vh] overflow-y-auto">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold text-white">Provision New User</h2>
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
                <label className="block text-xs text-slate-300 mb-1">Corporate Email</label>
                <input
                  type="email"
                  required
                  value={form.email}
                  onChange={(e) => setForm({ ...form, email: e.target.value })}
                  className="fs-input"
                />
              </div>
              <div>
                <label className="block text-xs text-slate-300 mb-1">Temporary Password</label>
                <input
                  type="password"
                  required
                  minLength={8}
                  value={form.password}
                  onChange={(e) => setForm({ ...form, password: e.target.value })}
                  className="fs-input"
                />
              </div>
              <div>
                <label className="block text-xs text-slate-300 mb-1">Role</label>
                <select
                  value={form.role_name}
                  onChange={(e) => setForm({ ...form, role_name: e.target.value })}
                  className="fs-input"
                >
                  <option value="admin">Administrator</option>
                  <option value="fraud_analyst">Fraud Analyst</option>
                  <option value="viewer">Viewer</option>
                </select>
              </div>
              <div className="flex flex-col-reverse sm:flex-row justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowCreate(false)} className="fs-btn-secondary">
                  Cancel
                </button>
                <button type="submit" className="fs-btn-primary">
                  Create User
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
