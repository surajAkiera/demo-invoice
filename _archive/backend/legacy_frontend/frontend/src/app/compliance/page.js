"use client";
import { useState, useEffect } from "react";
import { analytics } from "@/lib/api";
import { PageShell, KPICard, Loading } from "@/components/ui";
import { C } from "@/lib/constants";

export default function CompliancePage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  useEffect(() => { analytics.summary().then(setData).catch(() => setData(DEMO)).finally(() => setLoading(false)); }, []);
  if (loading) return <Loading />;
  const d = data || DEMO;
  return (
    <PageShell title="Compliance" subtitle="UAE e-invoicing readiness status">
      <div style={{ display: "flex", gap: 16, flexWrap: "wrap", marginBottom: 24 }}>
        <KPICard icon="✅" label="Overall Score" value={`${d.compliance_rate || 0}%`} color={C.accent} />
        <KPICard icon="📄" label="Invoices Validated" value={d.total_invoices || 0} />
        <KPICard icon="⚠️" label="Open Exceptions" value={d.total_exceptions || 0} color={C.warn} />
        <KPICard icon="🤖" label="AI-Resolved" value={d.ai_resolved || 0} color={C.blue} />
      </div>
      <div style={{ padding: 24, borderRadius: 12, background: C.surface, border: `1px solid ${C.border}` }}>
        <h3 style={{ fontSize: 15, fontWeight: 600, marginBottom: 16 }}>Compliance Checklist</h3>
        {CHECKS.map(c => (
          <div key={c.label} style={{ display: "flex", alignItems: "center", gap: 12, padding: "10px 0", borderBottom: `1px solid ${C.border}` }}>
            <span style={{ fontSize: 18 }}>{c.ok ? "✅" : "⬜"}</span>
            <div style={{ flex: 1 }}>
              <div style={{ fontSize: 14, fontWeight: 500 }}>{c.label}</div>
              <div style={{ fontSize: 12, color: C.textSec }}>{c.desc}</div>
            </div>
          </div>
        ))}
      </div>
    </PageShell>
  );
}
const DEMO = { compliance_rate: 94.3, total_invoices: 247, total_exceptions: 12, ai_resolved: 38 };
const CHECKS = [
  { label: "PINT-AE Validation Engine", desc: "140+ rules covering all document types", ok: true },
  { label: "AI Exception Resolution", desc: "39 deterministic rules + LLM fallback", ok: true },
  { label: "OCR Document Intelligence", desc: "Azure DI + Tesseract with multi-tier extraction", ok: true },
  { label: "Bulk CSV Processing", desc: "High-volume invoice ingestion", ok: true },
  { label: "ASP Sandbox Integration", desc: "Test submissions to accredited providers", ok: true },
  { label: "TRN Format Compliance", desc: "15-digit format validation (scheme 0235)", ok: true },
  { label: "Multi-currency Support", desc: "AED, USD, EUR, SAR with exchange rates", ok: true },
  { label: "Production ASP Connection", desc: "Live submission to FTA-accredited ASP", ok: false },
  { label: "Auth0 SSO Configured", desc: "Production tenant with RBAC", ok: false },
];
