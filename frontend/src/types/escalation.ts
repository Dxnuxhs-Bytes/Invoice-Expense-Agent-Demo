export type EscalationPriority =
  | "low"
  | "medium"
  | "high"
  | "critical";

export type EscalationStatus =
  | "open"
  | "in_progress"
  | "resolved";

export interface Escalation {
  id: number;
  invoice_id: number;
  created_by_user_id: number;
  assigned_to_user_id: number | null;
  reason: string;
  priority: EscalationPriority;
  status: EscalationStatus;
  resolution_notes: string | null;
  created_at: string;
  updated_at: string;
  resolved_at: string | null;
}

export interface EscalationComment {
  id: number;
  escalation_id: number;
  author_user_id: number;
  comment: string;
  created_at: string;
}

export interface EscalationUser {
  id: number;
  email: string;
  role: "admin" | "finance_reviewer" | "viewer";
  is_active: boolean;
}
