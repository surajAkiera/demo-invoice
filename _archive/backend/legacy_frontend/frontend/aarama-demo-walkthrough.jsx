import { useState, useEffect, useCallback } from "react";

const FD = "'Outfit', sans-serif";
const FM = "'JetBrains Mono', monospace";

const STEPS = [
  {
    id: "intro", title: "UAE E-Invoicing", subtitle: "Ministerial Decision 243 · PINT AE · Peppol",
    caption: "Aarama automates the entire e-invoicing lifecycle — creation through FTA submission.",
    duration: 5000, scene: "intro",
  },
  {
    id: "create", title: "Invoice Creation", subtitle: "API · ERP · CSV · OCR",
    caption: "Invoices enter via API, ERP sync, bulk CSV, or document scan. Each gets a UUID and enters RECEIVED state.",
    duration: 5500, scene: "create",
    inv: { num: "INV-2026-0042", buyer: "Gulf Petroleum Svc", trn: "100345678901234", amt: "52,500.00", vat: "2,625.00", tot: "55,125.00", lines: "3 items", cur: "AED" },
  },
  {
    id: "validate", title: "PINT AE Validation", subtitle: "16 Rules · 3 Categories",
    caption: "Runs PINT structure, FTA tax, and Peppol network checks. Failures create exceptions for AI review.",
    duration: 7000, scene: "validate",
    rules: [
      { id: "PINT-001", nm: "Invoice Number", ok: true }, { id: "PINT-002", nm: "Issue Date", ok: true },
      { id: "PINT-003", nm: "Type Code", ok: true }, { id: "PINT-005", nm: "Currency", ok: true },
      { id: "FTA-001", nm: "Seller TRN", ok: true }, { id: "FTA-002", nm: "Buyer TRN", ok: true },
      { id: "FTA-003", nm: "VAT Rate 5%", ok: true }, { id: "FTA-004", nm: "Arithmetic", ok: true },
      { id: "FTA-005", nm: "Tax Total", ok: true }, { id: "FTA-006", nm: "Amount Due", ok: true },
      { id: "PEP-001", nm: "Signature", ok: true }, { id: "PEP-002", nm: "UBL Schema", ok: true },
    ],
  },
  {
    id: "ubl", title: "UBL 2.1 XML", subtitle: "OASIS · EN 16931 · ISO 19845",
    caption: "Standards-compliant UBL document with party details, tax breakdown, and Peppol identifiers.",
    duration: 5500, scene: "ubl",
  },
  {
    id: "stamp", title: "QR + Crypto Stamp", subtitle: "ECDSA-P256 · TLV · SHA-256",
    caption: "XML signed with ECDSA. TLV payload with seller, amounts, and signature embedded in QR code.",
    duration: 6000, scene: "stamp",
  },
  {
    id: "submit", title: "ASP Submission", subtitle: "Peppol AS4 · DCTCE 5-Corner",
    caption: "Stamped invoice submitted to FTA through Peppol Access Point. Retry with exponential backoff.",
    duration: 5500, scene: "submit",
  },
  {
    id: "ai", title: "AI Exception Resolution", subtitle: "Claude API · Auto-fix · Smart Escalation",
    caption: "When rules fail, AI diagnoses root cause, auto-fixes TRN and arithmetic errors, and escalates complex cases.",
    duration: 6000, scene: "ai",
  },
  {
    id: "accepted", title: "FTA Accepted", subtitle: "Compliant · TDD Reported · Archived",
    caption: "FTA confirms compliance. Invoice archived for the mandatory 5-year retention period.",
    duration: 4500, scene: "accepted",
  },
  {
    id: "dashboard", title: "Compliance Dashboard", subtitle: "Real-time KPIs · Exceptions · Audit",
    caption: "Finance teams monitor pass rates, exception queues, vendor performance, and penalty exposure.",
    duration: 5000, scene: "dashboard",
  },
  {
    id: "closing", title: "Aarama E-Invoicing", subtitle: "Ready for UAE Mandate · July 2026",
    caption: "462 tests. 16 validation rules. AI resolution. End-to-end pipeline. Built by Aarama Ventures.",
    duration: 6000, scene: "closing",
  },
];

// ═══ PIPELINE ═══
const PNode = ({ label, active, done }) => (
  <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 4 }}>
    <div style={{
      width: 34, height: 34, borderRadius: 8, display: "flex", alignItems: "center", justifyContent: "center",
      background: done ? "#10b981" : active ? "#3b82f6" : "#f1f5f9",
      boxShadow: active ? "0 0 14px rgba(59,130,246,.3)" : "none",
      transition: "all .5s", transform: active ? "scale(1.1)" : "scale(1)",
    }}>
      <span style={{ fontSize: 14, color: done || active ? "#fff" : "#94a3b8" }}>{done ? "✓" : "●"}</span>
    </div>
    <span style={{ fontSize: 8, fontWeight: 600, color: done ? "#10b981" : active ? "#3b82f6" : "#94a3b8", fontFamily: FD, textTransform: "uppercase", letterSpacing: .4, textAlign: "center", lineHeight: 1.2, width: 44, wordBreak: "break-word" }}>{label}</span>
  </div>
);

const Pipeline = ({ activeStep }) => {
  const stages = [
    { id: "create", l: "Create" }, { id: "validate", l: "Validate" }, { id: "ubl", l: "UBL" },
    { id: "stamp", l: "Stamp" }, { id: "submit", l: "Submit" }, { id: "ai", l: "AI Fix" }, { id: "accepted", l: "Accept" },
  ];
  const idx = stages.findIndex(s => s.id === activeStep);
  return (
    <div style={{ display: "flex", alignItems: "flex-start", justifyContent: "center", padding: "14px 8px 6px", overflowX: "auto", gap: 2 }}>
      {stages.map((s, i) => (
        <div key={s.id} style={{ display: "flex", alignItems: "flex-start" }}>
          <PNode label={s.l} active={i === idx} done={i < idx} />
          {i < stages.length - 1 && (
            <div style={{ width: 14, display: "flex", alignItems: "center", marginTop: 16 }}>
              <div style={{ width: 10, height: 2, background: i < idx ? "#10b981" : "#e2e8f0", borderRadius: 1 }} />
            </div>
          )}
        </div>
      ))}
    </div>
  );
};

// ═══ SCENES ═══
const AnimList = ({ items, delay = 280 }) => {
  const [n, setN] = useState(0);
  useEffect(() => { setN(0); const t = setInterval(() => setN(s => Math.min(s + 1, items.length)), delay); return () => clearInterval(t); }, [items, delay]);
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 5, width: "100%" }}>
      {items.slice(0, n).map((item, i) => (
        <div key={i} style={{ display: "flex", alignItems: "center", gap: 8, padding: "7px 12px", background: "#f8fafc", borderRadius: 8, animation: "fadeIn .3s ease", borderLeft: `3px solid ${item.ok ? "#10b981" : "#ef4444"}` }}>
          <span style={{ fontSize: 15, color: item.ok ? "#10b981" : "#ef4444", flexShrink: 0 }}>{item.ok ? "✓" : "✗"}</span>
          <span style={{ fontSize: 12, fontFamily: FM, color: "#64748b", flexShrink: 0 }}>{item.id}</span>
          <span style={{ fontSize: 13, color: "#334155", fontWeight: 500 }}>{item.nm}</span>
        </div>
      ))}
    </div>
  );
};

const TypeWriter = ({ text, speed = 20 }) => {
  const [d, setD] = useState("");
  useEffect(() => { setD(""); let i = 0; const t = setInterval(() => { i++; setD(text.slice(0, i)); if (i >= text.length) clearInterval(t); }, speed); return () => clearInterval(t); }, [text, speed]);
  return <span>{d}<span style={{ animation: "blink 1s step-end infinite", color: "#3b82f6" }}>|</span></span>;
};

const XMLScene = () => {
  const lines = [
    ['<Invoice xmlns="urn:oasis:...ubl">', "tag"],
    ['  <ID>INV-2026-0042</ID>', "val"],
    ['  <IssueDate>2026-02-15</IssueDate>', "val"],
    ['  <TypeCode>380</TypeCode>', "val"],
    ['  <CurrencyCode>AED</CurrencyCode>', "val"],
    ['  <SupplierParty>', "tag"],
    ['    <EndpointID>100234567890003', "attr"],
    ['  </SupplierParty>', "tag"],
    ['  <TaxTotal>', "tag"],
    ['    <TaxAmount>2,625.00 AED', "attr"],
    ['  </TaxTotal>', "tag"],
    ['  <PayableAmount>55,125.00', "attr"],
    ['</Invoice>', "tag"],
  ];
  const [n, setN] = useState(0);
  useEffect(() => { setN(0); const t = setInterval(() => setN(s => Math.min(s + 1, lines.length)), 300); return () => clearInterval(t); }, []);
  const clr = { tag: "#64748b", val: "#0369a1", attr: "#7c3aed" };
  return (
    <div style={{ background: "#f8fafc", borderRadius: 10, padding: 14, fontFamily: FM, fontSize: 12, lineHeight: 1.8, border: "1px solid #e2e8f0", width: "100%", overflowX: "auto" }}>
      {lines.slice(0, n).map(([l, type], i) => (
        <div key={i} style={{ animation: "fadeIn .2s ease", whiteSpace: "pre-wrap", wordBreak: "break-all" }}>
          <span style={{ color: "#cbd5e1", marginRight: 8 }}>{String(i + 1).padStart(2)}</span>
          <span style={{ color: clr[type] }}>{l}</span>
        </div>
      ))}
    </div>
  );
};

const QRScene = () => {
  const [p, setP] = useState(0);
  useEffect(() => { const t = setInterval(() => setP(v => Math.min(v + 3, 100)), 70); return () => clearInterval(t); }, []);
  const sz = 110, cells = 17, mod = sz / cells;
  const grid = Array.from({ length: cells * cells }, (_, i) => {
    const r = Math.floor(i / cells), c = i % cells;
    const fin = (r < 5 && c < 5) || (r < 5 && c >= cells - 5) || (r >= cells - 5 && c < 5);
    return { r, c, on: fin || (!fin && ((r * cells + c) * 100 / (cells * cells)) < p) };
  });
  return (
    <div style={{ display: "flex", gap: 16, alignItems: "center", flexWrap: "wrap", justifyContent: "center", width: "100%" }}>
      <svg width={sz} height={sz} style={{ background: "#fff", borderRadius: 8, border: "1px solid #e2e8f0", padding: 6, flexShrink: 0 }}>
        {grid.filter(g => g.on).map((g, i) => (
          <rect key={i} x={g.c * mod} y={g.r * mod} width={mod - .5} height={mod - .5} fill="#0f172a" rx={.5} />
        ))}
      </svg>
      <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
        {[["Seller", "Aarama Ventures"], ["TRN", "100234567890003"], ["Total", "55,125.00 AED"], ["Sig", p < 75 ? "signing..." : "a7f3...e2b1"]].map(([t, v]) => (
          <div key={t} style={{ fontSize: 12 }}>
            <span style={{ color: "#3b82f6", fontWeight: 600, fontFamily: FM }}>{t}</span>
            <span style={{ color: "#94a3b8" }}>{" → "}</span>
            <span style={{ color: "#334155", fontFamily: FM, wordBreak: "break-all" }}>{v}</span>
          </div>
        ))}
      </div>
    </div>
  );
};

const PhaseList = ({ items }) => {
  const [ph, setPh] = useState(0);
  useEffect(() => { const ts = items.map((_, i) => setTimeout(() => setPh(i), 800 * (i + 1))); return () => ts.forEach(clearTimeout); }, [items]);
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 8, width: "100%" }}>
      {items.slice(0, ph + 1).map((it, i) => (
        <div key={i} style={{ display: "flex", alignItems: "center", gap: 10, padding: "10px 14px", background: "#f8fafc", borderRadius: 8, borderLeft: `3px solid ${it.c}`, animation: "fadeIn .4s ease" }}>
          {i < ph
            ? <span style={{ color: "#10b981", fontSize: 16, flexShrink: 0 }}>✓</span>
            : <span style={{ width: 14, height: 14, border: `2px solid ${it.c}`, borderTop: "2px solid transparent", borderRadius: "50%", animation: "spin .8s linear infinite", flexShrink: 0 }} />
          }
          <span style={{ fontSize: 13, color: "#334155", fontWeight: 500 }}>{it.l}</span>
        </div>
      ))}
    </div>
  );
};

const DashMini = () => {
  const bars = [72, 85, 65, 90, 78, 88, 95, 70, 82, 91];
  return (
    <div style={{ display: "flex", gap: 14, flexWrap: "wrap", justifyContent: "center", width: "100%" }}>
      <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
        {[["Pass Rate", "94.2%", "#10b981"], ["Invoices", "1,247", "#3b82f6"], ["Exceptions", "12", "#f59e0b"]].map(([l, v, c]) => (
          <div key={l} style={{ padding: "10px 16px", background: "#f8fafc", borderRadius: 8, borderLeft: `3px solid ${c}`, minWidth: 130 }}>
            <div style={{ fontSize: 10, color: "#94a3b8", textTransform: "uppercase", letterSpacing: .8 }}>{l}</div>
            <div style={{ fontSize: 22, fontWeight: 700, color: c, fontFamily: FM, marginTop: 2 }}>{v}</div>
          </div>
        ))}
      </div>
      <div style={{ display: "flex", alignItems: "flex-end", gap: 4, height: 100 }}>
        {bars.map((h, i) => (
          <div key={i} style={{ width: 14, height: `${h}%`, background: "linear-gradient(to top, #3b82f6, #10b981)", borderRadius: "3px 3px 0 0", opacity: .75, animation: `growUp .4s ease ${i * .06}s both` }} />
        ))}
      </div>
    </div>
  );
};

const SceneContent = ({ step }) => {
  switch (step.scene) {
    case "create":
      return (
        <div style={{ display: "flex", flexDirection: "column", gap: 8, width: "100%" }}>
          <div style={{ padding: 14, background: "#f8fafc", borderRadius: 10, border: "1px solid #e2e8f0" }}>
            {[["Invoice", step.inv.num], ["Buyer", step.inv.buyer], ["TRN", step.inv.trn], ["Lines", step.inv.lines]].map(([l, v]) => (
              <div key={l} style={{ display: "flex", justifyContent: "space-between", padding: "6px 0", borderBottom: "1px solid #f1f5f9" }}>
                <span style={{ fontSize: 13, color: "#64748b" }}>{l}</span>
                <span style={{ fontSize: 13, fontWeight: 600, color: "#0f172a", fontFamily: FM }}>{v}</span>
              </div>
            ))}
          </div>
          <div style={{ padding: 14, background: "#f0fdf4", borderRadius: 10, border: "1px solid #bbf7d0" }}>
            {[["Subtotal", step.inv.amt], ["VAT 5%", step.inv.vat]].map(([l, v]) => (
              <div key={l} style={{ display: "flex", justifyContent: "space-between", padding: "4px 0", fontSize: 13, color: "#334155" }}>
                <span>{l}</span><span style={{ fontFamily: FM }}>{step.inv.cur} {v}</span>
              </div>
            ))}
            <div style={{ display: "flex", justifyContent: "space-between", paddingTop: 6, marginTop: 4, borderTop: "2px solid #86efac", fontSize: 18, fontWeight: 700, color: "#065f46" }}>
              <span>Total</span><span style={{ fontFamily: FM }}>{step.inv.cur} {step.inv.tot}</span>
            </div>
          </div>
        </div>
      );
    case "validate": return <AnimList items={step.rules} delay={350} />;
    case "ubl": return <XMLScene />;
    case "stamp": return <QRScene />;
    case "submit": return (
      <PhaseList items={[
        { l: "Building AS4 envelope...", c: "#f59e0b" },
        { l: "Transmitting to Peppol...", c: "#3b82f6" },
        { l: "FTA gateway received", c: "#8b5cf6" },
        { l: "ACCEPTED — ASP-INV-0042", c: "#10b981" },
      ]} />
    );
    case "ai": return (
      <PhaseList items={[
        { l: "Exception: FTA-002 Buyer TRN", c: "#ef4444" },
        { l: "AI analyzing: format mismatch", c: "#f59e0b" },
        { l: "Diagnosis: missing trailing digit", c: "#3b82f6" },
        { l: "Auto-fix: TRN → 100345678901234", c: "#8b5cf6" },
        { l: "Resolved — confidence: 95%", c: "#10b981" },
      ]} />
    );
    case "accepted":
      return (
        <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 14, animation: "fadeIn .6s ease", width: "100%" }}>
          <div style={{ width: 56, height: 56, borderRadius: "50%", background: "linear-gradient(135deg, #10b981, #059669)", display: "flex", alignItems: "center", justifyContent: "center", boxShadow: "0 0 30px rgba(16,185,129,.25)", animation: "pulse 2s ease infinite" }}>
            <span style={{ fontSize: 26, color: "#fff" }}>✓</span>
          </div>
          <div style={{ fontFamily: FM, fontSize: 14, color: "#10b981", fontWeight: 600, textAlign: "center" }}>FTA-20260215-7F3A2B1C</div>
          <div style={{ fontFamily: FM, fontSize: 12, color: "#64748b", textAlign: "center" }}>Peppol: urn:peppol:ae:0042</div>
        </div>
      );
    case "dashboard": return <DashMini />;
    default: return null;
  }
};

// ═══ MAIN ═══
export default function App() {
  const [si, setSi] = useState(0);
  const [playing, setPlaying] = useState(true);
  const [elapsed, setElapsed] = useState(0);
  const step = STEPS[si];

  const advance = useCallback(() => {
    setSi(i => i < STEPS.length - 1 ? i + 1 : 0);
    setElapsed(0);
  }, []);

  useEffect(() => {
    if (!playing) return;
    const t = setInterval(() => {
      setElapsed(e => { if (e >= step.duration) { advance(); return 0; } return e + 100; });
    }, 100);
    return () => clearInterval(t);
  }, [playing, step.duration, advance]);

  const pct = Math.min((elapsed / step.duration) * 100, 100);
  const showPipe = !["intro", "dashboard", "closing"].includes(step.scene);

  return (
    <div style={{ minHeight: "100vh", background: "#fff", color: "#0f172a", fontFamily: FD, display: "flex", flexDirection: "column" }}>
      <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet" />
      <style>{`
        @keyframes spin{to{transform:rotate(360deg)}}
        @keyframes pulse{0%,100%{transform:scale(1)}50%{transform:scale(1.06)}}
        @keyframes fadeIn{from{opacity:0;transform:translateY(5px)}to{opacity:1;transform:translateY(0)}}
        @keyframes blink{50%{opacity:0}}
        @keyframes growUp{from{height:0}}
      `}</style>

      {/* Header */}
      <div style={{ padding: "12px 16px", display: "flex", justifyContent: "space-between", alignItems: "center", borderBottom: "1px solid #f1f5f9" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <span style={{ fontSize: 17, fontWeight: 800, letterSpacing: -.5 }}>AARAMA</span>
          <span style={{ fontSize: 10, color: "#94a3b8", letterSpacing: 1, textTransform: "uppercase" }}>Demo</span>
        </div>
        <span style={{ fontSize: 11, color: "#94a3b8", fontFamily: FM }}>{si + 1}/{STEPS.length}</span>
      </div>

      {showPipe && <Pipeline activeStep={step.scene} />}

      {/* Main */}
      <div style={{ flex: 1, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", padding: 16, gap: 16, maxWidth: 520, margin: "0 auto", width: "100%", boxSizing: "border-box" }}>
        <div key={step.id} style={{ animation: "fadeIn .4s ease", textAlign: "center", width: "100%" }}>
          <h1 style={{ fontSize: step.scene === "intro" || step.scene === "closing" ? 26 : 20, fontWeight: 700, margin: 0, color: "#0f172a", lineHeight: 1.2 }}>{step.title}</h1>
          <div style={{ fontSize: 12, color: "#3b82f6", fontFamily: FM, marginTop: 6, wordBreak: "break-word" }}>{step.subtitle}</div>
        </div>
        <div key={step.id + "s"} style={{ animation: "fadeIn .5s ease .1s both", width: "100%" }}>
          <SceneContent step={step} />
        </div>
        <div style={{ textAlign: "center", fontSize: 14, color: "#64748b", lineHeight: 1.6, minHeight: 44, padding: "0 4px" }}>
          <TypeWriter text={step.caption} speed={18} key={step.id} />
        </div>
      </div>

      {/* Controls */}
      <div style={{ padding: "10px 16px", borderTop: "1px solid #f1f5f9", display: "flex", alignItems: "center", gap: 6 }}>
        <button onClick={() => { setSi(Math.max(0, si - 1)); setElapsed(0); }} style={{ background: "#f8fafc", border: "1px solid #e2e8f0", borderRadius: 6, padding: "8px 10px", color: "#64748b", cursor: "pointer", fontSize: 14 }}>◀</button>
        <button onClick={() => setPlaying(!playing)} style={{ background: playing ? "#f1f5f9" : "#3b82f6", border: playing ? "1px solid #e2e8f0" : "none", borderRadius: 6, padding: "8px 14px", color: playing ? "#334155" : "#fff", cursor: "pointer", fontSize: 12, fontWeight: 600 }}>{playing ? "Pause" : "Play"}</button>
        <button onClick={advance} style={{ background: "#f8fafc", border: "1px solid #e2e8f0", borderRadius: 6, padding: "8px 10px", color: "#64748b", cursor: "pointer", fontSize: 14 }}>▶</button>
        <div style={{ flex: 1, height: 4, background: "#f1f5f9", borderRadius: 2, overflow: "hidden" }}>
          <div style={{ height: "100%", width: `${pct}%`, background: "linear-gradient(90deg, #3b82f6, #10b981)", transition: "width .1s linear", borderRadius: 2 }} />
        </div>
        <div style={{ display: "flex", gap: 3, flexShrink: 0 }}>
          {STEPS.map((_, i) => (
            <button key={i} onClick={() => { setSi(i); setElapsed(0); }} style={{ width: 7, height: 7, borderRadius: "50%", border: "none", background: i === si ? "#3b82f6" : i < si ? "#10b981" : "#e2e8f0", cursor: "pointer", padding: 0 }} />
          ))}
        </div>
      </div>
    </div>
  );
}
