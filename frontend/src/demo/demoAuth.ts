import axios from "axios";
import demoApi, {
  clearDemoAccessToken,
  getDemoAccessToken,
  saveDemoAccessToken,
} from "./demoApi";

interface DemoSessionResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
}

export async function createDemoSession(): Promise<string> {
  try {
    const response = await demoApi.post<DemoSessionResponse>(
      "/api/v1/auth/demo-session"
    );

    const token = response.data.access_token;

    if (!token) {
      throw new Error("The demo server returned an invalid session.");
    }

    saveDemoAccessToken(token);

    return token;
  } catch (error: unknown) {
    clearDemoAccessToken();

    if (axios.isAxiosError(error)) {
      if (error.response?.status === 429) {
        throw new Error(
          "Too many demo session requests. Please try again later."
        );
      }

      if (error.response?.status === 503) {
        throw new Error(
          "The public demo is temporarily unavailable."
        );
      }

      if (!error.response) {
        throw new Error(
          "Unable to connect to the demo server. Please try again."
        );
      }
    }

    throw error;
  }
}

export function getCurrentDemoSession(): string | null {
  return getDemoAccessToken();
}

export function endDemoSession(): void {
  clearDemoAccessToken();
}
