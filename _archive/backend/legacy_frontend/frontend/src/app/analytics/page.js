"use client";
import { useState, useEffect } from "react";
import { analytics as api } from "@/lib/api";
import { PageShell, KPICard, DataTable, Loading } from "@/components/ui";
import { C } from "@/lib/constants";

export default function AnalyticsPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.summary().then(setData).catch(() => setData(DEMO)).finally(() => setLoading(false));
  }, []);

  if (loading) return <Loading />;
  const d = data || DEMO;

  return (
    <PageShell title="Analytics" subtitle="Platform performance insights">
      <div style={{ display: "flex", gap: 16, flexWrap: "wrap", marginBottom: 24 }}>
        <KPICard icon="📄" label="Total Invoices" value={d.total_invoices || 0} />
        <KPICard icon="✅" label="Compliance Rate" value={`${d.compliance_rate || 0}%`} color={C.accent} />
        <KPICard icon="💰" label="Total Volume" value={`AED ${(d.total_volume || 0).toLocaleString()}`} color={C.blue} />
        <KPICard icon="⚡" label="Avg Validation" value={`${d.avg_validation_ms || 0}ms`} color={C.purple} />
      </div>

      {d.top_vendors?.length > 0 && (
        <div style={{ marginBottom: 24 }}>
          <h3 style={{ fontSize: 14, fontWeight: 600, marginBottom: 12, color: C.textSec }}>Top Vendors</h3>
          <DataTable columns={[
            { key: "name", label: "Vendor" },
            { key: "invoice_count", label: "Invoices" },
            { key: "total_amount", label: "Total", render: r => `AED ${Number(r.total_amount || 0).toLocaleString()}` },
          ]} rows={d.top_vendors} />
        </div>
      )}

      {d.vat_breakdown?.length > 0 && (
        <div>
          <h3 style={{ fontSize: 14, fontWeight: 600, marginBottom: 12, color: C.textSec }}>VAT Category Breakdown</h3>
          <DataTable columns={[
            { key: "category", label: "Category" },
            { key: "count", label: "Invoices" },
            { key: "taxable_amount", label: "Taxable", render: r => `AED ${Number(r.taxable_amount || 0).toLocaleString()}` },
            { key: "vat_amount", label: "VAT", render: r => `AED ${Number(r.vat_amount || 0).toLocaleString()}` },
          ]} rows={d.vat_breakdown} />
        </div>
      )}
    </PageShell>
  );
}

const DEMO = {
  total_invoices: 247, compliance_rate: 94.3, total_volume: 4850000, avg_validation_ms: 45,
  top_vendors: [
    { name: "Gulf Petroleum", invoice_count: 42, total_amount: "1250000" },
    { name: "Emirates Steel", invoice_count: 31, total_amount: "890000" },
    { name: "Etisalat Business", invoice_count: 28, total_amount: "420000" },
  ],
  vat_breakdown: [
    { category: "S — Standard (5%)", count: 198, taxable_amount: "4200000", vat_amount: "210000" },
    { category: "Z — Zero-rated", count: 35, taxable_amount: "520000", vat_amount: "0" },
    { category: "E — Exempt", count: 14, taxable_amount: "130000", vat_amount: "0" },
  ],
};
