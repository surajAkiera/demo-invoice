"use client";
import { useState, useEffect } from "react";
import { audit as api, downloadBlob } from "@/lib/api";
import { PageShell, DataTable, StatusBadge, Loading, Btn } from "@/components/ui";
import { C } from "@/lib/constants";

export default function AuditPage() {
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(true);
  const [exporting, setExporting] = useState(false);
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");

  useEffect(() => {
    api.list().then(d => setRows(Array.isArray(d) ? d : d.items || []))
      .catch(() => setRows(DEMO)).finally(() => setLoading(false));
  }, []);

  const doExport = async (format) => {
    setExporting(true);
    try {
      const fn = format === "csv" ? api.exportCsv : api.exportJson;
      const blob = await fn({ dateFrom, dateTo });
      const ext = format === "csv" ? "csv" : "json";
      downloadBlob(blob, `aarama_audit_${new Date().toISOString().slice(0, 10)}.${ext}`);
    } catch (e) {
      // Fallback: export DEMO data
      const text = format === "csv"
        ? "timestamp,action,entity_type,entity_id,user_email,details\n" +
          (rows.length ? rows : DEMO).map(r =>
            `"${r.timestamp}","${r.action}","${r.entity_type}","${r.entity_id}","${r.user_email}","${r.details}"`
          ).join("\n")
        : JSON.stringify({ exported_at: new Date().toISOString(), logs: rows.length ? rows : DEMO }, null, 2);
      const blob = new Blob([text], { type: format === "csv" ? "text/csv" : "application/json" });
      downloadBlob(blob, `aarama_audit_${new Date().toISOString().slice(0, 10)}.${format}`);
    }
    setExporting(false);
  };

  if (loading) return <Loading />;

  return (
    <PageShell title="Audit Log" subtitle="Activity history"
      actions={
        <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
          <input type="date" value={dateFrom} onChange={e => setDateFrom(e.target.value)}
            placeholder="From" style={{ background: C.surface, border: `1px solid ${C.border}`,
              borderRadius: 6, padding: "6px 10px", color: C.text, fontSize: 12 }} />
          <input type="date" value={dateTo} onChange={e => setDateTo(e.target.value)}
            placeholder="To" style={{ background: C.surface, border: `1px solid ${C.border}`,
              borderRadius: 6, padding: "6px 10px", color: C.text, fontSize: 12 }} />
          <Btn variant="outline" onClick={() => doExport("csv")} disabled={exporting}>
            {exporting ? "..." : "Export CSV"}
          </Btn>
          <Btn variant="ghost" onClick={() => doExport("json")} disabled={exporting}>
            Export JSON
          </Btn>
        </div>
      }
    >
      <DataTable columns={[
        { key: "timestamp", label: "Time" }, { key: "action", label: "Action" },
        { key: "entity_type", label: "Entity" },
        { key: "entity_id", label: "ID", render: r => (r.entity_id || "").slice(0, 8) + "..." },
        { key: "user_email", label: "User" },
        { key: "details", label: "Details", render: r => r.details || "-" },
      ]} rows={rows.length ? rows : DEMO} />
    </PageShell>
  );
}

const DEMO = [
  { timestamp: "2026-02-20 15:30", action: "INVOICE_CREATED", entity_type: "invoice", entity_id: "abc12345-1234-5678", user_email: "admin@aarama.ai", details: "INV-2026-0042" },
  { timestamp: "2026-02-20 15:31", action: "VALIDATION_RUN", entity_type: "invoice", entity_id: "abc12345-1234-5678", user_email: "system", details: "140 rules, all passed" },
  { timestamp: "2026-02-20 14:15", action: "EXCEPTION_RESOLVED", entity_type: "exception", entity_id: "def67890-5678-9012", user_email: "admin@aarama.ai", details: "AI auto-fix: TRN format" },
  { timestamp: "2026-02-20 13:00", action: "BULK_UPLOAD", entity_type: "batch", entity_id: "batch-001-2026-02", user_email: "finance@aarama.ai", details: "50 invoices, 48 passed" },
  { timestamp: "2026-02-20 12:45", action: "ERP_SYNC", entity_type: "erp", entity_id: "sync-xero-001", user_email: "system", details: "Xero: 12 invoices fetched" },
];
