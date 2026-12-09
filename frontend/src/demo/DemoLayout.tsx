import {
  LayoutDashboard,
  FileText,
  Building2,
  ShieldAlert,
  LogOut,
  Eye,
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

  function handleExit() {
    logout();
    navigate("/", { replace: true });
  }

  return (
    <div className="min-h-screen bg-[#F8F5EC]">
      <aside className="fixed inset-y-0 left-0 z-30 flex w-64 flex-col bg-[#14243A] text-white">
        <div className="border-b border-white/10 px-6 py-6">
          <h1 className="text-xl font-bold tracking-wide">
            Invoice<span className="text-[#C6A15B]">Agent</span>
          </h1>

          <p className="mt-1 text-xs text-slate-300">
            Expense Processing Platform
          </p>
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
          className="mt-7 flex-1 space-y-1 px-3"
        >
          {navigation.map((item) => {
            const Icon = item.icon;

            return (
              <NavLink
                key={item.path}
                to={item.path}
                end={item.end}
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

      <div className="ml-64 min-h-screen">
        <header className="flex min-h-16 items-center justify-between border-b border-[#EDE7D8] bg-[#FFFEFA] px-8">
          <div>
            <p className="text-sm font-semibold text-[#14243A]">
              Public demonstration environment
            </p>
            <p className="text-xs text-slate-500">
              Synthetic data · Read-only access
            </p>
          </div>

          <span className="rounded-full border border-[#C6A15B]/40 bg-[#C6A15B]/10 px-3 py-1 text-xs font-semibold text-[#80612A]">
            DEMO MODE
          </span>
        </header>

        <main className="p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
