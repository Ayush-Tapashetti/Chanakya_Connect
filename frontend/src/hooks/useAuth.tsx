import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";

import * as api from "../lib/api";
import { ApiError, isAbortError, setUnauthorizedHandler } from "../lib/api";
import type { User } from "../types/api";

type AuthState =
  | { status: "loading" }
  | { status: "anonymous" }
  | { status: "authenticated"; user: User }
  | { status: "error"; error: Error };

interface AuthContextValue {
  state: AuthState;
  /** Call after a successful login/signup response. */
  setUser: (user: User) => void;
  logout: () => Promise<void>;
  retry: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<AuthState>({ status: "loading" });

  const load = useCallback((signal?: AbortSignal) => {
    setState({ status: "loading" });
    api.me(signal).then(
      (user) => setState({ status: "authenticated", user }),
      (e: unknown) => {
        if (isAbortError(e)) return;
        if (e instanceof ApiError && e.code === "not_authenticated") setState({ status: "anonymous" });
        else setState({ status: "error", error: e instanceof Error ? e : new Error(String(e)) });
      },
    );
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    load(controller.signal);
    return () => controller.abort();
  }, [load]);

  // an expired or cleared session anywhere logs the user out everywhere
  useEffect(() => {
    setUnauthorizedHandler(() => setState({ status: "anonymous" }));
    return () => setUnauthorizedHandler(null);
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({
      state,
      setUser: (user) => setState({ status: "authenticated", user }),
      logout: async () => {
        try {
          await api.logout();
        } finally {
          setState({ status: "anonymous" });
        }
      },
      retry: () => load(),
    }),
    [state, load],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside <AuthProvider>");
  return ctx;
}

/** The logged-in user. Only call inside routes guarded by RequireAuth. */
export function useCurrentUser(): User {
  const { state } = useAuth();
  if (state.status !== "authenticated") throw new Error("No logged-in user");
  return state.user;
}
