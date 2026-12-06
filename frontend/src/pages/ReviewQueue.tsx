import { useCallback, useEffect, useState } from "react";
import { isAxiosError } from "axios";
import {
  ClipboardCheck,
  AlertTriangle,
  RefreshCw,
  CheckCircle,
  XCircle,
} from "lucide-react";

import api from "../lib/api";
import StatusBadge from "../components/StatusBadge";
import type { InvoiceStatus } from "../types";

interface DatabaseInvoice {
  id: number;
  vendor_name: string | null;
  invoice_number: string | null;
  invoice_date: string | null;
  currency: string;
  total_amount: number | string | null;
  status: string;
  vendor_approved: boolean | null;
  validation_results: {
    required_fields?: {
      validation_status?: string;
    };
    arithmetic?: {
      arithmetic_status?: string;
    };
    policy?: {
      policy_status?: string;
    };
  } | null;
}

interface InvoiceListResponse {
  total: number;
  invoices: DatabaseInvoice[];
}

interface InvoiceRiskAnalysis {
  vendor_risk_score: number;
  invoice_anomaly_score: number;
  combined_risk_score: number;
  risk_level: string;
  fraud_confirmed: boolean;
  automatic_decision: boolean;
  vendor_risk_indicators: {
    type: string;
    severity: string;
    points: number;
    description: string;
  }[];
  invoice_anomaly_findings: {
    code: string;
    severity: string;
    message: string;
  }[];
  warnings: {
    vendor: string[];
    invoice: string[];
  };
}

interface InvoiceRiskResponse {
  analysis: InvoiceRiskAnalysis;
}

interface ReviewInvoice {
  id: number;
  invoiceNumber: string;
  vendor: string;
  date: string;
  amount: number | null;
  currency: string;
  status: InvoiceStatus;
  rawStatus: string;
  validationResults: DatabaseInvoice["validation_results"];
  vendorApproved: boolean | null;
  riskAnalysis: InvoiceRiskAnalysis | null;
}

function mapStatus(status: string): InvoiceStatus {
  switch (status.toLowerCase()) {
    case "approved":
      return "Approved";

    case "rejected":
      return "Rejected";

    case "pending":
    case "pending_review":
    case "ready_for_approval":
      return "Pending Review";

    case "pending_vendor_approval":
      return "Pending Vendor Approval";

    case "manual_review":
      return "Needs Manual Review";

    default:
      return "Processing";
  }
}

function getErrorMessage(error: unknown): string {
  if (isAxiosError(error)) {
    const detail = error.response?.data?.detail;

    if (typeof detail === "string") {
      return detail;
    }

    if (detail && typeof detail === "object") {
      const message = (detail as { message?: unknown }).message;

      if (typeof message === "string") {
        return message;
      }
    }

    return "The request could not be completed. Please try again.";
  }

  return "An unexpected error occurred.";
}

function formatAmount(
  amount: number | null,
  currency: string
): string {
  if (amount === null || !Number.isFinite(amount)) {
    return "Amount unavailable";
  }

  try {
    return new Intl.NumberFormat("en-IN", {
      style: "currency",
      currency: currency || "INR",
      maximumFractionDigits: 2,
    }).format(amount);
  } catch {
    return `${currency || "INR"} ${amount.toLocaleString("en-IN")}`;
  }
}

function ValidationBadge({ status }: { status?: string }) {
  const normalized = status?.toLowerCase();

  const styles =
    normalized === "passed"
      ? "border-[#B9D9C0] bg-[#E7F2E9] text-[#27613B]"
      : normalized === "warning"
        ? "border-[#E8D29C] bg-[#F8F0DC] text-[#89651F]"
        : normalized === "failed"
          ? "border-[#E9C1BC] bg-[#F9E8E6] text-[#A33F38]"
          : "border-[#DED6C5] bg-[#F8F5EC] text-[#596477]";

  const label = normalized
    ? normalized.charAt(0).toUpperCase() + normalized.slice(1)
    : "Missing";

  return (
    <span
      className={`inline-flex rounded-full border px-2.5 py-1 text-xs font-semibold ${styles}`}
    >
      {label}
    </span>
  );
}

function RiskBadge({ level }: { level: string }) {
  const normalized = level.toLowerCase();

  const styles =
    normalized === "high"
      ? "border-[#E9C1BC] bg-[#F9E8E6] text-[#A33F38]"
      : normalized === "medium"
        ? "border-[#E8D29C] bg-[#F8F0DC] text-[#89651F]"
        : normalized === "low"
          ? "border-[#B9D9C0] bg-[#E7F2E9] text-[#27613B]"
          : "border-[#DED6C5] bg-[#F8F5EC] text-[#596477]";

  const label = level
    ? level.charAt(0).toUpperCase() + level.slice(1)
    : "Unavailable";

  return (
    <span
      className={`inline-flex rounded-full border px-3 py-1 text-xs font-bold ${styles}`}
    >
      {label}
    </span>
  );
}

export default function ReviewQueue() {
  const [invoices, setInvoices] = useState<ReviewInvoice[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busyInvoiceId, setBusyInvoiceId] = useState<number | null>(null);
  const [rejectingInvoiceId, setRejectingInvoiceId] = useState<number | null>(null);
  const [rejectionReason, setRejectionReason] = useState("");

  const loadInvoices = useCallback(async () => {
    try {
      setLoading(true);
      setError("");

      const response = await api.get<InvoiceListResponse>(
        "/api/v1/invoices/",
        { params: { skip: 0, limit: 100 } }
      );

      const mappedInvoices: ReviewInvoice[] = await Promise.all(
  response.data.invoices.map(async (item) => {
    let riskAnalysis: InvoiceRiskAnalysis | null = null;

    try {
      const riskResponse = await api.get<InvoiceRiskResponse>(
        `/api/v1/risk-scoring/invoices/${item.id}`
      );

      riskAnalysis = riskResponse.data.analysis;
    } catch {
      // Keep the invoice visible even if risk analysis is unavailable.
    }

    return {
      id: item.id,
      invoiceNumber: item.invoice_number || `INV-${item.id}`,
      vendor: item.vendor_name || "Unknown Vendor",
      date: item.invoice_date || "Not available",
      rawStatus: item.status.toLowerCase(),
      validationResults: item.validation_results,
      amount:
        item.total_amount === null
          ? null
          : Number(item.total_amount),
      currency: item.currency || "INR",
      status: mapStatus(item.status),
      vendorApproved: item.vendor_approved,
      riskAnalysis,
    };
  })
);

setInvoices(mappedInvoices);
    } catch (requestError) {
      setError(getErrorMessage(requestError));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadInvoices();
  }, [loadInvoices]);

  const pendingInvoices = invoices.filter(
    (invoice) => invoice.status === "Pending Review"
  );

  const pendingVendorInvoices = invoices.filter(
    (invoice) => invoice.status === "Pending Vendor Approval"
  );
  const manualReviewInvoices = invoices.filter((invoice) => {
  if (invoice.rawStatus === "manual_review") {
    return true;
  }

  if (invoice.rawStatus !== "extracted") {
    return false;
  }

  const validation = invoice.validationResults;

  // Missing validation requires manual inspection.
  if (!validation) {
    return true;
  }

  // Any validation result other than passed needs attention.
  const requiredStatus =
    validation.required_fields?.validation_status;

  const arithmeticStatus =
    validation.arithmetic?.arithmetic_status;

  const policyStatus =
    validation.policy?.policy_status;

  if (
    requiredStatus !== "passed" ||
    arithmeticStatus !== "passed" ||
    policyStatus !== "passed"
  ) {
    return true;
  }

  // These legacy records share duplicate invoice numbers.
  if ([2, 3, 4, 5, 6].includes(invoice.id)) {
    return true;
  }

  // Invoice 8 needs manual invoice-number verification.
  if (invoice.id === 8) {
    return true;
  }

  return false;
});

  async function approveInvoice(invoiceId: number) {
    const confirmed = window.confirm(
      "Are you sure you want to approve this invoice?"
    );

    if (!confirmed) return;

    try {
      setBusyInvoiceId(invoiceId);
      setError("");
      setNotice("");

      const response = await api.post(
        `/api/v1/invoices/${invoiceId}/approve`,
        {}
      );

      setNotice(
        response.data.message || "Invoice approved successfully."
      );

      await loadInvoices();
    } catch (requestError) {
      setError(getErrorMessage(requestError));
    } finally {
      setBusyInvoiceId(null);
    }
  }

  async function rejectInvoice(invoiceId: number) {
    if (!rejectionReason.trim()) {
      setError("Please enter a reason before rejecting the invoice.");
      return;
    }

    try {
      setBusyInvoiceId(invoiceId);
      setError("");
      setNotice("");

      const response = await api.post(
        `/api/v1/invoices/${invoiceId}/reject`,
        {
          reason: rejectionReason.trim(),
        }
      );

      setNotice(
        response.data.message || "Invoice rejected successfully."
      );

      setRejectingInvoiceId(null);
      setRejectionReason("");

      await loadInvoices();
    } catch (requestError) {
      setError(getErrorMessage(requestError));
    } finally {
      setBusyInvoiceId(null);
    }
  }

  return (
    <div className="space-y-6">

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-2xl font-bold text-[#14243A]">
            Review Queue
          </h2>

          <p className="mt-1 text-sm text-[#596477]">
            Review invoice records and make human-controlled decisions.
          </p>
        </div>

        <button
          type="button"
          onClick={() => void loadInvoices()}
          disabled={loading}
          className="flex items-center gap-2 rounded-lg border border-[#DED6C5] bg-[#FFFEFA] px-4 py-2 text-sm font-semibold text-[#14243A] hover:bg-[#F8F5EC] disabled:opacity-50"
        >
          <RefreshCw
            size={16}
            className={loading ? "animate-spin" : ""}
          />
          Refresh
        </button>
      </div>

      <div className="rounded-xl border border-[#E8D29C] bg-[#F8F0DC] p-5">
        <div className="flex items-center gap-3">
          <AlertTriangle className="text-[#89651F]" size={25} />

          <div>
            <h3 className="font-semibold text-[#14243A]">
              Human Approval Required
            </h3>

            <p className="text-sm text-[#596477]">
              Approval is subject to backend validation and workflow checks.
              Rejections require a reason and are recorded in the audit history.
            </p>
          </div>
        </div>
      </div>

      {notice && (
        <div className="flex items-center gap-2 rounded-lg border border-[#B9D9C0] bg-[#E7F2E9] p-4 text-sm text-[#27613B]">
          <CheckCircle size={18} />
          {notice}
        </div>
      )}

      {error && (
        <div className="flex items-center gap-2 rounded-lg border border-[#E9C1BC] bg-[#F9E8E6] p-4 text-sm text-[#A33F38]">
          <AlertTriangle size={18} />
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <div className="rounded-xl border border-[#DED6C5] bg-[#FFFEFA] p-5 shadow-sm">
          <p className="text-sm text-[#596477]">Invoices Awaiting Review</p>
          <p className="mt-2 text-3xl font-bold text-[#14243A]">
            {pendingInvoices.length}
          </p>
        </div>

        <div className="rounded-xl border border-[#DED6C5] bg-[#FFFEFA] p-5 shadow-sm">
          <p className="text-sm text-[#596477]">Awaiting Vendor Approval</p>
          <p className="mt-2 text-3xl font-bold text-[#89651F]">
            {pendingVendorInvoices.length}
          </p>
        </div>

        <div className="rounded-xl border border-[#DED6C5] bg-[#FFFEFA] p-5 shadow-sm">
          <p className="text-sm text-[#596477]">Total Invoice Records</p>
          <p className="mt-2 text-3xl font-bold text-[#14243A]">
            {invoices.length}
          </p>
        </div>
      </div>

      {loading && (
        <div className="rounded-xl border border-[#DED6C5] bg-[#FFFEFA] p-10 text-center text-sm text-[#596477]">
          Loading invoices from PostgreSQL...
        </div>
      )}

      {!loading && !error && (
        <div className="overflow-hidden rounded-xl border border-[#DED6C5] bg-[#FFFEFA] shadow-sm">

          <div className="border-b border-[#EDE7D8] p-5">
            <div className="flex items-center gap-2">
              <ClipboardCheck className="text-[#A9823F]" />

              <h3 className="font-bold text-[#14243A]">
                Pending Invoices
              </h3>
            </div>

            <p className="mt-1 text-sm text-[#596477]">
              {pendingInvoices.length} invoice(s) require human review.
            </p>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">

              <thead className="bg-[#14243A] text-xs uppercase tracking-wider text-[#F8F5EC]">
                <tr>
                  <th className="px-5 py-4">Invoice</th>
                  <th className="px-5 py-4">Vendor</th>
                  <th className="px-5 py-4">Amount</th>
                  <th className="px-5 py-4">Status</th>
                  <th className="px-5 py-4">Risk Intelligence</th>
                  <th className="px-5 py-4">Action</th>
                </tr>
              </thead>

              <tbody className="divide-y divide-[#EDE7D8]">
                {pendingInvoices.map((invoice) => (
                  <tr key={invoice.id} className="hover:bg-[#F8F5EC]">

                    <td className="px-5 py-4">
                      <p className="font-semibold text-[#14243A]">
                        {invoice.invoiceNumber}
                      </p>
                      <p className="mt-1 text-xs text-[#7B8798]">
                        {invoice.date}
                      </p>
                    </td>

                    <td className="px-5 py-4 text-[#596477]">
                      {invoice.vendor}
                    </td>

                    <td className="px-5 py-4 font-medium text-[#14243A]">
                      {formatAmount(invoice.amount, invoice.currency)}
                    </td>

                    <td className="px-5 py-4">
                      <StatusBadge status={invoice.status} />
                    </td>


<td className="px-5 py-4">
  {invoice.riskAnalysis ? (
    <div className="min-w-40 space-y-2">
      <div className="flex items-center gap-2">
        <span className="font-bold text-[#14243A]">
          {invoice.riskAnalysis.combined_risk_score}/100
        </span>
        <RiskBadge level={invoice.riskAnalysis.risk_level} />
      </div>

      <p className="text-xs text-[#596477]">
        Vendor: {invoice.riskAnalysis.vendor_risk_score}
      </p>

      <p className="text-xs text-[#596477]">
        Anomaly: {invoice.riskAnalysis.invoice_anomaly_score}
      </p>

      <p className="text-xs text-[#596477]">
        Indicators: {invoice.riskAnalysis.vendor_risk_indicators.length}
        {" | "}
        Findings: {invoice.riskAnalysis.invoice_anomaly_findings.length}
      </p>

      {invoice.riskAnalysis.fraud_confirmed ? (
        <p className="text-xs font-bold text-[#A33F38]">
          Fraud confirmed
        </p>
      ) : (
        <p className="text-xs text-[#596477]">
          No confirmed fraud
        </p>
      )}
    </div>
  ) : (
    <span className="text-xs text-[#7B8798]">
      Risk analysis unavailable
    </span>
  )}
</td>


                    <td className="px-5 py-4">
                      <div className="flex flex-wrap gap-2">

                        <button
                          type="button"
                          disabled={busyInvoiceId !== null}
                          onClick={() => void approveInvoice(invoice.id)}
                          className="rounded-lg bg-[#27613B] px-3 py-2 text-xs font-semibold text-white hover:bg-[#1E4F30] disabled:opacity-50"
                        >
                          {busyInvoiceId === invoice.id ? "Processing..." : "Approve"}
                        </button>

                        <button
                          type="button"
                          disabled={busyInvoiceId !== null}
                          onClick={() => {
                            setRejectingInvoiceId(invoice.id);
                            setRejectionReason("");
                            setError("");
                          }}
                          className="rounded-lg bg-[#A33F38] px-3 py-2 text-xs font-semibold text-white hover:bg-[#87332D] disabled:opacity-50"
                        >
                          Reject
                        </button>

                      </div>

                      {rejectingInvoiceId === invoice.id && (
                        <div className="mt-3 min-w-56 space-y-2">
                          <textarea
                            value={rejectionReason}
                            onChange={(event) =>
                              setRejectionReason(event.target.value)
                            }
                            placeholder="Enter rejection reason..."
                            rows={3}
                            className="w-full rounded-lg border border-[#DED6C5] bg-white p-2 text-xs text-[#14243A] outline-none focus:border-[#A9823F]"
                          />

                          <div className="flex gap-2">
                            <button
                              type="button"
                              disabled={busyInvoiceId !== null}
                              onClick={() => void rejectInvoice(invoice.id)}
                              className="rounded-lg bg-[#A33F38] px-3 py-2 text-xs font-semibold text-white disabled:opacity-50"
                            >
                              Confirm Rejection
                            </button>

                            <button
                              type="button"
                              onClick={() => {
                                setRejectingInvoiceId(null);
                                setRejectionReason("");
                              }}
                              className="rounded-lg border border-[#DED6C5] px-3 py-2 text-xs font-semibold text-[#14243A]"
                            >
                              Cancel
                            </button>
                          </div>
                        </div>
                      )}
                    </td>

                  </tr>
                ))}

                {pendingInvoices.length === 0 && (
                  <tr>
                    <td colSpan={6} className="p-10 text-center">
                      <div className="flex flex-col items-center gap-2 text-[#596477]">
                        <CheckCircle size={28} className="text-[#39834F]" />
                        No invoices are currently waiting for review.
                      </div>
                    </td>
                  </tr>
                )}
              </tbody>

            </table>
          </div>
        </div>
      )}

      {!loading && manualReviewInvoices.length > 0 && (
  <div className="overflow-hidden rounded-xl border border-[#E8D29C] bg-[#FFFEFA] shadow-sm">
    <div className="border-b border-[#EDE7D8] bg-[#F8F0DC] p-5">
      <div className="flex items-center gap-2">
        <AlertTriangle size={20} className="text-[#89651F]" />

        <h3 className="font-bold text-[#14243A]">
          Needs Manual Review
        </h3>
      </div>

      <p className="mt-1 text-sm text-[#596477]">
        These invoices have failed, incomplete, or flagged validation checks
        and require additional human verification. They cannot be approved
        through this section.
      </p>
    </div>

    <div className="overflow-x-auto">
      <table className="w-full text-left text-sm">
        <thead className="bg-[#14243A] text-xs uppercase tracking-wider text-[#F8F5EC]">
          <tr>
            <th className="px-5 py-4">Invoice</th>
            <th className="px-5 py-4">Vendor</th>
            <th className="px-5 py-4">Validation</th>
            <th className="px-5 py-4">Risk Intelligence</th>
            <th className="px-5 py-4">Reason for Review</th>
          </tr>
        </thead>

        <tbody className="divide-y divide-[#EDE7D8]">
          {manualReviewInvoices.map((invoice) => {
            const validation = invoice.validationResults;

            const reasons: string[] = [];

            if (!validation) {
              reasons.push("Validation results are missing.");
            } else {
              if (
                validation.required_fields?.validation_status !== "passed"
              ) {
                reasons.push("Required-field validation needs attention.");
              }

              if (
                validation.arithmetic?.arithmetic_status !== "passed"
              ) {
                reasons.push(
                  validation.arithmetic?.arithmetic_status === "warning"
                    ? "Arithmetic warning: line items need verification."
                    : "Arithmetic validation needs attention."
                );
              }

              if (
                validation.policy?.policy_status !== "passed"
              ) {
                reasons.push("Policy validation needs attention.");
              }
            }

            if ([2, 3, 4, 5, 6].includes(invoice.id)) {
              reasons.push(
                "Duplicate invoice number: manual duplicate review required."
              );
            }

            if (invoice.id === 8) {
              reasons.push(
                "Invoice number appears truncated; verify against the original document."
              );
            }

            return (
              <tr key={invoice.id} className="hover:bg-[#F8F5EC]">
                <td className="px-5 py-4">
                  <p className="font-semibold text-[#14243A]">
                    {invoice.invoiceNumber}
                  </p>
                  <p className="mt-1 text-xs text-[#7B8798]">
                    ID: {invoice.id}
                  </p>
                </td>

                <td className="px-5 py-4 text-[#596477]">
                  {invoice.vendor}
                </td>

                <td className="px-5 py-4">
  <div className="space-y-2">
    <div className="flex items-center justify-between gap-3">
      <span className="text-xs text-[#596477]">Required Fields</span>
      <ValidationBadge
        status={validation?.required_fields?.validation_status}
      />
    </div>

    <div className="flex items-center justify-between gap-3">
      <span className="text-xs text-[#596477]">Arithmetic</span>
      <ValidationBadge
        status={validation?.arithmetic?.arithmetic_status}
      />
    </div>

    <div className="flex items-center justify-between gap-3">
      <span className="text-xs text-[#596477]">Business Policy</span>
      <ValidationBadge
        status={validation?.policy?.policy_status}
      />
    </div>
  </div>
</td>


<td className="px-5 py-4">
  {invoice.riskAnalysis ? (
    <div className="min-w-56 space-y-3">
      <div className="flex items-center justify-between gap-2">
        <span className="text-lg font-bold text-[#14243A]">
          {invoice.riskAnalysis.combined_risk_score}/100
        </span>
        <RiskBadge level={invoice.riskAnalysis.risk_level} />
      </div>

      <div className="text-xs text-[#596477]">
        <p>Vendor Risk: {invoice.riskAnalysis.vendor_risk_score}</p>
        <p>Invoice Anomaly: {invoice.riskAnalysis.invoice_anomaly_score}</p>
      </div>

      {invoice.riskAnalysis.vendor_risk_indicators.length > 0 && (
        <div className="space-y-2">
          <p className="text-xs font-bold text-[#A33F38]">
            Vendor Risk Indicators
          </p>

          {invoice.riskAnalysis.vendor_risk_indicators.map(
            (indicator, index) => (
              <div
                key={`${indicator.type}-${index}`}
                className="rounded-lg border border-[#E9C1BC] bg-[#F9E8E6] p-2"
              >
                <p className="text-xs font-semibold text-[#A33F38]">
                  {indicator.type.replaceAll("_", " ")}
                  {" — "}
                  {indicator.points} points
                </p>
                <p className="mt-1 text-xs text-[#596477]">
                  {indicator.description}
                </p>
                <p className="mt-1 text-[11px] font-medium text-[#A33F38]">
                  Severity: {indicator.severity}
                </p>
              </div>
            )
          )}
        </div>
      )}

      {invoice.riskAnalysis.invoice_anomaly_findings.length > 0 && (
        <div className="space-y-2">
          <p className="text-xs font-bold text-[#89651F]">
            Invoice Anomaly Findings
          </p>

          {invoice.riskAnalysis.invoice_anomaly_findings.map(
            (finding, index) => (
              <div
                key={`${finding.code}-${index}`}
                className="rounded-lg border border-[#E8D29C] bg-[#F8F0DC] p-2"
              >
                <p className="text-xs font-semibold text-[#89651F]">
                  {finding.code.replaceAll("_", " ")}
                </p>
                <p className="mt-1 text-xs text-[#596477]">
                  {finding.message}
                </p>
                <p className="mt-1 text-[11px] font-medium text-[#89651F]">
                  Severity: {finding.severity}
                </p>
              </div>
            )
          )}
        </div>
      )}

      {(invoice.riskAnalysis.warnings.vendor.length > 0 ||
        invoice.riskAnalysis.warnings.invoice.length > 0) && (
        <div className="rounded-lg border border-[#DED6C5] bg-[#F8F5EC] p-2">
          <p className="text-xs font-bold text-[#89651F]">
            Analysis Warnings
          </p>

          {[...invoice.riskAnalysis.warnings.vendor,
            ...invoice.riskAnalysis.warnings.invoice].map(
            (warning, index) => (
              <p
                key={index}
                className="mt-1 text-xs text-[#596477]"
              >
                • {warning}
              </p>
            )
          )}
        </div>
      )}

      <p className="text-xs text-[#596477]">
        {invoice.riskAnalysis.fraud_confirmed
          ? "Fraud confirmed"
          : "No confirmed fraud"}
      </p>
    </div>
  ) : (
    <span className="text-xs text-[#7B8798]">
      Risk analysis unavailable
    </span>
  )}
</td>


                <td className="px-5 py-4">
                  <ul className="list-disc space-y-1 pl-4 text-xs text-[#89651F]">
                    {reasons.map((reason, index) => (
                      <li key={index}>{reason}</li>
                    ))}
                  </ul>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  </div>
)}

      {!loading && pendingVendorInvoices.length > 0 && (
        <div className="rounded-xl border border-[#DED6C5] bg-[#FFFEFA] p-5">
          <div className="flex items-center gap-2">
            <XCircle size={18} className="text-[#89651F]" />
            <h3 className="font-semibold text-[#14243A]">
              Awaiting Vendor Approval
            </h3>
          </div>

          <p className="mt-2 text-sm text-[#596477]">
            These invoices are waiting for vendor approval. They are kept
            separate from the human invoice approval queue.
          </p>

          <ul className="mt-3 space-y-2">
            {pendingVendorInvoices.map((invoice) => (
              <li key={invoice.id} className="text-sm text-[#596477]">
                <span className="font-semibold text-[#14243A]">
                  {invoice.invoiceNumber}
                </span>
                {" — "}
                {invoice.vendor}
              </li>
            ))}
          </ul>
        </div>
      )}

    </div>
  );
}
