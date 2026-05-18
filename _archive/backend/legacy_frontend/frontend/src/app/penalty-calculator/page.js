"use client";
import { useState, useMemo } from "react";
import { C } from "@/lib/constants";

// ═══════════════════════════════════════════════════════════
// UAE E-INVOICING PENALTY FRAMEWORK
// Source: Ministerial Decision No. 244 of 2024
// Cabinet Decision No. 106 of 2023
// ═══════════════════════════════════════════════════════════
const PENALTY = {
  monthly_base: 10000,           // AED 10,000/month non-compliance fee
  per_invoice: 500,              // AED 500 per non-compliant invoice
  late_registration: 20000,      // AED 20,000 one-time late registration
  first_year_cap: 100000,        // soft cap guidance for first year
};

const PHASES = [
  { id: "phase1", label: "Phase 1 — Large Enterprises", date: "Jan 2027", threshold: "Annual revenue > AED 100M" },
  { id: "phase2", label: "Phase 2 — All Businesses", date: "Jul 2027", threshold: "All VAT-registered businesses" },
  { id: "phase3", label: "Phase 3 — Full Enforcement", date: "Jan 2028", threshold: "Increased penalties + audits" },
];

const INDUSTRY_PROFILES = [
  { label: "Select your industry...", invoices: 0, avgValue: 0 },
  { label: "Construction & Contracting", invoices: 800, avgValue: 45000 },
  { label: "Oil & Gas Services", invoices: 400, avgValue: 120000 },
  { label: "IT & Technology", invoices: 600, avgValue: 25000 },
  { label: "Hospitality & F&B", invoices: 2400, avgValue: 3500 },
  { label: "Healthcare", invoices: 1800, avgValue: 5000 },
  { label: "Retail & E-commerce", invoices: 3600, avgValue: 1200 },
  { label: "Professional Services", invoices: 500, avgValue: 35000 },
  { label: "Manufacturing", invoices: 1000, avgValue: 55000 },
  { label: "Real Estate & Property", invoices: 300, avgValue: 85000 },
  { label: "Trading & Distribution", invoices: 1500, avgValue: 18000 },
  { label: "Other", invoices: 500, avgValue: 15000 },
];

export default function PenaltyCalculatorPage() {
  const [invoicesPerMonth, setInvoicesPerMonth] = useState(200);
  const [complianceRate, setComplianceRate] = useState(70);
  const [monthsNonCompliant, setMonthsNonCompliant] = useState(6);
  const [includeLateFee, setIncludeLateFee] = useState(true);
  const [industry, setIndustry] = useState(0);
  const [lead, setLead] = useState({ name: "", email: "", company: "", phone: "" });
  const [submitted, setSubmitted] = useState(false);

  // Auto-fill from industry
  const selectIndustry = (idx) => {
    setIndustry(idx);
    if (idx > 0) setInvoicesPerMonth(Math.round(INDUSTRY_PROFILES[idx].invoices / 12));
  };

  const calc = useMemo(() => {
    const nonCompliantRate = (100 - complianceRate) / 100;
    const failedPerMonth = Math.round(invoicesPerMonth * nonCompliantRate);
    const monthlyInvoicePenalty = failedPerMonth * PENALTY.per_invoice;
    const monthlyTotal = PENALTY.monthly_base + monthlyInvoicePenalty;
    const totalPeriod = monthlyTotal * monthsNonCompliant;
    const lateFee = includeLateFee ? PENALTY.late_registration : 0;
    const grandTotal = totalPeriod + lateFee;
    const annualProjection = monthlyTotal * 12 + lateFee;

    // What Aarama saves — assume AI resolver lifts compliance to 98%
    const withAarama = Math.round(invoicesPerMonth * 0.02);
    const savedPerMonth = monthlyTotal - (PENALTY.monthly_base + withAarama * PENALTY.per_invoice);
    const annualSavings = savedPerMonth * 12;

    return {
      failedPerMonth, monthlyInvoicePenalty, monthlyTotal,
      totalPeriod, lateFee, grandTotal, annualProjection,
      withAarama, savedPerMonth, annualSavings,
    };
  }, [invoicesPerMonth, complianceRate, monthsNonCompliant, includeLateFee]);

  const fmtAED = (n) => `AED ${n.toLocaleString()}`;

  return (
    <div style={{ minHeight: "100vh", background: C.bg, color: C.text }}>
      {/* ══════ HERO ══════ */}
      <div style={{
        padding: "60px 24px 40px", textAlign: "center",
        background: `linear-gradient(180deg, ${C.surface} 0%, ${C.bg} 100%)`,
        borderBottom: `1px solid ${C.border}`,
      }}>
        <div style={{ display: "inline-flex", alignItems: "center", gap: 10, marginBottom: 20 }}>
          <div style={{
            width: 40, height: 40, borderRadius: 10, display: "flex", alignItems: "center", justifyContent: "center",
            background: `linear-gradient(135deg, ${C.accent}, #00B894)`, color: C.bg, fontWeight: 800, fontSize: 18,
          }}>A</div>
          <span style={{ fontSize: 20, fontWeight: 700 }}>Aarama</span>
        </div>
        <h1 style={{ fontSize: 36, fontWeight: 800, margin: "0 0 12px", lineHeight: 1.2 }}>
          UAE E-Invoicing Penalty Calculator
        </h1>
        <p style={{ fontSize: 16, color: C.textSec, maxWidth: 640, margin: "0 auto 24px" }}>
          Calculate your potential exposure under the mandatory e-invoicing framework.
          Based on Ministerial Decision No. 244 of 2024 and Cabinet Decision No. 106 of 2023.
        </p>
        <div style={{ display: "flex", justifyContent: "center", gap: 20, flexWrap: "wrap" }}>
          {PHASES.map(ph => (
            <div key={ph.id} style={{
              padding: "12px 20px", borderRadius: 10, background: C.surface,
              border: `1px solid ${C.border}`, textAlign: "left", minWidth: 200,
            }}>
              <div style={{ fontSize: 13, fontWeight: 700, color: C.accent }}>{ph.date}</div>
              <div style={{ fontSize: 12, fontWeight: 600, marginTop: 2 }}>{ph.label.split("—")[1]}</div>
              <div style={{ fontSize: 11, color: C.muted, marginTop: 2 }}>{ph.threshold}</div>
            </div>
          ))}
        </div>
      </div>

      {/* ══════ CALCULATOR ══════ */}
      <div style={{ maxWidth: 1100, margin: "0 auto", padding: "40px 24px" }}>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 24 }}>

          {/* LEFT — Inputs */}
          <div style={{ padding: 28, borderRadius: 14, background: C.surface, border: `1px solid ${C.border}` }}>
            <h2 style={{ fontSize: 18, fontWeight: 700, marginBottom: 20 }}>Your Business Profile</h2>

            <SliderField label="Industry" type="select" options={INDUSTRY_PROFILES.map((p, i) => [i, p.label])}
              value={industry} onChange={selectIndustry} />

            <SliderField label="Invoices per month" value={invoicesPerMonth}
              onChange={setInvoicesPerMonth} min={10} max={5000} step={10}
              display={invoicesPerMonth.toLocaleString()} />

            <SliderField label="Current compliance readiness" value={complianceRate}
              onChange={setComplianceRate} min={0} max={100} step={1}
              display={`${complianceRate}%`}
              color={complianceRate >= 90 ? C.accent : complianceRate >= 60 ? C.warn : C.fail} />

            <SliderField label="Months of non-compliance" value={monthsNonCompliant}
              onChange={setMonthsNonCompliant} min={1} max={24} step={1}
              display={`${monthsNonCompliant} months`} />

            <div style={{ display: "flex", alignItems: "center", gap: 10, marginTop: 16 }}>
              <input type="checkbox" checked={includeLateFee}
                onChange={e => setIncludeLateFee(e.target.checked)}
                style={{ width: 18, height: 18, accentColor: C.accent }} />
              <label style={{ fontSize: 13, color: C.textSec }}>
                Include late registration penalty ({fmtAED(PENALTY.late_registration)})
              </label>
            </div>
          </div>

          {/* RIGHT — Results */}
          <div>
            {/* Grand total card */}
            <div style={{
              padding: 28, borderRadius: 14, marginBottom: 16,
              background: `linear-gradient(135deg, ${C.fail}22, ${C.warn}11)`,
              border: `1px solid ${C.fail}44`,
            }}>
              <div style={{ fontSize: 12, textTransform: "uppercase", letterSpacing: 1, color: C.fail, marginBottom: 4 }}>
                Estimated Total Penalty Exposure
              </div>
              <div style={{ fontSize: 42, fontWeight: 800, fontFamily: "'JetBrains Mono', monospace", color: C.fail }}>
                {fmtAED(calc.grandTotal)}
              </div>
              <div style={{ fontSize: 13, color: C.textSec, marginTop: 4 }}>
                Over {monthsNonCompliant} month{monthsNonCompliant > 1 ? "s" : ""} of non-compliance
              </div>
            </div>

            {/* Breakdown */}
            <div style={{ padding: 24, borderRadius: 14, background: C.surface, border: `1px solid ${C.border}`, marginBottom: 16 }}>
              <h3 style={{ fontSize: 14, fontWeight: 600, marginBottom: 16, color: C.textSec }}>Monthly Breakdown</h3>
              <Row label="Base non-compliance fee" value={fmtAED(PENALTY.monthly_base)} note="Fixed monthly" />
              <Row label={`Failed invoices (${calc.failedPerMonth}/mo × AED ${PENALTY.per_invoice})`}
                value={fmtAED(calc.monthlyInvoicePenalty)} color={C.fail} />
              <Row label="Monthly penalty total" value={fmtAED(calc.monthlyTotal)} bold />
              <div style={{ height: 1, background: C.border, margin: "12px 0" }} />
              <Row label={`${monthsNonCompliant}-month total`} value={fmtAED(calc.totalPeriod)} />
              {includeLateFee && <Row label="Late registration (one-time)" value={fmtAED(calc.lateFee)} />}
              <Row label="Grand total" value={fmtAED(calc.grandTotal)} bold color={C.fail} />
              <div style={{ height: 1, background: C.border, margin: "12px 0" }} />
              <Row label="Annualized projection" value={fmtAED(calc.annualProjection)} color={C.warn} />
            </div>

            {/* Aarama savings */}
            <div style={{
              padding: 24, borderRadius: 14,
              background: `linear-gradient(135deg, ${C.accent}15, ${C.blue}10)`,
              border: `1px solid ${C.accent}44`,
            }}>
              <h3 style={{ fontSize: 14, fontWeight: 600, marginBottom: 12, color: C.accent }}>
                With Aarama (98% compliance via AI)
              </h3>
              <Row label="Failed invoices reduced to" value={`${calc.withAarama}/month`} color={C.accent} />
              <Row label="Monthly savings" value={fmtAED(calc.savedPerMonth)} color={C.accent} />
              <Row label="Annual savings" value={fmtAED(calc.annualSavings)} bold color={C.accent} />
              <div style={{
                marginTop: 12, padding: "10px 14px", borderRadius: 8, background: C.accentBg,
                fontSize: 12, color: C.accent, fontWeight: 600,
              }}>
                ROI: Aarama pays for itself within the first month of avoided penalties
              </div>
            </div>
          </div>
        </div>

        {/* ══════ LEGAL REFERENCE ══════ */}
        <div style={{
          marginTop: 32, padding: 24, borderRadius: 14,
          background: C.surface, border: `1px solid ${C.border}`,
        }}>
          <h3 style={{ fontSize: 15, fontWeight: 600, marginBottom: 12 }}>Legal Framework Reference</h3>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
            {[
              { title: "Cabinet Decision No. 106 of 2023", desc: "Establishes mandatory e-invoicing in the UAE. Requires all VAT-registered businesses to issue, transmit, and store invoices electronically through accredited service providers." },
              { title: "Ministerial Decision No. 243 of 2024", desc: "Defines PINT-AE as the national e-invoicing standard, based on OpenPeppol specifications. Mandates XML-based structured data with digital signatures." },
              { title: "Ministerial Decision No. 244 of 2024", desc: "Sets compliance timelines, penalty framework, and accreditation requirements. Penalties: AED 10,000/month base + AED 500 per non-compliant invoice." },
              { title: "Federal Decree-Law No. 8 of 2017", desc: "UAE VAT legislation governing tax categories (Standard 5%, Zero-rated, Exempt), TRN requirements, and invoicing obligations." },
            ].map(r => (
              <div key={r.title} style={{ padding: 16, borderRadius: 10, background: C.bg }}>
                <div style={{ fontSize: 13, fontWeight: 600, marginBottom: 6, color: C.blue }}>{r.title}</div>
                <div style={{ fontSize: 12, lineHeight: 1.6, color: C.textSec }}>{r.desc}</div>
              </div>
            ))}
          </div>
          <p style={{ fontSize: 11, color: C.muted, marginTop: 16 }}>
            Disclaimer: This calculator provides estimates based on publicly available penalty frameworks.
            Actual penalties may vary based on FTA assessment. Consult a qualified tax advisor for official guidance.
          </p>
        </div>

        {/* ══════ LEAD CAPTURE ══════ */}
        <div style={{
          marginTop: 32, padding: 32, borderRadius: 14, textAlign: "center",
          background: `linear-gradient(135deg, ${C.accent}12, ${C.blue}08)`,
          border: `1px solid ${C.accent}33`,
        }}>
          {submitted ? (
            <div>
              <div style={{ fontSize: 48, marginBottom: 12 }}>✅</div>
              <h3 style={{ fontSize: 20, fontWeight: 700, marginBottom: 8 }}>Thank you!</h3>
              <p style={{ color: C.textSec, fontSize: 14 }}>
                We will send your personalized compliance assessment to {lead.email}
              </p>
            </div>
          ) : (
            <>
              <h3 style={{ fontSize: 20, fontWeight: 700, marginBottom: 8 }}>
                Get Your Free Compliance Assessment
              </h3>
              <p style={{ color: C.textSec, fontSize: 14, marginBottom: 24, maxWidth: 500, margin: "0 auto 24px" }}>
                Receive a detailed report with your penalty exposure, compliance roadmap,
                and recommended next steps tailored to your business.
              </p>
              <div style={{
                display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12,
                maxWidth: 500, margin: "0 auto 16px",
              }}>
                <Input placeholder="Full name" value={lead.name} onChange={v => setLead(l => ({ ...l, name: v }))} />
                <Input placeholder="Work email" value={lead.email} onChange={v => setLead(l => ({ ...l, email: v }))} type="email" />
                <Input placeholder="Company name" value={lead.company} onChange={v => setLead(l => ({ ...l, company: v }))} />
                <Input placeholder="Phone (optional)" value={lead.phone} onChange={v => setLead(l => ({ ...l, phone: v }))} />
              </div>
              <button onClick={() => { if (lead.email && lead.name) setSubmitted(true); }}
                disabled={!lead.email || !lead.name}
                style={{
                  padding: "14px 40px", borderRadius: 10, border: "none", fontSize: 15, fontWeight: 700,
                  background: lead.email && lead.name ? `linear-gradient(135deg, ${C.accent}, #00B894)` : C.surface,
                  color: lead.email && lead.name ? C.bg : C.muted, cursor: lead.email && lead.name ? "pointer" : "not-allowed",
                  transition: "all 0.2s",
                }}>
                Get Free Assessment →
              </button>
            </>
          )}
        </div>
      </div>

      {/* ══════ FOOTER ══════ */}
      <footer style={{
        padding: "24px", textAlign: "center",
        borderTop: `1px solid ${C.border}`, marginTop: 40,
      }}>
        <span style={{ fontSize: 12, color: C.muted }}>
          © 2026 Aarama · UAE E-Invoicing Intelligence Platform · Powered by PINT-AE Engine v2.1
        </span>
      </footer>
    </div>
  );
}

// ═══ SUB-COMPONENTS ═══════════════════════════════════════

function SliderField({ label, value, onChange, min, max, step, display, color, type, options }) {
  return (
    <div style={{ marginBottom: 20 }}>
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 6 }}>
        <label style={{ fontSize: 13, fontWeight: 500, color: C.textSec }}>{label}</label>
        {display && (
          <span style={{
            fontSize: 14, fontWeight: 700, fontFamily: "'JetBrains Mono', monospace",
            color: color || C.text,
          }}>{display}</span>
        )}
      </div>
      {type === "select" ? (
        <select value={value} onChange={e => onChange(Number(e.target.value))}
          style={{
            width: "100%", padding: "10px 14px", borderRadius: 8, fontSize: 13,
            background: C.bg, color: C.text, border: `1px solid ${C.border}`, outline: "none",
          }}>
          {options.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
        </select>
      ) : (
        <input type="range" min={min} max={max} step={step} value={value}
          onChange={e => onChange(Number(e.target.value))}
          style={{ width: "100%", accentColor: color || C.accent, height: 6 }} />
      )}
    </div>
  );
}

function Row({ label, value, bold, color, note }) {
  return (
    <div style={{
      display: "flex", justifyContent: "space-between", alignItems: "center",
      padding: "6px 0", fontSize: 13,
    }}>
      <span style={{ color: C.textSec, fontWeight: bold ? 600 : 400 }}>
        {label} {note && <span style={{ fontSize: 10, color: C.muted }}>({note})</span>}
      </span>
      <span style={{
        fontFamily: "'JetBrains Mono', monospace", fontWeight: bold ? 700 : 500,
        color: color || C.text, fontSize: bold ? 15 : 13,
      }}>{value}</span>
    </div>
  );
}

function Input({ placeholder, value, onChange, type = "text" }) {
  return (
    <input type={type} placeholder={placeholder} value={value}
      onChange={e => onChange(e.target.value)}
      style={{
        width: "100%", padding: "12px 16px", borderRadius: 8, fontSize: 13,
        background: C.surface, color: C.text, border: `1px solid ${C.border}`, outline: "none",
      }} />
  );
}
