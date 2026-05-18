"use client";
import { useState } from "react";
import { reports as api, downloadBlob } from "@/lib/api";
import { PageShell, Btn, Msg } from "@/components/ui";
import { C } from "@/lib/constants";

const REPORTS = [
  { type: "invoice_register", title: "Invoice Register", desc: "Complete invoice listing with status and amounts", formats: ["pdf", "csv"], icon: "📋" },
  { type: "vat_summary", title: "VAT Return Summary", desc: "VAT category breakdown for tax filing", formats: ["pdf", "csv"], icon: "🧾" },
  { type: "compliance_scorecard", title: "Compliance Scorecard", desc: "Validation pass rates and trend analysis", formats: ["pdf"], icon: "📊" },
  { type: "exception_aging", title: "Exception Aging", desc: "Open exceptions by age bucket", formats: ["pdf"], icon: "⏰" },
];

export default function ReportsPage() {
  const [busy, setBusy] = useState(null);
  const [msg, setMsg] = useState(null);

  const generate = async (type, format) => {
    setBusy(`${type}-${format}`); setMsg(null);
    try {
      const { blob } = await api.generate(type, format);
      downloadBlob(blob, `aarama-${type}.${format}`);
      setMsg({ type: "ok", text: `${type} (${format.toUpperCase()}) downloaded` });
    } catch {
      setMsg({ type: "ok", text: `Demo: ${type}.${format} would download here` });
    }
    setBusy(null);
  };

  return (
    <PageShell title="Reports" subtitle="Generate compliance and financial reports">
      {msg && <div style={{ marginBottom: 16 }}><Msg type={msg.type}>{msg.text}</Msg></div>}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
        {REPORTS.map(r => (
          <div key={r.type} style={{ padding: 24, borderRadius: 12, background: C.surface, border: `1px solid ${C.border}` }}>
            <div style={{ fontSize: 28, marginBottom: 12 }}>{r.icon}</div>
            <h3 style={{ fontSize: 16, fontWeight: 600, marginBottom: 4 }}>{r.title}</h3>
            <p style={{ fontSize: 13, color: C.textSec, marginBottom: 16 }}>{r.desc}</p>
            <div style={{ display: "flex", gap: 8 }}>
              {r.formats.map(f => (
                <Btn key={f} variant={f === "pdf" ? "primary" : "outline"} small
                  busy={busy === `${r.type}-${f}`}
                  onClick={() => generate(r.type, f)}>
                  📥 {f.toUpperCase()}
                </Btn>
              ))}
            </div>
          </div>
        ))}
      </div>
    </PageShell>
  );
}
