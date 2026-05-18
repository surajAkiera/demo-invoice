"use client";
import { useState } from "react";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { C } from "@/lib/constants";

const DEMO_EMAIL = "demo2@aarama.ae";
const DEMO_PASS = "demo123";

export default function LoginPage() {
  const { login, loginAuth0 } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [demoLoading, setDemoLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await login(email, password);
    } catch (err) {
      setError(err.message || "Login failed");
    }
    setLoading(false);
  };

  const handleDemo = async () => {
    setError("");
    setDemoLoading(true);
    setEmail(DEMO_EMAIL);
    setPassword(DEMO_PASS);
    try {
      await login(DEMO_EMAIL, DEMO_PASS);
    } catch (err) {
      setError("Demo account not set up yet. Run seed_demo.py on the server first.");
    }
    setDemoLoading(false);
  };

  return (
    <div style={{ minHeight: "100vh", background: C.bg, display: "flex", alignItems: "center", justifyContent: "center" }}>
      <div style={{ width: 420, padding: 40 }}>
        {/* Logo */}
        <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 32 }}>
          <div style={{
            width: 44, height: 44, borderRadius: 12, display: "flex", alignItems: "center", justifyContent: "center",
            background: `linear-gradient(135deg, ${C.accent}, #00B894)`, color: C.bg, fontWeight: 800, fontSize: 20,
          }}>A</div>
          <div>
            <div style={{ fontWeight: 700, fontSize: 18, color: C.text }}>Aarama</div>
            <div style={{ fontSize: 9, letterSpacing: 2, textTransform: "uppercase", color: C.muted }}>CFO Intelligence Platform</div>
          </div>
        </div>

        <h1 style={{ fontSize: 22, fontWeight: 700, color: C.text, marginBottom: 6 }}>Sign in</h1>
        <p style={{ fontSize: 13, color: C.textSec, marginBottom: 28 }}>
          Access your UAE e-invoicing dashboard
        </p>

        {/* ═══ DEMO BUTTON ═══ */}
        <button onClick={handleDemo} disabled={demoLoading} style={{
          width: "100%", padding: "14px 0", marginBottom: 20,
          background: `linear-gradient(135deg, #1B6B4A, #10b981)`,
          border: "none", borderRadius: 10, cursor: demoLoading ? "wait" : "pointer",
          opacity: demoLoading ? 0.7 : 1, transition: "opacity 0.2s",
        }}>
          <div style={{ color: "#fff", fontWeight: 700, fontSize: 14 }}>
            {demoLoading ? "Loading demo..." : "▶  Explore Live Demo"}
          </div>
          <div style={{ color: "rgba(255,255,255,0.7)", fontSize: 11, marginTop: 3 }}>
            Gulf Industrial Supplies · 10 invoices · pre-loaded data
          </div>
        </button>

        {/* Divider */}
        <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 20 }}>
          <div style={{ flex: 1, height: 1, background: C.border }} />
          <span style={{ fontSize: 11, color: C.muted }}>or sign in with your account</span>
          <div style={{ flex: 1, height: 1, background: C.border }} />
        </div>

        {error && (
          <div style={{ padding: "10px 14px", background: `${C.fail}15`, border: `1px solid ${C.fail}30`, borderRadius: 8, marginBottom: 16, fontSize: 12, color: C.fail }}>
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit}>
          <label style={{ display: "block", marginBottom: 14 }}>
            <span style={{ fontSize: 12, fontWeight: 600, color: C.textSec, display: "block", marginBottom: 6 }}>Email</span>
            <input type="email" value={email} onChange={e => setEmail(e.target.value)} required
              placeholder="you@company.ae"
              style={{
                width: "100%", padding: "10px 14px", background: C.surface, border: `1px solid ${C.border}`,
                borderRadius: 8, color: C.text, fontSize: 14, outline: "none",
              }}
              onFocus={e => e.target.style.borderColor = C.accent}
              onBlur={e => e.target.style.borderColor = C.border}
            />
          </label>

          <label style={{ display: "block", marginBottom: 20 }}>
            <span style={{ display: "flex", justifyContent: "space-between", marginBottom: 6 }}>
              <span style={{ fontSize: 12, fontWeight: 600, color: C.textSec }}>Password</span>
              <Link href="/forgot-password" style={{ fontSize: 11, color: C.accent, textDecoration: "none" }}>Forgot?</Link>
            </span>
            <input type="password" value={password} onChange={e => setPassword(e.target.value)} required
              placeholder="Enter password"
              style={{
                width: "100%", padding: "10px 14px", background: C.surface, border: `1px solid ${C.border}`,
                borderRadius: 8, color: C.text, fontSize: 14, outline: "none",
              }}
              onFocus={e => e.target.style.borderColor = C.accent}
              onBlur={e => e.target.style.borderColor = C.border}
            />
          </label>

          <button type="submit" disabled={loading} style={{
            width: "100%", padding: "12px 0", background: `linear-gradient(135deg, ${C.accent}, #00B894)`,
            border: "none", borderRadius: 8, color: C.bg, fontWeight: 700, fontSize: 14,
            cursor: loading ? "wait" : "pointer", opacity: loading ? 0.7 : 1,
          }}>
            {loading ? "Signing in..." : "Sign In"}
          </button>
        </form>

        {/* Divider */}
        <div style={{ display: "flex", alignItems: "center", gap: 12, margin: "24px 0" }}>
          <div style={{ flex: 1, height: 1, background: C.border }} />
          <span style={{ fontSize: 11, color: C.muted }}>or</span>
          <div style={{ flex: 1, height: 1, background: C.border }} />
        </div>

        {/* Auth0 SSO */}
        <button onClick={loginAuth0} style={{
          width: "100%", padding: "11px 0", background: C.surface, border: `1px solid ${C.border}`,
          borderRadius: 8, color: C.text, fontWeight: 600, fontSize: 13, cursor: "pointer",
        }}>
          Continue with SSO
        </button>

        <p style={{ textAlign: "center", marginTop: 28, fontSize: 13, color: C.textSec }}>
          No account?{" "}
          <Link href="/signup" style={{ color: C.accent, textDecoration: "none", fontWeight: 600 }}>
            Start free trial
          </Link>
        </p>
      </div>
    </div>
  );
}

