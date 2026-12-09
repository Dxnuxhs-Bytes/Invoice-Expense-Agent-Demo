import { useEffect, useState } from "react";
import {
  Building2,
  ChevronLeft,
  ChevronRight,
  RefreshCw,
  ShieldCheck,
  ShieldAlert,
  FileText,
  IndianRupee,
} from "lucide-react";

import { getDemoVendors } from "../demoData";
import type { DemoVendor } from "../types";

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

function riskStyle(level: string): string {
  switch (level.toLowerCase()) {
    case "high":
    case "critical":
      return "bg-red-100 text-red-800";
    case "medium":
    case "moderate":
      return "bg-amber-100 text-amber-800";
    case "low":
      return "bg-green-100 text-green-800";
    default:
      return "bg-slate-100 text-slate-700";
  }
}

export default function DemoVendors() {
  const [vendors, setVendors] = useState<DemoVendor[]>([]);
  const [total, setTotal] = useState(0);
  const [skip, setSkip] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let active = true;

    async function loadVendors() {
      setLoading(true);
      setError(null);

      try {
        const response = await getDemoVendors(skip, PAGE_SIZE);

        if (active) {
          setVendors(response.vendors);
          setTotal(response.total);
        }
      } catch {
        if (active) {
          setError("Unable to load vendors. Please try again.");
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    void loadVendors();

    return () => {
      active = false;
    };
  }, [skip, attempt]);

  const pageNumber = Math.floor(skip / PAGE_SIZE) + 1;
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="text-sm font-medium text-[#A17B37]">
            DEMONSTRATION RECORDS
          </p>

          <h1 className="mt-1 text-3xl font-bold text-[#14243A]">
            Vendors
          </h1>

          <p className="mt-2 text-sm text-slate-600">
            Explore synthetic vendor records, approval status,
            invoice values, and risk indicators.
          </p>
        </div>

        <div className="flex items-center gap-2 rounded-lg border border-[#EDE7D8] bg-[#FFFEFA] px-4 py-2 text-xs font-medium text-slate-600">
          <ShieldCheck size={16} className="text-[#A17B37]" />
          Read-only environment
        </div>
      </div>

      <div className="rounded-xl border border-[#EDE7D8] bg-[#FFFEFA] shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#EDE7D8] px-6 py-4">
          <div>
            <h2 className="font-semibold text-[#14243A]">
              Vendor register
            </h2>

            <p className="mt-1 text-xs text-slate-500">
              {total.toLocaleString("en-IN")} demonstration vendors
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
                Loading vendors...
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

        {!loading && !error && vendors.length === 0 && (
          <div className="p-10 text-center text-sm text-slate-500">
            No demonstration vendors are available.
          </div>
        )}

        {!loading && !error && vendors.length > 0 && (
          <>
            <div className="grid grid-cols-1 gap-4 p-5 sm:grid-cols-2 xl:grid-cols-3">
              {vendors.map((vendor) => (
                <article
                  key={vendor.vendor_name}
                  className="rounded-xl border border-[#EDE7D8] bg-white p-5 transition hover:border-[#C6A15B]"
                >
                  <div className="flex items-start justify-between gap-3">
                    <div className="flex min-w-0 items-center gap-3">
                      <div className="rounded-lg bg-[#C6A15B]/15 p-3">
                        <Building2
                          size={20}
                          className="text-[#80612A]"
                        />
                      </div>

                      <div className="min-w-0">
                        <h3 className="break-words font-semibold text-[#14243A]">
                          {vendor.vendor_name}
                        </h3>

                        <p className="mt-1 text-xs text-slate-500">
                          Vendor profile
                        </p>
                      </div>
                    </div>

                    <span className={`shrink-0 rounded-full px-2.5 py-1 text-xs font-semibold ${riskStyle(vendor.risk_level)}`}>
                      {vendor.risk_level} risk
                    </span>
                  </div>

                  <div className="mt-5 flex items-center justify-between border-t border-[#EDE7D8] pt-4">
                    <span className="text-sm text-slate-500">
                      Approval status
                    </span>

                    {vendor.is_approved ? (
                      <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-green-700">
                        <ShieldCheck size={15} />
                        Approved
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-amber-700">
                        <ShieldAlert size={15} />
                        Not approved
                      </span>
                    )}
                  </div>

                  <div className="mt-4 grid grid-cols-2 gap-3">
                    <div className="rounded-lg bg-[#F8F5EC] p-3">
                      <div className="flex items-center gap-1.5 text-xs text-slate-500">
                        <FileText size={14} />
                        Invoices
                      </div>

                      <p className="mt-2 text-xl font-bold text-[#14243A]">
                        {vendor.invoice_count.toLocaleString("en-IN")}
                      </p>
                    </div>

                    <div className="rounded-lg bg-[#F8F5EC] p-3">
                      <div className="flex items-center gap-1.5 text-xs text-slate-500">
                        <IndianRupee size={14} />
                        Risk score
                      </div>

                      <p className="mt-2 text-xl font-bold text-[#14243A]">
                        {vendor.risk_score.toFixed(1)}
                      </p>
                    </div>
                  </div>

                  <div className="mt-4">
                    <p className="text-xs text-slate-500">
                      Total invoice value
                    </p>

                    <p className="mt-1 break-words text-lg font-bold text-[#14243A]">
                      {formatCurrency(
                        vendor.total_invoice_value,
                        vendor.currency
                      )}
                    </p>
                  </div>
                </article>
              ))}
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[#EDE7D8] px-6 py-4">
              <p className="text-xs text-slate-500">
                Showing {skip + 1}–{Math.min(skip + vendors.length, total)} of {total}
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

      <p className="text-center text-xs text-slate-500">
        Vendor information and risk indicators are synthetic
        demonstration data, not real financial records.
      </p>
    </div>
  );
}
