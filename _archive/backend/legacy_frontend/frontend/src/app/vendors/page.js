"use client";
import { useState, useEffect } from "react";
import { vendors as api } from "@/lib/api";
import { PageShell, DataTable, Btn, Loading } from "@/components/ui";

export default function VendorsPage() {
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(true);
  useEffect(() => { api.list().then(d => setRows(Array.isArray(d) ? d : d.items || [])).catch(() => setRows(DEMO)).finally(() => setLoading(false)); }, []);
  if (loading) return <Loading />;
  return (
    <PageShell title="Vendors" subtitle={`${rows.length} vendors`}>
      <DataTable columns={[
        { key: "name", label: "Name" }, { key: "trn", label: "TRN" },
        { key: "email", label: "Email" }, { key: "city", label: "City" },
        { key: "invoice_count", label: "Invoices", render: r => r.invoice_count || 0 },
      ]} rows={rows} />
    </PageShell>
  );
}
const DEMO = [
  { name: "Gulf Petroleum Services", trn: "100987654321001", email: "ap@gulf.ae", city: "Dubai", invoice_count: 42 },
  { name: "Emirates Steel Industries", trn: "100456789012345", email: "finance@esi.ae", city: "Abu Dhabi", invoice_count: 31 },
];
