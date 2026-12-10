import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { StreamProvider } from "./context/StreamContext";
import { AnalyticsPage } from "./pages/AnalyticsPage";
import { AuditLogsPage } from "./pages/AuditLogsPage";
import { CustomerProfilePage } from "./pages/CustomerProfilePage";
import { CustomersPage } from "./pages/CustomersPage";
import { ExecutiveDashboardPage } from "./pages/ExecutiveDashboardPage";
import { InvestigationsPage } from "./pages/InvestigationsPage";
import { LoginPage } from "./pages/LoginPage";
import { MLPerformancePage } from "./pages/MLPerformancePage";
import { SettingsPage } from "./pages/SettingsPage";
import { TransactionDetailPage } from "./pages/TransactionDetailPage";
import { TransactionMonitoringPage } from "./pages/TransactionMonitoringPage";
import { UserManagementPage } from "./pages/UserManagementPage";
import type { RoleName } from "./types";

const ProtectedRoute: React.FC<{ children: React.ReactNode; roles?: RoleName[] }> = ({
  children,
  roles,
}) => {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen bg-[#060b16] flex items-center justify-center text-sm text-slate-400">
        Verifying session...
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace />;
  if (roles && !roles.includes(user.role.name)) return <Navigate to="/" replace />;
  return <>{children}</>;
};

export const AppRoutes: React.FC = () => {
  const { user } = useAuth();
  return (
    <Routes>
      <Route path="/login" element={user ? <Navigate to="/" replace /> : <LoginPage />} />
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <Layout />
          </ProtectedRoute>
        }
      >
        <Route index element={<ExecutiveDashboardPage />} />
        <Route path="transactions" element={<TransactionMonitoringPage />} />
        <Route path="transactions/:id" element={<TransactionDetailPage />} />
        <Route path="investigations" element={<InvestigationsPage />} />
        <Route path="investigations/:id" element={<InvestigationsPage />} />
        <Route path="customers" element={<CustomersPage />} />
        <Route path="customers/:id" element={<CustomerProfilePage />} />
        <Route path="analytics" element={<AnalyticsPage />} />
        <Route path="ml-performance" element={<MLPerformancePage />} />
        <Route
          path="users"
          element={
            <ProtectedRoute roles={["admin"]}>
              <UserManagementPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="audit-logs"
          element={
            <ProtectedRoute roles={["admin", "fraud_analyst"]}>
              <AuditLogsPage />
            </ProtectedRoute>
          }
        />
        <Route path="settings" element={<SettingsPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
};

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <StreamProvider>
          <AppRoutes />
        </StreamProvider>
      </AuthProvider>
    </BrowserRouter>
  );
}
