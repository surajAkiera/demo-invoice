"use client";
import { useState } from "react";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { C } from "@/lib/constants";

export default function SignupPage() {
  const { signup } = useAuth();
  const [form, setForm] = useState({ name: "", email: "", password: "", trn: "" });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    if (form.password.length < 8) { setError("Password must be at least 8 characters"); return; }
    if (form.trn && !/^\d{15}$/.test(form.trn)) { setError("TRN must be exactly 15 digits"); return; }
    setLoading(true);
    try {
      await signup(form.name, form.email, form.password, form.trn);
    } catch (err) {
      setError(err.message || "Signup failed");
    }
    setLoading(false);
  };

  const inputStyle = {
    width: "100%", padding: "10px 14px", background: C.surface, border: `1px solid ${C.border}`,
    borderRadius: 8, color: C.text, fontSize: 14, outline: "none",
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
            <div style={{ fontSize: 9, letterSpacing: 2, textTransform: "uppercase", color: C.muted }}>E-Invoicing Platform</div>
          </div>
        </div>

        <h1 style={{ fontSize: 22, fontWeight: 700, color: C.text, marginBottom: 6 }}>Create your account</h1>
        <p style={{ fontSize: 13, color: C.textSec, marginBottom: 28 }}>
          Free trial: 100 invoices/month, AI validation, full dashboard
        </p>

        {error && (
          <div style={{ padding: "10px 14px", background: `${C.fail}15`, border: `1px solid ${C.fail}30`, borderRadius: 8, marginBottom: 16, fontSize: 12, color: C.fail }}>
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit}>
          <label style={{ display: "block", marginBottom: 14 }}>
            <span style={{ fontSize: 12, fontWeight: 600, color: C.textSec, display: "block", marginBottom: 6 }}>Company / Name</span>
            <input value={form.name} onChange={set("name")} required placeholder="Acme Trading LLC" style={inputStyle} />
          </label>

          <label style={{ display: "block", marginBottom: 14 }}>
            <span style={{ fontSize: 12, fontWeight: 600, color: C.textSec, display: "block", marginBottom: 6 }}>Email</span>
            <input type="email" value={form.email} onChange={set("email")} required placeholder="you@company.ae" style={inputStyle} />
          </label>

          <label style={{ display: "block", marginBottom: 14 }}>
            <span style={{ fontSize: 12, fontWeight: 600, color: C.textSec, display: "block", marginBottom: 6 }}>Password</span>
            <input type="password" value={form.password} onChange={set("password")} required placeholder="Min 8 characters" style={inputStyle} />
          </label>

          <label style={{ display: "block", marginBottom: 20 }}>
            <span style={{ display: "flex", justifyContent: "space-between", marginBottom: 6 }}>
              <span style={{ fontSize: 12, fontWeight: 600, color: C.textSec }}>Tax Registration Number</span>
              <span style={{ fontSize: 10, color: C.muted }}>Optional — add later</span>
            </span>
            <input value={form.trn} onChange={set("trn")} placeholder="100XXXXXXXXXX (15 digits)" maxLength={15} style={inputStyle} />
          </label>

          <button type="submit" disabled={loading} style={{
            width: "100%", padding: "12px 0", background: `linear-gradient(135deg, ${C.accent}, #00B894)`,
            border: "none", borderRadius: 8, color: C.bg, fontWeight: 700, fontSize: 14,
            cursor: loading ? "wait" : "pointer", opacity: loading ? 0.7 : 1,
          }}>
            {loading ? "Creating account..." : "Start Free Trial"}
          </button>
        </form>

        <p style={{ textAlign: "center", marginTop: 24, fontSize: 12, color: C.muted, lineHeight: 1.6 }}>
          By signing up you agree to our Terms of Service.<br />
          No credit card required for trial.
        </p>

        <p style={{ textAlign: "center", marginTop: 20, fontSize: 13, color: C.textSec }}>
          Already have an account?{" "}
          <Link href="/login" style={{ color: C.accent, textDecoration: "none", fontWeight: 600 }}>
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
}
