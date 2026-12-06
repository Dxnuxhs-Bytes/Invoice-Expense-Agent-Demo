import { useCallback, useEffect, useState } from "react";
import { RefreshCw, ShieldAlert, ShieldCheck, CheckCircle } from "lucide-react";
import { isAxiosError } from "axios";
import api from "../lib/api";
import StatusBadge from "../components/StatusBadge";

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

interface RiskIndicator {
  type: string;
  severity: string;
  points: number;
  description: string;
}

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
  risk_indicators: RiskIndicator[];
  fraud_confirmed: boolean;
}

interface VendorRiskResponse {
  message: string;
  analysis: VendorRiskAnalysis;
}

interface VendorWithRisk extends Vendor {
  risk: VendorRiskAnalysis | null;
}

const riskStyles: Record<string, string> = {
  low: "bg-[#E7F2E9] text-[#27613B] border-[#B9D9C0]",
  medium: "bg-[#F8F0DC] text-[#89651F] border-[#E8D29C]",
  high: "bg-[#F9E8E6] text-[#A33F38] border-[#E9C1BC]",
};

export default function Vendors() {
  const [vendors, setVendors] = useState<VendorWithRisk[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [approvingVendorId, setApprovingVendorId] = useState<number | null>(null);
  const [actionMessage, setActionMessage] = useState("");
  const [actionError, setActionError] = useState("");

  const loadVendors = useCallback(async () => {
    try {
      setLoading(true);
      setError("");

      const response = await api.get<VendorListResponse>(
        "/api/v1/vendors/"
      );

      const vendorRecords = response.data.vendors;

      const riskResults = await Promise.all(
        vendorRecords.map(async (vendor) => {
          try {
            const riskResponse =
              await api.get<VendorRiskResponse>(
                `/api/v1/risk/vendors/${vendor.id}`
              );

            return {
              vendorId: vendor.id,
              risk: riskResponse.data.analysis,
            };
          } catch {
            return {
              vendorId: vendor.id,
              risk: null,
            };
          }
        })
      );

      const riskMap = new Map(
        riskResults.map((result) => [
          result.vendorId,
          result.risk,
        ])
      );

      setVendors(
        vendorRecords.map((vendor) => ({
          ...vendor,
          risk: riskMap.get(vendor.id) ?? null,
        }))
      );
    } catch {
      setError(
        "Unable to retrieve vendor records. Check that the backend and PostgreSQL are running."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadVendors();
  }, [loadVendors]);

  const approveVendor = async (vendor: VendorWithRisk) => {
  const confirmed = window.confirm(
    `Are you sure you want to approve ${vendor.vendor_name}? This will also re-evaluate its pending invoices.`
  );

  if (!confirmed) return;

  try {
    setApprovingVendorId(vendor.id);
    setActionMessage("");
    setActionError("");

    const response = await api.post(
      `/api/v1/vendors/${vendor.id}/approve`,
      {}
    );

    await loadVendors();

    setActionMessage(
      response.data.message || "Vendor approved successfully."
    );
  } catch (error) {
    if (isAxiosError(error)) {
      const detail = error.response?.data?.detail;

      setActionError(
        typeof detail === "string"
          ? detail
          : "Unable to approve vendor. Please try again."
      );
    } else {
      setActionError("An unexpected error occurred.");
    }
  } finally {
    setApprovingVendorId(null);
  }
};

  const approvedCount = vendors.filter(
    (vendor) => vendor.is_approved
  ).length;

  const unapprovedCount = vendors.length - approvedCount;

  const highRiskCount = vendors.filter(
    (vendor) => vendor.risk?.risk_level === "high"
  ).length;

  return (
    <div className="space-y-6">

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-2xl font-bold text-[#14243A]">
            Vendor Management
          </h2>

          <p className="mt-1 text-sm text-[#596477]">
            Monitor vendor approval status and rule-based risk assessments.
          </p>
        </div>

        <button
          type="button"
          onClick={() => void loadVendors()}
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

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">

        <div className="rounded-xl border border-[#DED6C5] bg-[#FFFEFA] p-5 shadow-sm">
          <p className="text-sm text-[#596477]">
            Total Vendors
          </p>
          <p className="mt-2 text-3xl font-bold text-[#14243A]">
            {vendors.length}
          </p>
        </div>

        <div className="rounded-xl border border-[#DED6C5] bg-[#FFFEFA] p-5 shadow-sm">
          <div className="flex items-center gap-2 text-sm text-[#596477]">
            <ShieldCheck size={17} className="text-[#39834F]" />
            Approved Vendors
          </div>
          <p className="mt-2 text-3xl font-bold text-[#27613B]">
            {approvedCount}
          </p>
        </div>

        <div className="rounded-xl border border-[#DED6C5] bg-[#FFFEFA] p-5 shadow-sm">
          <div className="flex items-center gap-2 text-sm text-[#596477]">
            <ShieldAlert size={17} className="text-[#B94C43]" />
            High Risk Vendors
          </div>
          <p className="mt-2 text-3xl font-bold text-[#A33F38]">
            {highRiskCount}
          </p>
        </div>

      </div>

      <div className="rounded-xl border border-[#DED6C5] bg-[#F8F5EC] p-4 text-sm text-[#596477]">
        Risk scores are generated using rule-based analysis.
        A high risk score is an indicator for further review,
        not confirmation of fraud.
      </div>

      {loading && (
        <div className="rounded-xl border border-[#DED6C5] bg-[#FFFEFA] p-10 text-center text-sm text-[#596477]">
          Loading vendor records and risk assessments...
        </div>
      )}

      {actionMessage && (
  <div className="rounded-xl border border-[#B9D9C0] bg-[#E7F2E9] p-4 text-sm text-[#27613B]">
    {actionMessage}
  </div>
)}

{actionError && (
  <div className="rounded-xl border border-[#E9C1BC] bg-[#F9E8E6] p-4 text-sm text-[#A33F38]">
    {actionError}
  </div>
)}

      {error && (
        <div className="rounded-xl border border-[#E9C1BC] bg-[#F9E8E6] p-5 text-sm text-[#A33F38]">
          {error}
        </div>
      )}

      {!loading && !error && (
        <div className="overflow-hidden rounded-xl border border-[#DED6C5] bg-[#FFFEFA] shadow-sm">

          <div className="border-b border-[#EDE7D8] p-5">
            <h3 className="font-bold text-[#14243A]">
              Vendor Directory
            </h3>

            <p className="mt-1 text-sm text-[#596477]">
              {vendors.length} vendor records found · {unapprovedCount} unapproved
            </p>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">

              <thead className="bg-[#14243A] text-xs uppercase tracking-wider text-[#F8F5EC]">
                <tr>
                  <th className="px-5 py-4">Vendor</th>
                  <th className="px-5 py-4">Contact</th>
                  <th className="px-5 py-4">Approval</th>
                  <th className="px-5 py-4">Risk Score</th>
                  <th className="px-5 py-4">Risk Level</th>
                  <th className="px-5 py-4">Risk Indicators</th>
                  <th className="px-5 py-4">Actions</th>
                </tr>
              </thead>

              <tbody className="divide-y divide-[#EDE7D8]">

                {vendors.map((vendor) => (
                  <tr
                    key={vendor.id}
                    className="transition-colors hover:bg-[#F8F5EC]"
                  >
                    <td className="px-5 py-4">
                      <p className="font-semibold text-[#14243A]">
                        {vendor.vendor_name}
                      </p>
                      <p className="mt-1 text-xs text-[#7B8798]">
                        Vendor ID: {vendor.id}
                      </p>
                    </td>

                    <td className="px-5 py-4 text-[#596477]">
                      <p>{vendor.email || "Email unavailable"}</p>
                      <p className="mt-1 text-xs">
                        {vendor.phone || "Phone unavailable"}
                      </p>
                    </td>

                    <td className="px-5 py-4">
                      <StatusBadge
                        status={
                          vendor.is_approved
                            ? "Approved"
                            : "Unapproved"
                        }
                      />
                    </td>

                    <td className="px-5 py-4 font-semibold text-[#14243A]">
                      {vendor.risk
                        ? `${vendor.risk.risk_score}/100`
                        : "Unavailable"}
                    </td>

                    <td className="px-5 py-4">
                      {vendor.risk ? (
                        <span
                          className={`inline-flex rounded-full border px-3 py-1.5 text-xs font-semibold uppercase ${
                            riskStyles[vendor.risk.risk_level] ||
                            "border-[#DED6C5] bg-[#F8F5EC] text-[#14243A]"
                          }`}
                        >
                          {vendor.risk.risk_level}
                        </span>
                      ) : (
                        <span className="text-xs text-[#7B8798]">
                          Unavailable
                        </span>
                      )}
                    </td>

                    <td className="px-5 py-4">
                      {vendor.risk === null ? (
                        <span className="text-xs text-[#7B8798]">
                          Risk analysis unavailable
                        </span>
                      ) : vendor.risk.risk_indicators.length === 0 ? (
                        <span className="text-xs text-[#27613B]">
                          No risk indicators
                        </span>
                      ) : (
                        <ul className="max-w-xs space-y-2">
                          {vendor.risk.risk_indicators.map(
                            (indicator, index) => (
                              <li
                                key={`${indicator.type}-${index}`}
                                className="text-xs leading-relaxed text-[#596477]"
                              >
                                <span className="font-semibold text-[#14243A]">
                                  {indicator.type.replace(/_/g, " ")}
                                </span>
                                <span className="ml-1 text-[#7B8798]">
                                  ({indicator.points} points)
                                </span>
                                <p className="mt-0.5">
                                  {indicator.description}
                                </p>
                              </li>
                            )
                          )}
                        </ul>
                      )}
                    </td>

                    <td className="px-5 py-4">
  {!vendor.is_approved ? (
    <button
      type="button"
      onClick={() => void approveVendor(vendor)}
      disabled={approvingVendorId !== null}
      className="inline-flex items-center gap-2 rounded-lg bg-[#14243A] px-3 py-2 text-xs font-semibold text-[#F8F5EC] hover:bg-[#203650] disabled:cursor-not-allowed disabled:opacity-50"
    >
      <CheckCircle size={15} />
      {approvingVendorId === vendor.id
        ? "Approving..."
        : "Approve Vendor"}
    </button>
  ) : (
    <span className="text-xs font-medium text-[#27613B]">
      Already approved
    </span>
  )}
</td>
                  </tr>
                ))}

                {vendors.length === 0 && (
                  <tr>
                    <td
                      colSpan={7}
                      className="p-10 text-center text-[#596477]"
                    >
                      No vendor records found.
                    </td>
                  </tr>
                )}

              </tbody>
            </table>
          </div>
        </div>
      )}

    </div>
  );
}
