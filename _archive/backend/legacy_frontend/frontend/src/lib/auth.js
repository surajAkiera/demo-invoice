/**
 * Aarama Auth Context
 * ═══════════════════
 * JWT-based auth state management.
 * Supports:
 *   - Email/password login (internal JWT)
 *   - Auth0 social/SSO login
 *   - Token refresh
 *   - Protected route gating
 *
 * Usage:
 *   import { AuthProvider, useAuth, ProtectedRoute } from "@/lib/auth";
 *   const { user, login, logout, isLoading } = useAuth();
 */
"use client";
import { createContext, useContext, useState, useCallback, useEffect } from "react";
import { useRouter, usePathname } from "next/navigation";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

const AuthContext = createContext({
  user: null, token: null, isLoading: true, isAuthenticated: false,
  login: async () => {}, signup: async () => {}, logout: () => {},
  loginAuth0: () => {},
});

// Routes that don't require auth
const PUBLIC_PATHS = [
  "/login", "/signup", "/penalty-calculator", "/forgot-password",
];

function isPublicPath(pathname) {
  return PUBLIC_PATHS.some(p => pathname.startsWith(p));
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const router = useRouter();
  const pathname = usePathname();

  // Restore session from localStorage on mount
  useEffect(() => {
    const stored = localStorage.getItem("aarama_token");
    const storedUser = localStorage.getItem("aarama_user");
    if (stored && storedUser) {
      try {
        const parsed = JSON.parse(storedUser);
        // Check expiry
        const payload = JSON.parse(atob(stored.split(".")[1]));
        if (payload.exp * 1000 > Date.now()) {
          setToken(stored);
          setUser(parsed);
        } else {
          localStorage.removeItem("aarama_token");
          localStorage.removeItem("aarama_user");
        }
      } catch {
        localStorage.removeItem("aarama_token");
        localStorage.removeItem("aarama_user");
      }
    }
    setIsLoading(false);
  }, []);

  // Redirect unauthenticated users away from protected routes
  useEffect(() => {
    if (!isLoading && !user && !isPublicPath(pathname)) {
      router.replace(`/login?next=${encodeURIComponent(pathname)}`);
    }
  }, [isLoading, user, pathname, router]);

  const login = useCallback(async (email, password) => {
    const res = await fetch(`${API_BASE}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || "Login failed");
    }
    const data = await res.json();
    setToken(data.access_token);
    setUser(data.user);
    localStorage.setItem("aarama_token", data.access_token);
    localStorage.setItem("aarama_user", JSON.stringify(data.user));
    if (data.refresh_token) {
      localStorage.setItem("aarama_refresh", data.refresh_token);
    }
    const next = new URLSearchParams(window.location.search).get("next") || "/";
    router.replace(next);
    return data;
  }, [router]);


const signup = useCallback(async (name, email, password, trn) => {
 const res = await fetch(`${API_BASE}/api/v1/auth/signup`, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ 
    "name": name,           
    "full_name": name,     
    "email": email,
    "password": password, 
    "trn": trn
  }),
});
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    // Log the actual error to the console so you can see it
    console.error("Backend Error Detail:", err.detail);
    throw new Error(err.detail?.[0]?.msg || "Signup failed");
  }
  
  const data = await res.json();
  setToken(data.access_token);
  setUser(data.user);
  localStorage.setItem("aarama_token", data.access_token);
  localStorage.setItem("aarama_user", JSON.stringify(data.user));
  router.replace("/");
  return data;
}, [router]);



  const loginAuth0 = useCallback(() => {
    const domain = process.env.NEXT_PUBLIC_AUTH0_DOMAIN;
    const clientId = process.env.NEXT_PUBLIC_AUTH0_CLIENT_ID;
    const redirectUri = `${window.location.origin}/auth/callback`;
    if (!domain || !clientId) {
      console.error("Auth0 not configured");
      return;
    }
    window.location.href = `https://${domain}/authorize?` +
      `response_type=code&client_id=${clientId}` +
      `&redirect_uri=${encodeURIComponent(redirectUri)}` +
      `&scope=openid%20profile%20email&audience=${encodeURIComponent(process.env.NEXT_PUBLIC_AUTH0_AUDIENCE || "")}`;
  }, []);

  const logout = useCallback(() => {
    setToken(null);
    setUser(null);
    localStorage.removeItem("aarama_token");
    localStorage.removeItem("aarama_user");
    localStorage.removeItem("aarama_refresh");
    router.replace("/login");
  }, [router]);

  return (
    <AuthContext.Provider value={{
      user, token, isLoading,
      isAuthenticated: !!user,
      login, signup, logout, loginAuth0,
    }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}

/**
 * ProtectedRoute — wraps children, shows nothing while checking auth.
 * Redirect handled by AuthProvider effect.
 */
export function ProtectedRoute({ children }) {
  const { isAuthenticated, isLoading } = useAuth();
  if (isLoading) return null;
  if (!isAuthenticated) return null; // Redirect handled by provider
  return <>{children}</>;
}

/**
 * Get auth headers for API calls.
 */
export function getAuthHeaders() {
  const token = typeof window !== "undefined" ? localStorage.getItem("aarama_token") : null;
  if (!token) return {};
  return { Authorization: `Bearer ${token}` };
}
