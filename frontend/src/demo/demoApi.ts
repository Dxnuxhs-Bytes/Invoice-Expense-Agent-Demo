import axios from "axios";

const DEMO_TOKEN_KEY = "invoice_agent_demo_token";

export function getDemoAccessToken(): string | null {
  return sessionStorage.getItem(DEMO_TOKEN_KEY);
}

export function saveDemoAccessToken(token: string): void {
  sessionStorage.setItem(DEMO_TOKEN_KEY, token);
}

export function clearDemoAccessToken(): void {
  sessionStorage.removeItem(DEMO_TOKEN_KEY);
}

const demoApi = axios.create({
  baseURL:
    import.meta.env.VITE_API_BASE_URL ||
    "http://localhost:8000",
  timeout: 30000,
});

demoApi.interceptors.request.use((config) => {
  const token = getDemoAccessToken();

  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }

  return config;
});

export default demoApi;
