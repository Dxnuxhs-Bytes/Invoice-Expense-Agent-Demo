import { useState, type FormEvent } from "react";
import { Navigate, Link } from "react-router-dom";
import {
  Eye,
  EyeOff,
  LockKeyhole,
  Mail,
  ReceiptText,
  ExternalLink,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

export default function Login() {
  const { user, loading, login } = useAuth();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#F8F5EC]">
        <div className="h-10 w-10 animate-spin rounded-full border-4 border-[#EDE7D8] border-t-[#C6A15B]" />
      </div>
    );
  }

  if (user) {
    return <Navigate to="/" replace />;
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setSubmitting(true);

    try {
      await login(email.trim(), password);
    } catch (err: unknown) {
      if (
        typeof err === "object" &&
        err !== null &&
        "response" in err
      ) {
        const response = (
          err as { response?: { data?: { detail?: string } } }
        ).response;

        setError(
          response?.data?.detail || "Unable to sign in. Please try again.",
        );
      } else {
        setError("Unable to connect to the server. Please try again.");
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-[#F8F5EC] px-4 py-10">
      <div className="w-full max-w-md">
        <div className="mb-8 text-center">
          <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-2xl bg-[#14243A] text-[#C6A15B] shadow-lg">
            <ReceiptText size={34} strokeWidth={2} />
          </div>

          <h1 className="text-3xl font-bold tracking-tight text-[#14243A]">
            InvoiceAI
          </h1>

          <p className="mt-2 text-sm text-[#7A8493]">
            Intelligent Invoice & Expense Processing
          </p>
        </div>

        <section className="rounded-2xl border border-[#DED6C5] bg-[#FFFEFA] p-8 shadow-xl shadow-[#14243A]/5">
          <div className="mb-7">
            <h2 className="text-2xl font-bold text-[#14243A]">
              Welcome back
            </h2>
            <p className="mt-2 text-sm text-[#7A8493]">
              Sign in to access your workspace.
            </p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-5">
            <div>
              <label
                htmlFor="email"
                className="mb-2 block text-sm font-semibold text-[#14243A]"
              >
                Email address
              </label>

              <div className="flex items-center gap-3 rounded-xl border border-[#DED6C5] bg-[#F8F5EC] px-4 transition focus-within:border-[#C6A15B] focus-within:ring-2 focus-within:ring-[#C6A15B]/20">
                <Mail size={18} className="shrink-0 text-[#A9823F]" />
                <input
                  id="email"
                  type="email"
                  autoComplete="username"
                  required
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  placeholder="you@example.com"
                  className="w-full bg-transparent py-3 text-sm text-[#14243A] outline-none placeholder:text-[#929AA6]"
                />
              </div>
            </div>

            <div>
              <label
                htmlFor="password"
                className="mb-2 block text-sm font-semibold text-[#14243A]"
              >
                Password
              </label>

              <div className="flex items-center gap-3 rounded-xl border border-[#DED6C5] bg-[#F8F5EC] px-4 transition focus-within:border-[#C6A15B] focus-within:ring-2 focus-within:ring-[#C6A15B]/20">
                <LockKeyhole size={18} className="shrink-0 text-[#A9823F]" />
                <input
                  id="password"
                  type={showPassword ? "text" : "password"}
                  autoComplete="current-password"
                  required
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  placeholder="Enter your password"
                  className="w-full bg-transparent py-3 text-sm text-[#14243A] outline-none placeholder:text-[#929AA6]"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((value) => !value)}
                  aria-label={showPassword ? "Hide password" : "Show password"}
                  className="shrink-0 text-[#7A8493] hover:text-[#A9823F]"
                >
                  {showPassword ? <EyeOff size={19} /> : <Eye size={19} />}
                </button>
              </div>
            </div>

            {error && (
              <div
                role="alert"
                className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700"
              >
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={submitting || !email.trim() || !password}
              className="w-full rounded-xl bg-[#14243A] px-5 py-3.5 text-sm font-semibold text-[#FFFEFA] shadow-md transition hover:bg-[#203650] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#C6A15B] disabled:cursor-not-allowed disabled:opacity-60"
            >
              {submitting ? "Signing in..." : "Sign in to InvoiceAI"}
            </button>
          </form>

          <div className="my-6 flex items-center gap-3">
            <div className="h-px flex-1 bg-[#DED6C5]" />
            <span className="text-xs font-medium uppercase tracking-wider text-[#929AA6]">
              or
            </span>
            <div className="h-px flex-1 bg-[#DED6C5]" />
          </div>

          <Link
            to="/demo"
            className="flex w-full items-center justify-center gap-2 rounded-xl border border-[#C6A15B] bg-[#F8F5EC] px-5 py-3.5 text-sm font-semibold text-[#14243A] transition hover:bg-[#F1E9D8] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#C6A15B]"
          >
            Explore Public Demo
            <ExternalLink size={16} />
          </Link>

          <p className="mt-3 text-center text-xs text-[#929AA6]">
            Read-only access · Synthetic sample data · No sign-in required
          </p>

          <div className="mt-7 border-t border-[#DED6C5] pt-5 text-center">
            <p className="text-xs text-[#929AA6]">
              Secure access · Role-based permissions
            </p>
          </div>
        </section>

        <p className="mt-6 text-center text-xs text-[#929AA6]">
          Invoice Expense Processing Agent · Version 1.0.0
        </p>
      </div>
    </main>
  );
}
