import React, { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Activity,
  BarChart3,
  BrainCircuit,
  FileText,
  LayoutDashboard,
  LogOut,
  Menu,
  Radio,
  Settings,
  ShieldAlert,
  ShieldCheck,
  UserCog,
  Users,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useStream } from "../context/StreamContext";

export const Layout: React.FC = () => {
  const { user, logout, hasRole } = useAuth();
  const { connected, events } = useStream();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const navItems = [
    { to: "/", label: "Executive Dashboard", icon: LayoutDashboard, show: true },
    { to: "/transactions", label: "Transaction Monitoring", icon: Activity, show: true },
    { to: "/investigations", label: "Fraud Investigation", icon: ShieldAlert, show: true },
    { to: "/customers", label: "Customer Management", icon: Users, show: true },
    { to: "/analytics", label: "Analytics & Reports", icon: BarChart3, show: true },
    { to: "/ml-performance", label: "ML Model Performance", icon: BrainCircuit, show: true },
    { to: "/users", label: "User Management", icon: UserCog, show: hasRole("admin") },
    { to: "/audit-logs", label: "Audit Logs", icon: FileText, show: hasRole("admin", "fraud_analyst") },
    { to: "/settings", label: "Settings", icon: Settings, show: true },
  ].filter((i) => i.show);

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  return (
    <div className="min-h-screen bg-[#060b16] text-slate-100 flex w-full overflow-x-clip">
      {/* Mobile / Tablet backdrop */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-black/65 backdrop-blur-xs lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-[82vw] max-w-[17rem] lg:w-64 xl:w-68 bg-[#0a1122] border-r border-slate-800/90 flex flex-col transition-transform duration-200 lg:static lg:translate-x-0 shrink-0 ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex items-center justify-between px-4 sm:px-5 h-14 sm:h-16 border-b border-slate-800/80 shrink-0">
          <div className="flex items-center gap-2.5 min-w-0">
            <div className="h-9 w-9 rounded-lg bg-cyan-500/15 border border-cyan-500/30 flex items-center justify-center shrink-0">
              <ShieldCheck className="h-5 w-5 text-cyan-400" />
            </div>
            <div className="min-w-0">
              <span className="font-semibold tracking-tight text-white text-base block truncate">
                FraudShield
              </span>
              <span className="block text-[10px] uppercase tracking-widest text-cyan-400/80 truncate">
                Enterprise Risk
              </span>
            </div>
          </div>
          <button
            type="button"
            aria-label="Close navigation"
            onClick={() => setSidebarOpen(false)}
            className="lg:hidden p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              onClick={() => setSidebarOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition ${
                  isActive
                    ? "bg-cyan-500/15 text-cyan-300 border border-cyan-500/25"
                    : "text-slate-400 hover:text-slate-100 hover:bg-slate-800/60 border border-transparent"
                }`
              }
            >
              <item.icon className="h-4 w-4 shrink-0" />
              <span className="truncate">{item.label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="border-t border-slate-800/80 p-4 space-y-3 shrink-0">
          <div className="rounded-lg bg-slate-900/90 border border-slate-800 p-3">
            <p className="text-xs font-medium text-white truncate">{user?.full_name}</p>
            <p className="text-[11px] text-slate-400 truncate">{user?.email}</p>
            <span className="mt-2 inline-block rounded bg-cyan-500/15 border border-cyan-500/30 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-cyan-300">
              {user?.role.name.replace("_", " ")}
            </span>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            className="w-full fs-btn-secondary justify-start text-slate-300 hover:text-rose-300"
          >
            <LogOut className="h-4 w-4 shrink-0" />
            Sign out
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-14 sm:h-16 border-b border-slate-800/80 bg-[#0a1122]/85 backdrop-blur-md px-3 sm:px-6 lg:px-8 flex items-center justify-between gap-2 sticky top-0 z-20">
          <div className="flex items-center gap-2.5 min-w-0">
            <button
              type="button"
              aria-label="Open navigation"
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden rounded-lg p-2 text-slate-400 hover:bg-slate-800 hover:text-white shrink-0"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="flex items-center gap-2 lg:hidden min-w-0">
              <ShieldCheck className="h-4 w-4 text-cyan-400 shrink-0" />
              <span className="font-semibold text-sm text-white truncate">FraudShield</span>
            </div>
            <span className="text-xs font-medium text-slate-400 hidden lg:inline truncate">
              Financial Crime &amp; Real-Time Transaction Surveillance
            </span>
          </div>

          <div className="flex items-center gap-2 sm:gap-4 shrink-0">
            <div
              className={`inline-flex items-center gap-1.5 sm:gap-2 rounded-full border px-2.5 sm:px-3 py-1 text-[11px] sm:text-xs font-medium ${
                connected
                  ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-300"
                  : "bg-slate-800 border-slate-700 text-slate-400"
              }`}
            >
              <Radio className={`h-3 w-3 sm:h-3.5 sm:w-3.5 shrink-0 ${connected ? "animate-pulse" : ""}`} />
              <span className="hidden xs:inline">{connected ? "Live SSE" : "Reconnecting"}</span>
              <span className="hidden sm:inline">{connected ? "Stream" : ""}</span>
              {events.length > 0 && (
                <span className="rounded-full bg-emerald-500/20 px-1.5 text-[10px] font-mono">
                  {events.length}
                </span>
              )}
            </div>
          </div>
        </header>

        <main className="flex-1 p-3 sm:p-5 lg:p-6 xl:p-8 max-w-[1680px] w-full mx-auto min-w-0">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
