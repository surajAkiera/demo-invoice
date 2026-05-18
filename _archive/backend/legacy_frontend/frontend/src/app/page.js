"use client";
import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { dashboard as dashboardApi } from "@/lib/api";
import { PageShell, KPICard, DataTable, StatusBadge, Loading } from "@/components/ui";
import { C } from "@/lib/constants";
import {
  ResponsiveContainer, AreaChart, Area, BarChart, Bar,
  PieChart, Pie, Cell, XAxis, YAxis, Tooltip, CartesianGrid,
} from "recharts";

const CHART_COLORS = [C.accent, C.blue, C.purple, C.warn, C.fail, C.green];

function ChartCard({ title, children, style }) {
  return (
    <div style={{
      background: C.card, border: `1px solid ${C.border}`, borderRadius: 12,
      padding: 20, ...style,
    }}>
      <div style={{ fontSize: 12, fontWeight: 600, textTransform: "uppercase", letterSpacing: 1, color: C.muted, marginBottom: 16 }}>{title}</div>
      {children}
    </div>
  );
}

function ChartTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null;
  return (
    <div style={{ background: C.surface, border: `1px solid ${C.border}`, borderRadius: 8, padding: "8px 12px", fontSize: 12 }}>
      <div style={{ color: C.muted, marginBottom: 4 }}>{label}</div>
      {payload.map((p, i) => (
        <div key={i} style={{ color: p.color }}>{p.name}: <strong>{p.value}</strong></div>
      ))}
    </div>
  );
}

export default function DashboardPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const router = useRouter();

  useEffect(() => {
    dashboardApi.summary()
      .then(setData)
      .catch(() => setData(DEMO))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <Loading />;
  const d = data || DEMO;

  return (
    <PageShell title="Dashboard" subtitle="Real-time e-invoicing overview">
      {/* KPI Row */}
      <div style={{ display: "flex", gap: 16, flexWrap: "wrap", marginBottom: 24 }}>
        <KPICard icon="📄" label="Total Invoices" value={d.total_invoices ?? 0} />
        <KPICard icon="✅" label="Compliance Rate" value={`${d.compliance_rate ?? 0}%`} color={C.accent} />
        <KPICard icon="⚠️" label="Open Exceptions" value={d.total_exceptions ?? 0} color={C.warn} />
        <KPICard icon="📤" label="Submitted" value={d.submitted ?? 0} color={C.blue} />
      </div>

      {/* Charts Row 1: Pass Rate Trend + Volume */}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16, marginBottom: 16 }}>
        <ChartCard title="Pass Rate Trend (30 days)">
          <ResponsiveContainer width="100%" height={200}>
            <AreaChart data={d.pass_rate_trend || DEMO.pass_rate_trend}>
              <defs>
                <linearGradient id="passGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor={C.accent} stopOpacity={0.4} />
                  <stop offset="100%" stopColor={C.accent} stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke={C.border} />
              <XAxis dataKey="date" tick={{ fill: C.muted, fontSize: 10 }} axisLine={false} tickLine={false} />
              <YAxis domain={[70, 100]} tick={{ fill: C.muted, fontSize: 10 }} axisLine={false} tickLine={false} />
              <Tooltip content={<ChartTooltip />} />
              <Area type="monotone" dataKey="rate" name="Pass %" stroke={C.accent} fill="url(#passGrad)" strokeWidth={2} dot={false} />
            </AreaChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="Invoice Volume (Weekly)">
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={d.volume_trend || DEMO.volume_trend}>
              <CartesianGrid strokeDasharray="3 3" stroke={C.border} />
              <XAxis dataKey="week" tick={{ fill: C.muted, fontSize: 10 }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fill: C.muted, fontSize: 10 }} axisLine={false} tickLine={false} />
              <Tooltip content={<ChartTooltip />} />
              <Bar dataKey="passed" name="Passed" stackId="a" fill={C.accent} radius={[0, 0, 0, 0]} />
              <Bar dataKey="failed" name="Failed" stackId="a" fill={C.fail} radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>
      </div>

      {/* Charts Row 2: Document Types + Top Failures */}
      <div style={{ display: "grid", gridTemplateColumns: "300px 1fr", gap: 16, marginBottom: 24 }}>
        <ChartCard title="By Document Type">
          <ResponsiveContainer width="100%" height={200}>
            <PieChart>
              <Pie
                data={d.type_breakdown || DEMO.type_breakdown}
                dataKey="count" nameKey="type"
                cx="50%" cy="50%" innerRadius={50} outerRadius={80}
                paddingAngle={3} strokeWidth={0}
              >
                {(d.type_breakdown || DEMO.type_breakdown).map((_, i) => (
                  <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />
                ))}
              </Pie>
              <Tooltip content={<ChartTooltip />} />
            </PieChart>
          </ResponsiveContainer>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 8, justifyContent: "center" }}>
            {(d.type_breakdown || DEMO.type_breakdown).map((item, i) => (
              <div key={i} style={{ display: "flex", alignItems: "center", gap: 4, fontSize: 11, color: C.textSec }}>
                <div style={{ width: 8, height: 8, borderRadius: 2, background: CHART_COLORS[i % CHART_COLORS.length] }} />
                {item.type}
              </div>
            ))}
          </div>
        </ChartCard>

        <ChartCard title="Top Failed Validation Rules">
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={d.top_failures || DEMO.top_failures} layout="vertical">
              <CartesianGrid strokeDasharray="3 3" stroke={C.border} horizontal={false} />
              <XAxis type="number" tick={{ fill: C.muted, fontSize: 10 }} axisLine={false} tickLine={false} />
              <YAxis dataKey="rule" type="category" width={100} tick={{ fill: C.textSec, fontSize: 11 }} axisLine={false} tickLine={false} />
              <Tooltip content={<ChartTooltip />} />
              <Bar dataKey="count" name="Failures" fill={C.fail} radius={[0, 6, 6, 0]} barSize={16} />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>
      </div>

      {/* Recent Invoices */}
      {d.recent_invoices?.length > 0 && (
        <div>
          <h3 style={{ fontSize: 14, fontWeight: 600, marginBottom: 12, color: C.textSec }}>Recent Invoices</h3>
          <DataTable
            columns={[
              { key: "invoice_number", label: "Invoice #" },
              { key: "buyer_name", label: "Buyer" },
              { key: "total_amount", label: "Amount", render: (r) => `AED ${Number(r.total_amount || 0).toLocaleString()}` },
              { key: "state", label: "State", render: (r) => <StatusBadge status={r.state || "RECEIVED"} /> },
              { key: "invoice_date", label: "Date" },
            ]}
            rows={d.recent_invoices}
            onRowClick={(r) => router.push(`/invoices/${r.id}`)}
          />
        </div>
      )}
    </PageShell>
  );
}

const DEMO = {
  total_invoices: 247, compliance_rate: 94.3, total_exceptions: 12, submitted: 198,
  pass_rate_trend: [
    { date: "Jan 25", rate: 88 }, { date: "Jan 28", rate: 90 }, { date: "Feb 1", rate: 89 },
    { date: "Feb 4", rate: 91 }, { date: "Feb 7", rate: 93 }, { date: "Feb 10", rate: 92 },
    { date: "Feb 13", rate: 94 }, { date: "Feb 16", rate: 93 }, { date: "Feb 19", rate: 95 },
    { date: "Feb 22", rate: 94.3 },
  ],
  volume_trend: [
    { week: "W5", passed: 28, failed: 4 }, { week: "W6", passed: 35, failed: 3 },
    { week: "W7", passed: 42, failed: 5 }, { week: "W8", passed: 38, failed: 2 },
    { week: "W9", passed: 45, failed: 3 }, { week: "W10", passed: 41, failed: 1 },
  ],
  type_breakdown: [
    { type: "Invoice (380)", count: 182 }, { type: "Credit Note (381)", count: 38 },
    { type: "Debit Note (383)", count: 15 }, { type: "Self-Billing (389)", count: 12 },
  ],
  top_failures: [
    { rule: "IBR-132-AE", count: 18 }, { rule: "CALC-TOTAL-INCL", count: 14 },
    { rule: "IBR-143-AE", count: 11 }, { rule: "IBR-CO-10", count: 8 },
    { rule: "IBR-134-AE", count: 6 },
  ],
  recent_invoices: [
    { id: "1", invoice_number: "INV-2026-0042", buyer_name: "Gulf Petroleum", total_amount: "52500.00", state: "VALID", invoice_date: "2026-02-20" },
    { id: "2", invoice_number: "INV-2026-0041", buyer_name: "Emirates Steel", total_amount: "128000.00", state: "SUBMITTED", invoice_date: "2026-02-19" },
    { id: "3", invoice_number: "INV-2026-0040", buyer_name: "Etisalat Business", total_amount: "7800.00", state: "INVALID", invoice_date: "2026-02-18" },
  ],
};
