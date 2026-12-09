import { useEffect, useState } from "react";
import {
  FileText,
  Building2,
  Clock,
  CheckCircle2,
  XCircle,
  IndianRupee,
  RefreshCw,
  ShieldCheck,
} from "lucide-react";

import { getDemoSummary } from "../demoData";
import type { DemoSummary } from "../types";

function formatCurrency(
  amount: number,
  currency: string
): string {
  try {
    return new Intl.NumberFormat("en-IN", {
      style: "currency",
      currency,
      maximumFractionDigits: 0,
    }).format(amount);
  } catch {
    return `${currency} ${amount.toLocaleString("en-IN")}`;
  }
}

export default function DemoDashboard() {
  const [summary, setSummary] = useState<DemoSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let active = true;

    async function loadSummary() {
      setLoading(true);
      setError(null);

      try {
        const data = await getDemoSummary();

        if (active) {
          setSummary(data);
        }
      } catch {
        if (active) {
          setError("Unable to load dashboard data. Please try again.");
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    void loadSummary();

    return () => {
      active = false;
    };
  }, [attempt]);

  const cards = summary
    ? [
        {
          title: "Total Invoices",
          value: summary.total_invoices.toLocaleString("en-IN"),
          icon: FileText,
          description: "Invoices in the demo dataset",
        },
        {
          title: "Total Vendors",
          value: summary.total_vendors.toLocaleString("en-IN"),
          icon: Building2,
          description: "Vendors represented",
        },
        {
          title: "Pending Invoices",
          value: summary.pending_invoices.toLocaleString("en-IN"),
          icon: Clock,
          description: "Awaiting a decision",
        },
        {
          title: "Approved Invoices",
          value: summary.approved_invoices.toLocaleString("en-IN"),
          icon: CheckCircle2,
          description: "Approved in the demo dataset",
        },
        {
          title: "Rejected Invoices",
          value: summary.rejected_invoices.toLocaleString("en-IN"),
          icon: XCircle,
          description: "Rejected in the demo dataset",
        },
        {
          title: "Total Invoice Value",
          value: formatCurrency(
            summary.total_invoice_value,
            summary.currency
          ),
          icon: IndianRupee,
          description: "Combined invoice value",
        },
      ]
    : [];

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="text-sm font-medium text-[#A17B37]">
            PUBLIC DEMONSTRATION
          </p>

          <h1 className="mt-1 text-3xl font-bold text-[#14243A]">
            Dashboard
          </h1>

          <p className="mt-2 text-sm text-slate-600">
            Explore invoice processing and financial risk insights
            using synthetic demonstration data.
          </p>
        </div>

        <div className="flex items-center gap-2 rounded-lg border border-[#EDE7D8] bg-[#FFFEFA] px-4 py-2 text-xs font-medium text-slate-600">
          <ShieldCheck size={16} className="text-[#A17B37]" />
          Read-only environment
        </div>
      </div>

      {loading && (
        <div
          className="flex min-h-64 items-center justify-center"
          role="status"
        >
          <div className="text-center">
            <div className="mx-auto h-9 w-9 animate-spin rounded-full border-4 border-[#EDE7D8] border-t-[#C6A15B]" />
            <p className="mt-3 text-sm text-slate-500">
              Loading dashboard...
            </p>
          </div>
        </div>
      )}

      {!loading && error && (
        <div className="rounded-xl border border-red-200 bg-white p-6">
          <p className="font-semibold text-[#14243A]">
            Dashboard unavailable
          </p>
          <p className="mt-2 text-sm text-slate-600">{error}</p>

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

      {!loading && !error && summary && (
        <>
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-3">
            {cards.map((card) => {
              const Icon = card.icon;

              return (
                <article
                  key={card.title}
                  className="rounded-xl border border-[#EDE7D8] bg-[#FFFEFA] p-6 shadow-sm"
                >
                  <div className="flex items-center justify-between">
                    <p className="text-sm font-medium text-slate-600">
                      {card.title}
                    </p>

                    <div className="rounded-lg bg-[#C6A15B]/15 p-2.5">
                      <Icon size={19} className="text-[#80612A]" />
                    </div>
                  </div>

                  <p className="mt-5 break-words text-2xl font-bold text-[#14243A]">
                    {card.value}
                  </p>

                  <p className="mt-2 text-xs text-slate-500">
                    {card.description}
                  </p>
                </article>
              );
            })}
          </div>

          <div className="rounded-xl border border-[#EDE7D8] bg-[#FFFEFA] p-6">
            <div className="flex items-center gap-2">
              <ShieldCheck size={19} className="text-[#A17B37]" />
              <h2 className="font-semibold text-[#14243A]">
                About this demonstration
              </h2>
            </div>

            <p className="mt-3 text-sm leading-6 text-slate-600">
              All information shown in this environment is synthetic
              demonstration data. No real supplier or financial records
              are displayed. This public environment is read-only and
              does not permit invoice uploads, approvals, or changes
              to business records.
            </p>
          </div>
        </>
      )}
    </div>
  );
}
