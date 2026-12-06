import { useMemo, useState } from "react";
import type { Invoice } from "../types";
import StatusBadge from "./StatusBadge";
import InvoiceDetailsModal from "./InvoiceDetailsModal";

import { FileText, Eye } from "lucide-react";

interface InvoiceTableProps {
  data: Invoice[];
}

const currencyFormatters: Record<string, Intl.NumberFormat> = {};

function formatAmount(
  amount: number | null,
  currency: string
): string {
  if (amount === null || !Number.isFinite(amount)) {
    return "—";
  }

  try {
    if (!currencyFormatters[currency]) {
      currencyFormatters[currency] = new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency,
        maximumFractionDigits: 2,
      });
    }

    return currencyFormatters[currency].format(amount);
  } catch {
    return `${currency} ${amount.toLocaleString("en-IN")}`;
  }
}

function formatDate(date: string): string {
  if (!date || date === "Not available") {
    return "Not available";
  }

  const parsedDate = new Date(`${date}T00:00:00`);

  if (Number.isNaN(parsedDate.getTime())) {
    return date;
  }

  return parsedDate.toLocaleDateString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}
type SortKey = "invoiceNumber" | "vendor" | "date" | "amount" | "status";
export default function InvoiceTable({ data }: InvoiceTableProps) {
  const [selectedInvoiceId, setSelectedInvoiceId] = useState<number | null>(
    null
  );
  const [sortKey, setSortKey] = useState<SortKey>("date");
const [sortDirection, setSortDirection] = useState<"asc" | "desc">("desc");

const sortedData = useMemo(() => {
  return [...data].sort((a, b) => {
    let comparison = 0;

    switch (sortKey) {
      case "invoiceNumber":
        comparison = a.invoiceNumber.localeCompare(b.invoiceNumber);
        break;

      case "vendor":
        comparison = a.vendor.localeCompare(b.vendor);
        break;

      case "date":
        comparison = a.date.localeCompare(b.date);
        break;

      case "amount":
        comparison = (a.amount ?? -Infinity) - (b.amount ?? -Infinity);
        break;

      case "status":
        comparison = a.status.localeCompare(b.status);
        break;
    }

    return sortDirection === "asc" ? comparison : -comparison;
  });
}, [data, sortKey, sortDirection]);

function handleSort(key: SortKey) {
  if (sortKey === key) {
    setSortDirection((current) =>
      current === "asc" ? "desc" : "asc"
    );
  } else {
    setSortKey(key);
    setSortDirection("asc");
  }
}

  return (
    <>
      <div className="overflow-x-auto rounded-xl border border-[#DED6C5] bg-[#FFFEFA] shadow-sm">
        <table className="w-full text-left text-sm">
          
          <thead className="bg-[#14243A] text-xs uppercase tracking-wider text-[#F8F5EC]">
  <tr>
    {(
      [
        ["invoiceNumber", "Invoice ID"],
        ["vendor", "Vendor"],
        ["date", "Date"],
        ["amount", "Amount"],
        ["status", "Status"],
      ] as [SortKey, string][]
    ).map(([key, label]) => (
      <th key={key} className="px-5 py-4 text-left font-semibold">
        <button
          type="button"
          onClick={() => handleSort(key)}
          className="inline-flex items-center gap-2 transition-colors hover:text-[#DCC28C]"
          aria-label={`Sort by ${label}`}
        >
          {label}
          <span className="text-[#DCC28C]">
            {sortKey === key
              ? sortDirection === "asc"
                ? "↑"
                : "↓"
              : "↕"}
          </span>
        </button>
      </th>
    ))}

    <th className="px-5 py-4 text-right font-semibold">Action</th>
  </tr>
</thead>

          <tbody className="divide-y divide-[#EDE7D8]">
            {sortedData.map((invoice) => (
              <tr
                key={invoice.id}
                className="transition-colors duration-200 hover:bg-[#F8F5EC]"
              >
                <td className="px-5 py-4 font-semibold text-[#14243A]">
                  {invoice.invoiceNumber}
                </td>

                <td className="px-5 py-4 font-medium text-[#596477]">
                  {invoice.vendor}
                </td>

                <td className="px-5 py-4 text-[#596477]">
                  {formatDate(invoice.date)}
                </td>

                <td className="px-5 py-4 font-semibold text-[#14243A]">
                  {formatAmount(invoice.amount, invoice.currency)}
                </td>

                <td className="px-5 py-4">
                  <StatusBadge status={invoice.status} />
                </td>

                <td className="px-5 py-4 text-right">
                  <button
                    type="button"
                    onClick={() => setSelectedInvoiceId(invoice.id)}
                    className="inline-flex items-center gap-2 rounded-lg border border-[#C6A15B] px-3 py-2 text-xs font-semibold text-[#14243A] transition-colors hover:bg-[#F8F5EC]"
                    aria-label={`View details for ${invoice.invoiceNumber}`}
                  >
                    <Eye size={15} />
                    View Details
                  </button>
                </td>
              </tr>
            ))}

            {data.length === 0 && (
              <tr>
                <td colSpan={6} className="px-5 py-10 text-center">
                  <div className="flex flex-col items-center gap-2">
                    <FileText
                      size={28}
                      className="text-[#C6A15B]"
                      aria-hidden="true"
                    />

                    <p className="font-semibold text-[#14243A]">
                      No invoices found
                    </p>

                    <p className="text-sm text-[#596477]">
                      Your invoices will appear here once available.
                    </p>
                  </div>
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {selectedInvoiceId !== null && (
        <InvoiceDetailsModal
          invoiceId={selectedInvoiceId}
          onClose={() => setSelectedInvoiceId(null)}
        />
      )}
    </>
  );
}
