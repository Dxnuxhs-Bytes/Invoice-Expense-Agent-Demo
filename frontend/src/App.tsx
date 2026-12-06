import { lazy, Suspense } from "react";
import { Routes, Route, Navigate } from "react-router-dom";

import DashboardLayout from "./layouts/DashboardLayout";
import ProtectedRoute from "./components/ProtectedRoute";

const Login = lazy(() => import("./pages/Login"));
const Dashboard = lazy(() => import("./pages/Dashboard"));
const UploadInvoice = lazy(() => import("./pages/UploadInvoice"));
const Invoices = lazy(() => import("./pages/Invoices"));
const ReviewQueue = lazy(() => import("./pages/ReviewQueue"));
const Vendors = lazy(() => import("./pages/Vendors"));
const Analytics = lazy(() => import("./pages/Analytics"));
const Escalations = lazy(() => import("./pages/Escalations"));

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

