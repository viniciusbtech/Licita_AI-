"use client";
import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { api, ApiError, demoMode } from "./api";

type Session = { email: string; token: string; expiresAt: number };
type User = { email: string; role: string };
type Login = { access_token: string; expires_in: number };
const key = "licita:session";
const demoToken = "local-demo";
const demoEmail = "admin@demo.local";

async function verify(token: string) {
  if (demoMode && token === demoToken) return { email: demoEmail, role: "ADMIN" };
  if (token === demoToken) throw new ApiError(401, "invalidSession");
  const user = await api<User>("/auth/me", { token });
  if (user.role !== "ADMIN") throw new ApiError(403, "adminForbidden");
  return user;
}

const Context = createContext<{
  session: Session | null;
  loading: boolean;
  signIn: (email: string, password: string) => Promise<void>;
  signOut: () => void;
} | null>(null);

export function SessionProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session | null>(null);
  const [loading, setLoading] = useState(true);
  const signOut = useCallback(() => {
    sessionStorage.removeItem(key);
    setSession(null);
  }, []);
  useEffect(() => {
    let active = true;
    async function restore() {
      try {
        const saved = JSON.parse(sessionStorage.getItem(key) ?? "null") as Session | null;
        if (!saved || !Number.isFinite(saved.expiresAt) || saved.expiresAt <= Date.now()) {
          if (active) signOut();
          return;
        }
        const user = await verify(saved.token);
        if (active) setSession({ ...saved, email: user.email });
      } catch {
        if (active) signOut();
      } finally {
        if (active) setLoading(false);
      }
    }
    void restore();
    return () => {
      active = false;
    };
  }, [signOut]);
  useEffect(() => {
    if (!session) return;
    const expire = () => {
      if (Date.now() >= session.expiresAt) signOut();
    };
    const unauthorized = (event: Event) => {
      if ((event as CustomEvent<string>).detail === session.token) signOut();
    };
    const timer = window.setInterval(expire, 1000);
    window.addEventListener("focus", expire);
    window.addEventListener("licita:expired", unauthorized);
    return () => {
      clearInterval(timer);
      window.removeEventListener("focus", expire);
      window.removeEventListener("licita:expired", unauthorized);
    };
  }, [session, signOut]);
  async function signIn(email: string, password: string) {
    let result: Login;
    if (demoMode) {
      await new Promise((resolve) => setTimeout(resolve, 450));
      if (email.toLowerCase() !== demoEmail || password !== "LicitaDemo123")
        throw new ApiError(401, "invalidCredentials");
      result = { access_token: demoToken, expires_in: 3600 };
    } else {
      result = await api<Login>("/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
    }
    if (!result.access_token || !Number.isFinite(result.expires_in) || result.expires_in <= 0)
      throw new ApiError(502, "invalidSession");
    const user = await verify(result.access_token);
    const next = {
      email: user.email,
      token: result.access_token,
      expiresAt: Date.now() + result.expires_in * 1000,
    };
    sessionStorage.setItem(key, JSON.stringify(next));
    setSession(next);
  }
  return (
    <Context.Provider value={{ session, loading, signIn, signOut }}>{children}</Context.Provider>
  );
}

export function useSession() {
  const context = useContext(Context);
  if (!context) throw new Error("SessionProvider ausente.");
  return context;
}
