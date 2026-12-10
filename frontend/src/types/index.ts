export type RoleName = "admin" | "fraud_analyst" | "viewer";
export type RiskCategory = "low" | "medium" | "high" | "critical";

export interface Role {
  id: number;
  name: RoleName;
  description: string;
  permissions: string[];
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  last_login_at: string | null;
  created_at: string;
  role: Role;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface Account {
  id: string;
  customer_id: string;
  account_number: string;
  account_type: string;
  current_balance: string;
  currency: string;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface Customer {
  id: string;
  customer_code: string;
  full_name: string;
  email: string;
  phone: string;
  address: string;
  risk_category: RiskCategory;
  account_status: string;
  registration_date: string;
  updated_at: string;
  accounts: Account[];
}

export interface CustomerSummary {
  customer: Customer;
  total_balance: string;
  total_transactions: number;
  flagged_transactions: number;
  avg_transaction_amount: number;
}

export interface DetectionReason {
  code: string;
  source: string;
  severity: string;
  description: string;
  contribution: number;
}

export interface FraudPrediction {
  id: string;
  transaction_id: string;
  model_version_id: string | null;
  model_version_label: string | null;
  fraud_probability: number;
  anomaly_score: number;
  rule_score: number;
  risk_score: number;
  risk_category: RiskCategory;
  detection_reasons: DetectionReason[];
  feature_snapshot: Record<string, number>;
  predicted_at: string;
}

export interface TransactionItem {
  id: string;
  transaction_ref: string;
  customer_id: string;
  customer_name: string | null;
  account_id: string;
  account_number: string | null;
  amount: string;
  currency: string;
  transaction_type: string;
  merchant: string;
  merchant_category: string;
  location_country: string;
  location_city: string;
  device_info: string;
  ip_address: string;
  status: string;
  timestamp: string;
  risk_score: number | null;
  risk_category: RiskCategory | null;
  fraud_probability: number | null;
}

export interface TransactionDetail {
  transaction: TransactionItem;
  latitude: number;
  longitude: number;
  fraud_prediction: FraudPrediction | null;
  investigation_id: string | null;
  investigation_case_number: string | null;
  investigation_status: string | null;
}

export interface FraudRule {
  id: string;
  rule_key: string;
  name: string;
  description: string;
  is_enabled: boolean;
  threshold_value: number;
  weight: number;
  config: Record<string, unknown>;
  updated_at: string;
}

export interface AlertItem {
  id: string;
  transaction_id: string;
  transaction_ref: string | null;
  fraud_prediction_id: string | null;
  severity: string;
  status: string;
  title: string;
  description: string;
  risk_score: number | null;
  created_at: string;
  acknowledged_at: string | null;
}

export interface InvestigationItem {
  id: string;
  case_number: string;
  transaction_id: string;
  transaction_ref: string | null;
  customer_id: string | null;
  customer_name: string | null;
  amount: number | null;
  currency: string | null;
  assigned_analyst_id: string | null;
  assigned_analyst_name: string | null;
  status: string;
  priority: string;
  risk_score: number;
  opened_at: string;
  updated_at: string;
  resolved_at: string | null;
}

export interface InvestigationNote {
  id: string;
  investigation_id: string;
  author_id: string | null;
  author_name: string | null;
  note_type: string;
  content: string;
  created_at: string;
}

export interface InvestigationDetail {
  case: InvestigationItem;
  resolution_summary: string | null;
  notes: InvestigationNote[];
}

export interface ExecutiveKPIs {
  total_transactions: number;
  total_transaction_value: number;
  suspicious_transaction_count: number;
  confirmed_fraud_cases: number;
  false_positive_cases: number;
  open_investigations: number;
  fraud_rate_pct: number;
  false_positive_rate_pct: number;
  estimated_fraud_losses: number;
  prevented_fraud_value: number;
  avg_transaction_value: number;
}

export interface TrendPoint {
  period: string;
  total_transactions: number;
  suspicious_count: number;
  confirmed_fraud_count: number;
  total_volume: number;
  fraud_rate_pct: number;
  rolling_avg_volume: number;
}

export interface AnalyticsDistribution {
  by_type: Array<{
    transaction_type: string;
    total_count: number;
    suspicious_count: number;
    total_volume: number;
    avg_risk_score: number;
    fraud_rate_pct: number;
  }>;
  by_country: Array<{
    country: string;
    total_count: number;
    suspicious_count: number;
    total_volume: number;
    avg_risk_score: number;
  }>;
  by_risk_segment: Array<{
    risk_category: string;
    customer_count: number;
    transaction_count: number;
    total_volume: number;
    avg_risk_score: number;
  }>;
}

export interface MerchantRiskRank {
  rank: number;
  merchant: string;
  merchant_category: string;
  total_count: number;
  suspicious_count: number;
  total_volume: number;
  avg_risk_score: number;
  suspicious_rate_pct: number;
}

export interface ModelVersion {
  id: string;
  version: string;
  algorithm_summary: string;
  is_active: boolean;
  metrics: {
    threshold: number;
    accuracy: number;
    precision: number;
    recall: number;
    f1_score: number;
    roc_auc: number;
    false_positive_rate: number;
    isolation_forest_fraud_capture_rate?: number;
    confusion_matrix: { tn: number; fp: number; fn: number; tp: number };
    precision_recall_curve: Array<{ recall: number; precision: number }>;
    test_samples: number;
    test_fraud_count: number;
  };
  feature_importances: Array<{ feature: string; importance: number }>;
  training_samples: number;
  data_source_note: string;
  trained_at: string;
}

export interface MLMetricsResponse {
  active_model: ModelVersion;
  disclaimer: string;
}

export interface AuditLogItem {
  id: string;
  user_id: string | null;
  user_email: string | null;
  action: string;
  entity_type: string;
  entity_id: string;
  details: Record<string, unknown>;
  ip_address: string;
  created_at: string;
}

export interface StreamEvent {
  event: string;
  timestamp: string;
  data: Record<string, unknown>;
}
