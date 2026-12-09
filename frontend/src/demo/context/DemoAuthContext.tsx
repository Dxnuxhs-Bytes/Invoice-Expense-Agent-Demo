import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";

import {
  createDemoSession,
  endDemoSession,
} from "../demoAuth";

interface DemoAuthContextType {
  loading: boolean;
  error: string | null;
  authenticated: boolean;
  retry: () => void;
  logout: () => void;
}

const DemoAuthContext = createContext<
  DemoAuthContextType | undefined
>(undefined);

let sessionRequest: Promise<string> | null = null;

function requestDemoSession(): Promise<string> {
  if (!sessionRequest) {
    sessionRequest = createDemoSession().finally(() => {
      sessionRequest = null;
    });
  }

  return sessionRequest;
}

export function DemoAuthProvider({
  children,
}: {
  children: ReactNode;
}) {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [authenticated, setAuthenticated] = useState(false);
  const [attempt, setAttempt] = useState(0);

  const logout = useCallback(() => {
    endDemoSession();
    setAuthenticated(false);
    setError("Your demo session has ended. Please retry to continue.");
  }, []);

  const retry = useCallback(() => {
    endDemoSession();
    setError(null);
    setLoading(true);
    setAuthenticated(false);
    setAttempt((current) => current + 1);
  }, []);

  useEffect(() => {
    let active = true;

    async function initializeSession() {
      setLoading(true);
      setError(null);

      try {
        await requestDemoSession();

        if (active) {
          setAuthenticated(true);
        }
      } catch (sessionError: unknown) {
        if (active) {
          setAuthenticated(false);
          setError(
            sessionError instanceof Error
              ? sessionError.message
              : "Unable to start the public demo."
          );
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    void initializeSession();

    return () => {
      active = false;
    };
  }, [attempt]);

  return (
    <DemoAuthContext.Provider
      value={{
        loading,
        error,
        authenticated,
        retry,
        logout,
      }}
    >
      {children}
    </DemoAuthContext.Provider>
  );
}

export function useDemoAuth() {
  const context = useContext(DemoAuthContext);

  if (!context) {
    throw new Error(
      "useDemoAuth must be used inside DemoAuthProvider."
    );
  }

  return context;
}
