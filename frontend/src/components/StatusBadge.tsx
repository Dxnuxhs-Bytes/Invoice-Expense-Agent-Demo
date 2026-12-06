import type { InvoiceStatus } from "../types";

interface StatusBadgeProps {
  status: InvoiceStatus | "Unapproved";
}

export default function StatusBadge({ status }: StatusBadgeProps) {
  const styles: Record<string, string> = {
    Approved:
      "bg-[#E7F2E9] text-[#27613B] border border-[#B9D9C0]",

    "Pending Review":
      "bg-[#F8F0DC] text-[#89651F] border border-[#E8D29C]",

    "Pending Vendor Approval":
      "bg-[#F8F0DC] text-[#89651F] border border-[#E8D29C]",

    Processing:
      "bg-[#E8EDF4] text-[#294867] border border-[#C5D2E1]",

    Rejected:
      "bg-[#F9E8E6] text-[#A33F38] border border-[#E9C1BC]",

    Unapproved:
      "bg-[#F9E8E6] text-[#A33F38] border border-[#E9C1BC]",
  };

  const indicatorColors: Record<string, string> = {
    Approved: "bg-[#39834F]",
    "Pending Review": "bg-[#C6A15B]",
    "Pending Vendor Approval": "bg-[#C6A15B]",
    Processing: "bg-[#42688E]",
    Rejected: "bg-[#B94C43]",
    Unapproved: "bg-[#B94C43]",
  };

  return (
    <span
      className={`inline-flex items-center whitespace-nowrap rounded-full px-3 py-1.5 text-xs font-semibold tracking-wide ${
        styles[status] ||
        "border border-[#DED6C5] bg-[#F8F5EC] text-[#14243A]"
      }`}
    >
      <span
        className={`mr-2 h-1.5 w-1.5 rounded-full ${
          indicatorColors[status] || "bg-[#596477]"
        }`}
      />

      {status}
    </span>
  );
}
