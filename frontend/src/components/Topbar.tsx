import {
  Bell,
  Search,
  UserCircle,
  LogOut,
} from "lucide-react";
import { useLocation, useNavigate } from "react-router-dom";

import { useAuth } from "../context/AuthContext";

const pageTitles: Record<string, string> = {
  "/": "Dashboard",
  "/upload": "Upload Invoice",
  "/invoices": "All Invoices",
  "/review": "Review Queue",
  "/vendors": "Vendor Management",
  "/analytics": "Analytics",
  "/escalations": "Escalation Management",
};

const roleLabels: Record<string, string> = {
  admin: "Administrator",
  finance_reviewer: "Finance Reviewer",
  viewer: "Viewer",
};

export default function Topbar() {
  const location = useLocation();
  const navigate = useNavigate();
  const { user, logout } = useAuth();

  const title = pageTitles[location.pathname] || "InvoiceAI";
  const roleLabel = user
    ? roleLabels[user.role] || user.role
    : "User";

  function handleLogout() {
    logout();
    navigate("/login", { replace: true });
  }

  return (
    <header className="flex h-20 items-center justify-between border-b border-[#DED6C5] bg-[#FFFEFA] px-8 shadow-sm">

      <div>
        <h2 className="text-xl font-bold tracking-tight text-[#14243A]">
          {title}
        </h2>

        <p className="mt-1 text-sm text-[#7A8493]">
          Manage your invoice operations
        </p>
      </div>

      <div className="flex items-center gap-5">

        <div className="hidden items-center gap-2 rounded-xl border border-[#DED6C5] bg-[#F8F5EC] px-3 py-2 transition-all duration-200 focus-within:border-[#C6A15B] focus-within:ring-2 focus-within:ring-[#C6A15B]/20 md:flex">
          <Search size={18} className="text-[#A9823F]" />

          <input
            type="text"
            placeholder="Search..."
            aria-label="Search"
            className="w-36 bg-transparent text-sm text-[#14243A] outline-none placeholder:text-[#929AA6]"
          />
        </div>

        <button
          type="button"
          aria-label="Notifications"
          className="relative rounded-xl p-2.5 text-[#596477] transition-all duration-200 hover:bg-[#F8F5EC] hover:text-[#A9823F] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#C6A15B]"
        >
          <Bell size={21} />

          <span className="absolute right-2 top-2 h-2 w-2 rounded-full border-2 border-[#FFFEFA] bg-[#C6A15B]" />
        </button>

        <div className="flex items-center gap-3 border-l border-[#DED6C5] pl-5">

          <UserCircle
            size={32}
            strokeWidth={1.7}
            className="shrink-0 text-[#A9823F]"
          />

          <div className="hidden max-w-40 sm:block">
            <p className="truncate text-sm font-semibold text-[#14243A]">
              {user?.email || "User"}
            </p>

            <p className="text-xs text-[#7A8493]">
              {roleLabel}
            </p>
          </div>

          <button
            type="button"
            onClick={handleLogout}
            aria-label="Sign out"
            title="Sign out"
            className="rounded-xl p-2.5 text-[#596477] transition hover:bg-[#F8F5EC] hover:text-red-600 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#C6A15B]"
          >
            <LogOut size={19} />
          </button>

        </div>
      </div>
    </header>
  );
}
