import {
  LayoutDashboard,
  FileUp,
  Files,
  ClipboardCheck,
  Users,
  ChartNoAxesCombined,
  ReceiptText,
  ShieldAlert,
} from "lucide-react";

import { NavLink } from "react-router-dom";

const navigation = [
  {
    name: "Dashboard",
    path: "/",
    icon: LayoutDashboard,
  },
  {
    name: "Upload Invoice",
    path: "/upload",
    icon: FileUp,
  },
  {
    name: "All Invoices",
    path: "/invoices",
    icon: Files,
  },
  {
    name: "Review Queue",
    path: "/review",
    icon: ClipboardCheck,
  },
  {
    name: "Escalations",
    path: "/escalations",
    icon: ShieldAlert,
  },
  {
    name: "Vendors",
    path: "/vendors",
    icon: Users,
  },
  {
    name: "Analytics",
    path: "/analytics",
    icon: ChartNoAxesCombined,
  },
];

export default function Sidebar() {
  return (
    <aside className="fixed left-0 top-0 z-20 flex h-screen w-64 flex-col bg-[#14243A] text-[#F8F5EC] shadow-xl">

      <div className="flex h-20 items-center gap-3 border-b border-[#2B3B50] px-6">
        <div className="rounded-xl bg-[#C6A15B] p-2 text-[#14243A] shadow-md">
          <ReceiptText size={24} strokeWidth={2.2} />
        </div>

        <div>
          <h1 className="text-lg font-bold tracking-wide text-[#FFFEFA]">
            InvoiceAI
          </h1>

          <p className="text-xs text-[#DCC28C]">
            Expense Processing
          </p>
        </div>
      </div>

      <div className="px-5 py-6">
        <p className="mb-4 px-3 text-xs font-semibold uppercase tracking-[0.15em] text-[#C6A15B]">
          Workspace
        </p>

        <nav className="space-y-2">
          {navigation.map((item) => {
            const Icon = item.icon;

            return (
              <NavLink
                key={item.path}
                to={item.path}
                end={item.path === "/"}
                className={({ isActive }) =>
                  `group flex items-center gap-3 rounded-xl px-4 py-3 text-sm font-medium transition-all duration-200 ${
                    isActive
                      ? "bg-[#C6A15B] text-[#14243A] shadow-md shadow-black/10"
                      : "text-[#D5DCE5] hover:bg-[#203650] hover:text-[#DCC28C]"
                  }`
                }
              >
                {({ isActive }) => (
                  <>
                    <Icon
                      size={19}
                      strokeWidth={isActive ? 2.4 : 1.9}
                      className={
                        isActive
                          ? "text-[#14243A]"
                          : "text-[#C6A15B] transition-colors group-hover:text-[#DCC28C]"
                      }
                    />

                    <span>{item.name}</span>

                    {isActive && (
                      <span className="ml-auto h-1.5 w-1.5 rounded-full bg-[#14243A]" />
                    )}
                  </>
                )}
              </NavLink>
            );
          })}
        </nav>
      </div>

      <div className="mt-auto border-t border-[#2B3B50] p-5">
        <div className="mb-2 flex items-center gap-2">
          <div className="h-2 w-2 rounded-full bg-[#C6A15B]" />

          <p className="text-xs font-medium text-[#DCC28C]">
            Invoice Expense Agent
          </p>
        </div>

        <p className="text-sm text-[#AEBAC9]">
          Version 1.0.0
        </p>
      </div>
    </aside>
  );
}
