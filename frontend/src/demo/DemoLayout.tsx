import { useState } from "react";
import {
  LayoutDashboard,
  FileText,
  Building2,
  ShieldAlert,
  LogOut,
  Eye,
  Menu,
  X,
} from "lucide-react";

import { NavLink, Outlet, useNavigate } from "react-router-dom";

import { useDemoAuth } from "./context/DemoAuthContext";

const navigation = [
  {
    name: "Dashboard",
    path: "/demo",
    icon: LayoutDashboard,
    end: true,
  },
  {
    name: "Invoices",
    path: "/demo/invoices",
    icon: FileText,
    end: false,
  },
  {
    name: "Vendors",
    path: "/demo/vendors",
    icon: Building2,
    end: false,
  },
  {
    name: "Escalations",
    path: "/demo/escalations",
    icon: ShieldAlert,
    end: false,
  },
];

export default function DemoLayout() {
  const { logout } = useDemoAuth();
  const navigate = useNavigate();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  function handleExit() {
    setMobileMenuOpen(false);
    logout();
    navigate("/", { replace: true });
  }

  function closeMobileMenu() {
    setMobileMenuOpen(false);
  }

  return (
    <div className="min-h-screen bg-[#F8F5EC]">
      {mobileMenuOpen && (
        <button
          type="button"
          aria-label="Close navigation menu"
          onClick={closeMobileMenu}
          className="fixed inset-0 z-40 bg-[#14243A]/50 lg:hidden"
        />
      )}

      <aside
        id="demo-navigation"
        className={[
          "fixed inset-y-0 left-0 z-50 flex w-64 flex-col bg-[#14243A] text-white",
          "transition-transform duration-200 ease-in-out lg:translate-x-0",
          mobileMenuOpen ? "translate-x-0" : "-translate-x-full",
        ].join(" ")}
      >
        <div className="flex items-center justify-between border-b border-white/10 px-6 py-6">
          <div>
            <h1 className="text-xl font-bold tracking-wide">
              Invoice<span className="text-[#C6A15B]">Agent</span>
            </h1>

            <p className="mt-1 text-xs text-slate-300">
              Expense Processing Platform
            </p>
          </div>

          <button
            type="button"
            onClick={closeMobileMenu}
            aria-label="Close navigation menu"
            className="rounded-lg p-2 text-slate-300 hover:bg-white/10 hover:text-white lg:hidden"
          >
            <X size={20} />
          </button>
        </div>

        <div className="mx-4 mt-5 flex items-center gap-2 rounded-lg border border-[#C6A15B]/40 bg-[#C6A15B]/10 px-3 py-2">
          <Eye size={16} className="text-[#C6A15B]" />

          <div>
            <p className="text-xs font-semibold tracking-wide text-[#E7C98E]">
              PUBLIC DEMO
            </p>
            <p className="text-[10px] text-slate-300">
              READ ONLY
            </p>
          </div>
        </div>

        <nav
          aria-label="Demo navigation"
          className="mt-7 flex-1 space-y-1 overflow-y-auto px-3"
        >
          {navigation.map((item) => {
            const Icon = item.icon;

            return (
              <NavLink
                key={item.path}
                to={item.path}
                end={item.end}
                onClick={closeMobileMenu}
                className={({ isActive }) =>
                  [
                    "flex items-center gap-3 rounded-lg px-4 py-3 text-sm font-medium transition",
                    isActive
                      ? "bg-[#C6A15B] text-[#14243A]"
                      : "text-slate-300 hover:bg-white/10 hover:text-white",
                  ].join(" ")
                }
              >
                <Icon size={18} />
                {item.name}
              </NavLink>
            );
          })}
        </nav>

        <div className="border-t border-white/10 p-4">
          <button
            type="button"
            onClick={handleExit}
            className="flex w-full items-center gap-3 rounded-lg px-4 py-3 text-sm text-slate-300 transition hover:bg-white/10 hover:text-white"
          >
            <LogOut size={18} />
            Exit demo
          </button>
        </div>
      </aside>

      <div className="min-h-screen lg:ml-64">
        <header className="flex min-h-16 items-center justify-between gap-3 border-b border-[#EDE7D8] bg-[#FFFEFA] px-4 py-3 sm:px-6 lg:px-8">
          <div className="flex min-w-0 items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileMenuOpen(true)}
              aria-label="Open navigation menu"
              aria-expanded={mobileMenuOpen}
              aria-controls="demo-navigation"
              className="shrink-0 rounded-lg border border-[#DED6C5] p-2 text-[#14243A] transition hover:bg-[#F8F5EC] lg:hidden"
            >
              <Menu size={20} />
            </button>

            <div className="min-w-0">
              <p className="text-sm font-semibold text-[#14243A]">
                Public demonstration environment
              </p>
              <p className="text-xs text-slate-500">
                Synthetic data · Read-only access
              </p>
            </div>
          </div>

          <span className="shrink-0 rounded-full border border-[#C6A15B]/40 bg-[#C6A15B]/10 px-3 py-1 text-xs font-semibold text-[#80612A]">
            DEMO MODE
          </span>
        </header>

        <main className="p-4 sm:p-6 lg:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
