import { useState, useMemo, useEffect, useCallback } from "react";

// ═══ API CLIENT ═══
const API = "http://localhost:8000/api/v1";
const api = {
  get: async (path) => {
    const r = await fetch(`${API}${path}`);
    if (!r.ok) throw new Error(`${r.status}`);
    return r.json();
  },
  post: async (path, body) => {
    const r = await fetch(`${API}${path}`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!r.ok) throw new Error(`${r.status}`);
    return r.json();
  },
};

// ═══ CONSTANTS ═══
const MF = "'JetBrains Mono',monospace";
const RULES = [
  { id: "PINT-001", nm: "Invoice Number", cat: "PINT", sev: "CRITICAL" },
  { id: "PINT-002", nm: "Issue Date", cat: "PINT", sev: "CRITICAL" },
  { id: "PINT-003", nm: "Type Code", cat: "PINT", sev: "CRITICAL" },
  { id: "PINT-005", nm: "Currency Code", cat: "PINT", sev: "CRITICAL" },
  { id: "PINT-024", nm: "Spec ID", cat: "PINT", sev: "HIGH" },
  { id: "FTA-001", nm: "Seller TRN", cat: "FTA", sev: "CRITICAL" },
  { id: "FTA-002", nm: "Buyer TRN", cat: "FTA", sev: "CRITICAL" },
  { id: "FTA-003", nm: "VAT Rate", cat: "FTA", sev: "CRITICAL" },
  { id: "FTA-004", nm: "Arithmetic", cat: "FTA", sev: "CRITICAL" },
  { id: "FTA-005", nm: "Tax Total", cat: "FTA", sev: "CRITICAL" },
  { id: "PEP-001", nm: "Signature", cat: "PEPPOL", sev: "CRITICAL" },
  { id: "PEP-002", nm: "UBL Schema", cat: "PEPPOL", sev: "CRITICAL" },
  { id: "PEP-003", nm: "Exchange Rate", cat: "PEPPOL", sev: "CONDITIONAL" },
  { id: "PEP-004", nm: "HSN/SAC", cat: "PEPPOL", sev: "HIGH" },
];
const STS = ["ACCEPTED", "EXCEPTION", "VALIDATING", "READY", "REJECTED", "SUBMITTED", "RECEIVED"];
const SC = { ACCEPTED: { b: "#ecfdf5", t: "#065f46", d: "#10b981" }, EXCEPTION: { b: "#fef3c7", t: "#92400e", d: "#f59e0b" }, VALIDATING: { b: "#eff6ff", t: "#1e40af", d: "#3b82f6" }, READY: { b: "#f0fdf4", t: "#166534", d: "#22c55e" }, REJECTED: { b: "#fef2f2", t: "#991b1b", d: "#ef4444" }, SUBMITTED: { b: "#f5f3ff", t: "#5b21b6", d: "#8b5cf6" }, RECEIVED: { b: "#f8fafc", t: "#475569", d: "#94a3b8" }, ERROR: { b: "#fef2f2", t: "#991b1b", d: "#ef4444" } };
const SVC = { CRITICAL: "#ef4444", HIGH: "#f59e0b", CONDITIONAL: "#3b82f6", error: "#ef4444", warning: "#f59e0b", info: "#64748b" };
const TL = [{ d: "Jul 2026", e: "Pilot programme" }, { d: "31 Jul 2026", e: "Large biz appoint ASP" }, { d: "1 Jan 2027", e: "Mandatory: Large biz" }, { d: "31 Mar 2027", e: "SME+Govt appoint ASP" }, { d: "1 Jul 2027", e: "Mandatory: All" }, { d: "1 Oct 2027", e: "Mandatory: B2G" }];
const PEN = [{ v: "No e-invoicing system", p: "5,000/mo" }, { v: "No ASP appointed", p: "5,000/mo" }, { v: "Invoice not transmitted", p: "100/inv (cap 5K)" }, { v: "System failure unreported", p: "1,000/day" }, { v: "Invoice >14 days late", p: "2,500/case" }, { v: "Records not kept", p: "10K (20K repeat)" }];

// ═══ SYNTHETIC FALLBACK (when API unavailable) ═══
function rng(s) { let x = s; return () => { x = (x * 16807) % 2147483647; return (x - 1) / 2147483646; }; }
const VEN = [{ id: "v1", nm: "Al Falah Trading", trn: "100234567890003", em: "Dubai" }, { id: "v2", nm: "Gulf Petroleum Svc", trn: "100345678901234", em: "Abu Dhabi" }, { id: "v3", nm: "Arabian Jewels", trn: "100456789012345", em: "Dubai" }, { id: "v4", nm: "TechStar Solutions", trn: "100567890123456", em: "Sharjah" }, { id: "v5", nm: "Dubai Fresh Foods", trn: "100678901234567", em: "Dubai" }];
const DS = ["Server HW", "Consulting", "Raw Materials", "Shipping", "Software Lic", "Maintenance", "Equipment", "Cloud Infra", "Training", "Security"];
function mkSynthetic() {
  const r = rng(42), inv = [];
  for (let i = 0; i < 50; i++) {
    const v = VEN[Math.floor(r() * VEN.length)], st = STS[Math.floor(r() * (i < 30 ? 7 : 4))];
    const sub = Math.round((r() * 95e3 + 5e3) * 100) / 100, vr = r() > .15 ? 5 : 0;
    const vat = Math.round(sub * vr / 100 * 100) / 100, tot = Math.round((sub + vat) * 100) / 100;
    const lc = Math.floor(r() * 3) + 1, lines = [];
    for (let j = 0; j < lc; j++) {
      const q = Math.floor(r() * 20) + 1, p = Math.round((r() * 2e3 + 100) * 100) / 100;
      lines.push({ n: j + 1, d: DS[Math.floor(r() * DS.length)], q, p, t: Math.round(q * p * 100) / 100, vr, va: Math.round(q * p * vr / 100 * 100) / 100, h: `${Math.floor(r() * 9e3 + 1e3)}` });
    }
    const vals = RULES.map(ru => ({ ...ru, ok: st === "REJECTED" ? r() > .35 : st === "EXCEPTION" ? r() > .3 : r() > .06 }));
    const dy = Math.floor(r() * 28) + 1, mo = Math.floor(r() * 3);
    inv.push({ id: `INV-2026-${String(i + 1).padStart(4, "0")}`, v, dt: `2026-${String(mo + 1).padStart(2, "0")}-${String(dy).padStart(2, "0")}`, cur: r() > .92 ? "USD" : "AED", sub, vat, tot, vr, st, dc: "380", src: ["erp", "api", "upload", "peppol"][Math.floor(r() * 4)], lines, vals, pt: Math.round((r() * 4 + .5) * 10) / 10, pp: { msg: `MSG-${String(Math.floor(r() * 999999)).padStart(6, "0")}`, asp: st === "ACCEPTED" ? "delivered" : "pending" } });
  }
  return inv;
}

// ═══ TRANSFORM API DATA → DASHBOARD FORMAT ═══
function apiToInv(item) {
  const vr = item.total_vat > 0 && item.subtotal > 0 ? Math.round(item.total_vat / item.subtotal * 100) : 0;
  const lines = (item.lines || []).map((l, i) => ({
    n: l.line_number || i + 1, d: l.description || "", q: Number(l.quantity || 1),
    p: Number(l.unit_price || 0), t: Number(l.line_total || 0), vr: Number(l.vat_rate || 0),
    va: Number(l.vat_amount || 0), h: l.item_code || "",
  }));
  const vals = (item.validation_results || []).map(vr => ({
    id: vr.rule_id, nm: vr.rule_id, cat: vr.rule_category || "PINT",
    sev: vr.severity || "CRITICAL", ok: vr.passed,
  }));
  if (!vals.length) {
    RULES.forEach(ru => vals.push({ ...ru, ok: item.state === "ACCEPTED" || item.state === "READY" }));
  }
  return {
    id: item.invoice_number, uuid: item.id, v: { id: "api", nm: item.vendor_name || item.buyer_name || "—", trn: item.buyer_trn || "", em: "" },
    dt: item.invoice_date, cur: item.currency_code || "AED", sub: Number(item.subtotal),
    vat: Number(item.total_vat), tot: Number(item.total_amount), vr, st: item.state,
    dc: item.document_type_code || "380", src: item.source_type || "api",
    lines: lines.length ? lines : [{ n: 1, d: "—", q: 1, p: Number(item.total_amount), t: Number(item.total_amount), vr, va: Number(item.total_vat), h: "" }],
    vals, pt: 1.2,
    pp: { msg: item.crypto_stamp ? item.crypto_stamp.slice(0, 12) : "—", asp: item.state === "ACCEPTED" ? "delivered" : "pending" },
    qr: item.qr_code_data, stamp: item.crypto_stamp, ubl: !!item.ubl_xml,
  };
}

// ═══ SHARED COMPONENTS ═══
const IC = { dashboard: "M3 13h8V3H3v10zm0 8h8v-6H3v6zm10 0h8V11h-8v10zm0-18v6h8V3h-8z", invoice: "M14 2H6c-1.1 0-2 .9-2 2v16c0 1.1.9 2 2 2h12c1.1 0 2-.9 2-2V8l-6-6zm4 18H6V4h7v5h5v11zm-3-7H9v-2h6v2zm0 4H9v-2h6v2z", exception: "M1 21h22L12 2 1 21zm12-3h-2v-2h2v2zm0-4h-2v-4h2v4z", analytics: "M19 3H5c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2V5c0-1.1-.9-2-2-2zM9 17H7v-7h2v7zm4 0h-2V7h2v10zm4 0h-2v-4h2v4z", vendor: "M12 12c2.21 0 4-1.79 4-4s-1.79-4-4-4-4 1.79-4 4 1.79 4 4 4zm0 2c-2.67 0-8 1.34-8 4v2h16v-2c0-2.66-5.33-4-8-4z", audit: "M19 3h-4.18C14.4 1.84 13.3 1 12 1s-2.4.84-2.82 2H5c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2V5c0-1.1-.9-2-2-2zm-7 0c.55 0 1 .45 1 1s-.45 1-1 1-1-.45-1-1 .45-1 1-1zm-2 14l-4-4 1.41-1.41L10 14.17l6.59-6.59L18 9l-8 8z", shield: "M12 1L3 5v6c0 5.55 3.84 10.74 9 12 5.16-1.26 9-6.45 9-12V5l-9-4zm-2 16l-4-4 1.41-1.41L10 14.17l6.59-6.59L18 9l-8 8z", check: "M9 16.17L4.83 12l-1.42 1.41L9 19 21 7l-1.41-1.41z", x: "M19 6.41L17.59 5 12 10.59 6.41 5 5 6.41 10.59 12 5 17.59 6.41 19 12 13.41 17.59 19 19 17.59 13.41 12z", arrow: "M8.59 16.59L13.17 12 8.59 7.41 10 6l6 6-6 6z", back: "M15.41 16.59L10.83 12l4.58-4.59L14 6l-6 6 6 6z", search: "M15.5 14h-.79l-.28-.27A6.47 6.47 0 0016 9.5 6.5 6.5 0 109.5 16c1.61 0 3.09-.59 4.23-1.57l.27.28v.79l5 4.99L20.49 19l-4.99-5zm-6 0C7.01 14 5 11.99 5 9.5S7.01 5 9.5 5 14 7.01 14 9.5 11.99 14 9.5 14z", download: "M19 9h-4V3H9v6H5l7 7 7-7zM5 18v2h14v-2H5z", filter: "M10 18h4v-2h-4v2zM3 6v2h18V6H3zm3 7h12v-2H6v2z", settings: "M19.14 12.94c.04-.3.06-.61.06-.94 0-.32-.02-.64-.07-.94l2.03-1.58c.18-.14.23-.41.12-.61l-1.92-3.32c-.12-.22-.37-.29-.59-.22l-2.39.96c-.5-.38-1.03-.7-1.62-.94l-.36-2.54c-.04-.24-.24-.41-.48-.41h-3.84c-.24 0-.43.17-.47.41l-.36 2.54c-.59.24-1.13.57-1.62.94l-2.39-.96c-.22-.08-.47 0-.59.22L2.74 8.87c-.12.21-.08.47.12.61l2.03 1.58c-.05.3-.09.63-.09.94s.02.64.07.94l-2.03 1.58c-.18.14-.23.41-.12.61l1.92 3.32c.12.22.37.29.59.22l2.39-.96c.5.38 1.03.7 1.62.94l.36 2.54c.05.24.24.41.48.41h3.84c.24 0 .44-.17.47-.41l.36-2.54c.59-.24 1.13-.56 1.62-.94l2.39.96c.22.08.47 0 .59-.22l1.92-3.32c.12-.22.07-.47-.12-.61l-2.01-1.58zM12 15.6A3.6 3.6 0 1112 8.4a3.6 3.6 0 010 7.2z", refresh: "M17.65 6.35A7.958 7.958 0 0012 4c-4.42 0-7.99 3.58-7.99 8s3.57 8 7.99 8c3.73 0 6.84-2.55 7.73-6h-2.08A5.99 5.99 0 0112 18c-3.31 0-6-2.69-6-6s2.69-6 6-6c1.66 0 3.14.69 4.22 1.78L13 11h7V4l-2.35 2.35z", send: "M2.01 21L23 12 2.01 3 2 10l15 2-15 2z" };
const I = ({ n, s = 15, c = "currentColor" }) => (
  <svg width={s} height={s} viewBox="0 0 24 24" fill={c}><path d={IC[n] || IC.dashboard} /></svg>
);
const Badge = ({ s, sm }) => { const c = SC[s] || SC.RECEIVED; return (<span style={{ display: "inline-flex", alignItems: "center", gap: 4, padding: sm ? "2px 6px" : "3px 8px", borderRadius: 20, background: c.b, color: c.t, fontSize: sm ? 9 : 10, fontWeight: 600 }}><span style={{ width: sm ? 5 : 6, height: sm ? 5 : 6, borderRadius: "50%", background: c.d }} />{s}</span>); };
const SevB = ({ s }) => { const c = SVC[s] || "#94a3b8"; return (<span style={{ fontSize: 8, fontWeight: 700, padding: "1px 5px", borderRadius: 3, background: `${c}18`, color: c, textTransform: "uppercase" }}>{s}</span>); };
const KPI = ({ l, v, sub, c, onClick }) => (
  <div onClick={onClick} style={{ flex: 1, padding: "14px 16px", background: "#fff", borderRadius: 8, border: "1px solid #e2e8f0", position: "relative", overflow: "hidden", cursor: onClick ? "pointer" : "default" }}><div style={{ position: "absolute", top: 0, left: 0, right: 0, height: 3, background: c }} /><div style={{ fontSize: 9, color: "#64748b", fontWeight: 500, textTransform: "uppercase", letterSpacing: .6 }}>{l}</div><div style={{ fontSize: 24, fontWeight: 700, color: "#0f172a", marginTop: 3, fontFamily: MF }}>{v}</div>{sub && <div style={{ fontSize: 9, color: "#94a3b8", marginTop: 1 }}>{sub}</div>}</div>
);
const Card = ({ title, children, action, style: s }) => (
  <div style={{ padding: 14, background: "#fff", borderRadius: 8, border: "1px solid #e2e8f0", ...s }}>{(title || action) && <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>{title && <div style={{ fontSize: 12, fontWeight: 600, color: "#0f172a" }}>{title}</div>}{action}</div>}{children}</div>
);
const fmt = n => Number(n).toLocaleString("en", { minimumFractionDigits: 2 });
const TH = ({ c }) => (<thead><tr style={{ background: "#f8fafc" }}>{c.map(h => <th key={h} style={{ padding: "6px 7px", textAlign: "left", fontSize: 8, fontWeight: 600, color: "#64748b", textTransform: "uppercase", borderBottom: "1px solid #e2e8f0" }}>{h}</th>)}</tr></thead>);
const Spin = ({ sz = 12 }) => (<span style={{ width: sz, height: sz, border: "2px solid #e2e8f0", borderTop: "2px solid #3b82f6", borderRadius: "50%", display: "inline-block", animation: "spin .8s linear infinite" }} />);
const Donut = ({ data, sz = 100 }) => { const tot = data.reduce((a, b) => a + b.v, 0); let acc = 0; const Ra = sz / 2 - 8, cx = sz / 2, cy = sz / 2; return (<svg width={sz} height={sz}>{data.map((d, i) => { const s = acc / tot * 2 * Math.PI - Math.PI / 2; acc += d.v; const e = acc / tot * 2 * Math.PI - Math.PI / 2; return (<path key={i} d={`M ${cx + Ra * Math.cos(s)} ${cy + Ra * Math.sin(s)} A ${Ra} ${Ra} 0 ${d.v / tot > .5 ? 1 : 0} 1 ${cx + Ra * Math.cos(e)} ${cy + Ra * Math.sin(e)}`} fill="none" stroke={d.c} strokeWidth={11} />); })}<text x={cx} y={cy + 4} textAnchor="middle" fill="#0f172a" fontSize={14} fontWeight={700} fontFamily={MF}>{tot}</text></svg>); };
const BarC = ({ data, w = 560, h = 130 }) => { const mx = Math.max(...data.map(d => d.inv)); const bw = (w - 20) / data.length - 2; return (<svg width={w} height={h + 18} style={{ display: "block" }}>{data.map((d, i) => { const bh = (d.inv / mx) * h, eh = ((d.exc || 0) / mx) * h, x = 10 + i * ((w - 20) / data.length); return (<g key={i}><rect x={x} y={h - bh} width={bw * .6} height={bh} fill="#3b82f6" rx={2} opacity={.7} /><rect x={x + bw * .55} y={h - eh} width={bw * .4} height={eh} fill="#f59e0b" rx={2} opacity={.7} />{i % 5 === 0 && <text x={x + bw / 2} y={h + 13} fill="#94a3b8" fontSize={8} textAnchor="middle">{d.dt}</text>}</g>); })}</svg>); };

const ConnBadge = ({ live }) => (
  <span style={{ padding: "2px 7px", borderRadius: 5, background: live ? "#ecfdf5" : "#fef3c7", color: live ? "#065f46" : "#92400e", fontSize: 8, fontWeight: 600, display: "flex", alignItems: "center", gap: 3 }}>
    <span style={{ width: 5, height: 5, borderRadius: "50%", background: live ? "#10b981" : "#f59e0b" }} />
    {live ? "LIVE" : "DEMO"}
  </span>
);

// ═══ P1: DASHBOARD ═══
const P1 = ({ inv, nav, dv }) => {
  const acc = inv.filter(i => i.st === "ACCEPTED").length, exc = inv.filter(i => i.st === "EXCEPTION").length;
  const pr = inv.length ? ((acc / inv.length) * 100).toFixed(1) : "0.0";
  const eR = {}; inv.forEach(iv => iv.vals.filter(v => !v.ok).forEach(v => { eR[v.id] = (eR[v.id] || 0) + 1; }));
  const topR = Object.entries(eR).sort((a, b) => b[1] - a[1]).slice(0, 6); const mx = topR.length ? topR[0][1] : 1;
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
      <div style={{ padding: "10px 14px", background: "linear-gradient(135deg,#0f172a,#1e293b)", borderRadius: 8, display: "flex", justifyContent: "space-between", alignItems: "center" }}><div style={{ display: "flex", alignItems: "center", gap: 8 }}><I n="shield" s={15} c="#3b82f6" /><div><div style={{ fontSize: 11, fontWeight: 600, color: "#fff" }}>UAE FTA E-Invoicing Mandate</div><div style={{ fontSize: 9, color: "#94a3b8" }}>Pilot: Jul 2026 · Mandatory: Jan 2027</div></div></div><div style={{ display: "flex", gap: 14 }}>{[["Days to Pilot", 152], ["ASP", "Connected"], ["Peppol", "Active"]].map(([n, v]) => <div key={n} style={{ textAlign: "center" }}><div style={{ fontSize: 13, fontWeight: 700, color: "#3b82f6", fontFamily: MF }}>{v}</div><div style={{ fontSize: 7, color: "#64748b", textTransform: "uppercase" }}>{n}</div></div>)}</div></div>
      <div className="kpi-row"><KPI l="Invoices" v={inv.length} sub="Total" c="#3b82f6" /><KPI l="Pass Rate" v={`${pr}%`} sub={`${acc} accepted`} c="#10b981" /><KPI l="Exceptions" v={exc} sub="Needs action" c="#f59e0b" onClick={() => nav("exceptions")} /><KPI l="Total Value" v={Math.round(inv.reduce((a, b) => a + b.tot, 0)).toLocaleString()} sub="AED" c="#8b5cf6" /></div>
      <div className="card-row">
        <Card title="Daily Volume (30d)" style={{ flex: 2 }}><div style={{ display: "flex", gap: 10, marginBottom: 5 }}>{[["Invoices", "#3b82f6"], ["Exceptions", "#f59e0b"]].map(([l, c]) => <span key={l} style={{ display: "flex", alignItems: "center", gap: 3, fontSize: 9, color: "#64748b" }}><span style={{ width: 8, height: 8, borderRadius: 2, background: c }} />{l}</span>)}</div><BarC data={dv} /></Card>
        <Card title="Top Failed Rules" style={{ flex: 1 }}>{topR.length === 0 ? <div style={{ fontSize: 10, color: "#94a3b8", padding: 8 }}>No failures</div> : topR.map(([id, c]) => <div key={id} style={{ display: "flex", alignItems: "center", gap: 5, padding: "3px 0" }}><span style={{ width: 60, fontSize: 8, fontFamily: MF, color: "#64748b" }}>{id}</span><div style={{ flex: 1, height: 10, background: "#f1f5f9", borderRadius: 3 }}><div style={{ width: `${(c / mx) * 100}%`, height: "100%", background: "linear-gradient(90deg,#f59e0b,#ef4444)", borderRadius: 3 }} /></div><span style={{ width: 16, fontSize: 9, fontWeight: 600, textAlign: "right" }}>{c}</span></div>)}</Card>
      </div>
      <Card title="Recent Invoices" action={<button onClick={() => nav("invoices")} style={{ fontSize: 9, color: "#3b82f6", background: "none", border: "none", cursor: "pointer", fontWeight: 600 }}>All Invoices &#8594;</button>}>{inv.slice(0, 7).map((iv, i) => <div key={iv.id + i} onClick={() => nav("detail", iv)} style={{ display: "flex", alignItems: "center", gap: 7, padding: "5px 0", borderBottom: i < 6 ? "1px solid #f1f5f9" : "none", cursor: "pointer" }}><Badge s={iv.st} sm /><span style={{ fontSize: 10, fontWeight: 600, fontFamily: MF }}>{iv.id}</span><span style={{ flex: 1, fontSize: 10, color: "#64748b" }}>{iv.v.nm}</span><span style={{ fontSize: 10, fontFamily: MF }}>{fmt(iv.tot)}</span></div>)}</Card>
    </div>
  );
};

// ═══ P2: INVOICE LIST ═══
const P2 = ({ inv, nav }) => {
  const [s, setS] = useState(""); const [sf, setSf] = useState("ALL"); const [pg, setPg] = useState(1); const pp = 12;
  const fi = useMemo(() => inv.filter(i => (sf === "ALL" || i.st === sf) && (!s || i.id.toLowerCase().includes(s.toLowerCase()) || i.v.nm.toLowerCase().includes(s.toLowerCase()))), [inv, s, sf]);
  const tp = Math.ceil(fi.length / pp), pd = fi.slice((pg - 1) * pp, pg * pp);
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
      <div style={{ display: "flex", gap: 8, alignItems: "center" }}><div style={{ flex: 1, position: "relative" }}><div style={{ position: "absolute", left: 8, top: "50%", transform: "translateY(-50%)" }}><I n="search" s={12} c="#94a3b8" /></div><input value={s} onChange={e => { setS(e.target.value); setPg(1); }} placeholder="Search..." style={{ width: "100%", padding: "6px 8px 6px 26px", border: "1px solid #e2e8f0", borderRadius: 6, fontSize: 11, outline: "none", boxSizing: "border-box" }} /></div>
        <div style={{ display: "flex", gap: 1, background: "#f8fafc", padding: 2, borderRadius: 5, border: "1px solid #e2e8f0", flexWrap: "wrap" }}>{["ALL", ...STS].map(x => <button key={x} onClick={() => { setSf(x); setPg(1); }} style={{ padding: "3px 5px", borderRadius: 3, border: "none", background: sf === x ? "#0f172a" : "transparent", color: sf === x ? "#fff" : "#64748b", fontSize: 8, fontWeight: 600, cursor: "pointer" }}>{x}</button>)}</div></div>
      <div className="tbl-wrap" style={{ background: "#fff", borderRadius: 8, border: "1px solid #e2e8f0" }}><table style={{ width: "100%", borderCollapse: "collapse", minWidth: 600 }}><TH c={["Invoice", "Vendor", "Date", "Amount", "VAT", "Status", "Src", ""]} /><tbody>{pd.map(i => <tr key={i.id} onClick={() => nav("detail", i)} style={{ cursor: "pointer", borderBottom: "1px solid #f1f5f9" }} onMouseEnter={e => e.currentTarget.style.background = "#f8fafc"} onMouseLeave={e => e.currentTarget.style.background = ""}><td style={{ padding: "7px", fontSize: 11, fontWeight: 600, fontFamily: MF }}>{i.id}</td><td style={{ padding: "7px", fontSize: 11 }}>{i.v.nm}</td><td style={{ padding: "7px", fontSize: 10, color: "#64748b" }}>{i.dt}</td><td style={{ padding: "7px", fontSize: 11, fontWeight: 600, fontFamily: MF }}>{fmt(i.tot)}</td><td style={{ padding: "7px", fontSize: 10, color: "#64748b" }}>{i.vr}%</td><td style={{ padding: "7px" }}><Badge s={i.st} sm /></td><td style={{ padding: "7px", fontSize: 8, color: "#94a3b8", textTransform: "uppercase" }}>{i.src}</td><td style={{ padding: "7px" }}><I n="arrow" s={10} c="#cbd5e1" /></td></tr>)}</tbody></table></div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}><span style={{ fontSize: 10, color: "#94a3b8" }}>{fi.length ? `${(pg - 1) * pp + 1}–${Math.min(pg * pp, fi.length)} of ${fi.length}` : "0 results"}</span><div style={{ display: "flex", gap: 2 }}><button onClick={() => setPg(Math.max(1, pg - 1))} disabled={pg === 1} style={{ padding: "3px 8px", border: "1px solid #e2e8f0", borderRadius: 4, background: "#fff", fontSize: 10, cursor: pg === 1 ? "default" : "pointer", opacity: pg === 1 ? .4 : 1 }}>&#8249;</button><button onClick={() => setPg(Math.min(tp, pg + 1))} disabled={pg >= tp} style={{ padding: "3px 8px", border: "1px solid #e2e8f0", borderRadius: 4, background: "#fff", fontSize: 10, cursor: pg >= tp ? "default" : "pointer", opacity: pg >= tp ? .4 : 1 }}>&#8250;</button></div></div>
    </div>
  );
};

// ═══ P3: INVOICE DETAIL + ACTIONS ═══
const P3 = ({ inv, back, live, onRefresh }) => {
  const [busy, setBusy] = useState("");
  const [msg, setMsg] = useState(null);
  if (!inv) return null;
  const pc = inv.vals.filter(v => v.ok).length, fc = inv.vals.length - pc;

  const doAction = async (action) => {
    if (!live || !inv.uuid) { setMsg({ t: "error", m: "API not connected" }); return; }
    setBusy(action); setMsg(null);
    try {
      if (action === "validate") {
        const r = await api.post(`/invoices/${inv.uuid}/revalidate`, {});
        setMsg({ t: "ok", m: `State: ${r.state}` });
      } else if (action === "submit") {
        const r = await api.post(`/invoices/${inv.uuid}/submit`, {});
        setMsg({ t: "ok", m: `${r.status} — ASP: ${r.asp_reference_id || "—"}` });
      }
      if (onRefresh) onRefresh();
    } catch (e) { setMsg({ t: "error", m: e.message }); }
    setBusy("");
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
      <button onClick={back} style={{ display: "flex", alignItems: "center", gap: 4, background: "none", border: "none", color: "#3b82f6", fontSize: 11, fontWeight: 600, cursor: "pointer", padding: 0 }}><I n="back" s={12} c="#3b82f6" />Back</button>
      <div className="detail-row">
        <div style={{ flex: 2, padding: 16, background: "#fff", borderRadius: 8, border: "1px solid #e2e8f0" }}>
          <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 12 }}><div><div style={{ fontSize: 17, fontWeight: 700, fontFamily: MF }}>{inv.id}</div><div style={{ fontSize: 10, color: "#64748b" }}>Type: {inv.dc} · {inv.cur} · {inv.src}</div></div><Badge s={inv.st} /></div>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 8, marginBottom: 12, padding: 8, background: "#f8fafc", borderRadius: 6 }}>{[["Vendor", inv.v.nm], ["TRN", inv.v.trn || "—"], ["Date", inv.dt], ["Peppol", inv.pp.asp], ["Stamp", inv.stamp ? inv.stamp.slice(0, 12) + "..." : "—"], ["UBL", inv.ubl ? "Generated" : "Pending"]].map(([l, v]) => <div key={l}><div style={{ fontSize: 8, color: "#94a3b8", textTransform: "uppercase" }}>{l}</div><div style={{ fontSize: 10, fontWeight: 600, marginTop: 1 }}>{v}</div></div>)}</div>
          {/* Action buttons */}
          <div style={{ display: "flex", gap: 6, marginBottom: 12 }}>
            <button onClick={() => doAction("validate")} disabled={!!busy} style={{ padding: "5px 12px", borderRadius: 5, border: "none", background: busy === "validate" ? "#94a3b8" : "#3b82f6", color: "#fff", fontSize: 10, fontWeight: 600, cursor: busy ? "default" : "pointer", display: "flex", alignItems: "center", gap: 4 }}>{busy === "validate" ? <><Spin sz={9} /> Validating</> : <><I n="refresh" s={11} c="#fff" /> Validate + UBL + QR</>}</button>
            <button onClick={() => doAction("submit")} disabled={!!busy || inv.st !== "READY"} style={{ padding: "5px 12px", borderRadius: 5, border: "none", background: inv.st !== "READY" ? "#e2e8f0" : busy === "submit" ? "#94a3b8" : "#10b981", color: inv.st !== "READY" ? "#94a3b8" : "#fff", fontSize: 10, fontWeight: 600, cursor: inv.st !== "READY" || busy ? "default" : "pointer", display: "flex", alignItems: "center", gap: 4 }}>{busy === "submit" ? <><Spin sz={9} /> Submitting</> : <><I n="send" s={11} c={inv.st !== "READY" ? "#94a3b8" : "#fff"} /> Submit to ASP</>}</button>
            {msg && <div style={{ padding: "4px 8px", borderRadius: 4, background: msg.t === "ok" ? "#ecfdf5" : "#fef2f2", color: msg.t === "ok" ? "#065f46" : "#991b1b", fontSize: 9, fontWeight: 600, display: "flex", alignItems: "center" }}>{msg.m}</div>}
          </div>
          <table style={{ width: "100%", borderCollapse: "collapse" }}><TH c={["#", "Desc", "HSN", "Qty", "Price", "VAT", "Total"]} /><tbody>{inv.lines.map(l => <tr key={l.n} style={{ borderBottom: "1px solid #f1f5f9" }}><td style={{ padding: 4, fontSize: 10, color: "#94a3b8" }}>{l.n}</td><td style={{ padding: 4, fontSize: 10 }}>{l.d}</td><td style={{ padding: 4, fontSize: 9, fontFamily: MF, color: "#94a3b8" }}>{l.h}</td><td style={{ padding: 4, fontSize: 10, textAlign: "right" }}>{l.q}</td><td style={{ padding: 4, fontSize: 10, textAlign: "right", fontFamily: MF }}>{fmt(l.p)}</td><td style={{ padding: 4, fontSize: 10, textAlign: "right", fontFamily: MF, color: "#64748b" }}>{fmt(l.va)}</td><td style={{ padding: 4, fontSize: 10, fontWeight: 600, textAlign: "right", fontFamily: MF }}>{fmt(l.t)}</td></tr>)}</tbody></table>
          <div style={{ display: "flex", justifyContent: "flex-end", marginTop: 8 }}><div style={{ width: 200, padding: 8, background: "#f8fafc", borderRadius: 5 }}>{[["Subtotal", inv.sub], [`VAT ${inv.vr}%`, inv.vat]].map(([l, v]) => <div key={l} style={{ display: "flex", justifyContent: "space-between", padding: "2px 0", fontSize: 10, color: "#64748b" }}><span>{l}</span><span style={{ fontFamily: MF }}>{fmt(v)}</span></div>)}<div style={{ display: "flex", justifyContent: "space-between", padding: "4px 0 0", marginTop: 3, borderTop: "2px solid #e2e8f0", fontSize: 12, fontWeight: 700 }}><span>Total</span><span style={{ fontFamily: MF }}>{fmt(inv.tot)}</span></div></div></div>
        </div>
        <div style={{ flex: 1 }}><Card title="Validation" action={<span style={{ fontSize: 9 }}><span style={{ color: "#10b981", fontWeight: 700 }}>{pc}&#10003;</span> <span style={{ color: "#ef4444", fontWeight: 700 }}>{fc}&#10007;</span></span>}>{inv.vals.map(v => <div key={v.id} style={{ display: "flex", alignItems: "center", gap: 4, padding: "3px 0", borderBottom: "1px solid #f8fafc" }}><I n={v.ok ? "check" : "x"} s={10} c={v.ok ? "#10b981" : "#ef4444"} /><span style={{ fontSize: 8, fontFamily: MF, color: "#94a3b8" }}>{v.id}</span><SevB s={v.sev} /><span style={{ fontSize: 9, color: v.ok ? "#334155" : "#991b1b", flex: 1 }}>{v.nm}</span></div>)}</Card></div>
      </div>
    </div>
  );
};

// ═══ P9: SUBMIT INVOICE (API-connected) ═══
const P9 = ({ nav, live, onRefresh }) => {
  const eLine = { d: "", q: 1, p: 0, vr: 5, h: "" };
  const [fm, setFm] = useState({ dc: "380", bTrn: "", bNm: "", cur: "AED", dt: "2026-02-15", lines: [{ ...eLine }] });
  const [er, setEr] = useState({}); const [done, setDone] = useState(false); const [busy, setBusy] = useState(false); const [result, setResult] = useState(null);
  const set = (k, v) => setFm(f => ({ ...f, [k]: v }));
  const setL = (i, k, v) => setFm(f => { const ls = [...f.lines]; ls[i] = { ...ls[i], [k]: v }; return { ...f, lines: ls }; });
  const lt = l => Math.round(l.q * l.p * 100) / 100, lv = l => Math.round(lt(l) * (l.vr / 100) * 100) / 100;
  const sub = fm.lines.reduce((a, l) => a + lt(l), 0), tvat = fm.lines.reduce((a, l) => a + lv(l), 0), gt = Math.round((sub + tvat) * 100) / 100;
  const validate = () => { const e = {}; if (!/^\d{15}$/.test(fm.bTrn)) e.bTrn = 1; if (!fm.bNm.trim()) e.bNm = 1; fm.lines.forEach((l, i) => { if (!l.d.trim()) e[`l${i}d`] = 1; if (l.q <= 0) e[`l${i}q`] = 1; if (l.p <= 0) e[`l${i}p`] = 1; }); setEr(e); return !Object.keys(e).length; };
  const iS = err => ({ width: "100%", padding: "5px 7px", border: `1px solid ${err ? "#fca5a5" : "#e2e8f0"}`, borderRadius: 4, fontSize: 10, outline: "none", background: err ? "#fef2f2" : "#fff", color: "#0f172a", boxSizing: "border-box" });

  const handleSubmit = async () => {
    if (!validate()) return;
    setBusy(true);
    try {
      if (live) {
        const body = {
          invoice_number: `INV-2026-${String(Math.floor(Math.random() * 9000 + 1000))}`,
          document_type_code: fm.dc, invoice_date: fm.dt, currency_code: fm.cur,
          buyer_name: fm.bNm, buyer_trn: fm.bTrn,
          lines: fm.lines.map(l => ({
            description: l.d, item_code: l.h || null, quantity: l.q,
            unit_price: l.p, vat_rate: l.vr,
          })),
        };
        const r = await api.post("/invoices", body);
        setResult({ num: r.invoice_number, cur: fm.cur, tot: fmt(gt), vat: fmt(tvat), lc: fm.lines.length, state: r.state, id: r.id });
        if (onRefresh) onRefresh();
      } else {
        await new Promise(r => setTimeout(r, 1200));
        setResult({ num: `INV-2026-${Math.floor(Math.random() * 9000 + 1000)}`, cur: fm.cur, tot: fmt(gt), vat: fmt(tvat), lc: fm.lines.length, state: "RECEIVED" });
      }
    } catch (e) { setResult({ num: "ERROR", cur: fm.cur, tot: "—", vat: "—", lc: 0, state: e.message }); }
    setBusy(false); setDone(true);
  };

  if (done) return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", minHeight: 300, gap: 12 }}>
      <div style={{ width: 44, height: 44, borderRadius: "50%", background: "#ecfdf5", display: "flex", alignItems: "center", justifyContent: "center" }}><I n="check" s={22} c="#10b981" /></div>
      <div style={{ fontSize: 16, fontWeight: 700 }}>Invoice Created</div>
      {result && <div style={{ padding: 10, background: "#f8fafc", borderRadius: 6, textAlign: "center" }}><div style={{ fontSize: 12, fontWeight: 700, fontFamily: MF }}>{result.num}</div><div style={{ fontSize: 10, color: "#64748b", marginTop: 4 }}>State: <Badge s={result.state || "RECEIVED"} sm /></div><div style={{ fontSize: 11, fontWeight: 600, fontFamily: MF, marginTop: 4 }}>{result.cur} {result.tot}</div></div>}
      <div style={{ display: "flex", gap: 6, marginTop: 4 }}><button onClick={() => { setDone(false); setResult(null); setFm({ dc: "380", bTrn: "", bNm: "", cur: "AED", dt: "2026-02-15", lines: [{ ...eLine }] }); }} style={{ padding: "6px 14px", borderRadius: 5, border: "1px solid #e2e8f0", background: "#fff", fontSize: 10, fontWeight: 600, cursor: "pointer" }}>Another</button><button onClick={() => nav("invoices")} style={{ padding: "6px 14px", borderRadius: 5, border: "none", background: "#3b82f6", color: "#fff", fontSize: 10, fontWeight: 600, cursor: "pointer" }}>Invoices</button></div>
    </div>
  );
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
      <Card title="Header"><div style={{ display: "flex", gap: 8, marginBottom: 8 }}>
        <div style={{ flex: 1 }}><div style={{ fontSize: 9, fontWeight: 600, color: "#334155", marginBottom: 2 }}>Type</div><select value={fm.dc} onChange={e => set("dc", e.target.value)} style={{ ...iS(), cursor: "pointer" }}><option value="380">380 — Invoice</option><option value="381">381 — Credit Note</option><option value="383">383 — Debit Note</option></select></div>
        <div style={{ flex: 1 }}><div style={{ fontSize: 9, fontWeight: 600, color: "#334155", marginBottom: 2 }}>Date</div><input type="date" value={fm.dt} onChange={e => set("dt", e.target.value)} style={iS()} /></div>
        <div style={{ flex: 1 }}><div style={{ fontSize: 9, fontWeight: 600, color: "#334155", marginBottom: 2 }}>Currency</div><select value={fm.cur} onChange={e => set("cur", e.target.value)} style={{ ...iS(), cursor: "pointer" }}><option>AED</option><option>USD</option><option>EUR</option></select></div>
      </div></Card>
      <div className="card-row">
        <Card title="Seller" style={{ flex: 1 }}><div style={{ display: "flex", gap: 8 }}><div style={{ flex: 1 }}><div style={{ fontSize: 9, fontWeight: 600, color: "#334155", marginBottom: 2 }}>TRN</div><input value="100234567890003" disabled style={{ ...iS(), background: "#f8fafc", color: "#94a3b8" }} /></div><div style={{ flex: 1 }}><div style={{ fontSize: 9, fontWeight: 600, color: "#334155", marginBottom: 2 }}>Name</div><input value="Aarama Ventures LLP" disabled style={{ ...iS(), background: "#f8fafc", color: "#94a3b8" }} /></div></div></Card>
        <Card title="Buyer" style={{ flex: 1 }}><div style={{ display: "flex", gap: 8 }}><div style={{ flex: 1 }}><div style={{ fontSize: 9, fontWeight: 600, color: "#334155", marginBottom: 2 }}>TRN</div><input value={fm.bTrn} onChange={e => set("bTrn", e.target.value)} placeholder="15-digit" maxLength={15} style={iS(er.bTrn)} />{er.bTrn && <div style={{ fontSize: 8, color: "#dc2626", marginTop: 1 }}>Must be 15 digits</div>}</div><div style={{ flex: 1 }}><div style={{ fontSize: 9, fontWeight: 600, color: "#334155", marginBottom: 2 }}>Name</div><input value={fm.bNm} onChange={e => set("bNm", e.target.value)} placeholder="Company" style={iS(er.bNm)} /></div></div></Card>
      </div>
      <Card title="Line Items" action={<button onClick={() => setFm(f => ({ ...f, lines: [...f.lines, { ...eLine }] }))} style={{ padding: "3px 8px", borderRadius: 4, border: "1px solid #3b82f6", background: "#eff6ff", color: "#1e40af", fontSize: 9, fontWeight: 600, cursor: "pointer" }}>+ Add</button>}>
        <div className="tbl-wrap">
        <table style={{ width: "100%", borderCollapse: "collapse", minWidth: 550 }}><TH c={["#", "Description", "HSN", "Qty", "Price", "VAT%", "VAT", "Total", ""]} /><tbody>{fm.lines.map((l, i) => <tr key={i} style={{ borderBottom: "1px solid #f1f5f9" }}><td style={{ padding: 3, fontSize: 9, color: "#94a3b8", width: 20, textAlign: "right" }}>{i + 1}</td><td style={{ padding: 3, minWidth: 110 }}><input value={l.d} onChange={e => setL(i, "d", e.target.value)} placeholder="Desc" style={{ ...iS(er[`l${i}d`]), padding: "3px 5px", fontSize: 9 }} /></td><td style={{ padding: 3, width: 55 }}><input value={l.h} onChange={e => setL(i, "h", e.target.value)} placeholder="HSN" style={{ ...iS(), padding: "3px 5px", fontSize: 9 }} /></td><td style={{ padding: 3, width: 40 }}><input type="number" min="1" value={l.q} onChange={e => setL(i, "q", parseInt(e.target.value) || 0)} style={{ ...iS(er[`l${i}q`]), padding: "3px 5px", fontSize: 9, textAlign: "right" }} /></td><td style={{ padding: 3, width: 65 }}><input type="number" min="0" step=".01" value={l.p} onChange={e => setL(i, "p", parseFloat(e.target.value) || 0)} style={{ ...iS(er[`l${i}p`]), padding: "3px 5px", fontSize: 9, textAlign: "right" }} /></td><td style={{ padding: 3, width: 42 }}><select value={l.vr} onChange={e => setL(i, "vr", parseFloat(e.target.value))} style={{ ...iS(), padding: "3px", fontSize: 9, cursor: "pointer" }}><option value={5}>5%</option><option value={0}>0%</option></select></td><td style={{ padding: 3, fontSize: 9, color: "#64748b", textAlign: "right", fontFamily: MF, width: 55 }}>{fmt(lv(l))}</td><td style={{ padding: 3, fontSize: 9, fontWeight: 600, textAlign: "right", fontFamily: MF, width: 65 }}>{fmt(lt(l))}</td><td style={{ padding: 3, width: 18 }}>{fm.lines.length > 1 && <button onClick={() => setFm(f => ({ ...f, lines: f.lines.filter((_, j) => j !== i) }))} style={{ background: "none", border: "none", cursor: "pointer", padding: 0 }}><I n="x" s={9} c="#ef4444" /></button>}</td></tr>)}</tbody></table>
        </div>
        <div style={{ display: "flex", justifyContent: "flex-end", marginTop: 8 }}><div style={{ width: 200, padding: 8, background: "#f8fafc", borderRadius: 5 }}>{[["Subtotal", sub], ["VAT", tvat]].map(([l, v]) => <div key={l} style={{ display: "flex", justifyContent: "space-between", padding: "1px 0", fontSize: 10, color: "#64748b" }}><span>{l}</span><span style={{ fontFamily: MF }}>{fmt(v)}</span></div>)}<div style={{ display: "flex", justifyContent: "space-between", padding: "4px 0 0", marginTop: 3, borderTop: "2px solid #e2e8f0", fontSize: 12, fontWeight: 700 }}><span>Total ({fm.cur})</span><span style={{ fontFamily: MF }}>{fmt(gt)}</span></div></div></div>
      </Card>
      <div style={{ display: "flex", justifyContent: "flex-end", gap: 6, flexWrap: "wrap" }}>{Object.keys(er).length > 0 && <div style={{ flex: 1, padding: "5px 8px", background: "#fef2f2", borderRadius: 5, fontSize: 9, color: "#991b1b", display: "flex", alignItems: "center", gap: 3 }}><I n="exception" s={11} c="#ef4444" />{Object.keys(er).length} error(s)</div>}<button onClick={() => nav("invoices")} style={{ padding: "6px 14px", borderRadius: 5, border: "1px solid #e2e8f0", background: "#fff", fontSize: 10, fontWeight: 600, cursor: "pointer" }}>Cancel</button><button onClick={handleSubmit} disabled={busy} style={{ padding: "6px 16px", borderRadius: 5, border: "none", background: busy ? "#94a3b8" : "#3b82f6", color: "#fff", fontSize: 10, fontWeight: 600, cursor: busy ? "default" : "pointer", display: "flex", alignItems: "center", gap: 4 }}>{busy ? <><Spin sz={10} /> Creating</> : <><I n="check" s={11} c="#fff" /> Create Invoice</>}</button></div>
    </div>
  );
};

// ═══ P8: COMPLIANCE (static, no API needed) ═══
const P8 = () => {
  const [tab, setTab] = useState("timeline");
  const checks = [["ASP Appointed", "done"], ["Peppol Certified", "done"], ["PINT AE Ready", "done"], ["ERP Integrated", "done"], ["Digital Signature", "done"], ["Data Residency", "done"], ["TDD Reporting", "done"], ["5yr Archive", "done"]];
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
      <div style={{ display: "flex", gap: 2, background: "#f8fafc", padding: 2, borderRadius: 6, border: "1px solid #e2e8f0" }}>{[["timeline", "Timeline"], ["rules", "Rules"], ["penalties", "Penalties"], ["asp", "ASP Config"]].map(([id, l]) => <button key={id} onClick={() => setTab(id)} style={{ padding: "6px 14px", borderRadius: 4, border: "none", background: tab === id ? "#0f172a" : "transparent", color: tab === id ? "#fff" : "#64748b", fontSize: 10, fontWeight: 600, cursor: "pointer", flex: 1 }}>{l}</button>)}</div>
      {tab === "timeline" && <div style={{ display: "flex", gap: 10 }}><Card title="Phases" style={{ flex: 1 }}><div style={{ paddingLeft: 16, position: "relative" }}><div style={{ position: "absolute", left: 5, top: 0, bottom: 0, width: 2, background: "#e2e8f0" }} />{TL.map((t, i) => <div key={i} style={{ position: "relative", paddingBottom: i < TL.length - 1 ? 14 : 0, paddingLeft: 12 }}><div style={{ position: "absolute", left: -14, top: 2, width: 8, height: 8, borderRadius: "50%", background: i < 2 ? "#3b82f6" : "#e2e8f0", border: `2px solid ${i < 2 ? "#3b82f6" : "#cbd5e1"}` }} /><div style={{ fontSize: 11, fontWeight: 600 }}>{t.d}</div><div style={{ fontSize: 10, color: "#64748b" }}>{t.e}</div></div>)}</div></Card><Card title="Checklist" style={{ flex: 1 }}>{checks.map(([nm, st]) => <div key={nm} style={{ display: "flex", alignItems: "center", gap: 6, padding: "4px 0", borderBottom: "1px solid #f8fafc" }}><I n="check" s={12} c="#10b981" /><span style={{ flex: 1, fontSize: 11 }}>{nm}</span><span style={{ fontSize: 8, fontWeight: 600, padding: "2px 5px", borderRadius: 3, background: "#ecfdf5", color: "#065f46" }}>Done</span></div>)}<div style={{ marginTop: 8, padding: 6, background: "#ecfdf5", borderRadius: 5, fontSize: 10, color: "#065f46", fontWeight: 600 }}>100% Complete — All 8 ready</div></Card></div>}
      {tab === "rules" && <Card title="PINT AE Validation Rules"><table style={{ width: "100%", borderCollapse: "collapse" }}><TH c={["ID", "Name", "Category", "Severity"]} /><tbody>{RULES.map(r => <tr key={r.id} style={{ borderBottom: "1px solid #f1f5f9" }}><td style={{ padding: "5px 7px", fontSize: 9, fontFamily: MF, color: "#3b82f6" }}>{r.id}</td><td style={{ padding: "5px 7px", fontSize: 10, fontWeight: 600 }}>{r.nm}</td><td style={{ padding: "5px 7px" }}><span style={{ fontSize: 8, padding: "1px 4px", borderRadius: 3, background: r.cat === "FTA" ? "#fef3c7" : r.cat === "PINT" ? "#eff6ff" : "#f5f3ff", color: r.cat === "FTA" ? "#92400e" : r.cat === "PINT" ? "#1e40af" : "#5b21b6", fontWeight: 600 }}>{r.cat}</span></td><td style={{ padding: "5px 7px" }}><SevB s={r.sev} /></td></tr>)}</tbody></table></Card>}
      {tab === "penalties" && <Card title="Cabinet Decision 106/2025"><table style={{ width: "100%", borderCollapse: "collapse" }}><thead><tr style={{ background: "#fef2f2" }}>{["Violation", "Penalty (AED)"].map(h => <th key={h} style={{ padding: "6px 7px", textAlign: "left", fontSize: 8, fontWeight: 600, color: "#991b1b", textTransform: "uppercase", borderBottom: "1px solid #fecaca" }}>{h}</th>)}</tr></thead><tbody>{PEN.map((p, i) => <tr key={i} style={{ borderBottom: "1px solid #f1f5f9" }}><td style={{ padding: "6px 7px", fontSize: 11 }}>{p.v}</td><td style={{ padding: "6px 7px", fontSize: 11, fontWeight: 600, color: "#dc2626", fontFamily: MF }}>{p.p}</td></tr>)}</tbody></table></Card>}
      {tab === "asp" && <Card title="ASP Configuration"><div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>{[["ASP", "Aarama Ventures"], ["Authority", "MOFAIC UAE"], ["Protocol", "AS4 (ebMS3)"], ["Model", "DCTCE 5-Corner"], ["Format", "UBL 2.1 XML"], ["FTA", "einvoicing.tax.gov.ae"], ["Residency", "UAE (Required)"], ["Archive", "5yr VAT / 7yr CT"]].map(([k, v]) => <div key={k} style={{ padding: 8, background: "#f8fafc", borderRadius: 5 }}><div style={{ fontSize: 8, color: "#94a3b8", textTransform: "uppercase" }}>{k}</div><div style={{ fontSize: 11, fontWeight: 600, marginTop: 1 }}>{v}</div></div>)}</div></Card>}
    </div>
  );
};

// ═══ APP SHELL ═══
export default function App() {
  const [pg, setPg] = useState("dashboard");
  const [sel, setSel] = useState(null);
  const [live, setLive] = useState(false);
  const [inv, setInv] = useState([]);
  const [loading, setLoading] = useState(true);
  const [dv, setDv] = useState([]);
  const [menuOpen, setMenuOpen] = useState(false);

  // Responsive hook
  const [mob, setMob] = useState(false);
  useEffect(() => {
    const check = () => setMob(window.innerWidth < 768);
    check();
    window.addEventListener("resize", check);
    return () => window.removeEventListener("resize", check);
  }, []);

  const nav = (p, d) => { setPg(p); if (d) setSel(d); setMenuOpen(false); };

  // Generate daily volume chart data
  const makeDV = (invoices) => {
    const r = rng(99);
    return Array.from({ length: 30 }, (_, i) => {
      const d = new Date(2026, 1, 15 - (29 - i));
      return { dt: `${d.getMonth() + 1}/${d.getDate()}`, inv: Math.floor(r() * 30 + 25), exc: Math.floor(r() * 8 + 2) };
    });
  };

  const loadData = useCallback(async () => {
    try {
      const r = await api.get("/invoices?page_size=100");
      if (r.items && r.items.length > 0) {
        // Fetch full details for each invoice to get lines + validation
        const detailed = [];
        for (const item of r.items.slice(0, 50)) {
          try {
            const d = await api.get(`/invoices/${item.id}`);
            detailed.push(apiToInv(d));
          } catch { detailed.push(apiToInv(item)); }
        }
        setInv(detailed);
        setDv(makeDV(detailed));
        setLive(true);
      } else { throw new Error("empty"); }
    } catch {
      const synthetic = mkSynthetic();
      setInv(synthetic);
      setDv(makeDV(synthetic));
      setLive(false);
    }
    setLoading(false);
  }, []);

  useEffect(() => { loadData(); }, [loadData]);

  const onRefresh = () => { loadData(); };

  const NI = [{ id: "dashboard", l: "Overview", ic: "dashboard" }, { id: "invoices", l: "Invoices", ic: "invoice" }, { id: "submit", l: "Submit", ic: "check" }, { id: "exceptions", l: "Exceptions", ic: "exception" }, { id: "analytics", l: "Analytics", ic: "analytics" }, { id: "vendors", l: "Vendors", ic: "vendor" }, { id: "audit", l: "Audit Trail", ic: "audit" }, { id: "compliance", l: "Compliance", ic: "shield" }];
  const PT = { dashboard: "Dashboard", invoices: "Invoices", detail: "Invoice " + (sel?.id || ""), submit: "Submit Invoice", exceptions: "Exception Queue", analytics: "Analytics", vendors: "Vendor Directory", audit: "Audit Trail", compliance: "Compliance" };

  const exc = inv.filter(i => i.st === "EXCEPTION");
  const acc = inv.filter(i => i.st === "ACCEPTED").length;
  const sd = STS.map(s => ({ l: s, v: inv.filter(i => i.st === s).length, c: (SC[s] || SC.RECEIVED).d }));
  const tv = inv.reduce((a, b) => a + b.tot, 0);

  if (loading) return (
    <div style={{ display: "flex", alignItems: "center", justifyContent: "center", minHeight: "100vh", background: "#0f172a", fontFamily: "-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif" }}>
      <div style={{ textAlign: "center" }}><Spin sz={28} /><div style={{ color: "#94a3b8", fontSize: 12, marginTop: 12 }}>Connecting to API...</div></div>
    </div>
  );

  return (
    <div style={{ display: "flex", minHeight: "100vh", background: "#f1f5f9", fontFamily: "-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif" }}>
      <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;700&display=swap" rel="stylesheet" />
      <style>{`@keyframes spin{to{transform:rotate(360deg)}}
.tbl-wrap{overflow-x:auto;-webkit-overflow-scrolling:touch}
.kpi-row{display:flex;gap:10px}
.card-row{display:flex;gap:10px}
.detail-row{display:flex;gap:10px}
@media(max-width:767px){
  .kpi-row{flex-wrap:wrap}.kpi-row>div{min-width:calc(50% - 6px)}
  .card-row{flex-direction:column}
  .detail-row{flex-direction:column}
}
`}</style>
      {/* Mobile overlay */}
      {mob && menuOpen && <div onClick={() => setMenuOpen(false)} style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,.5)", zIndex: 40 }} />}
      {/* Sidebar */}
      <div style={{ width: mob ? 220 : 190, background: "#0f172a", padding: "18px 0", display: "flex", flexDirection: "column", flexShrink: 0, ...(mob ? { position: "fixed", top: 0, left: 0, bottom: 0, zIndex: 50, transform: menuOpen ? "translateX(0)" : "translateX(-100%)", transition: "transform .25s ease" } : {}) }}>
        <div style={{ padding: "0 14px 16px", borderBottom: "1px solid #1e293b" }}><div style={{ fontSize: 15, fontWeight: 800, color: "#fff", letterSpacing: -.5 }}>AARAMA</div><div style={{ fontSize: 8, color: "#64748b", textTransform: "uppercase", letterSpacing: 1.5, marginTop: 1 }}>E-Invoicing &middot; UAE</div></div>
        <nav style={{ padding: "8px 6px", display: "flex", flexDirection: "column", gap: 1, flex: 1 }}>
          {NI.map(item => {
            const isA = pg === item.id || (item.id === "invoices" && pg === "detail"); const exC = item.id === "exceptions" ? exc.length : 0;
            return (<button key={item.id} onClick={() => nav(item.id)} style={{ display: "flex", alignItems: "center", gap: 7, padding: "7px 9px", borderRadius: 6, border: "none", background: isA ? "#1e293b" : "transparent", color: isA ? "#fff" : "#94a3b8", fontSize: 11, fontWeight: isA ? 600 : 400, cursor: "pointer", width: "100%", textAlign: "left", position: "relative" }}><I n={item.ic} s={13} c={isA ? "#3b82f6" : "#64748b"} />{item.l}{exC > 0 && <span style={{ position: "absolute", right: 8, width: 16, height: 16, borderRadius: "50%", background: "#f59e0b", color: "#fff", fontSize: 8, fontWeight: 700, display: "flex", alignItems: "center", justifyContent: "center" }}>{exC}</span>}</button>);
          })}
        </nav>
        <div style={{ padding: "10px 14px", borderTop: "1px solid #1e293b" }}><div style={{ fontSize: 9, color: "#475569" }}>Aarama Ventures LLP</div><div style={{ fontSize: 8, color: "#334155", marginTop: 1, fontFamily: MF }}>TRN: 100234567890003</div><div style={{ fontSize: 8, color: "#334155", marginTop: 1 }}>ASP: Aarama Ventures</div></div>
      </div>
      <div style={{ flex: 1, display: "flex", flexDirection: "column", minWidth: 0 }}>
        <header style={{ background: "#fff", borderBottom: "1px solid #e2e8f0", padding: mob ? "8px 12px" : "10px 20px", display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            {mob && <button onClick={() => setMenuOpen(!menuOpen)} style={{ background: "none", border: "none", cursor: "pointer", padding: 4, display: "flex", flexDirection: "column", gap: 3 }}><span style={{ width: 18, height: 2, background: "#0f172a", borderRadius: 1, display: "block" }} /><span style={{ width: 18, height: 2, background: "#0f172a", borderRadius: 1, display: "block" }} /><span style={{ width: 18, height: 2, background: "#0f172a", borderRadius: 1, display: "block" }} /></button>}
            <h1 style={{ fontSize: mob ? 13 : 15, fontWeight: 700, color: "#0f172a", margin: 0 }}>{PT[pg] || "Dashboard"}</h1>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: mob ? 6 : 10, flexShrink: 0 }}>
            <ConnBadge live={live} />
            <button onClick={onRefresh} style={{ padding: "3px 8px", borderRadius: 4, border: "1px solid #e2e8f0", background: "#fff", fontSize: 9, fontWeight: 600, cursor: "pointer", display: "flex", alignItems: "center", gap: 3 }}><I n="refresh" s={10} c="#64748b" />{mob ? "" : "Refresh"}</button>
            {!mob && <span style={{ padding: "2px 8px", borderRadius: 5, background: "#eff6ff", color: "#1e40af", fontSize: 9, fontWeight: 600 }}>PINT AE v1.0</span>}
            <div style={{ width: 26, height: 26, borderRadius: "50%", background: "#3b82f6", display: "flex", alignItems: "center", justifyContent: "center", color: "#fff", fontSize: 9, fontWeight: 700 }}>MF</div>
          </div>
        </header>
        <main style={{ flex: 1, padding: mob ? 10 : 16, overflow: "auto" }}>
          {pg === "dashboard" && <P1 inv={inv} nav={nav} dv={dv} />}
          {pg === "invoices" && <P2 inv={inv} nav={nav} />}
          {pg === "detail" && <P3 inv={sel} back={() => nav("invoices")} live={live} onRefresh={onRefresh} />}
          {pg === "submit" && <P9 nav={nav} live={live} onRefresh={onRefresh} />}
          {pg === "exceptions" && <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            <div className="kpi-row"><KPI l="Exceptions" v={exc.length} c="#f59e0b" /><KPI l="Rejected" v={inv.filter(i => i.st === "REJECTED").length} c="#ef4444" /><KPI l="Penalty Est" v={(exc.length * 100).toLocaleString()} sub="AED/mo" c="#dc2626" /></div>
            <div className="tbl-wrap" style={{ background: "#fff", borderRadius: 8, border: "1px solid #e2e8f0" }}><table style={{ width: "100%", borderCollapse: "collapse", minWidth: 500 }}><thead><tr style={{ background: "#fef2f2" }}>{["Invoice", "Vendor", "Amount", "Status", "Failed Rules"].map(h => <th key={h} style={{ padding: "6px 7px", textAlign: "left", fontSize: 8, fontWeight: 600, color: "#991b1b", textTransform: "uppercase", borderBottom: "1px solid #fecaca" }}>{h}</th>)}</tr></thead><tbody>{inv.filter(i => i.st === "EXCEPTION" || i.st === "REJECTED").map(i => <tr key={i.id} onClick={() => nav("detail", i)} style={{ cursor: "pointer", borderBottom: "1px solid #f1f5f9" }}><td style={{ padding: "6px 7px", fontSize: 10, fontWeight: 600, fontFamily: MF }}>{i.id}</td><td style={{ padding: "6px 7px", fontSize: 10 }}>{i.v.nm}</td><td style={{ padding: "6px 7px", fontSize: 10, fontFamily: MF }}>{fmt(i.tot)}</td><td style={{ padding: "6px 7px" }}><Badge s={i.st} sm /></td><td style={{ padding: "6px 7px", fontSize: 8, color: "#dc2626" }}>{i.vals.filter(v => !v.ok).map(r => r.id).join(", ") || "—"}</td></tr>)}</tbody></table></div>
          </div>}
          {pg === "analytics" && <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            <div className="kpi-row"><KPI l="Total Value" v={Math.round(tv).toLocaleString()} sub="AED" c="#3b82f6" /><KPI l="Avg Invoice" v={inv.length ? Math.round(tv / inv.length).toLocaleString() : "0"} sub="AED" c="#10b981" /><KPI l="Vendors" v={new Set(inv.map(i => i.v.nm)).size} c="#8b5cf6" /><KPI l="First-Pass" v={inv.length ? `${Math.round(acc / inv.length * 100)}%` : "0%"} c="#10b981" /></div>
            <div className="card-row">
              <Card title="Status" style={{ flex: 1 }}><div style={{ display: "flex", alignItems: "center", gap: 14 }}><Donut data={sd.filter(d => d.v > 0).map(d => ({ v: d.v, c: d.c }))} /><div>{sd.filter(d => d.v > 0).map(d => <div key={d.l} style={{ display: "flex", alignItems: "center", gap: 4, padding: "1px 0" }}><span style={{ width: 7, height: 7, borderRadius: 2, background: d.c }} /><span style={{ fontSize: 10, color: "#64748b", width: 65 }}>{d.l}</span><span style={{ fontSize: 10, fontWeight: 700, fontFamily: MF }}>{d.v}</span></div>)}</div></div></Card>
              <Card title="Top Vendors" style={{ flex: 1 }}>{(() => { const vv = {}; inv.forEach(i => { vv[i.v.nm] = (vv[i.v.nm] || 0) + 1; }); return Object.entries(vv).sort((a, b) => b[1] - a[1]).slice(0, 5).map(([nm, ct], i) => <div key={nm} style={{ display: "flex", alignItems: "center", gap: 5, padding: "4px 0", borderBottom: "1px solid #f8fafc" }}><span style={{ width: 16, height: 16, borderRadius: "50%", background: "#f1f5f9", display: "flex", alignItems: "center", justifyContent: "center", fontSize: 8, fontWeight: 700, color: "#64748b" }}>{i + 1}</span><span style={{ flex: 1, fontSize: 10 }}>{nm}</span><span style={{ fontSize: 10, fontWeight: 700, fontFamily: MF }}>{ct}</span></div>); })()}</Card>
            </div>
          </div>}
          {pg === "vendors" && <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            <div className="tbl-wrap" style={{ background: "#fff", borderRadius: 8, border: "1px solid #e2e8f0" }}><table style={{ width: "100%", borderCollapse: "collapse", minWidth: 500 }}><TH c={["Vendor", "Invoices", "Total Value", "Pass Rate"]} /><tbody>{(() => { const m = {}; inv.forEach(i => { if (!m[i.v.nm]) m[i.v.nm] = { nm: i.v.nm, ic: 0, tv: 0, ac: 0 }; m[i.v.nm].ic++; m[i.v.nm].tv += i.tot; if (i.st === "ACCEPTED") m[i.v.nm].ac++; }); return Object.values(m).sort((a, b) => b.ic - a.ic).map(v => <tr key={v.nm} style={{ borderBottom: "1px solid #f1f5f9" }}><td style={{ padding: "6px 7px", fontSize: 10, fontWeight: 600 }}>{v.nm}</td><td style={{ padding: "6px 7px", fontSize: 10, fontFamily: MF }}>{v.ic}</td><td style={{ padding: "6px 7px", fontSize: 10, fontFamily: MF }}>{Math.round(v.tv).toLocaleString()}</td><td style={{ padding: "6px 7px", fontSize: 10, fontWeight: 600, color: v.ic ? (v.ac / v.ic > .7 ? "#10b981" : "#f59e0b") : "#94a3b8" }}>{v.ic ? Math.round(v.ac / v.ic * 100) : 0}%</td></tr>); })()}</tbody></table></div>
          </div>}
          {pg === "audit" && <Card title="Recent Activity"><div style={{ fontSize: 10, color: "#94a3b8", padding: 8 }}>Audit trail loads from API when connected. {inv.slice(0, 10).map((iv, i) => <div key={iv.id + i} style={{ display: "flex", gap: 6, padding: "4px 0", borderBottom: "1px solid #f8fafc" }}><span style={{ fontSize: 9, fontFamily: MF, color: "#94a3b8", width: 100 }}>{iv.dt}</span><Badge s={iv.st} sm /><span style={{ fontSize: 10, fontFamily: MF }}>{iv.id}</span><span style={{ flex: 1, fontSize: 10, color: "#64748b" }}>{iv.v.nm}</span></div>)}</div></Card>}
          {pg === "compliance" && <P8 />}
        </main>
      </div>
    </div>
  );
}
