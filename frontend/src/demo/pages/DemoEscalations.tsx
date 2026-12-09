import { useEffect, useState } from "react";
import {
  AlertTriangle,
  ChevronLeft,
  ChevronRight,
  Clock,
  RefreshCw,
  ShieldCheck,
} from "lucide-react";
import { Link } from "react-router-dom";

import { getDemoEscalations } from "../demoData";
import type { DemoEscalation } from "../types";

const PAGE_SIZE = 20;

function formatDate(value: string | null): string {
  if (!value) {
    return "Not resolved";
  }

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return value;
  }

  return new Intl.DateTimeFormat("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}

function priorityStyle(priority: string): string {
  switch (priority.toLowerCase()) {
    case "critical":
    case "urgent":
      return "bg-red-100 text-red-800";
    case "high":
      return "bg-orange-100 text-orange-800";
    case "medium":
      return "bg-amber-100 text-amber-800";
    case "low":
      return "bg-green-100 text-green-800";
    default:
      return "bg-slate-100 text-slate-700";
  }
}

function statusStyle(status: string): string {
  switch (status.toLowerCase()) {
    case "resolved":
    case "closed":
      return "bg-green-100 text-green-800";
    case "open":
    case "reopened":
      return "bg-red-100 text-red-800";
    case "in_progress":
    case "assigned":
      return "bg-amber-100 text-amber-800";
    default:
      return "bg-slate-100 text-slate-700";
  }
}

export default function DemoEscalations() {
  const [escalations, setEscalations] = useState<DemoEscalation[]>([]);
  const [total, setTotal] = useState(0);
  const [skip, setSkip] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let active = true;

    async function loadEscalations() {
      setLoading(true);
      setError(null);

      try {
        const response = await getDemoEscalations(skip, PAGE_SIZE);

        if (active) {
          setEscalations(response.escalations);
          setTotal(response.total);
        }
      } catch {
        if (active) {
          setError("Unable to load escalations. Please try again.");
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    void loadEscalations();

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
            Escalations
          </h1>

          <p className="mt-2 text-sm text-slate-600">
            Review synthetic invoice escalation records and their
            current status.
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
              Escalation register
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
                Loading escalations...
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

        {!loading && !error && escalations.length === 0 && (
          <div className="p-10 text-center">
            <AlertTriangle
              size={28}
              className="mx-auto text-[#A17B37]"
            />

            <p className="mt-3 text-sm text-slate-500">
              No demonstration escalations are available.
            </p>
          </div>
        )}

        {!loading && !error && escalations.length > 0 && (
          <>
            <div className="divide-y divide-[#EDE7D8]">
              {escalations.map((escalation, index) => (
                <article
                  key={`${escalation.invoice_reference}-${index}`}
                  className="p-6 transition hover:bg-[#F8F5EC]/40"
                >
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div className="min-w-0">
                      <p className="text-xs font-medium uppercase tracking-wide text-slate-500">
                        Invoice reference
                      </p>

                      <Link
                        to={`/demo/invoices/${encodeURIComponent(escalation.invoice_reference)}`}
                        className="mt-1 inline-block break-all font-semibold text-[#80612A] hover:text-[#14243A] hover:underline"
                      >
                        {escalation.invoice_reference}
                      </Link>
                    </div>

                    <div className="flex flex-wrap gap-2">
                      <span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${priorityStyle(escalation.priority)}`}>
                        {escalation.priority} priority
                      </span>

                      <span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${statusStyle(escalation.status)}`}>
                        {escalation.status.replaceAll("_", " ")}
                      </span>
                    </div>
                  </div>

                  <p className="mt-4 whitespace-pre-wrap break-words text-sm leading-6 text-slate-700">
                    {escalation.description}
                  </p>

                  <div className="mt-5 grid grid-cols-1 gap-4 border-t border-[#EDE7D8] pt-4 sm:grid-cols-3">
                    <div>
                      <p className="text-xs text-slate-500">
                        <Clock size={13} className="mr-1 inline" />
                        Created
                      </p>

                      <p className="mt-1 text-sm font-medium text-[#14243A]">
                        {formatDate(escalation.created_at)}
                      </p>
                    </div>

                    <div>
                      <p className="text-xs text-slate-500">
                        <Clock size={13} className="mr-1 inline" />
                        Last updated
                      </p>

                      <p className="mt-1 text-sm font-medium text-[#14243A]">
                        {formatDate(escalation.updated_at)}
                      </p>
                    </div>

                    <div>
                      <p className="text-xs text-slate-500">
                        Resolution date
                      </p>

                      <p className="mt-1 text-sm font-medium text-[#14243A]">
                        {formatDate(escalation.resolved_at)}
                      </p>
                    </div>
                  </div>
                </article>
              ))}
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[#EDE7D8] px-6 py-4">
              <p className="text-xs text-slate-500">
                Showing {skip + 1}–{Math.min(skip + escalations.length, total)} of {total}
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
        Escalation information is synthetic demonstration data.
        This public environment does not support comments,
        assignments, or status changes.
      </p>
    </div>
  );
}
