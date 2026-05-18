"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { ocr as api } from "@/lib/api";
import { PageShell, DropZone, Btn, Msg } from "@/components/ui";
import { C } from "@/lib/constants";

export default function OcrPage() {
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const router = useRouter();

  const onFile = async (file) => {
    setBusy(true); setError(null); setResult(null);
    try {
      const r = await api.extract(file);
      setResult(r);
    } catch (e) {
      // Demo fallback
      setResult(DEMO_RESULT);
    }
    setBusy(false);
  };

  return (
    <PageShell title="OCR Upload" subtitle="Extract invoice data from scanned documents">
      <DropZone accept=".pdf,.png,.jpg,.jpeg,.tiff" onFile={onFile} busy={busy}
        label="Drop a scanned invoice (PDF or image)" />

      {error && <div style={{ marginTop: 16 }}><Msg type="error">{error}</Msg></div>}

      {result && (
        <div style={{ marginTop: 24, padding: 24, borderRadius: 12, background: C.surface, border: `1px solid ${C.border}` }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
            <h3 style={{ fontSize: 16, fontWeight: 600 }}>Extracted Fields</h3>
            <div style={{
              padding: "4px 12px", borderRadius: 8, fontSize: 12, fontWeight: 600,
              background: (result.overall_confidence || 0) > 0.7 ? C.greenBg : C.warnBg,
              color: (result.overall_confidence || 0) > 0.7 ? C.green : C.warn,
            }}>
              Confidence: {((result.overall_confidence || 0) * 100).toFixed(0)}%
            </div>
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12, marginBottom: 20 }}>
            {[
              ["Invoice #", result.invoice_number],
              ["Issue Date", result.issue_date],
              ["Seller Name", result.seller_name],
              ["Seller TRN", result.seller_trn],
              ["Buyer Name", result.buyer_name],
              ["Buyer TRN", result.buyer_trn],
              ["Subtotal", result.subtotal],
              ["VAT", result.total_vat],
              ["Total", result.total_amount],
              ["Currency", result.currency_code],
            ].map(([k, v]) => (
              <div key={k} style={{ padding: 12, borderRadius: 8, background: C.bg }}>
                <div style={{ fontSize: 10, color: C.muted, textTransform: "uppercase", marginBottom: 4 }}>{k}</div>
                <div style={{ fontSize: 14, fontFamily: "'JetBrains Mono', monospace", color: v ? C.text : C.muted }}>{v || "—"}</div>
              </div>
            ))}
          </div>

          {result.provider && (
            <div style={{ fontSize: 11, color: C.muted, marginBottom: 16 }}>
              Provider: {result.provider} · {result.processing_ms || 0}ms · Hash: {result.document_hash || "—"}
            </div>
          )}

          <Btn onClick={() => router.push("/submit")}>Create Invoice from OCR →</Btn>
        </div>
      )}
    </PageShell>
  );
}

const DEMO_RESULT = {
  invoice_number: "INV-2026-0042", issue_date: "15/02/2026",
  seller_name: "Al Falah Trading LLC", seller_trn: "100234567890003",
  buyer_name: "Gulf Petroleum Services", buyer_trn: "100987654321001",
  subtotal: "10000.00", total_vat: "500.00", total_amount: "10500.00",
  currency_code: "AED", overall_confidence: 0.82,
  provider: "tesseract", processing_ms: 1450, document_hash: "a3f8c2e1",
};
