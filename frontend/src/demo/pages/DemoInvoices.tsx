import { useEffect, useState } from "react";
import { Eye, RefreshCw, ChevronLeft, ChevronRight } from "lucide-react";
import { Link } from "react-router-dom";

import { getDemoInvoices } from "../demoData";
import type { DemoInvoice } from "../types";

const PAGE_SIZE = 20;

function formatCurrency(amount: number, currency: string): string {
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

function formatDate(value: string): string {
  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return value;
  }

  return new Intl.DateTimeFormat("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  }).format(date);
}

function statusStyle(status: string): string {
  switch (status.toLowerCase()) {
    case "approved":
      return "bg-green-100 text-green-800";
    case "rejected":
      return "bg-red-100 text-red-800";
    case "pending":
    case "under_review":
      return "bg-amber-100 text-amber-800";
    default:
      return "bg-slate-100 text-slate-700";
  }
}

export default function DemoInvoices() {
  const [invoices, setInvoices] = useState<DemoInvoice[]>([]);
  const [total, setTotal] = useState(0);
  const [skip, setSkip] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let active = true;

    async function loadInvoices() {
      setLoading(true);
      setError(null);

      try {
        const response = await getDemoInvoices(skip, PAGE_SIZE);

        if (active) {
          setInvoices(response.invoices);
          setTotal(response.total);
        }
      } catch {
        if (active) {
          setError("Unable to load invoices. Please try again.");
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    void loadInvoices();

    return () => {
      active = false;
    };
  }, [skip, attempt]);

  const pageNumber = Math.floor(skip / PAGE_SIZE) + 1;
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  return (
    <div className="space-y-6">
      <div>
        <p className="text-sm font-medium text-[#A17B37]">
          DEMONSTRATION RECORDS
        </p>

        <h1 className="mt-1 text-3xl font-bold text-[#14243A]">
          Invoices
        </h1>

        <p className="mt-2 text-sm text-slate-600">
          Browse synthetic invoice records and inspect their risk
          assessments. All records are read-only.
        </p>
      </div>

      <div className="rounded-xl border border-[#EDE7D8] bg-[#FFFEFA] shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#EDE7D8] px-6 py-4">
          <div>
            <h2 className="font-semibold text-[#14243A]">
              Invoice register
            </h2>
            <p className="mt-1 text-xs text-slate-500">
              {total.toLocaleString("en-IN")} demonstration records
            </p>
          </div>

          <span className="rounded-full bg-[#C6A15B]/15 px-3 py-1 text-xs font-semibold text-[#80612A]">
            READ ONLY
          </span>
        </div>

        {loading && (
          <div className="flex min-h-56 items-center justify-center">
            <div className="text-center">
              <div className="mx-auto h-9 w-9 animate-spin rounded-full border-4 border-[#EDE7D8] border-t-[#C6A15B]" />
              <p className="mt-3 text-sm text-slate-500">
                Loading invoices...
              </p>
            </div>
          </div>
        )}

        {!loading && error && (
          <div className="p-8 text-center">
            <p className="text-sm text-slate-600">{error}</p>
            <button
              type="button"
              onClick={() => setAttempt((current) => current + 1)}
              className="mt-4 inline-flex items-center gap-2 rounded-lg bg-[#14243A] px-4 py-2 text-sm font-medium text-white hover:bg-[#203957]"
            >
              <RefreshCw size={15} />
              Retry
            </button>
          </div>
        )}

        {!loading && !error && invoices.length === 0 && (
          <div className="p-10 text-center text-sm text-slate-500">
            No demonstration invoices are available.
          </div>
        )}

        {!loading && !error && invoices.length > 0 && (
          <>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[850px] text-left">
                <thead className="bg-[#F8F5EC] text-xs uppercase tracking-wide text-slate-500">
                  <tr>
                    <th className="px-6 py-4 font-semibold">Reference</th>
                    <th className="px-6 py-4 font-semibold">Vendor</th>
                    <th className="px-6 py-4 font-semibold">Invoice date</th>
                    <th className="px-6 py-4 font-semibold">Amount</th>
                    <th className="px-6 py-4 font-semibold">Status</th>
                    <th className="px-6 py-4 font-semibold">Vendor approval</th>
                    <th className="px-6 py-4 text-right font-semibold">Details</th>
                  </tr>
                </thead>

                <tbody className="divide-y divide-[#EDE7D8]">
                  {invoices.map((invoice) => (
                    <tr
                      key={invoice.reference}
                      className="transition hover:bg-[#F8F5EC]/60"
                    >
                      <td className="whitespace-nowrap px-6 py-4 text-sm font-semibold text-[#14243A]">
                        {invoice.reference}
                      </td>

                      <td className="px-6 py-4 text-sm text-slate-700">
                        {invoice.vendor_name}
                      </td>

                      <td className="whitespace-nowrap px-6 py-4 text-sm text-slate-600">
                        {formatDate(invoice.invoice_date)}
                      </td>

                      <td className="whitespace-nowrap px-6 py-4 text-sm font-medium text-[#14243A]">
                        {formatCurrency(
                          invoice.total_amount,
                          invoice.currency
                        )}
                      </td>

                      <td className="px-6 py-4">
                        <span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${statusStyle(invoice.status)}`}>
                          {invoice.status.replaceAll("_", " ")}
                        </span>
                      </td>

                      <td className="px-6 py-4 text-sm">
                        {invoice.vendor_approved ? (
                          <span className="font-medium text-green-700">
                            Approved
                          </span>
                        ) : (
                          <span className="font-medium text-amber-700">
                            Not approved
                          </span>
                        )}
                      </td>

                      <td className="px-6 py-4 text-right">
                        <Link
                          to={`/demo/invoices/${encodeURIComponent(invoice.reference)}`}
                          aria-label={`View invoice ${invoice.reference}`}
                          className="inline-flex items-center gap-1.5 rounded-lg border border-[#EDE7D8] px-3 py-2 text-xs font-semibold text-[#14243A] transition hover:border-[#C6A15B] hover:bg-[#F8F5EC]"
                        >
                          <Eye size={14} />
                          View
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[#EDE7D8] px-6 py-4">
              <p className="text-xs text-slate-500">
                Showing {skip + 1}–{Math.min(skip + invoices.length, total)} of {total}
              </p>

              <div className="flex items-center gap-3">
                <button
                  type="button"
                  disabled={skip === 0}
                  onClick={() => setSkip((current) => Math.max(0, current - PAGE_SIZE))}
                  className="inline-flex items-center gap-1 rounded-lg border border-[#EDE7D8] px-3 py-2 text-xs font-medium text-[#14243A] hover:bg-[#F8F5EC] disabled:cursor-not-allowed disabled:opacity-40"
                >
                  <ChevronLeft size={15} />
                  Previous
                </button>

                <span className="text-xs text-slate-600">
                  Page {pageNumber} of {totalPages}
                </span>

                <button
                  type="button"
                  disabled={skip + PAGE_SIZE >= total}
                  onClick={() => setSkip((current) => current + PAGE_SIZE)}
                  className="inline-flex items-center gap-1 rounded-lg border border-[#EDE7D8] px-3 py-2 text-xs font-medium text-[#14243A] hover:bg-[#F8F5EC] disabled:cursor-not-allowed disabled:opacity-40"
                >
                  Next
                  <ChevronRight size={15} />
                </button>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
