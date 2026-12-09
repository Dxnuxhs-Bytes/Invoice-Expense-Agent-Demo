import { lazy, Suspense } from "react";
import { Routes, Route, Navigate } from "react-router-dom";

import DashboardLayout from "./layouts/DashboardLayout";
import ProtectedRoute from "./components/ProtectedRoute";

import { DemoAuthProvider } from "./demo/context/DemoAuthContext";
import DemoSessionGuard from "./demo/DemoSessionGuard";
import DemoLayout from "./demo/DemoLayout";

const Login = lazy(() => import("./pages/Login"));
const Dashboard = lazy(() => import("./pages/Dashboard"));
const UploadInvoice = lazy(() => import("./pages/UploadInvoice"));
const Invoices = lazy(() => import("./pages/Invoices"));
const ReviewQueue = lazy(() => import("./pages/ReviewQueue"));
const Vendors = lazy(() => import("./pages/Vendors"));
const Analytics = lazy(() => import("./pages/Analytics"));
const Escalations = lazy(() => import("./pages/Escalations"));

const DemoDashboard = lazy(() => import("./demo/pages/DemoDashboard"));
const DemoInvoices = lazy(() => import("./demo/pages/DemoInvoices"));
const DemoInvoiceDetail = lazy(() => import("./demo/pages/DemoInvoiceDetail"));
const DemoVendors = lazy(() => import("./demo/pages/DemoVendors"));
const DemoEscalations = lazy(() => import("./demo/pages/DemoEscalations"));

function PageLoader() {
  return (
    <div
      className="flex min-h-[300px] items-center justify-center"
      role="status"
      aria-label="Loading page"
    >
      <div className="h-9 w-9 animate-spin rounded-full border-4 border-[#EDE7D8] border-t-[#C6A15B]" />
    </div>
  );
}

export default function App() {
  return (
    <Suspense fallback={<PageLoader />}>
      <Routes>
        <Route path="/login" element={<Login />} />

        <Route
          path="/demo"
          element={
            <DemoAuthProvider>
              <DemoSessionGuard />
            </DemoAuthProvider>
          }
        >
          <Route element={<DemoLayout />}>
            <Route index element={<DemoDashboard />} />
            <Route path="invoices" element={<DemoInvoices />} />
            <Route path="invoices/:reference" element={<DemoInvoiceDetail />} />
            <Route path="vendors" element={<DemoVendors />} />
            <Route path="escalations" element={<DemoEscalations />} />
          </Route>
        </Route>

        <Route element={<ProtectedRoute />}>
          <Route element={<DashboardLayout />}>
            <Route path="/" element={<Dashboard />} />
            <Route path="/upload" element={<UploadInvoice />} />
            <Route path="/invoices" element={<Invoices />} />
            <Route path="/review" element={<ReviewQueue />} />
            <Route path="/vendors" element={<Vendors />} />
            <Route path="/analytics" element={<Analytics />} />
            <Route path="/escalations" element={<Escalations />} />
          </Route>
        </Route>

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Suspense>
  );
}

