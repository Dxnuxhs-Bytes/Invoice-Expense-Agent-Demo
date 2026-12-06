const TOKEN_KEY = "invoice_agent_access_token";

export interface AuthUser {
  id: number;
  email: string;
  role: "admin" | "finance_reviewer" | "viewer";
  is_active: boolean;
}

export function getAccessToken(): string | null {
  return sessionStorage.getItem(TOKEN_KEY);
}

export function saveAccessToken(token: string): void {
  sessionStorage.setItem(TOKEN_KEY, token);
}

export function clearAccessToken(): void {
  sessionStorage.removeItem(TOKEN_KEY);
}
