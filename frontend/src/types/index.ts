export type InvoiceStatus =
  | "Approved"
  | "Pending Review"
  | "Pending Vendor Approval"
  | "Needs Manual Review"
  | "Processing"
  | "Rejected";

export interface Invoice {
  id: number;
  invoiceNumber: string;
  vendor: string;
  date: string;
  amount: number | null;
  currency: string;
  status: InvoiceStatus;
}

export interface Vendor {
  id: number;
  name: string;
  email: string;
  category: string;
  status: "Approved" | "Unapproved";
}

// --------------------------------------------------
// LangGraph Invoice Analysis Types
// --------------------------------------------------

export interface RiskScoringBreakdown {
  vendor_risk: {
    original_score: number;
    weight: number;
    weighted_contribution: number;
  };
  invoice_anomaly: {
    original_score: number;
    weight: number;
    weighted_contribution: number;
  };
  formula: string;
}

export interface CombinedRiskAssessment {
  vendor_id: number | null;
  vendor_name: string | null;
  invoice_id: number;
  invoice_number: string | null;
  vendor_risk_score: number;
  invoice_anomaly_score: number;
  combined_risk_score: number;
  risk_level: "low" | "medium" | "high" | string;
  scoring_breakdown: RiskScoringBreakdown;
  vendor_risk_indicators: unknown[];
  invoice_anomaly_findings: unknown[];
  warnings: {
    vendor: string[];
    invoice: string[];
  };
  analysis_type: string;
  fraud_confirmed: boolean;
  automatic_decision: boolean;
}

export interface LangGraphExecutionMetadata {
  workflow_status: "completed" | "failed" | string;
  nodes_executed: number;
  execution_order: string[];
  node_statuses: Record<string, string>;
  failed_nodes: string[];
}

export interface LangGraphAnalysisReport {
  invoice_id: number;
  analysis_status: "completed" | "failed" | string;
  invoice: Record<string, unknown>;
  validation: Record<string, unknown>;
  rag_policy_assessment: Record<string, unknown>;
  combined_risk: CombinedRiskAssessment | Record<string, never>;
  analysis_type: "advisory_only" | string;
  automatic_decision: false;
  approval_decision: null;
  errors: string[];
  execution_metadata: LangGraphExecutionMetadata;
}

export interface LangGraphAnalysisResponse {
  message: string;
  invoice_id: number;
  analysis: LangGraphAnalysisReport;
}
