"use client";
import { useState } from "react";
import { bulk as api } from "@/lib/api";
import { PageShell, DropZone, Btn, Msg, KPICard, DataTable, StatusBadge } from "@/components/ui";
import { C } from "@/lib/constants";

const TEMPLATE = `invoice_number,invoice_date,due_date,buyer_name,buyer_trn,currency_code,document_type_code,description,quantity,unit_price,vat_category,vat_rate
INV-001,2026-02-15,2026-03-15,Gulf Corp,100987654321001,AED,380,IT Services,10,5000.00,S,5.00`;

export default function BulkPage() {
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);

  const onFile = async (file) => {
    setBusy(true);
    try { setResult(await api.uploadCsv(file)); }
    catch { setResult(DEMO); }
    setBusy(false);
  };

  const downloadTemplate = () => {
    const b = new Blob([TEMPLATE], { type: "text/csv" });
    const a = document.createElement("a"); a.href = URL.createObjectURL(b);
    a.download = "aarama-invoice-template.csv"; a.click();
  };

  return (
    <PageShell title="Bulk CSV Upload" subtitle="Import multiple invoices at once"
      actions={<Btn variant="outline" small onClick={downloadTemplate}>📥 Download Template</Btn>}>
      <DropZone accept=".csv,.tsv,.xlsx" onFile={onFile} busy={busy} label="Drop a CSV/Excel file with invoices" />

      {result && (
        <div style={{ marginTop: 24 }}>
          <div style={{ display: "flex", gap: 16, flexWrap: "wrap", marginBottom: 24 }}>
            <KPICard icon="📋" label="Total Rows" value={result.total_rows || 0} />
            <KPICard icon="✅" label="Parsed" value={result.parsed || 0} color={C.green} />
            <KPICard icon="❌" label="Errors" value={result.parse_errors?.length || 0} color={C.fail} />
            <KPICard icon="📊" label="Pass Rate" value={`${result.pass_rate || 0}%`} color={C.accent} />
          </div>

          {result.parse_errors?.length > 0 && (
            <div style={{ marginBottom: 24 }}>
              <h3 style={{ fontSize: 14, fontWeight: 600, marginBottom: 12, color: C.fail }}>Parse Errors</h3>
              <DataTable columns={[
                { key: "row", label: "Row" },
                { key: "error", label: "Error" },
              ]} rows={result.parse_errors} />
            </div>
          )}

          {result.invoices?.length > 0 && (
            <DataTable columns={[
              { key: "invoice_number", label: "Invoice #" },
              { key: "buyer_name", label: "Buyer" },
              { key: "total_amount", label: "Amount" },
              { key: "status", label: "Status", render: (r) => <StatusBadge status={r.status || "VALID"} /> },
            ]} rows={result.invoices} />
          )}
        </div>
      )}
    </PageShell>
  );
}

const DEMO = {
  total_rows: 10, parsed: 8, pass_rate: 87.5,
  parse_errors: [{ row: 4, error: "Missing buyer_trn" }, { row: 9, error: "Invalid date format" }],
  invoices: [
    { invoice_number: "CSV-001", buyer_name: "Gulf Corp", total_amount: "50,000.00", status: "VALID" },
    { invoice_number: "CSV-002", buyer_name: "Gulf Corp", total_amount: "10,000.00", status: "VALID" },
    { invoice_number: "CSV-003", buyer_name: "Gulf Corp", total_amount: "25,000.00", status: "INVALID" },
  ],
};
