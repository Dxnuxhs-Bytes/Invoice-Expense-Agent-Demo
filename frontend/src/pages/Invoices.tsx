import { useCallback, useEffect, useMemo, useState } from "react";
import { Search, RefreshCw } from "lucide-react";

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

export default function Invoices() {
 const [search, setSearch] = useState("");
const [statusFilter, setStatusFilter] = useState("All");
const [vendorFilter, setVendorFilter] = useState("All");
const [startDate, setStartDate] = useState("");
const [endDate, setEndDate] = useState("");
const [minAmount, setMinAmount] = useState("");
const [maxAmount, setMaxAmount] = useState("");

const [invoices, setInvoices] = useState<Invoice[]>([]);
const [loading, setLoading] = useState(true);
const [error, setError] = useState("");

  const loadInvoices = useCallback(async () => {
    try {
      setLoading(true);
      setError("");

      const response = await api.get<InvoiceListResponse>(
        "/api/v1/invoices/",
        {
          params: {
            skip: 0,
            limit: 100,
          },
        }
      );

      const mappedInvoices: Invoice[] =
  response.data.invoices.map((item) => {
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
        "Unable to retrieve invoices. Check that the backend and PostgreSQL are running."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadInvoices();
  }, [loadInvoices]);

  const vendors = useMemo(
  () => Array.from(new Set(invoices.map((invoice) => invoice.vendor))).sort(),
  [invoices]
);

const filteredInvoices = useMemo(() => {
  const normalizedSearch = search.trim().toLowerCase();

  const min = minAmount.trim() === "" ? null : Number(minAmount);
  const max = maxAmount.trim() === "" ? null : Number(maxAmount);

  return invoices.filter((invoice) => {
    const matchesSearch = `${invoice.invoiceNumber} ${invoice.vendor}`
      .toLowerCase()
      .includes(normalizedSearch);

    const matchesStatus =
      statusFilter === "All" || invoice.status === statusFilter;

    const matchesVendor =
      vendorFilter === "All" || invoice.vendor === vendorFilter;

    const invoiceDate =
      invoice.date === "Not available" ? "" : invoice.date;

    const matchesStartDate =
      !startDate || (!!invoiceDate && invoiceDate >= startDate);

    const matchesEndDate =
      !endDate || (!!invoiceDate && invoiceDate <= endDate);

    const matchesMinAmount =
      min === null ||
      (Number.isFinite(min) &&
        invoice.amount !== null &&
        invoice.amount >= min);

    const matchesMaxAmount =
      max === null ||
      (Number.isFinite(max) &&
        invoice.amount !== null &&
        invoice.amount <= max);

    return (
      matchesSearch &&
      matchesStatus &&
      matchesVendor &&
      matchesStartDate &&
      matchesEndDate &&
      matchesMinAmount &&
      matchesMaxAmount
    );
  });
}, [
  invoices,
  search,
  statusFilter,
  vendorFilter,
  startDate,
  endDate,
  minAmount,
  maxAmount,
]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-2xl font-bold text-[#14243A]">
            Invoices
          </h2>
          <p className="mt-1 text-sm text-[#596477]">
            Search and review all invoice records.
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

      <div className="grid grid-cols-1 gap-3 rounded-xl border border-[#DED6C5] bg-[#FFFEFA] p-4 sm:grid-cols-2 lg:grid-cols-5">
        <select
          value={statusFilter}
          onChange={(event) => setStatusFilter(event.target.value)}
          className="rounded-lg border border-[#DED6C5] bg-white px-3 py-2 text-sm text-[#14243A]"
          aria-label="Filter by status"
        >
          <option value="All">All statuses</option>
          <option value="Approved">Approved</option>
          <option value="Rejected">Rejected</option>
          <option value="Pending Review">Pending Review</option>
          <option value="Pending Vendor Approval">Pending Vendor Approval</option>
          <option value="Processing">Processing</option>
        </select>

        <select
          value={vendorFilter}
          onChange={(event) => setVendorFilter(event.target.value)}
          className="rounded-lg border border-[#DED6C5] bg-white px-3 py-2 text-sm text-[#14243A]"
          aria-label="Filter by vendor"
        >
          <option value="All">All vendors</option>
          {vendors.map((vendor) => (
            <option key={vendor} value={vendor}>
              {vendor}
            </option>
          ))}
        </select>

        <input
          type="date"
          value={startDate}
          onChange={(event) => setStartDate(event.target.value)}
          className="rounded-lg border border-[#DED6C5] bg-white px-3 py-2 text-sm text-[#14243A]"
          aria-label="Start date"
        />

        <input
          type="date"
          value={endDate}
          onChange={(event) => setEndDate(event.target.value)}
          className="rounded-lg border border-[#DED6C5] bg-white px-3 py-2 text-sm text-[#14243A]"
          aria-label="End date"
        />

        <div className="flex gap-2">
          <input
            type="number"
            min="0"
            value={minAmount}
            onChange={(event) => setMinAmount(event.target.value)}
            placeholder="Min amount"
            className="w-1/2 min-w-0 rounded-lg border border-[#DED6C5] bg-white px-3 py-2 text-sm text-[#14243A]"
            aria-label="Minimum amount"
          />
          <input
            type="number"
            min="0"
            value={maxAmount}
            onChange={(event) => setMaxAmount(event.target.value)}
            placeholder="Max amount"
            className="w-1/2 min-w-0 rounded-lg border border-[#DED6C5] bg-white px-3 py-2 text-sm text-[#14243A]"
            aria-label="Maximum amount"
          />
        </div>
      </div>

      <div className="rounded-xl border border-[#DED6C5] bg-[#FFFEFA] shadow-sm">
        <div className="flex flex-col justify-between gap-4 border-b border-[#EDE7D8] p-5 sm:flex-row">
          <div>
            <h3 className="font-bold text-[#14243A]">
              Invoice Records
            </h3>

            <p className="text-sm text-[#596477]">
              {loading
                ? "Loading records..."
                : `${filteredInvoices.length} of ${invoices.length} records found`}
            </p>
          </div>

          <div className="flex items-center gap-2 rounded-lg border border-[#DED6C5] px-3 py-2">
            <Search size={18} className="text-[#7B8798]" />

            <input
              type="text"
              placeholder="Search invoice or vendor..."
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              className="w-full text-sm outline-none sm:w-64"
            />
            <div className="grid grid-cols-1 gap-3 border-b border-[#EDE7D8] p-5 sm:grid-cols-2 lg:grid-cols-3">
  <select
    value={statusFilter}
    onChange={(e) => setStatusFilter(e.target.value)}
    className="rounded-lg border border-[#DED6C5] bg-[#FFFEFA] px-3 py-2 text-sm text-[#14243A] outline-none focus:border-[#C6A15B]"
  >
    <option value="All">All Statuses</option>
    <option value="Approved">Approved</option>
    <option value="Rejected">Rejected</option>
    <option value="Pending Review">Pending Review</option>
    <option value="Pending Vendor Approval">Pending Vendor Approval</option>
    <option value="Processing">Processing</option>
  </select>

  <select
    value={vendorFilter}
    onChange={(e) => setVendorFilter(e.target.value)}
    className="rounded-lg border border-[#DED6C5] bg-[#FFFEFA] px-3 py-2 text-sm text-[#14243A] outline-none focus:border-[#C6A15B]"
  >
    <option value="All">All Vendors</option>
    {vendors.map((vendor) => (
      <option key={vendor} value={vendor}>
        {vendor}
      </option>
    ))}
  </select>

  <input
    type="date"
    value={startDate}
    onChange={(e) => setStartDate(e.target.value)}
    aria-label="Start date"
    className="rounded-lg border border-[#DED6C5] bg-[#FFFEFA] px-3 py-2 text-sm text-[#14243A] outline-none focus:border-[#C6A15B]"
  />

  <input
    type="date"
    value={endDate}
    onChange={(e) => setEndDate(e.target.value)}
    aria-label="End date"
    className="rounded-lg border border-[#DED6C5] bg-[#FFFEFA] px-3 py-2 text-sm text-[#14243A] outline-none focus:border-[#C6A15B]"
  />

  <input
    type="number"
    min="0"
    value={minAmount}
    onChange={(e) => setMinAmount(e.target.value)}
    placeholder="Minimum amount"
    className="rounded-lg border border-[#DED6C5] bg-[#FFFEFA] px-3 py-2 text-sm text-[#14243A] outline-none focus:border-[#C6A15B]"
  />

  <input
    type="number"
    min="0"
    value={maxAmount}
    onChange={(e) => setMaxAmount(e.target.value)}
    placeholder="Maximum amount"
    className="rounded-lg border border-[#DED6C5] bg-[#FFFEFA] px-3 py-2 text-sm text-[#14243A] outline-none focus:border-[#C6A15B]"
  />

  <button
    type="button"
    onClick={() => {
      setSearch("");
      setStatusFilter("All");
      setVendorFilter("All");
      setStartDate("");
      setEndDate("");
      setMinAmount("");
      setMaxAmount("");
    }}
    className="rounded-lg border border-[#C6A15B] px-4 py-2 text-sm font-semibold text-[#A9823F] transition hover:bg-[#EDE7D8]"
  >
    Reset Filters
  </button>
</div>
          </div>
        </div>

        {loading && (
          <p className="p-8 text-center text-sm text-[#596477]">
            Loading invoices from PostgreSQL...
          </p>
        )}

        {error && (
          <div className="p-6 text-sm text-red-700">
            {error}
          </div>
        )}

        {!loading && !error && (
          <InvoiceTable data={filteredInvoices} />
        )}
      </div>
    </div>
  );
}
