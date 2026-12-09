import { Outlet } from "react-router-dom";

import { useDemoAuth } from "./context/DemoAuthContext";

export default function DemoSessionGuard() {
  const {
    loading,
    error,
    authenticated,
    retry,
  } = useDemoAuth();

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#F8F5EC]">
        <div className="text-center">
          <div className="mx-auto h-10 w-10 animate-spin rounded-full border-4 border-[#EDE7D8] border-t-[#C6A15B]" />

          <p className="mt-4 text-sm font-medium text-[#14243A]">
            Preparing your public demo...
          </p>
        </div>
      </div>
    );
  }

  if (!authenticated) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#F8F5EC] px-6">
        <div className="w-full max-w-md rounded-2xl border border-[#EDE7D8] bg-[#FFFEFA] p-8 text-center shadow-sm">
          <h1 className="text-xl font-semibold text-[#14243A]">
            Demo temporarily unavailable
          </h1>

          <p className="mt-3 text-sm leading-6 text-slate-600">
            {error ?? "We could not start your demo session."}
          </p>

          <button
            type="button"
            onClick={retry}
            className="mt-6 rounded-lg bg-[#14243A] px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-[#203957]"
          >
            Try again
          </button>
        </div>
      </div>
    );
  }

  return <Outlet />;
}
