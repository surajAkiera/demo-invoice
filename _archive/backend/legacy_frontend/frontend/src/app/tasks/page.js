"use client";
import { useState, useEffect } from "react";
import { tasks as api } from "@/lib/api";
import { PageShell, DataTable, StatusBadge, Btn, Loading } from "@/components/ui";
import { C } from "@/lib/constants";

export default function TasksPage() {
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.list().then(d => setRows(Array.isArray(d) ? d : d.items || []))
      .catch(() => setRows(DEMO)).finally(() => setLoading(false));
  }, []);

  const poll = async (id) => {
    try { const r = await api.get(id); setRows(prev => prev.map(t => t.id === id ? { ...t, ...r } : t)); }
    catch {}
  };

  if (loading) return <Loading />;
  return (
    <PageShell title="Async Tasks" subtitle="Background job tracker">
      <DataTable columns={[
        { key: "task_type", label: "Type" },
        { key: "status", label: "Status", render: r => <StatusBadge status={r.status || "PENDING"} /> },
        { key: "progress", label: "Progress", render: r => {
          const pct = r.progress_total ? Math.round((r.progress_current / r.progress_total) * 100) : 0;
          return (
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <div style={{ flex: 1, height: 6, borderRadius: 3, background: C.border }}>
                <div style={{ height: "100%", borderRadius: 3, background: C.accent, width: `${pct}%`, transition: "width 0.3s" }} />
              </div>
              <span style={{ fontSize: 11, color: C.muted, minWidth: 35, textAlign: "right" }}>{pct}%</span>
            </div>
          );
        }},
        { key: "created_at", label: "Created" },
        { key: "action", label: "", render: r => <Btn variant="ghost" small onClick={() => poll(r.id)}>↻ Poll</Btn> },
      ]} rows={rows} />
    </PageShell>
  );
}

const DEMO = [
  { id: "1", task_type: "batch_validation", status: "SUCCESS", progress_current: 50, progress_total: 50, created_at: "2026-02-20 14:30" },
  { id: "2", task_type: "report_generation", status: "PROGRESS", progress_current: 3, progress_total: 10, created_at: "2026-02-20 15:00" },
  { id: "3", task_type: "ocr_batch", status: "PENDING", progress_current: 0, progress_total: 25, created_at: "2026-02-20 15:05" },
];
