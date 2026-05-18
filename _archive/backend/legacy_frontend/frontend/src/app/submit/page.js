"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { invoices as api } from "@/lib/api";
import { PageShell, Btn, Msg } from "@/components/ui";
import { C } from "@/lib/constants";

const EMPTY = {
  invoice_number: "", document_type_code: "380", invoice_date: new Date().toISOString().slice(0, 10),
  due_date: "", currency_code: "AED", buyer_name: "", buyer_trn: "", source_type: "manual",
  lines: [{ description: "", item_code: "", quantity: "1", unit_price: "0", vat_category: "S", vat_rate: "5.00" }],
};

export default function SubmitPage() {
  const [form, setForm] = useState({ ...EMPTY, lines: [...EMPTY.lines] });
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState(null);
  const router = useRouter();

  const set = (k, v) => setForm(f => ({ ...f, [k]: v }));
  const setLine = (i, k, v) => setForm(f => {
    const lines = [...f.lines]; lines[i] = { ...lines[i], [k]: v }; return { ...f, lines };
  });
  const addLine = () => setForm(f => ({ ...f, lines: [...f.lines, { ...EMPTY.lines[0] }] }));
  const removeLine = (i) => setForm(f => ({ ...f, lines: f.lines.filter((_, j) => j !== i) }));

  const submit = async () => {
    setBusy(true); setMsg(null);
    try {
      const r = await api.create(form);
      setMsg({ type: "ok", text: `Invoice ${r.invoice_number} created (ID: ${r.id})` });
      setTimeout(() => router.push(`/invoices/${r.id}`), 1500);
    } catch (e) { setMsg({ type: "error", text: e.message }); }
    setBusy(false);
  };

  const F = ({ label, k, type = "text", options }) => (
    <div style={{ flex: "1 1 200px" }}>
      <label style={{ fontSize: 11, color: C.textSec, textTransform: "uppercase", letterSpacing: 1, display: "block", marginBottom: 4 }}>{label}</label>
      {options ? (
        <select value={form[k]} onChange={e => set(k, e.target.value)} style={inputStyle}>{options.map(o => <option key={o[0]} value={o[0]}>{o[1]}</option>)}</select>
      ) : (
        <input type={type} value={form[k]} onChange={e => set(k, e.target.value)} style={inputStyle} />
      )}
    </div>
  );

  return (
    <PageShell title="Submit Invoice" subtitle="Create a new invoice for validation">
      {msg && <div style={{ marginBottom: 16 }}><Msg type={msg.type}>{msg.text}</Msg></div>}

      <div style={{ padding: 24, borderRadius: 12, background: C.surface, border: `1px solid ${C.border}` }}>
        <div style={{ display: "flex", gap: 12, flexWrap: "wrap", marginBottom: 20 }}>
          <F label="Invoice Number" k="invoice_number" />
          <F label="Type" k="document_type_code" options={[["380", "380 — Invoice"], ["381", "381 — Credit Note"], ["383", "383 — Debit Note"], ["389", "389 — Self-billing"]]} />
          <F label="Date" k="invoice_date" type="date" />
          <F label="Due Date" k="due_date" type="date" />
          <F label="Currency" k="currency_code" options={[["AED", "AED"], ["USD", "USD"], ["EUR", "EUR"], ["SAR", "SAR"]]} />
        </div>

        <div style={{ display: "flex", gap: 12, flexWrap: "wrap", marginBottom: 20 }}>
          <F label="Buyer Name" k="buyer_name" />
          <F label="Buyer TRN" k="buyer_trn" />
        </div>

        <h4 style={{ fontSize: 13, fontWeight: 600, color: C.textSec, marginBottom: 12 }}>Line Items</h4>
        {form.lines.map((ln, i) => (
          <div key={i} style={{ display: "flex", gap: 8, alignItems: "end", marginBottom: 8, padding: 12, borderRadius: 8, background: C.bg }}>
            <div style={{ flex: 3 }}>
              {i === 0 && <label style={labelStyle}>Description</label>}
              <input value={ln.description} onChange={e => setLine(i, "description", e.target.value)} style={inputStyle} />
            </div>
            <div style={{ flex: 1 }}>
              {i === 0 && <label style={labelStyle}>Qty</label>}
              <input value={ln.quantity} onChange={e => setLine(i, "quantity", e.target.value)} style={inputStyle} />
            </div>
            <div style={{ flex: 1 }}>
              {i === 0 && <label style={labelStyle}>Unit Price</label>}
              <input value={ln.unit_price} onChange={e => setLine(i, "unit_price", e.target.value)} style={inputStyle} />
            </div>
            <div style={{ flex: 1 }}>
              {i === 0 && <label style={labelStyle}>VAT %</label>}
              <input value={ln.vat_rate} onChange={e => setLine(i, "vat_rate", e.target.value)} style={inputStyle} />
            </div>
            {form.lines.length > 1 && <Btn variant="ghost" small onClick={() => removeLine(i)}>✕</Btn>}
          </div>
        ))}
        <Btn variant="outline" small onClick={addLine} style={{ marginTop: 8 }}>+ Add Line</Btn>
      </div>

      <div style={{ marginTop: 16, display: "flex", gap: 12 }}>
        <Btn busy={busy} onClick={submit}>Submit Invoice</Btn>
        <Btn variant="ghost" onClick={() => setForm({ ...EMPTY, lines: [...EMPTY.lines] })}>Reset</Btn>
      </div>
    </PageShell>
  );
}

const inputStyle = {
  width: "100%", padding: "8px 12px", borderRadius: 8, fontSize: 13, border: `1px solid ${C.border}`,
  background: C.surface, color: C.text, outline: "none",
};
const labelStyle = { fontSize: 10, color: C.muted, textTransform: "uppercase", letterSpacing: 1, display: "block", marginBottom: 4 };
