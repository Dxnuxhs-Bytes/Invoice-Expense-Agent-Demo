import { useCallback, useEffect, useMemo, useState } from "react";

import {
  RefreshCw,
  FileText,
  IndianRupee,
  Building2,
  ShieldAlert,
} from "lucide-react";

import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Legend,
} from "recharts";

import api from "../lib/api";
import type { Invoice, InvoiceStatus } from "../types";

// Backend invoice structure
interface DatabaseInvoice {
  id: number;
  vendor_name: string | null;
  invoice_number: string | null;
  invoice_date: string | null;
  currency: string;
  total_amount: number | string | null;
  status: string;
}

interface InvoiceListResponse {
  total: number;
  invoices: DatabaseInvoice[];
}

// Backend vendor structure
interface Vendor {
  id: number;
  vendor_name: string;
  email: string | null;
  phone: string | null;
  is_approved: boolean;
  created_at: string;
}

interface VendorListResponse {
  total: number;
  vendors: Vendor[];
}

// Backend risk structure
interface VendorRiskAnalysis {
  vendor_id: number;
  vendor_name: string;
  risk_score: number;
  risk_level: "low" | "medium" | "high";
  total_invoices: number;
  approved_vendor: boolean;
  failed_validation_count: number;
  rejected_invoice_count: number;
  amount_outlier_count: number;
  risk_indicators: {
    type: string;
    severity: string;
    points: number;
    description: string;
  }[];
  fraud_confirmed: boolean;
}

interface VendorRiskResponse {
  message: string;
  analysis: VendorRiskAnalysis;
}

interface VendorWithRisk extends Vendor {
  risk: VendorRiskAnalysis | null;
}

interface MonthlyRecord {
  label: string;
  amount: number;
  count: number;
}

interface VendorRecord {
  vendor: string;
  count: number;
  amount: number;
}


interface LangGraphAnalysisHistoryItem {
  audit_id: number;
  invoice_id: number | null;
  status: string;
  action: string;
  analysis_type: string;
  performed_by: string;
  created_at: string | null;
  errors: string[];
  error_type: string | null;
  execution_metadata: {
    workflow_status?: string;
    nodes_executed?: number;
    execution_order?: string[];
    node_statuses?: Record<string, string>;
    failed_nodes?: string[];
  };
}

interface LangGraphAnalysisHistoryResponse {
  message: string;
  summary: {
    total_runs: number;
    successful_runs: number;
    failed_runs: number;
    success_rate: number;
    node_status_counts: Record<string, number>;
  };
  total: number;
  skip: number;
  limit: number;
  history: LangGraphAnalysisHistoryItem[];
}

const chartColors = {
  approved: "#27613B",
  pending: "#C6A15B",
  vendor: "#A9823F",
  processing: "#416A94",
  rejected: "#B94B43",
  low: "#4C956C",
  medium: "#D5A33D",
  high: "#C65A50",
};

function mapStatus(status: string): InvoiceStatus {
  switch (status.toLowerCase()) {
    case "approved":
      return "Approved";

    case "rejected":
      return "Rejected";

    case "extracted":
    case "pending":
    case "pending_review":
    case "ready_for_approval":
      return "Pending Review";

    case "pending_vendor_approval":
      return "Pending Vendor Approval";

    case "processing":
      return "Processing";

    default:
      return "Processing";
  }
}

function formatCurrency(amount: number): string {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(amount);
}

function formatCompactCurrency(amount: number): string {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    notation: "compact",
    maximumFractionDigits: 2,
  }).format(amount);
}

export default function Analytics() {
  const [invoices, setInvoices] = useState<Invoice[]>([]);
  const [vendors, setVendors] = useState<VendorWithRisk[]>([]);
  const [analysisHistory, setAnalysisHistory] =
    useState<LangGraphAnalysisHistoryResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadAnalytics = useCallback(async () => {
    try {
      setLoading(true);
      setError("");

      // Fetch all invoice records
      const allRecords: DatabaseInvoice[] = [];

      let totalRecords = 0;
      let skip = 0;

      do {
        const response = await api.get<InvoiceListResponse>(
          "/api/v1/invoices/",
          {
            params: {
              skip,
              limit: 100,
            },
          }
        );

        allRecords.push(...response.data.invoices);
        totalRecords = response.data.total;
        skip += response.data.invoices.length;

        if (response.data.invoices.length === 0) {
          break;
        }
      } while (skip < totalRecords);

      const mappedInvoices: Invoice[] = allRecords.map((item) => {
        const parsedAmount =
          item.total_amount === null
            ? null
            : Number(item.total_amount);

        return {
          id: item.id,
          invoiceNumber: item.invoice_number || `INV-${item.id}`,
          vendor: item.vendor_name || "Unknown Vendor",
          date: item.invoice_date || "Not available",
          amount:
            parsedAmount !== null && Number.isFinite(parsedAmount)
              ? parsedAmount
              : null,
          currency: item.currency || "INR",
          status: mapStatus(item.status),
        };
      });

      setInvoices(mappedInvoices);

      // Fetch vendors
      const vendorResponse = await api.get<VendorListResponse>(
        "/api/v1/vendors/"
      );

      // Fetch each vendor's risk assessment
      const vendorRecords = await Promise.all(
        vendorResponse.data.vendors.map(async (vendor) => {
          try {
            const riskResponse =
              await api.get<VendorRiskResponse>(
                `/api/v1/risk/vendors/${vendor.id}`
              );

            return {
              ...vendor,
              risk: riskResponse.data.analysis,
            };
          } catch {
            return {
              ...vendor,
              risk: null,
            };
          }
        })
      );

      setVendors(vendorRecords);

      // Fetch recent LangGraph analysis history independently
      try {
        const analysisResponse =
          await api.get<LangGraphAnalysisHistoryResponse>(
            "/api/v1/workflows/analysis-history",
            {
              params: {
                skip: 0,
                limit: 10,
              },
            }
          );

        setAnalysisHistory(analysisResponse.data);
      } catch {
        setAnalysisHistory(null);
      }
    } catch {
      setError(
        "Unable to retrieve analytics data. Check that the backend and PostgreSQL are running."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAnalytics();
  }, [loadAnalytics]);

  // Invoice statistics
  const invoiceStats = useMemo(() => {
    const totalAmount = invoices.reduce(
      (sum, invoice) => sum + (invoice.amount ?? 0),
      0
    );

    return {
      total: invoices.length,
      totalAmount,
      approved: invoices.filter(
        (invoice) => invoice.status === "Approved"
      ).length,
      pending: invoices.filter(
        (invoice) => invoice.status === "Pending Review"
      ).length,
      pendingVendor: invoices.filter(
        (invoice) => invoice.status === "Pending Vendor Approval"
      ).length,
      processing: invoices.filter(
        (invoice) => invoice.status === "Processing"
      ).length,
      rejected: invoices.filter(
        (invoice) => invoice.status === "Rejected"
      ).length,
    };
  }, [invoices]);

  // Monthly invoice amount and count
  const monthlyData = useMemo(() => {
    const now = new Date();

    const months: MonthlyRecord[] = Array.from(
      { length: 6 },
      (_, index) => {
        const date = new Date(
          now.getFullYear(),
          now.getMonth() - 5 + index,
          1
        );

        return {
          label: date.toLocaleDateString("en-IN", {
            month: "short",
            year: "2-digit",
          }),
          amount: 0,
          count: 0,
        };
      }
    );

    const monthDates = Array.from(
      { length: 6 },
      (_, index) =>
        new Date(
          now.getFullYear(),
          now.getMonth() - 5 + index,
          1
        )
    );

    invoices.forEach((invoice) => {
      if (
        !invoice.date ||
        invoice.date === "Not available"
      ) {
        return;
      }

      const date = new Date(`${invoice.date}T00:00:00`);

      if (Number.isNaN(date.getTime())) {
        return;
      }

      const monthIndex = monthDates.findIndex(
        (month) =>
          month.getFullYear() === date.getFullYear() &&
          month.getMonth() === date.getMonth()
      );

      if (monthIndex !== -1) {
        months[monthIndex].count += 1;
        months[monthIndex].amount += invoice.amount ?? 0;
      }
    });

    return months;
  }, [invoices]);

  // Invoice status distribution
  const statusData = useMemo(
    () => [
      { name: "Approved", value: invoiceStats.approved },
      { name: "Pending Review", value: invoiceStats.pending },
      {
        name: "Pending Vendor Approval",
        value: invoiceStats.pendingVendor,
      },
      { name: "Processing", value: invoiceStats.processing },
      { name: "Rejected", value: invoiceStats.rejected },
    ],
    [invoiceStats]
  );

  // Vendor invoice count and amount
  const vendorData = useMemo(() => {
    const records = new Map<string, VendorRecord>();

    invoices.forEach((invoice) => {
      const name = invoice.vendor || "Unknown Vendor";

      const existing = records.get(name) ?? {
        vendor: name,
        count: 0,
        amount: 0,
      };

      existing.count += 1;
      existing.amount += invoice.amount ?? 0;

      records.set(name, existing);
    });

    return Array.from(records.values()).sort(
      (a, b) => b.amount - a.amount
    );
  }, [invoices]);

  // Vendor risk distribution
  const riskData = useMemo(() => {
    const assessedVendors = vendors.filter(
      (vendor) => vendor.risk !== null
    );

    return [
      {
        name: "Low Risk",
        value: assessedVendors.filter(
          (vendor) => vendor.risk?.risk_level === "low"
        ).length,
        color: chartColors.low,
      },
      {
        name: "Medium Risk",
        value: assessedVendors.filter(
          (vendor) => vendor.risk?.risk_level === "medium"
        ).length,
        color: chartColors.medium,
      },
      {
        name: "High Risk",
        value: assessedVendors.filter(
          (vendor) => vendor.risk?.risk_level === "high"
        ).length,
        color: chartColors.high,
      },
    ];
  }, [vendors]);

  const assessedVendorCount = vendors.filter(
    (vendor) => vendor.risk !== null
  ).length;

  const highRiskCount = riskData.find(
    (item) => item.name === "High Risk"
  )?.value ?? 0;

  const riskUnavailableCount = vendors.length - assessedVendorCount;

  return (
    <div className="space-y-6">

      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-[#14243A]">
            Invoice Analytics
          </h2>

          <p className="mt-1 text-sm text-[#596477]">
            Real-time insights into invoice processing and vendor risk.
          </p>
        </div>

        <button
          type="button"
          onClick={() => void loadAnalytics()}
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

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          {error}
        </div>
      )}

      {/* Summary cards */}
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-4">

        <div className="rounded-xl border border-[#DED6C5] bg-[#FFFEFA] p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <p className="text-sm text-[#596477]">
              Total Invoices
            </p>
            <FileText className="text-[#14243A]" size={21} />
          </div>

          <h3 className="mt-3 text-2xl font-bold text-[#14243A]">
            {loading ? "..." : invoiceStats.total}
          </h3>

          <p className="mt-1 text-xs text-[#7B8798]">
            All saved invoice records
          </p>
        </div>

        <div className="rounded-xl border border-[#DED6C5] bg-[#FFFEFA] p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <p className="text-sm text-[#596477]">
              Total Invoice Amount
            </p>
            <IndianRupee className="text-[#A9823F]" size={21} />
          </div>

          <h3 className="mt-3 text-2xl font-bold text-[#14243A]">
            {loading
              ? "..."
              : formatCompactCurrency(invoiceStats.totalAmount)}
          </h3>

          <p className="mt-1 text-xs text-[#7B8798]">
            Combined invoice value
          </p>
        </div>

        <div className="rounded-xl border border-[#DED6C5] bg-[#FFFEFA] p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <p className="text-sm text-[#596477]">
              Vendors Analyzed
            </p>
            <Building2 className="text-[#A9823F]" size={21} />
          </div>

          <h3 className="mt-3 text-2xl font-bold text-[#14243A]">
            {loading
              ? "..."
              : `${assessedVendorCount}/${vendors.length}`}
          </h3>

          <p className="mt-1 text-xs text-[#7B8798]">
            Successful risk assessments
          </p>
        </div>

        <div className="rounded-xl border border-[#DED6C5] bg-[#FFFEFA] p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <p className="text-sm text-[#596477]">
              High-Risk Vendors
            </p>
            <ShieldAlert className="text-red-600" size={21} />
          </div>

          <h3 className="mt-3 text-2xl font-bold text-[#14243A]">
            {loading ? "..." : highRiskCount}
          </h3>

          <p className="mt-1 text-xs text-[#7B8798]">
            Require further review
          </p>
        </div>

      </div>

      {/* LangGraph analysis history */}
      <section className="space-y-5">
        <div>
          <h3 className="text-xl font-bold text-[#14243A]">
            LangGraph Analysis History
          </h3>
          <p className="mt-1 text-sm text-[#596477]">
            Advisory workflow execution statistics and recent audit activity.
          </p>
        </div>

        {!analysisHistory ? (
          <div className="rounded-xl border border-[#DED6C5] bg-[#FFFEFA] p-5 text-sm text-[#596477]">
            LangGraph analysis history is currently unavailable.
          </div>
        ) : (
          <>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
              {[
                { label: "Total Analysis Runs", value: analysisHistory.summary.total_runs, color: "text-[#14243A]" },
                { label: "Successful Runs", value: analysisHistory.summary.successful_runs, color: "text-[#27613B]" },
                { label: "Failed Runs", value: analysisHistory.summary.failed_runs, color: "text-[#B94B43]" },
                { label: "Success Rate", value: `${analysisHistory.summary.success_rate.toFixed(2)}%`, color: "text-[#A9823F]" },
              ].map((metric) => (
                <div key={metric.label} className="rounded-xl border border-[#DED6C5] bg-[#FFFEFA] p-5 shadow-sm">
                  <p className="text-sm text-[#596477]">{metric.label}</p>
                  <h4 className={`mt-3 text-2xl font-bold ${metric.color}`}>{metric.value}</h4>
                </div>
              ))}
            </div>

            <div className="rounded-xl border border-[#DED6C5] bg-[#FFFEFA] p-6 shadow-sm">
              <h4 className="font-bold text-[#14243A]">Node Execution Status</h4>
              <p className="mb-4 mt-1 text-sm text-[#596477]">
                Recorded node statuses across analysis runs.
              </p>
              <div className="flex flex-wrap gap-3">
                {Object.entries(analysisHistory.summary.node_status_counts).length === 0 ? (
                  <p className="text-sm text-[#7B8798]">No node execution metadata is available yet.</p>
                ) : (
                  Object.entries(analysisHistory.summary.node_status_counts).map(([status, count]) => (
                    <div key={status} className="rounded-lg border border-[#EDE7D8] bg-[#F8F5EC] px-4 py-3">
                      <p className="text-xs capitalize text-[#596477]">{status.replaceAll("_", " ")}</p>
                      <p className="mt-1 text-xl font-bold text-[#14243A]">{count}</p>
                    </div>
                  ))
                )}
              </div>
            </div>

            <div className="overflow-hidden rounded-xl border border-[#DED6C5] bg-[#FFFEFA] shadow-sm">
              <div className="border-b border-[#EDE7D8] p-6">
                <h4 className="font-bold text-[#14243A]">Recent Analysis Activity</h4>
                <p className="mt-1 text-sm text-[#596477]">Latest 10 LangGraph analysis audit events.</p>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="bg-[#14243A] text-xs uppercase tracking-wider text-[#F8F5EC]">
                    <tr>
                      <th className="px-5 py-4">Audit ID</th>
                      <th className="px-5 py-4">Invoice</th>
                      <th className="px-5 py-4">Status</th>
                      <th className="px-5 py-4">Nodes Executed</th>
                      <th className="px-5 py-4">Date</th>
                      <th className="px-5 py-4">Details</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#EDE7D8]">
                    {analysisHistory.history.map((item) => (
                      <tr key={item.audit_id} className="hover:bg-[#F8F5EC]">
                        <td className="px-5 py-4 font-semibold text-[#14243A]">#{item.audit_id}</td>
                        <td className="px-5 py-4 text-[#596477]">
                          {item.invoice_id === null ? "N/A" : `#${item.invoice_id}`}
                        </td>
                        <td className="px-5 py-4">
                          <span className={`rounded-full px-3 py-1 text-xs font-semibold ${
                            item.status === "completed"
                              ? "bg-green-100 text-green-800"
                              : "bg-red-100 text-red-700"
                          }`}>
                            {item.status}
                          </span>
                        </td>
                        <td className="px-5 py-4 text-[#596477]">
                          {item.execution_metadata.nodes_executed ?? "N/A"}
                        </td>
                        <td className="whitespace-nowrap px-5 py-4 text-[#596477]">
                          {item.created_at ? new Date(item.created_at).toLocaleString("en-IN") : "Not available"}
                        </td>
                        <td className="max-w-xs px-5 py-4 text-xs text-[#B94B43]">
                          {item.errors.length > 0
                            ? item.errors.join("; ")
                            : item.status === "completed"
                              ? "No errors"
                              : "Failure details unavailable"}
                        </td>
                      </tr>
                    ))}
                    {analysisHistory.history.length === 0 && (
                      <tr>
                        <td colSpan={6} className="px-5 py-8 text-center text-[#7B8798]">
                          No LangGraph analysis runs recorded yet.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </>
        )}
      </section>

      {/* Monthly invoice trends */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">

        <div className="rounded-xl border border-[#DED6C5] bg-[#FFFEFA] p-6 shadow-sm">
          <h3 className="font-bold text-[#14243A]">
            Monthly Invoice Amount
          </h3>

          <p className="mb-6 mt-1 text-sm text-[#596477]">
            Invoice value recorded over the last six months
          </p>

          <div className="h-72">
            {loading ? (
              <div className="flex h-full items-center justify-center text-sm text-[#596477]">
                Loading monthly data...
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={monthlyData}>
                  <CartesianGrid
                    strokeDasharray="3 3"
                    vertical={false}
                    stroke="#EDE7D8"
                  />

                  <XAxis dataKey="label" stroke="#7B8798" />
                  <YAxis
                    stroke="#7B8798"
                    tickFormatter={(value: number) =>
                      value >= 1000
                        ? `₹${(value / 1000).toFixed(0)}k`
                        : `₹${value}`
                    }
                  />

                  <Tooltip
                    formatter={(value) => [
                      formatCurrency(Number(value)),
                      "Invoice Amount",
                    ]}
                  />

                  <Bar
                    dataKey="amount"
                    name="Invoice Amount"
                    fill="#C6A15B"
                    radius={[6, 6, 0, 0]}
                  />
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>

        {/* Status distribution */}
        <div className="rounded-xl border border-[#DED6C5] bg-[#FFFEFA] p-6 shadow-sm">
          <h3 className="font-bold text-[#14243A]">
            Invoice Status Distribution
          </h3>

          <p className="mb-6 mt-1 text-sm text-[#596477]">
            Breakdown of actual invoice statuses
          </p>

          <div className="h-72">
            {loading ? (
              <div className="flex h-full items-center justify-center text-sm text-[#596477]">
                Loading status data...
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={statusData}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    outerRadius={90}
                    label
                  >
                    {statusData.map((entry) => {
                      const colors: Record<string, string> = {
                        Approved: chartColors.approved,
                        "Pending Review": chartColors.pending,
                        "Pending Vendor Approval": chartColors.vendor,
                        Processing: chartColors.processing,
                        Rejected: chartColors.rejected,
                      };

                      return (
                        <Cell
                          key={entry.name}
                          fill={colors[entry.name]}
                        />
                      );
                    })}
                  </Pie>

                  <Tooltip />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>

      </div>

      {/* Vendor analytics */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">

        <div className="rounded-xl border border-[#DED6C5] bg-[#FFFEFA] p-6 shadow-sm">
          <h3 className="font-bold text-[#14243A]">
            Vendor Invoice Activity
          </h3>

          <p className="mb-6 mt-1 text-sm text-[#596477]">
            Invoice count by vendor
          </p>

          <div className="h-80">
            {loading ? (
              <div className="flex h-full items-center justify-center text-sm text-[#596477]">
                Loading vendor data...
              </div>
            ) : vendorData.length === 0 ? (
              <div className="flex h-full items-center justify-center text-sm text-[#596477]">
                No vendor invoice data available.
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={vendorData} layout="vertical">
                  <CartesianGrid
                    strokeDasharray="3 3"
                    horizontal={false}
                    stroke="#EDE7D8"
                  />

                  <XAxis type="number" allowDecimals={false} />

                  <YAxis
                    type="category"
                    dataKey="vendor"
                    width={120}
                    tick={{ fontSize: 11 }}
                  />

                  <Tooltip
                    formatter={(value) => [
                      Number(value),
                      "Invoices",
                    ]}
                  />

                  <Bar
                    dataKey="count"
                    name="Invoice Count"
                    fill="#A9823F"
                    radius={[0, 6, 6, 0]}
                  />
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>

        {/* Vendor risk */}
        <div className="rounded-xl border border-[#DED6C5] bg-[#FFFEFA] p-6 shadow-sm">
          <h3 className="font-bold text-[#14243A]">
            Vendor Risk Distribution
          </h3>

          <p className="mb-6 mt-1 text-sm text-[#596477]">
            Rule-based vendor risk assessments
          </p>

          <div className="h-80">
            {loading ? (
              <div className="flex h-full items-center justify-center text-sm text-[#596477]">
                Loading risk data...
              </div>
            ) : assessedVendorCount === 0 ? (
              <div className="flex h-full items-center justify-center text-sm text-[#596477]">
                No vendor risk assessments available.
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={riskData.filter((item) => item.value > 0)}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    outerRadius={95}
                    label
                  >
                    {riskData
                      .filter((item) => item.value > 0)
                      .map((entry) => (
                        <Cell
                          key={entry.name}
                          fill={entry.color}
                        />
                      ))}
                  </Pie>

                  <Tooltip />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            )}
          </div>

          <div className="mt-3 border-t border-[#EDE7D8] pt-3 text-xs text-[#596477]">
            {riskUnavailableCount > 0
              ? `${riskUnavailableCount} vendor risk assessment(s) unavailable.`
              : "All vendor risk assessments are available."}
            {" "}Risk scores are indicators for review, not confirmation of fraud.
          </div>
        </div>

      </div>

      {/* Vendor value summary */}
      <div className="overflow-hidden rounded-xl border border-[#DED6C5] bg-[#FFFEFA] shadow-sm">
        <div className="border-b border-[#EDE7D8] p-6">
          <h3 className="font-bold text-[#14243A]">
            Vendor Invoice Summary
          </h3>

          <p className="mt-1 text-sm text-[#596477]">
            Invoice count and total value by vendor
          </p>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-[#14243A] text-xs uppercase tracking-wider text-[#F8F5EC]">
              <tr>
                <th className="px-5 py-4">Vendor</th>
                <th className="px-5 py-4">Invoices</th>
                <th className="px-5 py-4">Total Amount</th>
              </tr>
            </thead>

            <tbody className="divide-y divide-[#EDE7D8]">
              {vendorData.map((vendor) => (
                <tr
                  key={vendor.vendor}
                  className="hover:bg-[#F8F5EC]"
                >
                  <td className="px-5 py-4 font-semibold text-[#14243A]">
                    {vendor.vendor}
                  </td>

                  <td className="px-5 py-4 text-[#596477]">
                    {vendor.count}
                  </td>

                  <td className="px-5 py-4 font-semibold text-[#14243A]">
                    {formatCurrency(vendor.amount)}
                  </td>
                </tr>
              ))}

              {!loading && vendorData.length === 0 && (
                <tr>
                  <td
                    colSpan={3}
                    className="px-5 py-8 text-center text-[#7B8798]"
                  >
                    No vendor invoice records available.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

    </div>
  );
}
