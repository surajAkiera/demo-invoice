"use client";
import { useState, useEffect } from "react";
import { exceptions as api } from "@/lib/api";
import { PageShell, DataTable, StatusBadge, Btn, Msg, Loading } from "@/components/ui";
import { C } from "@/lib/constants";

export default function ExceptionsPage() {
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(null);
  const [msg, setMsg] = useState(null);

  const load = () => api.list().then(d => setRows(Array.isArray(d) ? d : d.items || []))
    .catch(() => setRows(DEMO)).finally(() => setLoading(false));
  useEffect(() => { load(); }, []);

  const resolve = async (id) => {
    setBusy(id); setMsg(null);
    try { await api.aiResolve(id); setMsg({ type: "ok", text: "AI resolution complete" }); load(); }
    catch (e) { setMsg({ type: "error", text: e.message }); }
    setBusy(null);
  };

  if (loading) return <Loading />;
  return (
    <PageShell title="Exceptions" subtitle={`${rows.length} exceptions`}>
      {msg && <div style={{ marginBottom: 16 }}><Msg type={msg.type}>{msg.text}</Msg></div>}
      <DataTable columns={[
        { key: "invoice_number", label: "Invoice #" },
        { key: "rule_id", label: "Rule" },
        { key: "severity", label: "Severity" },
        { key: "status", label: "Status", render: r => <StatusBadge status={r.status || "OPEN"} /> },
        { key: "priority", label: "Priority" },
        { key: "action", label: "Action", render: r => (
          <Btn variant="outline" small busy={busy === r.id} onClick={() => resolve(r.id)}>🤖 AI Resolve</Btn>
        )},
      ]} rows={rows} />
    </PageShell>
  );
}

const DEMO = [
  { id: "1", invoice_number: "INV-2026-0040", rule_id: "IBR-132-AE", severity: "FATAL", status: "OPEN", priority: "HIGH" },
  { id: "2", invoice_number: "INV-2026-0038", rule_id: "CALC-TOTAL-INCL", severity: "ERROR", status: "IN_PROGRESS", priority: "MEDIUM" },
  { id: "3", invoice_number: "INV-2026-0035", rule_id: "IBR-143-AE", severity: "ERROR", status: "RESOLVED", priority: "LOW" },
];
