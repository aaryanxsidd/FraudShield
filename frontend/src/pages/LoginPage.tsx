import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Lock, Mail, ShieldCheck, User as UserIcon } from "lucide-react";
import { useAuth } from "../context/AuthContext";

const DEMO_ACCOUNTS = [
  { label: "Administrator", email: "admin@fraudshield.bank", pass: "Admin@FraudShield2026" },
  { label: "Fraud Analyst", email: "analyst@fraudshield.bank", pass: "Analyst@FraudShield2026" },
  { label: "Viewer", email: "viewer@fraudshield.bank", pass: "Viewer@FraudShield2026" },
];

export const LoginPage: React.FC = () => {
  const { login, register } = useAuth();
  const navigate = useNavigate();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("analyst@fraudshield.bank");
  const [password, setPassword] = useState("Analyst@FraudShield2026");
  const [fullName, setFullName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      if (mode === "login") {
        await login(email, password);
      } else {
        await register(email, fullName, password);
      }
      navigate("/");
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Authentication failed. Check your credentials.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#060b16] flex items-center justify-center p-3 sm:p-6 relative overflow-hidden">
      <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-cyan-900/20 via-slate-950 to-[#060b16]" />

      <div className="relative z-10 w-full max-w-md space-y-5 sm:space-y-6">
        <div className="text-center space-y-2">
          <div className="mx-auto h-12 w-12 sm:h-14 sm:w-14 rounded-2xl bg-cyan-500/15 border border-cyan-500/30 flex items-center justify-center">
            <ShieldCheck className="h-7 w-7 sm:h-8 sm:w-8 text-cyan-400" />
          </div>
          <h1 className="text-xl sm:text-2xl font-bold tracking-tight text-white">
            FraudShield Enterprise
          </h1>
          <p className="text-xs sm:text-sm text-slate-400">
            Intelligent Banking Fraud Detection &amp; Transaction Surveillance
          </p>
        </div>

        <div className="fs-card p-4 sm:p-6 space-y-5">
          <div className="grid grid-cols-2 rounded-lg bg-slate-950 p-1 border border-slate-800">
            <button
              type="button"
              onClick={() => {
                setMode("login");
                setError(null);
              }}
              className={`rounded-md py-1.5 text-xs sm:text-sm font-medium transition ${
                mode === "login" ? "bg-cyan-600 text-white" : "text-slate-400 hover:text-white"
              }`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => {
                setMode("register");
                setEmail("");
                setPassword("");
                setError(null);
              }}
              className={`rounded-md py-1.5 text-xs sm:text-sm font-medium transition ${
                mode === "register" ? "bg-cyan-600 text-white" : "text-slate-400 hover:text-white"
              }`}
            >
              Register (Viewer)
            </button>
          </div>

          {error && (
            <div className="rounded-lg bg-rose-500/15 border border-rose-500/30 px-3 py-2.5 text-xs text-rose-300">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === "register" && (
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1.5">Full Name</label>
                <div className="relative">
                  <UserIcon className="h-4 w-4 text-slate-500 absolute left-3 top-2.5" />
                  <input
                    type="text"
                    required
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="Jordan Blake"
                    className="fs-input pl-9"
                  />
                </div>
              </div>
            )}

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Corporate Email</label>
              <div className="relative">
                <Mail className="h-4 w-4 text-slate-500 absolute left-3 top-2.5" />
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="analyst@fraudshield.bank"
                  className="fs-input pl-9"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Password</label>
              <div className="relative">
                <Lock className="h-4 w-4 text-slate-500 absolute left-3 top-2.5" />
                <input
                  type="password"
                  required
                  minLength={8}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••••••"
                  className="fs-input pl-9"
                />
              </div>
            </div>

            <button type="submit" disabled={submitting} className="w-full fs-btn-primary py-2.5">
              {submitting
                ? "Authenticating..."
                : mode === "login"
                ? "Sign In to Console"
                : "Create Viewer Account"}
            </button>
          </form>

          {mode === "login" && (
            <div className="pt-4 border-t border-slate-800 space-y-2">
              <p className="text-[11px] uppercase tracking-wider text-slate-400 font-medium">
                Local Dev Role Quick-Fill
              </p>
              <div className="grid grid-cols-1 xs:grid-cols-3 gap-2">
                {DEMO_ACCOUNTS.map((acc) => (
                  <button
                    key={acc.label}
                    type="button"
                    onClick={() => {
                      setEmail(acc.email);
                      setPassword(acc.pass);
                    }}
                    className="rounded-lg border border-slate-700/80 bg-slate-950/70 hover:bg-slate-800 px-2 py-2 text-[11px] font-medium text-slate-300 transition text-center"
                  >
                    {acc.label}
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
