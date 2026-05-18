"use client";
import { useState, useEffect } from "react";
import { platform as api } from "@/lib/api";
import { PageShell, Loading } from "@/components/ui";
import { C } from "@/lib/constants";

const FEATURES = [
  { name: "Validation Engine", detail: "140+ PINT-AE rules", on: true },
  { name: "AI Exception Resolver", detail: "Groq + Anthropic", on: true },
  { name: "OCR Extraction", detail: "Azure DI / Tesseract", on: true },
  { name: "Bulk CSV Upload", detail: "Multi-format ingestion", on: true },
  { name: "PDF Report Generator", detail: "4 report types", on: true },
  { name: "Email Notifications", detail: "Console / SendGrid", on: true },
  { name: "Auth0 SSO", detail: "JWT + RBAC", on: false },
  { name: "ASP Provider", detail: "Sandbox mode", on: true },
  { name: "Celery Workers", detail: "5 queues", on: true },
];

export default function SettingsPage() {
  const [status, setStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  useEffect(() => { api.status().then(setStatus).catch(() => setStatus(DEMO)).finally(() => setLoading(false)); }, []);
  if (loading) return <Loading />;
  const s = status || DEMO;

  return (
    <PageShell title="Settings" subtitle="Platform configuration & status">
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16, marginBottom: 24 }}>
        {[["Version", s.version], ["Environment", s.environment], ["Health", s.health], ["Uptime", s.uptime || "—"]].map(([k, v]) => (
          <div key={k} style={{ padding: 16, borderRadius: 10, background: C.surface, border: `1px solid ${C.border}` }}>
            <div style={{ fontSize: 10, color: C.muted, textTransform: "uppercase", marginBottom: 4 }}>{k}</div>
            <div style={{ fontSize: 16, fontWeight: 600, fontFamily: "'JetBrains Mono', monospace",
              color: k === "Health" && v === "ok" ? C.accent : C.text }}>{v}</div>
          </div>
        ))}
      </div>

      <h3 style={{ fontSize: 14, fontWeight: 600, marginBottom: 12, color: C.textSec }}>Feature Toggles</h3>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 12, marginBottom: 24 }}>
        {FEATURES.map(f => (
          <div key={f.name} style={{
            padding: 16, borderRadius: 10, background: C.surface, border: `1px solid ${C.border}`,
            opacity: f.on ? 1 : 0.5,
          }}>
            <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 4 }}>
              <span style={{
                width: 8, height: 8, borderRadius: "50%",
                background: f.on ? C.accent : C.muted,
              }} />
              <span style={{ fontSize: 13, fontWeight: 600 }}>{f.name}</span>
            </div>
            <div style={{ fontSize: 11, color: C.textSec }}>{f.detail}</div>
          </div>
        ))}
      </div>

      {s.tenant && (
        <>
          <h3 style={{ fontSize: 14, fontWeight: 600, marginBottom: 12, color: C.textSec }}>Tenant Configuration</h3>
          <div style={{ padding: 20, borderRadius: 10, background: C.surface, border: `1px solid ${C.border}` }}>
            {Object.entries(s.tenant).map(([k, v]) => (
              <div key={k} style={{ display: "flex", justifyContent: "space-between", padding: "8px 0", borderBottom: `1px solid ${C.border}` }}>
                <span style={{ fontSize: 13, color: C.textSec }}>{k}</span>
                <span style={{ fontSize: 13, fontFamily: "'JetBrains Mono', monospace" }}>{String(v)}</span>
              </div>
            ))}
          </div>
        </>
      )}
    </PageShell>
  );
}

const DEMO = {
  version: "2.1.4", environment: "development", health: "ok",
  tenant: { name: "Aarama Demo Corp", trn: "100234567890003", plan: "enterprise", emirate: "DXB" },
};
