import { useEffect, useState } from "react";
import {
  ArrowLeft,
  AlertTriangle,
  CheckCircle2,
  Clock,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  XCircle,
} from "lucide-react";
import { Link, useParams } from "react-router-dom";

import {
  getDemoInvoice,
  getDemoInvoiceRisk,
} from "../demoData";

import type {
  DemoInvoice,
  DemoRisk,
  DemoRiskScoreComponent,
} from "../types";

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
    month: "long",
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

function ScoreComponent({
  title,
  component,
}: {
  title: string;
  component: DemoRiskScoreComponent;
}) {
  return (
    <div className="rounded-lg border border-[#EDE7D8] bg-white p-4">
      <h4 className="text-sm font-semibold text-[#14243A]">
        {title}
      </h4>

      <div className="mt-4 grid grid-cols-3 gap-3">
        <div>
          <p className="text-xs text-slate-500">Raw score</p>
          <p className="mt-1 text-lg font-bold text-[#14243A]">
            {component.score.toFixed(1)}
          </p>
        </div>

        <div>
          <p className="text-xs text-slate-500">Weight</p>
          <p className="mt-1 text-lg font-bold text-[#14243A]">
            {(component.weight * 100).toFixed(0)}%
          </p>
        </div>

        <div>
          <p className="text-xs text-slate-500">Contribution</p>
          <p className="mt-1 text-lg font-bold text-[#14243A]">
            {component.weighted_contribution.toFixed(1)}
          </p>
        </div>
      </div>
    </div>
  );
}

export default function DemoInvoiceDetail() {
  const { reference } = useParams<{ reference: string }>();

  const [invoice, setInvoice] = useState<DemoInvoice | null>(null);
  const [risk, setRisk] = useState<DemoRisk | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let active = true;

    async function loadDetails() {
      if (!reference) {
        setError("Invoice reference is missing.");
        setLoading(false);
        return;
      }

      setLoading(true);
      setError(null);

      try {
        const [invoiceData, riskData] = await Promise.all([
          getDemoInvoice(reference),
          getDemoInvoiceRisk(reference),
        ]);

        if (active) {
          setInvoice(invoiceData);
          setRisk(riskData);
        }
      } catch {
        if (active) {
          setError(
            "Unable to load invoice details and risk analysis. Please try again."
          );
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    void loadDetails();

    return () => {
      active = false;
    };
  }, [reference, attempt]);

  return (
    <div className="space-y-6">
      <Link
        to="/demo/invoices"
        className="inline-flex items-center gap-2 text-sm font-medium text-[#80612A] transition hover:text-[#14243A]"
      >
        <ArrowLeft size={16} />
        Back to invoices
      </Link>

      {loading && (
        <div className="flex min-h-72 items-center justify-center">
          <div className="text-center">
            <div className="mx-auto h-9 w-9 animate-spin rounded-full border-4 border-[#EDE7D8] border-t-[#C6A15B]" />
            <p className="mt-3 text-sm text-slate-500">
              Loading invoice and risk analysis...
            </p>
          </div>
        </div>
      )}

      {!loading && error && (
        <div className="rounded-xl border border-red-200 bg-white p-8 text-center">
          <AlertTriangle
            size={28}
            className="mx-auto text-red-600"
          />

          <h2 className="mt-3 font-semibold text-[#14243A]">
            Invoice details unavailable
          </h2>

          <p className="mt-2 text-sm text-slate-600">
            {error}
          </p>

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

      {!loading && !error && invoice && risk && (
        <>
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <p className="text-sm font-medium text-[#A17B37]">
                INVOICE DETAILS
              </p>

              <h1 className="mt-1 break-all text-3xl font-bold text-[#14243A]">
                {invoice.reference}
              </h1>

              <p className="mt-2 text-sm text-slate-600">
                {invoice.vendor_name}
              </p>
            </div>

            <span className="rounded-full border border-[#EDE7D8] bg-[#FFFEFA] px-3 py-2 text-xs font-semibold text-slate-600">
              READ ONLY DEMONSTRATION
            </span>
          </div>

          <section className="rounded-xl border border-[#EDE7D8] bg-[#FFFEFA] p-6 shadow-sm">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h2 className="text-lg font-semibold text-[#14243A]">
                Invoice overview
              </h2>

              <span className={`rounded-full px-3 py-1 text-xs font-semibold ${statusStyle(invoice.status)}`}>
                {invoice.status.replaceAll("_", " ")}
              </span>
            </div>

            <div className="mt-6 grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-4">
              <div>
                <p className="text-xs text-slate-500">Vendor</p>
                <p className="mt-1 font-semibold text-[#14243A]">
                  {invoice.vendor_name}
                </p>
              </div>

              <div>
                <p className="text-xs text-slate-500">Invoice date</p>
                <p className="mt-1 font-semibold text-[#14243A]">
                  {formatDate(invoice.invoice_date)}
                </p>
              </div>

              <div>
                <p className="text-xs text-slate-500">Vendor approval</p>
                <p className={`mt-1 font-semibold ${invoice.vendor_approved ? "text-green-700" : "text-amber-700"}`}>
                  {invoice.vendor_approved ? "Approved" : "Not approved"}
                </p>
              </div>

              <div>
                <p className="text-xs text-slate-500">Currency</p>
                <p className="mt-1 font-semibold text-[#14243A]">
                  {invoice.currency}
                </p>
              </div>
            </div>

            <div className="mt-6 grid grid-cols-1 gap-4 border-t border-[#EDE7D8] pt-5 sm:grid-cols-3">
              <div>
                <p className="text-xs text-slate-500">Subtotal</p>
                <p className="mt-1 text-lg font-semibold text-[#14243A]">
                  {formatCurrency(invoice.subtotal, invoice.currency)}
                </p>
              </div>

              <div>
                <p className="text-xs text-slate-500">Tax amount</p>
                <p className="mt-1 text-lg font-semibold text-[#14243A]">
                  {formatCurrency(invoice.tax_amount, invoice.currency)}
                </p>
              </div>

              <div>
                <p className="text-xs text-slate-500">Total amount</p>
                <p className="mt-1 text-xl font-bold text-[#14243A]">
                  {formatCurrency(invoice.total_amount, invoice.currency)}
                </p>
              </div>
            </div>
          </section>

          <section className="overflow-hidden rounded-xl border border-[#EDE7D8] bg-[#FFFEFA] shadow-sm">
            <div className="border-b border-[#EDE7D8] px-6 py-4">
              <h2 className="font-semibold text-[#14243A]">
                Invoice line items
              </h2>
              <p className="mt-1 text-xs text-slate-500">
                {invoice.line_items.length} item(s)
              </p>
            </div>

            {invoice.line_items.length === 0 ? (
              <p className="p-6 text-sm text-slate-500">
                No line items are available for this invoice.
              </p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full min-w-[650px] text-left">
                  <thead className="bg-[#F8F5EC] text-xs uppercase tracking-wide text-slate-500">
                    <tr>
                      <th className="px-6 py-3 font-semibold">Description</th>
                      <th className="px-6 py-3 text-right font-semibold">Quantity</th>
                      <th className="px-6 py-3 text-right font-semibold">Unit price</th>
                      <th className="px-6 py-3 text-right font-semibold">Amount</th>
                    </tr>
                  </thead>

                  <tbody className="divide-y divide-[#EDE7D8]">
                    {invoice.line_items.map((item, index) => (
                      <tr key={`${item.description}-${index}`}>
                        <td className="px-6 py-4 text-sm text-slate-700">
                          {item.description}
                        </td>

                        <td className="px-6 py-4 text-right text-sm text-slate-600">
                          {item.quantity.toLocaleString("en-IN")}
                        </td>

                        <td className="px-6 py-4 text-right text-sm text-slate-600">
                          {formatCurrency(item.unit_price, invoice.currency)}
                        </td>

                        <td className="px-6 py-4 text-right text-sm font-semibold text-[#14243A]">
                          {formatCurrency(item.amount, invoice.currency)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>

          <section className="space-y-5 rounded-xl border border-[#EDE7D8] bg-[#FFFEFA] p-6 shadow-sm">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <p className="text-sm font-medium text-[#A17B37]">
                  FINANCIAL RISK ASSESSMENT
                </p>

                <h2 className="mt-1 text-xl font-bold text-[#14243A]">
                  Risk analysis
                </h2>
              </div>

              <span className={`rounded-full px-3 py-1.5 text-xs font-bold uppercase ${riskStyle(risk.risk_level)}`}>
                {risk.risk_level} risk
              </span>
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <div className="rounded-lg border border-[#EDE7D8] bg-white p-5">
                <p className="text-xs text-slate-500">Overall risk score</p>
                <p className="mt-2 text-3xl font-bold text-[#14243A]">
                  {risk.score.toFixed(1)}
                </p>
              </div>

              <div className="rounded-lg border border-[#EDE7D8] bg-white p-5">
                <p className="text-xs text-slate-500">Vendor risk score</p>
                <p className="mt-2 text-3xl font-bold text-[#14243A]">
                  {risk.vendor_risk_score.toFixed(1)}
                </p>
              </div>

              <div className="rounded-lg border border-[#EDE7D8] bg-white p-5">
                <p className="text-xs text-slate-500">Invoice anomaly score</p>
                <p className="mt-2 text-3xl font-bold text-[#14243A]">
                  {risk.invoice_anomaly_score.toFixed(1)}
                </p>
              </div>
            </div>

            <div>
              <h3 className="mb-3 font-semibold text-[#14243A]">
                Scoring breakdown
              </h3>

              <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
                <ScoreComponent
                  title="Vendor risk"
                  component={risk.scoring_breakdown.vendor_risk}
                />

                <ScoreComponent
                  title="Invoice anomaly"
                  component={risk.scoring_breakdown.invoice_anomaly}
                />
              </div>

              <div className="mt-3 rounded-lg bg-[#F8F5EC] p-4">
                <p className="text-xs font-semibold text-slate-600">
                  Scoring formula
                </p>
                <p className="mt-2 break-words font-mono text-sm text-[#14243A]">
                  {risk.scoring_breakdown.formula}
                </p>
              </div>
            </div>

            <div>
              <h3 className="mb-3 font-semibold text-[#14243A]">
                Risk factors
              </h3>

              {risk.risk_factors.length > 0 ? (
                <ul className="space-y-2">
                  {risk.risk_factors.map((factor, index) => (
                    <li
                      key={`${factor}-${index}`}
                      className="flex items-start gap-2 rounded-lg border border-[#EDE7D8] bg-white p-3 text-sm text-slate-700"
                    >
                      <AlertTriangle
                        size={16}
                        className="mt-0.5 shrink-0 text-[#A17B37]"
                      />
                      <span>{factor}</span>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="rounded-lg bg-white p-4 text-sm text-slate-500">
                  No specific risk factors were reported.
                </p>
              )}
            </div>

            <div className="grid grid-cols-1 gap-3 border-t border-[#EDE7D8] pt-5 sm:grid-cols-2">
              <div className="flex items-center gap-3 rounded-lg bg-white p-4">
                {risk.fraud_confirmed ? (
                  <XCircle size={20} className="shrink-0 text-red-600" />
                ) : (
                  <ShieldCheck size={20} className="shrink-0 text-green-700" />
                )}

                <div>
                  <p className="text-xs text-slate-500">
                    Fraud confirmation
                  </p>
                  <p className="mt-1 text-sm font-semibold text-[#14243A]">
                    {risk.fraud_confirmed ? "Confirmed" : "Not confirmed"}
                  </p>
                </div>
              </div>

              <div className="flex items-center gap-3 rounded-lg bg-white p-4">
                {risk.automatic_decision ? (
                  <CheckCircle2 size={20} className="shrink-0 text-green-700" />
                ) : (
                  <Clock size={20} className="shrink-0 text-[#A17B37]" />
                )}

                <div>
                  <p className="text-xs text-slate-500">
                    Automatic decision
                  </p>
                  <p className="mt-1 text-sm font-semibold text-[#14243A]">
                    {risk.automatic_decision ? "Applied" : "Not applied"}
                  </p>
                </div>
              </div>
            </div>

            <div className="rounded-lg border border-[#EDE7D8] bg-[#F8F5EC] p-4">
              <div className="flex items-center gap-2">
                <ShieldAlert size={17} className="text-[#80612A]" />
                <h3 className="text-sm font-semibold text-[#14243A]">
                  Risk assessment disclaimer
                </h3>
              </div>

              <p className="mt-2 text-sm leading-6 text-slate-600">
                {risk.disclaimer}
              </p>
            </div>
          </section>

          <p className="text-center text-xs leading-5 text-slate-500">
            This is a public, read-only demonstration using synthetic
            data. Risk scores are illustrative and must not be treated
            as confirmation of fraud or as a real financial decision.
          </p>
        </>
      )}
    </div>
  );
}
