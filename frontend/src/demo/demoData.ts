import demoApi from "./demoApi";
import type {
  DemoEscalationListResponse,
  DemoInvoice,
  DemoInvoiceListResponse,
  DemoRisk,
  DemoSummary,
  DemoVendorListResponse,
} from "./types";

const DEFAULT_PAGE_SIZE = 20;

export async function getDemoSummary(): Promise<DemoSummary> {
  const response = await demoApi.get<DemoSummary>(
    "/api/v1/demo/summary"
  );

  return response.data;
}

export async function getDemoInvoices(
  skip = 0,
  limit = DEFAULT_PAGE_SIZE
): Promise<DemoInvoiceListResponse> {
  const response = await demoApi.get<DemoInvoiceListResponse>(
    "/api/v1/demo/invoices",
    { params: { skip, limit } }
  );

  return response.data;
}

export async function getDemoInvoice(
  reference: string
): Promise<DemoInvoice> {
  const response = await demoApi.get<DemoInvoice>(
    `/api/v1/demo/invoices/${encodeURIComponent(reference)}`
  );

  return response.data;
}

export async function getDemoInvoiceRisk(
  reference: string
): Promise<DemoRisk> {
  const response = await demoApi.get<DemoRisk>(
    `/api/v1/demo/invoices/${encodeURIComponent(reference)}/risk`
  );

  return response.data;
}

export async function getDemoVendors(
  skip = 0,
  limit = DEFAULT_PAGE_SIZE
): Promise<DemoVendorListResponse> {
  const response = await demoApi.get<DemoVendorListResponse>(
    "/api/v1/demo/vendors",
    { params: { skip, limit } }
  );

  return response.data;
}

export async function getDemoEscalations(
  skip = 0,
  limit = DEFAULT_PAGE_SIZE
): Promise<DemoEscalationListResponse> {
  const response = await demoApi.get<DemoEscalationListResponse>(
    "/api/v1/demo/escalations",
    { params: { skip, limit } }
  );

  return response.data;
}
