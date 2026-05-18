"use client";
import { useState, useEffect } from "react";
import { useParams, useRouter } from "next/navigation";
import { invoices as api } from "@/lib/api";
import { PageShell, StatusBadge, Btn, Msg, Loading, DataTable } from "@/components/ui";
import { C } from "@/lib/constants";

export default function InvoiceDetailPage() {
  const { id } = useParams();
  const router = useRouter();
  const [inv, setInv] = useState(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(null);
  const [msg, setMsg] = useState(null);

  const load = () => api.get(id).then(setInv).catch(() => setInv(DEMO)).finally(() => setLoading(false));
  useEffect(() => { load(); }, [id]);

  const action = async (fn, label) => {
    setBusy(label); setMsg(null);
    try { await fn(); setMsg({ type: "ok", text: `${label} complete` }); load(); }
    catch (e) { setMsg({ type: "error", text: e.message }); }
    finally { setBusy(null); }
  };

  if (loading) return <Loading />;
  if (!inv) return <PageShell title="Not Found"><Msg type="error">Invoice not found</Msg></PageShell>;

  return (
    <PageShell title={`Invoice ${inv.invoice_number}`}
      subtitle={`${inv.document_type_code === "381" ? "Credit Note" : "Invoice"} · ${inv.invoice_date}`}
      actions={<>
        <Btn variant="outline" small busy={busy === "revalidate"} onClick={() => action(() => api.revalidate(id), "revalidate")}>↻ Revalidate</Btn>
        <Btn small busy={busy === "submit"} onClick={() => action(() => api.submit(id), "submit")}>📤 Submit to ASP</Btn>
      </>}>

      {msg && <div style={{ marginBottom: 16 }}><Msg type={msg.type}>{msg.text}</Msg></div>}

      {/* Header info */}
      <div style={{ display: "flex", gap: 16, flexWrap: "wrap", marginBottom: 24 }}>
        {[
          ["State", <StatusBadge key="s" status={inv.state || "RECEIVED"} />],
          ["Buyer", inv.buyer_name], ["Buyer TRN", inv.buyer_trn],
          ["Currency", inv.currency_code], ["Total", `${inv.currency_code || "AED"} ${Number(inv.total_amount || 0).toLocaleString()}`],
          ["Due Date", inv.due_date || "—"],
        ].map(([k, v]) => (
          <div key={k} style={{ padding: "12px 16px", borderRadius: 10, background: C.surface, border: `1px solid ${C.border}`, minWidth: 140 }}>
            <div style={{ fontSize: 10, textTransform: "uppercase", color: C.textSec, marginBottom: 4 }}>{k}</div>
            <div style={{ fontSize: 14, fontWeight: 600 }}>{v}</div>
          </div>
        ))}
      </div>

      {/* Validation Results */}
      {inv.validation_results?.length > 0 && (
        <div style={{ marginBottom: 24 }}>
          <h3 style={{ fontSize: 14, fontWeight: 600, marginBottom: 12, color: C.textSec }}>Validation Results</h3>
          <DataTable
            columns={[
              { key: "rule_id", label: "Rule" },
              { key: "rule_category", label: "Category" },
              { key: "passed", label: "Status", render: (r) => <StatusBadge status={r.passed ? "PASSED" : "FAILED"} /> },
              { key: "error_message", label: "Message", render: (r) => r.error_message || "—" },
            ]}
            rows={inv.validation_results}
          />
        </div>
      )}

      {/* State History */}
      {inv.state_history?.length > 0 && (
        <div>
          <h3 style={{ fontSize: 14, fontWeight: 600, marginBottom: 12, color: C.textSec }}>State History</h3>
          {inv.state_history.map((h, i) => (
            <div key={i} style={{ display: "flex", alignItems: "center", gap: 12, padding: "8px 0", borderBottom: `1px solid ${C.border}` }}>
              <StatusBadge status={h.to_state || h.state} />
              <span style={{ fontSize: 12, color: C.muted }}>{h.changed_at || h.timestamp}</span>
              {h.reason && <span style={{ fontSize: 12, color: C.textSec }}>{h.reason}</span>}
            </div>
          ))}
        </div>
      )}
    </PageShell>
  );
}

const DEMO = {
  id: "1", invoice_number: "INV-2026-0042", document_type_code: "380", invoice_date: "2026-02-20",
  buyer_name: "Gulf Petroleum", buyer_trn: "100987654321001", currency_code: "AED",
  total_amount: "52500.00", due_date: "2026-03-22", state: "VALID",
  validation_results: [
    { rule_id: "IBR-132-AE", rule_category: "PINT-AE", passed: true, error_message: null },
    { rule_id: "CALC-TOTAL-INCL", rule_category: "ALIGNED", passed: true, error_message: null },
  ],
  state_history: [
    { to_state: "RECEIVED", changed_at: "2026-02-20 09:00" },
    { to_state: "VALID", changed_at: "2026-02-20 09:01", reason: "All 140 rules passed" },
  ],
};
