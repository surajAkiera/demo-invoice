"use client";
import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { invoices as api } from "@/lib/api";
import { PageShell, DataTable, StatusBadge, Btn, Loading } from "@/components/ui";

export default function InvoicesPage() {
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const router = useRouter();

  useEffect(() => {
    api.list(page).then((d) => setRows(Array.isArray(d) ? d : d.items || []))
      .catch(() => setRows(DEMO))
      .finally(() => setLoading(false));
  }, [page]);

  if (loading) return <Loading />;

  return (
    <PageShell title="Invoices" subtitle={`${rows.length} invoices`}
      actions={<Btn onClick={() => router.push("/submit")}>+ New Invoice</Btn>}>
      <DataTable
        columns={[
          { key: "invoice_number", label: "Invoice #" },
          { key: "document_type_code", label: "Type" },
          { key: "buyer_name", label: "Buyer" },
          { key: "total_amount", label: "Amount", render: (r) => `${r.currency_code || "AED"} ${Number(r.total_amount || 0).toLocaleString()}` },
          { key: "state", label: "State", render: (r) => <StatusBadge status={r.state || "RECEIVED"} /> },
          { key: "invoice_date", label: "Date" },
        ]}
        rows={rows}
        onRowClick={(r) => router.push(`/invoices/${r.id}`)}
      />
      <div style={{ display: "flex", justifyContent: "center", gap: 8, marginTop: 16 }}>
        <Btn variant="ghost" small disabled={page <= 1} onClick={() => setPage(p => p - 1)}>← Prev</Btn>
        <span style={{ padding: "6px 12px", fontSize: 13, color: "#7A8BA8" }}>Page {page}</span>
        <Btn variant="ghost" small onClick={() => setPage(p => p + 1)}>Next →</Btn>
      </div>
    </PageShell>
  );
}

const DEMO = [
  { id: "1", invoice_number: "INV-2026-0042", document_type_code: "380", buyer_name: "Gulf Petroleum", currency_code: "AED", total_amount: "52500.00", state: "VALID", invoice_date: "2026-02-20" },
  { id: "2", invoice_number: "CN-2026-0015", document_type_code: "381", buyer_name: "Emirates Steel", currency_code: "AED", total_amount: "12800.00", state: "SUBMITTED", invoice_date: "2026-02-19" },
  { id: "3", invoice_number: "INV-2026-0040", document_type_code: "380", buyer_name: "Etisalat Business", currency_code: "AED", total_amount: "7800.00", state: "INVALID", invoice_date: "2026-02-18" },
];
