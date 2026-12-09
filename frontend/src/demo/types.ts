export interface DemoLineItem {
  description: string;
  quantity: number;
  unit_price: number;
  amount: number;
}

export interface DemoInvoice {
  reference: string;
  vendor_name: string;
  vendor_approved: boolean;
  invoice_date: string;
  currency: string;
  subtotal: number;
  tax_amount: number;
  total_amount: number;
  status: string;
  line_items: DemoLineItem[];
}

export interface DemoInvoiceListResponse {
  total: number;
  invoices: DemoInvoice[];
}

export interface DemoVendor {
  vendor_name: string;
  is_approved: boolean;
  invoice_count: number;
  total_invoice_value: number;
  currency: string;
  risk_score: number;
  risk_level: string;
}

export interface DemoVendorListResponse {
  total: number;
  vendors: DemoVendor[];
}

export interface DemoRiskScoreComponent {
  score: number;
  weight: number;
  weighted_contribution: number;
}

export interface DemoRiskScoringBreakdown {
  vendor_risk: DemoRiskScoreComponent;
  invoice_anomaly: DemoRiskScoreComponent;
  formula: string;
}

export interface DemoRisk {
  reference: string;
  score: number;
  vendor_risk_score: number;
  invoice_anomaly_score: number;
  risk_level: string;
  scoring_breakdown: DemoRiskScoringBreakdown;
  risk_factors: string[];
  fraud_confirmed: boolean;
  automatic_decision: boolean;
  disclaimer: string;
}

export interface DemoEscalation {
  invoice_reference: string;
  description: string;
  priority: string;
  status: string;
  created_at: string;
  updated_at: string;
  resolved_at: string | null;
}

export interface DemoEscalationListResponse {
  total: number;
  escalations: DemoEscalation[];
}

export interface DemoSummary {
  total_invoices: number;
  total_vendors: number;
  pending_invoices: number;
  approved_invoices: number;
  rejected_invoices: number;
  total_invoice_value: number;
  currency: string;
}
