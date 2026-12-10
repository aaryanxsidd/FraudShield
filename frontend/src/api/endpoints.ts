import { apiClient } from "./client";
import type {
  Account,
  AlertItem,
  AnalyticsDistribution,
  AuditLogItem,
  Customer,
  CustomerSummary,
  ExecutiveKPIs,
  FraudRule,
  InvestigationDetail,
  InvestigationItem,
  InvestigationNote,
  MerchantRiskRank,
  MLMetricsResponse,
  ModelVersion,
  PaginatedResponse,
  TokenResponse,
  TransactionDetail,
  TransactionItem,
  TrendPoint,
  User,
} from "../types";

export const authApi = {
  login: (email: string, password: string) =>
    apiClient.post<TokenResponse>("/auth/login", { email, password }).then((r) => r.data),
  register: (email: string, full_name: string, password: string) =>
    apiClient.post<TokenResponse>("/auth/register", { email, full_name, password }).then((r) => r.data),
  logout: (refresh_token: string | null) =>
    apiClient.post("/auth/logout", { refresh_token }).then((r) => r.data),
  me: () => apiClient.get<User>("/auth/me").then((r) => r.data),
};

export const healthApi = {
  get: () => apiClient.get("/health").then((r) => r.data),
};

export const usersApi = {
  list: (params?: Record<string, unknown>) =>
    apiClient.get<PaginatedResponse<User>>("/users", { params }).then((r) => r.data),
  create: (payload: { email: string; full_name: string; password: string; role_name: string }) =>
    apiClient.post<User>("/users", payload).then((r) => r.data),
  update: (id: string, payload: { full_name?: string; role_name?: string; is_active?: boolean }) =>
    apiClient.patch<User>(`/users/${id}`, payload).then((r) => r.data),
};

export const customersApi = {
  list: (params?: Record<string, unknown>) =>
    apiClient.get<PaginatedResponse<Customer>>("/customers", { params }).then((r) => r.data),
  get: (id: string) => apiClient.get<CustomerSummary>(`/customers/${id}`).then((r) => r.data),
  create: (payload: Record<string, unknown>) =>
    apiClient.post<Customer>("/customers", payload).then((r) => r.data),
  update: (id: string, payload: Record<string, unknown>) =>
    apiClient.patch<Customer>(`/customers/${id}`, payload).then((r) => r.data),
  transactions: (id: string, params?: Record<string, unknown>) =>
    apiClient
      .get<PaginatedResponse<TransactionItem>>(`/customers/${id}/transactions`, { params })
      .then((r) => r.data),
  createAccount: (payload: {
    customer_id: string;
    account_type: string;
    currency: string;
    initial_balance: string;
  }) => apiClient.post<Account>("/accounts", payload).then((r) => r.data),
  updateAccount: (id: string, status: string) =>
    apiClient.patch<Account>(`/accounts/${id}`, { status }).then((r) => r.data),
};

export const transactionsApi = {
  list: (params?: Record<string, unknown>) =>
    apiClient.get<PaginatedResponse<TransactionItem>>("/transactions", { params }).then((r) => r.data),
  get: (id: string) => apiClient.get<TransactionDetail>(`/transactions/${id}`).then((r) => r.data),
  create: (payload: Record<string, unknown>) =>
    apiClient.post<TransactionDetail>("/transactions", payload).then((r) => r.data),
  simulate: (profile: "random" | "legitimate" | "suspicious" = "random", customer_id?: string) =>
    apiClient
      .post<TransactionDetail>("/transactions/simulate", { profile, customer_id })
      .then((r) => r.data),
};

export const fraudApi = {
  listRules: () => apiClient.get<FraudRule[]>("/fraud/rules").then((r) => r.data),
  updateRule: (id: string, payload: Partial<Pick<FraudRule, "is_enabled" | "threshold_value" | "weight">>) =>
    apiClient.patch<FraudRule>(`/fraud/rules/${id}`, payload).then((r) => r.data),
  listAlerts: (params?: Record<string, unknown>) =>
    apiClient.get<PaginatedResponse<AlertItem>>("/alerts", { params }).then((r) => r.data),
  updateAlert: (id: string, status: "acknowledged" | "dismissed" | "escalated") =>
    apiClient.patch<AlertItem>(`/alerts/${id}`, { status }).then((r) => r.data),
};

export const investigationsApi = {
  list: (params?: Record<string, unknown>) =>
    apiClient.get<PaginatedResponse<InvestigationItem>>("/investigations", { params }).then((r) => r.data),
  get: (id: string) => apiClient.get<InvestigationDetail>(`/investigations/${id}`).then((r) => r.data),
  assign: (id: string, analyst_id: string | null) =>
    apiClient.patch<InvestigationDetail>(`/investigations/${id}/assign`, { analyst_id }).then((r) => r.data),
  updateStatus: (id: string, status: string, resolution_summary?: string) =>
    apiClient
      .patch<InvestigationDetail>(`/investigations/${id}/status`, { status, resolution_summary })
      .then((r) => r.data),
  addNote: (id: string, content: string, note_type: "comment" | "evidence" = "comment") =>
    apiClient
      .post<InvestigationNote>(`/investigations/${id}/notes`, { content, note_type })
      .then((r) => r.data),
};

export const analyticsApi = {
  overview: (params?: Record<string, unknown>) =>
    apiClient.get<ExecutiveKPIs>("/analytics/overview", { params }).then((r) => r.data),
  trends: (params?: Record<string, unknown>) =>
    apiClient.get<TrendPoint[]>("/analytics/trends", { params }).then((r) => r.data),
  distribution: (params?: Record<string, unknown>) =>
    apiClient.get<AnalyticsDistribution>("/analytics/distribution", { params }).then((r) => r.data),
  merchants: (params?: Record<string, unknown>) =>
    apiClient.get<MerchantRiskRank[]>("/analytics/merchants", { params }).then((r) => r.data),
};

export const mlApi = {
  metrics: () => apiClient.get<MLMetricsResponse>("/ml/metrics").then((r) => r.data),
  models: () => apiClient.get<ModelVersion[]>("/ml/models").then((r) => r.data),
  train: () => apiClient.post<MLMetricsResponse>("/ml/train").then((r) => r.data),
};

export const auditApi = {
  list: (params?: Record<string, unknown>) =>
    apiClient.get<PaginatedResponse<AuditLogItem>>("/audit", { params }).then((r) => r.data),
};
