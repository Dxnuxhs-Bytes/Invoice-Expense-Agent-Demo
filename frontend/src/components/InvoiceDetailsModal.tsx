
import { useEffect, useState } from "react";
import {
  X,
  FileText,
  Clock,
  CheckCircle2,
  XCircle,
  AlertCircle,
  Loader2,
  BrainCircuit,
  Play,
  ShieldCheck,
} from "lucide-react";

import api from "../lib/api";
import type {
  LangGraphAnalysisReport,
  LangGraphAnalysisResponse,
} from "../types";

interface InvoiceDetailsModalProps {
  invoiceId: number;
  onClose: () => void;
}

interface LineItem {
  id: number;
  description: string;
  quantity: number | string | null;
  unit_price: number | string | null;
  amount: number | string | null;
}

interface ValidationSection {
  validation_status?: string;
  arithmetic_status?: string;
  policy_status?: string;
  checks?: Record<string, string>;
  errors?: string[];
  warnings?: string[];
}

interface InvoiceDetails {
  id: number;
  vendor_id: number | null;
  vendor_name: string | null;
  vendor_approved: boolean | null;
  invoice_number: string | null;
  invoice_date: string | null;
  currency: string;
  subtotal: number | string | null;
  tax_amount: number | string | null;
  total_amount: number | string | null;
  original_filename: string | null;
  status: string;
  extraction_confidence: Record<string, unknown> | null;
  validation_results: {
    required_fields?: ValidationSection;
    arithmetic?: ValidationSection;
    policy?: ValidationSection;
  } | null;
  created_at: string;
  line_items: LineItem[];
}

interface AuditEvent {
  id: number;
  action: string;
  details: string;
  performed_by: string;
  created_at: string;
}

interface AuditResponse {
  invoice_id: number;
  total: number;
  audit_history: AuditEvent[];
}

function formatAmount(
  value: number | string | null,
  currency: string
): string {
  const amount = Number(value);

  if (value === null || !Number.isFinite(amount)) {
    return "Not available";
  }

  try {
    return new Intl.NumberFormat("en-IN", {
      style: "currency",
      currency,
      maximumFractionDigits: 2,
    }).format(amount);
  } catch {
    return `${currency} ${amount.toLocaleString("en-IN")}`;
  }
}

function formatDate(value: string | null): string {
  if (!value) return "Not available";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return value;
  }

  return date.toLocaleDateString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

function formatTimestamp(value: string): string {
  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return value;
  }

  return date.toLocaleString("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

function formatLabel(value: string): string {
  return value
    .replace(/_/g, " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function ValidationCard({
  title,
  section,
  statusKey,
}: {
  title: string;
  section?: ValidationSection;
  statusKey: keyof ValidationSection;
}) {
  if (!section) return null;

  const status = section[statusKey] as string | undefined;
  const passed = status === "passed";

  return (
    <div className="rounded-lg border border-[#DED6C5] bg-[#FFFEFA] p-4">
      <div className="mb-3 flex items-center justify-between gap-2">
        <h4 className="font-semibold text-[#14243A]">{title}</h4>

        <span
          className={`rounded-full px-3 py-1 text-xs font-semibold ${
            passed
              ? "bg-green-100 text-green-800"
              : "bg-amber-100 text-amber-800"
          }`}
        >
          {status ? formatLabel(status) : "Not available"}
        </span>
      </div>

      <div className="space-y-2">
        {Object.entries(section.checks || {}).map(([name, result]) => (
          <div
            key={name}
            className="flex items-center justify-between gap-3 text-sm"
          >
            <span className="text-[#596477]">
              {formatLabel(name)}
            </span>

            <span
              className={
                result === "passed"
                  ? "font-medium text-green-700"
                  : "font-medium text-amber-700"
              }
            >
              {formatLabel(result)}
            </span>
          </div>
        ))}
      </div>

      {section.errors && section.errors.length > 0 && (
        <div className="mt-3 space-y-1 border-t border-[#EDE7D8] pt-3">
          {section.errors.map((error, index) => (
            <p key={index} className="text-sm text-red-700">
              {error}
            </p>
          ))}
        </div>
      )}

      {section.warnings && section.warnings.length > 0 && (
        <div className="mt-3 space-y-1 border-t border-[#EDE7D8] pt-3">
          {section.warnings.map((warning, index) => (
            <p key={index} className="text-sm text-amber-700">
              {warning}
            </p>
          ))}
        </div>
      )}
    </div>
  );
}

export default function InvoiceDetailsModal({
  invoiceId,
  onClose,
}: InvoiceDetailsModalProps) {
  const [invoice, setInvoice] = useState<InvoiceDetails | null>(null);
  const [auditHistory, setAuditHistory] = useState<AuditEvent[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [analysisResult, setAnalysisResult] =
    useState<LangGraphAnalysisReport | null>(null);
  const [analysisLoading, setAnalysisLoading] = useState(false);
  const [analysisError, setAnalysisError] = useState("");
  const [documentPreviewUrl, setDocumentPreviewUrl] = useState<string | null>(null);
const [documentLoading, setDocumentLoading] = useState(true);
const [documentError, setDocumentError] = useState("");

  async function runLangGraphAnalysis() {
    try {
      setAnalysisLoading(true);
      setAnalysisError("");

      const response = await api.post<LangGraphAnalysisResponse>(
        `/api/v1/workflows/invoices/${invoiceId}/analyze`,
        {}
      );

      setAnalysisResult(response.data.analysis);

      // Refresh the audit timeline to include the new analysis event.
      try {
        const auditResponse = await api.get<AuditResponse>(
          `/api/v1/invoices/${invoiceId}/audit-history`
        );
        setAuditHistory(auditResponse.data.audit_history);
      } catch {
        // Analysis succeeded; an audit refresh failure should not hide it.
      }
    } catch (requestError: unknown) {
      setAnalysisResult(null);

      let message = "LangGraph analysis failed. Please try again.";

      if (
        typeof requestError === "object" &&
        requestError !== null &&
        "response" in requestError
      ) {
        const response = (
          requestError as {
            response?: {
              data?: {
                detail?: unknown;
              };
            };
          }
        ).response;

        const detail = response?.data?.detail;

        if (typeof detail === "string") {
          message = detail;
        } else if (
          typeof detail === "object" &&
          detail !== null &&
          "errors" in detail &&
          Array.isArray(detail.errors)
        ) {
          message = detail.errors.join(" ");
        }
      }

      setAnalysisError(message);
    } finally {
      setAnalysisLoading(false);
    }
  }

  useEffect(() => {
    let active = true;

    async function loadDetails() {
      try {
        setLoading(true);
        setError("");

        const [invoiceResponse, auditResponse] = await Promise.all([
          api.get<InvoiceDetails>(`/api/v1/invoices/${invoiceId}`),
          api.get<AuditResponse>(
            `/api/v1/invoices/${invoiceId}/audit-history`
          ),
        ]);

        if (!active) return;

        setInvoice(invoiceResponse.data);
        setAuditHistory(auditResponse.data.audit_history);
      } catch {
        if (active) {
          setError(
            "Unable to load invoice details or audit history. Please try again."
          );
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    loadDetails();

    return () => {
      active = false;
    };
  }, [invoiceId]);

useEffect(() => {
  let active = true;
  let objectUrl: string | null = null;

  async function loadDocument() {
    try {
      setDocumentLoading(true);
      setDocumentError("");
      setDocumentPreviewUrl(null);

      const response = await api.get<Blob>(
        `/api/v1/invoices/${invoiceId}/document`,
        {
          responseType: "blob",
        }
      );

      const url = URL.createObjectURL(response.data);

      if (active) {
        objectUrl = url;
        setDocumentPreviewUrl(url);
      } else {
        URL.revokeObjectURL(url);
      }
    } catch {
      if (active) {
        setDocumentError(
          "Unable to load the original invoice document. Please check your login."
        );
      }
    } finally {
      if (active) {
        setDocumentLoading(false);
      }
    }
  }

  loadDocument();

  return () => {
    active = false;

    if (objectUrl) {
      URL.revokeObjectURL(objectUrl);
    }
  };
}, [invoiceId]);

  const statusColors: Record<string, string> = {
    approved: "bg-green-100 text-green-800",
    rejected: "bg-red-100 text-red-800",
    pending_vendor_approval: "bg-amber-100 text-amber-800",
    ready_for_approval: "bg-blue-100 text-blue-800",
    extracted: "bg-blue-100 text-blue-800",
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-[#0B1728]/60 p-3 sm:p-6"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="invoice-details-title"
        className="flex max-h-[92vh] w-full max-w-4xl flex-col overflow-hidden rounded-2xl border border-[#DED6C5] bg-[#F8F5EC] shadow-2xl"
      >
        <div className="flex items-center justify-between border-b border-[#DED6C5] bg-[#14243A] px-5 py-4 text-[#F8F5EC]">
          <div className="flex items-center gap-3">
            <FileText size={22} className="text-[#DCC28C]" />

            <div>
              <h2
                id="invoice-details-title"
                className="font-bold"
              >
                Invoice Details
              </h2>

              <p className="text-xs text-[#D7DFE8]">
                Invoice ID: {invoiceId}
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={onClose}
            aria-label="Close invoice details"
            className="rounded-lg p-2 hover:bg-white/10"
          >
            <X size={20} />
          </button>
        </div>

        <div className="overflow-y-auto p-5 sm:p-6">
          {loading && (
            <div className="flex min-h-64 flex-col items-center justify-center gap-3">
              <Loader2
                size={32}
                className="animate-spin text-[#C6A15B]"
              />
              <p className="text-sm text-[#596477]">
                Loading invoice details...
              </p>
            </div>
          )}

          {error && !loading && (
            <div className="flex items-center gap-3 rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
              <AlertCircle size={20} />
              {error}
            </div>
          )}

          {!loading && !error && invoice && (
            <div className="space-y-7">
              <section>
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <p className="text-sm text-[#596477]">
                      Invoice Number
                    </p>

                    <h3 className="mt-1 text-xl font-bold text-[#14243A]">
                      {invoice.invoice_number || `INV-${invoice.id}`}
                    </h3>

                    <p className="mt-1 text-sm text-[#596477]">
                      {invoice.original_filename || "File name unavailable"}
                    </p>
                  </div>

                  <span
                    className={`rounded-full px-3 py-1.5 text-xs font-semibold ${
                      statusColors[invoice.status] ||
                      "bg-gray-100 text-gray-700"
                    }`}
                  >
                    {formatLabel(invoice.status)}
                  </span>
                </div>

                <div className="mt-5 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
                  <div className="rounded-lg bg-[#FFFEFA] p-4">
                    <p className="text-xs text-[#596477]">Vendor</p>
                    <p className="mt-1 font-semibold text-[#14243A]">
                      {invoice.vendor_name || "Unknown Vendor"}
                    </p>
                  </div>

                  <div className="rounded-lg bg-[#FFFEFA] p-4">
                    <p className="text-xs text-[#596477]">Invoice Date</p>
                    <p className="mt-1 font-semibold text-[#14243A]">
                      {formatDate(invoice.invoice_date)}
                    </p>
                  </div>

                  <div className="rounded-lg bg-[#FFFEFA] p-4">
                    <p className="text-xs text-[#596477]">Total Amount</p>
                    <p className="mt-1 font-bold text-[#14243A]">
                      {formatAmount(invoice.total_amount, invoice.currency)}
                    </p>
                  </div>
                </div>
              </section>

              <section>
                <h3 className="mb-3 font-bold text-[#14243A]">
                  Financial Summary
                </h3>

                <div className="space-y-2 rounded-lg border border-[#DED6C5] bg-[#FFFEFA] p-4 text-sm">
                  <div className="flex justify-between gap-3">
                    <span className="text-[#596477]">Subtotal</span>
                    <span className="font-medium text-[#14243A]">
                      {formatAmount(invoice.subtotal, invoice.currency)}
                    </span>
                  </div>

                  <div className="flex justify-between gap-3">
                    <span className="text-[#596477]">Tax</span>
                    <span className="font-medium text-[#14243A]">
                      {formatAmount(invoice.tax_amount, invoice.currency)}
                    </span>
                  </div>

                  <div className="flex justify-between gap-3 border-t border-[#EDE7D8] pt-3">
                    <span className="font-bold text-[#14243A]">Total</span>
                    <span className="font-bold text-[#14243A]">
                      {formatAmount(invoice.total_amount, invoice.currency)}
                    </span>
                  </div>
                </div>
              </section>

              

<section>
  <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
    <h3 className="font-bold text-[#14243A]">
      Original Invoice Document
    </h3>

    {documentPreviewUrl && (
      <div className="flex items-center gap-3">
        <a
          href={documentPreviewUrl}
          target="_blank"
          rel="noopener noreferrer"
          className="rounded-lg border border-[#C6A15B] px-4 py-2 text-sm font-semibold text-[#A9823F] hover:bg-[#EDE7D8]"
        >
          Open Original
        </a>

        <a
          href={documentPreviewUrl}
          download={invoice.original_filename || "invoice"}
          className="rounded-lg border border-[#C6A15B] bg-[#DCC28C] px-4 py-2 text-sm font-semibold text-[#14243A] hover:bg-[#C6A15B]"
        >
          Download Invoice
        </a>
      </div>
    )}
  </div>

  {documentLoading ? (
    <div className="rounded-lg border border-[#DED6C5] bg-[#FFFEFA] p-6 text-center text-sm text-[#596477]">
      <Loader2 className="mx-auto mb-2 animate-spin" size={22} />
      Loading original invoice document...
    </div>
  ) : documentError ? (
    <p className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
      {documentError}
    </p>
  ) : documentPreviewUrl &&
    invoice.original_filename?.toLowerCase().endsWith(".pdf") ? (
    <iframe
      src={documentPreviewUrl}
      title="Original invoice document"
      className="h-[500px] w-full rounded-lg border border-[#DED6C5] bg-white"
    />
  ) : documentPreviewUrl &&
    invoice.original_filename?.toLowerCase().match(/\.(png|jpg|jpeg)$/) ? (
    <div className="overflow-hidden rounded-lg border border-[#DED6C5] bg-white p-3">
      <img
        src={documentPreviewUrl}
        alt="Original uploaded invoice"
        className="mx-auto max-h-[600px] max-w-full object-contain"
      />
    </div>
  ) : (
    <p className="rounded-lg border border-[#DED6C5] bg-[#FFFEFA] p-4 text-sm text-[#596477]">
      Preview is unavailable for this document format.
    </p>
  )}
</section>

              <section>
                <h3 className="mb-3 font-bold text-[#14243A]">
                  Vendor Verification
                </h3>

                <div className="flex items-center gap-3 rounded-lg border border-[#DED6C5] bg-[#FFFEFA] p-4">
                  {invoice.vendor_approved ? (
                    <CheckCircle2 className="text-green-700" size={22} />
                  ) : (
                    <AlertCircle className="text-amber-700" size={22} />
                  )}

                  <div>
                    <p className="font-semibold text-[#14243A]">
                      {invoice.vendor_approved === null
                        ? "Vendor status unavailable"
                        : invoice.vendor_approved
                          ? "Vendor Approved"
                          : "Vendor Not Approved"}
                    </p>

                    <p className="text-xs text-[#596477]">
                      Vendor ID: {invoice.vendor_id ?? "Not available"}
                    </p>
                  </div>
                </div>
              </section>

              <section>
                <h3 className="mb-3 font-bold text-[#14243A]">
                  Line Items
                </h3>

                <div className="overflow-x-auto rounded-lg border border-[#DED6C5] bg-[#FFFEFA]">
                  <table className="w-full min-w-[520px] text-left text-sm">
                    <thead className="bg-[#14243A] text-xs text-[#F8F5EC]">
                      <tr>
                        <th className="px-4 py-3">Description</th>
                        <th className="px-4 py-3">Quantity</th>
                        <th className="px-4 py-3">Unit Price</th>
                        <th className="px-4 py-3">Amount</th>
                      </tr>
                    </thead>

                    <tbody className="divide-y divide-[#EDE7D8]">
                      {invoice.line_items.map((item) => (
                        <tr key={item.id}>
                          <td className="px-4 py-3 font-medium text-[#14243A]">
                            {item.description}
                          </td>

                          <td className="px-4 py-3 text-[#596477]">
                            {item.quantity ?? "—"}
                          </td>

                          <td className="px-4 py-3 text-[#596477]">
                            {formatAmount(item.unit_price, invoice.currency)}
                          </td>

                          <td className="px-4 py-3 font-semibold text-[#14243A]">
                            {formatAmount(item.amount, invoice.currency)}
                          </td>
                        </tr>
                      ))}

                      {invoice.line_items.length === 0 && (
                        <tr>
                          <td
                            colSpan={4}
                            className="px-4 py-6 text-center text-[#596477]"
                          >
                            No line items available.
                          </td>
                        </tr>
                      )}
                    </tbody>
                  </table>
                </div>
              </section>

              <section>
                <h3 className="mb-3 font-bold text-[#14243A]">
                  Validation Results
                </h3>

                <div className="grid grid-cols-1 gap-3 lg:grid-cols-3">
                  <ValidationCard
                    title="Required Fields"
                    section={invoice.validation_results?.required_fields}
                    statusKey="validation_status"
                  />

                  <ValidationCard
                    title="Arithmetic"
                    section={invoice.validation_results?.arithmetic}
                    statusKey="arithmetic_status"
                  />

                  <ValidationCard
                    title="Business Policy"
                    section={invoice.validation_results?.policy}
                    statusKey="policy_status"
                  />
                </div>
              </section>

              <section className="rounded-xl border border-[#DED6C5] bg-[#FFFEFA] p-5">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="flex items-center gap-2">
                    <BrainCircuit size={21} className="text-[#C6A15B]" />
                    <h3 className="font-bold text-[#14243A]">
                      LangGraph Invoice Analysis
                    </h3>
                  </div>

                  <button
                    type="button"
                    onClick={runLangGraphAnalysis}
                    disabled={analysisLoading}
                    className="inline-flex items-center gap-2 rounded-lg bg-[#14243A] px-4 py-2 text-sm font-semibold text-white hover:bg-[#203650] disabled:cursor-not-allowed disabled:opacity-60"
                  >
                    {analysisLoading ? (
                      <Loader2 size={16} className="animate-spin" />
                    ) : (
                      <Play size={16} />
                    )}
                    {analysisLoading
                      ? "Analyzing..."
                      : analysisResult
                        ? "Run Again"
                        : "Run LangGraph Analysis"}
                  </button>
                </div>

                <div className="mt-4 flex items-start gap-3 rounded-lg border border-[#DCC28C] bg-[#F8F5EC] p-3">
                  <ShieldCheck size={20} className="mt-0.5 shrink-0 text-[#A9823F]" />
                  <div>
                    <p className="text-sm font-semibold text-[#14243A]">
                      Advisory Only ? No Automatic Approval
                    </p>
                    <p className="mt-1 text-xs text-[#596477]">
                      This analysis provides risk and policy insights only.
                      It does not approve, reject, or change the invoice status.
                      Human review remains required.
                    </p>
                  </div>
                </div>

                {analysisLoading && (
                  <div className="mt-4 flex items-center gap-3 rounded-lg bg-[#F8F5EC] p-4 text-sm text-[#596477]">
                    <Loader2 size={19} className="animate-spin text-[#C6A15B]" />
                    Running invoice context, risk, and advisory report nodes...
                  </div>
                )}

                {analysisError && (
                  <div className="mt-4 flex items-start gap-2 rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
                    <AlertCircle size={19} className="mt-0.5 shrink-0" />
                    <div>
                      <p className="font-semibold">Analysis failed</p>
                      <p className="mt-1">{analysisError}</p>
                    </div>
                  </div>
                )}

                {analysisResult && (
                  <div className="mt-5 space-y-5">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <p className="text-xs text-[#596477]">Workflow status</p>
                        <p className="mt-1 font-semibold text-[#14243A]">
                          {formatLabel(analysisResult.analysis_status)}
                        </p>
                      </div>

                      <span className="rounded-full bg-green-100 px-3 py-1 text-xs font-semibold text-green-800">
                        Completed
                      </span>
                    </div>

                    {analysisResult.combined_risk &&
                      "combined_risk_score" in analysisResult.combined_risk && (
                        <div>
                          <h4 className="mb-3 font-semibold text-[#14243A]">
                            Combined Risk Assessment
                          </h4>

                          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                            <div className="rounded-lg bg-[#F8F5EC] p-3">
                              <p className="text-xs text-[#596477]">Combined Risk</p>
                              <p className="mt-1 text-2xl font-bold text-[#14243A]">
                                {analysisResult.combined_risk.combined_risk_score}/100
                              </p>
                              <p className="text-xs font-semibold text-[#A9823F]">
                                {formatLabel(analysisResult.combined_risk.risk_level)}
                              </p>
                            </div>

                            <div className="rounded-lg bg-[#F8F5EC] p-3">
                              <p className="text-xs text-[#596477]">Vendor Risk</p>
                              <p className="mt-1 text-xl font-bold text-[#14243A]">
                                {analysisResult.combined_risk.vendor_risk_score}/100
                              </p>
                            </div>

                            <div className="rounded-lg bg-[#F8F5EC] p-3">
                              <p className="text-xs text-[#596477]">Invoice Anomaly</p>
                              <p className="mt-1 text-xl font-bold text-[#14243A]">
                                {analysisResult.combined_risk.invoice_anomaly_score}/100
                              </p>
                            </div>
                          </div>

                          <p className="mt-2 text-xs text-[#596477]">
                            Weighted formula: 40% vendor risk + 60% invoice anomaly.
                          </p>

                          {(
                            analysisResult.combined_risk.vendor_risk_indicators.length > 0 ||
                            analysisResult.combined_risk.invoice_anomaly_findings.length > 0
                          ) && (
                            <div className="mt-3 space-y-2">
                              {analysisResult.combined_risk.vendor_risk_indicators.map(
                                (item, index) => (
                                  <p key={`vendor-${index}`} className="text-sm text-[#596477]">
                                    Vendor indicator: {typeof item === "string" ? item : JSON.stringify(item)}
                                  </p>
                                )
                              )}
                              {analysisResult.combined_risk.invoice_anomaly_findings.map(
                                (item, index) => (
                                  <p key={`anomaly-${index}`} className="text-sm text-[#596477]">
                                    Anomaly finding: {typeof item === "string" ? item : JSON.stringify(item)}
                                  </p>
                                )
                              )}
                            </div>
                          )}

                          {[...analysisResult.combined_risk.warnings.vendor,
                            ...analysisResult.combined_risk.warnings.invoice].map(
                            (warning, index) => (
                              <p key={index} className="mt-2 text-xs text-amber-700">
                                Warning: {warning}
                              </p>
                            )
                          )}
                        </div>
                      )}

                    <div>
                      <h4 className="mb-2 font-semibold text-[#14243A]">
                        RAG Policy Evidence
                      </h4>
                      <p className="rounded-lg bg-[#F8F5EC] p-3 text-sm text-[#596477]">
                        Evidence status:{" "}
                        <span className="font-semibold text-[#14243A]">
                          {String(
                            analysisResult.rag_policy_assessment.status ?? "unavailable"
                          )}
                        </span>
                      </p>
                      <p className="mt-1 text-xs text-[#596477]">
                        RAG evidence is advisory and does not determine invoice approval.
                      </p>
                    </div>

                    <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                      <div className="rounded-xl border border-[#DED6C5] bg-[#FFFEFA] p-4">
                        <p className="text-xs font-medium text-[#596477]">
                          Analysis Type
                        </p>
                        <p className="mt-2 text-sm font-bold text-[#A9823F]">
                          {formatLabel(analysisResult.analysis_type)}
                        </p>
                      </div>

                      <div className="rounded-xl border border-[#DED6C5] bg-[#FFFEFA] p-4">
                        <p className="text-xs font-medium text-[#596477]">
                          Automatic Decision
                        </p>
                        <p className="mt-2 text-sm font-bold text-green-700">
                          {String(analysisResult.automatic_decision)}
                        </p>
                      </div>

                      <div className="rounded-xl border border-[#DED6C5] bg-[#FFFEFA] p-4">
                        <p className="text-xs font-medium text-[#596477]">
                          Approval Decision
                        </p>
                        <p className="mt-2 text-sm font-bold text-[#14243A]">
                          {analysisResult.approval_decision === null
                            ? "None"
                            : String(analysisResult.approval_decision)}
                        </p>
                      </div>
                    </div>

                    <div>
                      <h4 className="mb-3 font-semibold text-[#14243A]">
                        Node Execution Trace
                      </h4>
                      <div className="space-y-2">
                        {analysisResult.execution_metadata.execution_order.map(
                          (node, index) => {
                            const status =
                              analysisResult.execution_metadata.node_statuses[node] ??
                              "unknown";

                            return (
                              <div
                                key={node}
                                className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-[#F8F5EC] p-3 text-sm"
                              >
                                <span className="font-medium text-[#14243A]">
                                  {index + 1}. {formatLabel(node)}
                                </span>
                                <span className={
                                  status === "completed"
                                    ? "font-semibold text-green-700"
                                    : status === "failed"
                                      ? "font-semibold text-red-700"
                                      : "font-semibold text-amber-700"
                                }>
                                  {formatLabel(status)}
                                </span>
                              </div>
                            );
                          }
                        )}
                      </div>

                      <p className="mt-2 text-xs text-[#596477]">
                        Nodes executed: {analysisResult.execution_metadata.nodes_executed}
                      </p>
                    </div>

                    {analysisResult.execution_metadata.failed_nodes.length > 0 && (
                      <div className="rounded-lg border border-red-200 bg-red-50 p-3">
                        <p className="font-semibold text-red-700">Failed nodes</p>
                        {analysisResult.execution_metadata.failed_nodes.map((node) => (
                          <p key={node} className="mt-1 text-sm text-red-700">
                            {formatLabel(node)}
                          </p>
                        ))}
                      </div>
                    )}

                    {analysisResult.errors.length > 0 && (
                      <div className="rounded-lg border border-amber-200 bg-amber-50 p-3">
                        {analysisResult.errors.map((item, index) => (
                          <p key={index} className="text-sm text-amber-800">
                            {item}
                          </p>
                        ))}
                      </div>
                    )}


                  </div>
                )}
              </section>

              <section>
                <div className="mb-4 flex items-center gap-2">
                  <Clock size={19} className="text-[#C6A15B]" />

                  <h3 className="font-bold text-[#14243A]">
                    Audit Timeline
                  </h3>

                  <span className="rounded-full bg-[#EDE7D8] px-2 py-1 text-xs font-semibold text-[#596477]">
                    {auditHistory.length} events
                  </span>
                </div>

                {auditHistory.length === 0 ? (
                  <p className="rounded-lg bg-[#FFFEFA] p-4 text-sm text-[#596477]">
                    No audit events recorded.
                  </p>
                ) : (
                  <div className="space-y-4">
                    {auditHistory.map((event, index) => (
                      <div key={event.id} className="relative flex gap-3">
                        <div className="flex flex-col items-center">
                          {event.action === "INVOICE_APPROVED" ? (
                            <CheckCircle2
                              size={20}
                              className="text-green-700"
                            />
                          ) : event.action === "INVOICE_REJECTED" ? (
                            <XCircle
                              size={20}
                              className="text-red-700"
                            />
                          ) : (
                            <span className="mt-1 h-3 w-3 rounded-full bg-[#C6A15B]" />
                          )}

                          {index !== auditHistory.length - 1 && (
                            <span className="mt-1 min-h-8 w-px flex-1 bg-[#DED6C5]" />
                          )}
                        </div>

                        <div className="min-w-0 flex-1 rounded-lg border border-[#DED6C5] bg-[#FFFEFA] p-3">
                          <p className="font-semibold text-[#14243A]">
                            {formatLabel(event.action)}
                          </p>

                          <p className="mt-1 whitespace-pre-wrap break-words text-sm text-[#596477]">
                            {event.details}
                          </p>

                          <div className="mt-2 flex flex-wrap justify-between gap-2 text-xs text-[#7B8798]">
                            <span>
                              Performed by: {event.performed_by}
                            </span>

                            <span>
                              {formatTimestamp(event.created_at)}
                            </span>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </section>
            </div>
          )}
        </div>

        <div className="flex justify-end border-t border-[#DED6C5] bg-[#FFFEFA] px-5 py-3">
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg bg-[#14243A] px-5 py-2 text-sm font-semibold text-white hover:bg-[#203650]"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
}
