
import { useEffect, useMemo, useState } from "react";

import {
  FileText,
  IndianRupee,
  Clock,
  CheckCircle,
  RefreshCw,
} from "lucide-react";

import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";

import StatCard from "../components/StatCard";
import InvoiceTable from "../components/InvoiceTable";
import api from "../lib/api";

import type { Invoice, InvoiceStatus } from "../types";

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

export default function Dashboard() {
  const [invoices, setInvoices] = useState<Invoice[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadInvoices() {
    try {
      setLoading(true);
      setError("");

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
    } catch {
      setError(
        "Unable to retrieve dashboard data. Check that the backend and PostgreSQL are running."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadInvoices();
  }, []);

  const stats = useMemo(() => {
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

  const monthlyData = useMemo(() => {
    const now = new Date();

    const months = Array.from({ length: 6 }, (_, index) => {
      const date = new Date(
        now.getFullYear(),
        now.getMonth() - 5 + index,
        1
      );

      return {
        year: date.getFullYear(),
        month: date.getMonth(),
        label: date.toLocaleDateString("en-IN", {
          month: "short",
        }),
        amount: 0,
      };
    });

    invoices.forEach((invoice) => {
      if (
        !invoice.date ||
        invoice.date === "Not available" ||
        invoice.amount === null
      ) {
        return;
      }

      const date = new Date(`${invoice.date}T00:00:00`);

      if (Number.isNaN(date.getTime())) {
        return;
      }

      const matchingMonth = months.find(
        (month) =>
          month.year === date.getFullYear() &&
          month.month === date.getMonth()
      );

      if (matchingMonth) {
        matchingMonth.amount += invoice.amount;
      }
    });

    return months;
  }, [invoices]);

  const summaryItems = [
    {
      label: "Approved",
      count: stats.approved,
      color: "bg-emerald-500",
    },
    {
      label: "Pending Review",
      count: stats.pending,
      color: "bg-amber-500",
    },
    {
      label: "Awaiting Vendor Approval",
      count: stats.pendingVendor,
      color: "bg-[#C6A15B]",
    },
    {
      label: "Processing",
      count: stats.processing,
      color: "bg-blue-500",
    },
    {
      label: "Rejected",
      count: stats.rejected,
      color: "bg-red-500",
    },
  ];

  return (
    <div className="space-y-8">

      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-[#14243A]">
            Welcome to InvoiceAI
          </h2>

          <p className="mt-1 text-sm text-[#596477]">
            Here's an overview of your invoice processing activity.
          </p>
        </div>

        <button
          type="button"
          onClick={loadInvoices}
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

      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-4">

        <StatCard
          title="Total Invoices"
          value={loading ? "..." : stats.total.toString()}
          description="All saved invoices"
          icon={FileText}
          color="bg-[#E8EDF3] text-[#14243A]"
        />

        <StatCard
          title="Total Amount"
          value={
            loading
              ? "..."
              : formatCompactCurrency(stats.totalAmount)
          }
          description="Total invoice value"
          icon={IndianRupee}
          color="bg-[#F2EAD8] text-[#A9823F]"
        />

        <StatCard
          title="Pending Review"
          value={loading ? "..." : stats.pending.toString()}
          description="Waiting for approval"
          icon={Clock}
          color="bg-amber-100 text-amber-700"
        />

        <StatCard
          title="Approved"
          value={loading ? "..." : stats.approved.toString()}
          description="Successfully approved"
          icon={CheckCircle}
          color="bg-emerald-100 text-emerald-700"
        />

      </div>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">

        <div className="rounded-xl border border-[#DED6C5] bg-[#FFFEFA] p-6 shadow-sm xl:col-span-2">

          <div className="mb-6">
            <h3 className="font-bold text-[#14243A]">
              Monthly Invoice Processing
            </h3>

            <p className="text-sm text-[#596477]">
              Invoice amount recorded each month
            </p>
          </div>

          <div className="h-72">
            {loading ? (
              <div className="flex h-full items-center justify-center text-sm text-[#596477]">
                Loading monthly invoice data...
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={monthlyData}>

                  <defs>
                    <linearGradient
                      id="invoiceGradient"
                      x1="0"
                      y1="0"
                      x2="0"
                      y2="1"
                    >
                      <stop
                        offset="5%"
                        stopColor="#C6A15B"
                        stopOpacity={0.35}
                      />

                      <stop
                        offset="95%"
                        stopColor="#C6A15B"
                        stopOpacity={0}
                      />
                    </linearGradient>
                  </defs>

                  <CartesianGrid
                    strokeDasharray="3 3"
                    vertical={false}
                    stroke="#EDE7D8"
                  />

                  <XAxis
                    dataKey="label"
                    stroke="#7B8798"
                  />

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

                  <Area
                    type="monotone"
                    dataKey="amount"
                    stroke="#A9823F"
                    fill="url(#invoiceGradient)"
                    strokeWidth={3}
                  />

                </AreaChart>
              </ResponsiveContainer>
            )}
          </div>

        </div>

        <div className="rounded-xl border border-[#DED6C5] bg-[#FFFEFA] p-6 shadow-sm">

          <h3 className="font-bold text-[#14243A]">
            Processing Summary
          </h3>

          <p className="mt-1 text-sm text-[#596477]">
            Current invoice status
          </p>

          <div className="mt-6 space-y-6">

            {summaryItems.map((item) => {
              const percentage =
                stats.total > 0
                  ? (item.count / stats.total) * 100
                  : 0;

              return (
                <div key={item.label}>
                  <div className="mb-2 flex justify-between gap-2 text-sm">
                    <span className="text-[#596477]">
                      {item.label}
                    </span>

                    <span className="font-semibold text-[#14243A]">
                      {loading ? "..." : item.count}
                    </span>
                  </div>

                  <div className="h-2 rounded-full bg-[#EDE7D8]">
                    <div
                      className={`h-2 rounded-full ${item.color}`}
                      style={{
                        width: `${percentage}%`,
                      }}
                    />
                  </div>
                </div>
              );
            })}

          </div>
        </div>

      </div>

      <div className="overflow-hidden rounded-xl border border-[#DED6C5] bg-[#FFFEFA] shadow-sm">

        <div className="border-b border-[#EDE7D8] p-6">
          <h3 className="font-bold text-[#14243A]">
            Recent Invoices
          </h3>

          <p className="mt-1 text-sm text-[#596477]">
            Recently saved invoice records
          </p>
        </div>

        {loading ? (
          <p className="p-8 text-center text-sm text-[#596477]">
            Loading recent invoices...
          </p>
        ) : (
          <InvoiceTable data={invoices.slice(0, 5)} />
        )}

      </div>

    </div>
  );
}
