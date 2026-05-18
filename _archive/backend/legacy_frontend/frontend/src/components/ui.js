"use client";
import { useState, useRef } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { C, NAV_ITEMS } from "@/lib/constants";

// ═══ SIDEBAR ══════════════════════════════════════════════
export function Sidebar() {
  const pathname = usePathname();
  const [collapsed, setCollapsed] = useState(false);
  let t, dir, LangSw;
  try {
    const i18n = require("@/lib/i18n");
    t = i18n.useT();
    dir = i18n.useLang().dir;
    LangSw = i18n.LangSwitcher;
  } catch { t = (k) => k; dir = "ltr"; }

  const borderSide = dir === "rtl" ? "borderLeft" : "borderRight";
  const borderSideTop = dir === "rtl" ? "borderTopLeft" : "borderTopRight";

  return (
    <aside style={{
      width: collapsed ? 64 : 220, background: C.surface, [borderSide]: `1px solid ${C.border}`,
      display: "flex", flexDirection: "column", transition: "width 0.2s", flexShrink: 0,
    }}>
      {/* Logo */}
      <div style={{ padding: "16px 12px", display: "flex", alignItems: "center", gap: 10, borderBottom: `1px solid ${C.border}` }}>
        <div style={{
          width: 36, height: 36, borderRadius: 10, display: "flex", alignItems: "center", justifyContent: "center",
          background: `linear-gradient(135deg, ${C.accent}, #00B894)`, color: C.bg, fontWeight: 800, fontSize: 16, flexShrink: 0,
        }}>A</div>
        {!collapsed && (
          <div>
            <div style={{ fontWeight: 700, fontSize: 15, letterSpacing: -0.5 }}>Aarama</div>
            <div style={{ fontSize: 9, textTransform: "uppercase", letterSpacing: 2, color: C.muted }}>E-Invoicing</div>
          </div>
        )}
      </div>

      {/* Nav items */}
      <nav style={{ flex: 1, padding: "8px 6px", overflowY: "auto" }}>
        {NAV_ITEMS.map(item => {
          const active = item.path === "/" ? pathname === "/" : pathname.startsWith(item.path);
          const label = t ? t(`nav.${item.id}`) : item.label;
          return (
            <Link key={item.id} href={item.path} style={{
              display: "flex", alignItems: "center", gap: 10, padding: collapsed ? "10px 14px" : "8px 12px",
              borderRadius: 8, marginBottom: 2, textDecoration: "none", transition: "all 0.15s",
              background: active ? C.accentBg : "transparent",
              color: active ? C.accent : C.textSec,
              flexDirection: dir === "rtl" ? "row-reverse" : "row",
            }}>
              <span style={{ fontSize: 16, width: 20, textAlign: "center" }}>{item.icon}</span>
              {!collapsed && <span style={{ fontSize: 13, fontWeight: active ? 600 : 400 }}>{label}</span>}
            </Link>
          );
        })}
      </nav>

      {/* Language switcher + collapse */}
      <div style={{ borderTop: `1px solid ${C.border}`, padding: collapsed ? "8px 4px" : "8px 12px", display: "flex", flexDirection: "column", gap: 4 }}>
        {!collapsed && LangSw && <LangSw compact />}
        <button onClick={() => setCollapsed(!collapsed)} style={{
          padding: 8, border: "none", background: "none", color: C.muted,
          cursor: "pointer", fontSize: 14,
        }}>
          {collapsed ? (dir === "rtl" ? "←" : "→") : (dir === "rtl" ? "طي →" : "← Collapse")}
        </button>
      </div>
    </aside>
  );
}

// ═══ BUTTON ═══════════════════════════════════════════════
const BTN_STYLES = {
  primary: { bg: C.accent, color: C.bg },
  danger: { bg: C.fail, color: "#fff" },
  success: { bg: C.green, color: "#fff" },
  outline: { bg: "transparent", color: C.accent, border: `1px solid ${C.accent}` },
  ghost: { bg: "transparent", color: C.textSec },
};

export function Btn({ children, variant = "primary", onClick, busy, disabled, small, style: sx }) {
  const s = BTN_STYLES[variant] || BTN_STYLES.primary;
  return (
    <button onClick={onClick} disabled={busy || disabled} style={{
      padding: small ? "6px 14px" : "10px 20px", borderRadius: 8, fontWeight: 600,
      fontSize: small ? 12 : 13, border: s.border || "none", cursor: busy ? "wait" : "pointer",
      background: busy ? C.surface : s.bg, color: busy ? C.muted : s.color,
      opacity: disabled ? 0.5 : 1, transition: "all 0.15s", ...sx,
    }}>
      {busy ? "⏳" : ""} {children}
    </button>
  );
}

// ═══ MESSAGE BOX ══════════════════════════════════════════
export function Msg({ type = "ok", children }) {
  const map = { ok: { bg: C.greenBg, color: C.green, icon: "✓" }, error: { bg: C.failBg, color: C.fail, icon: "✗" }, warning: { bg: C.warnBg, color: C.warn, icon: "⚠" } };
  const s = map[type] || map.ok;
  return (
    <div style={{ padding: "12px 16px", borderRadius: 10, background: s.bg, color: s.color, fontSize: 13, display: "flex", alignItems: "center", gap: 8 }}>
      <span style={{ fontSize: 16 }}>{s.icon}</span> {children}
    </div>
  );
}

// ═══ DROP ZONE ════════════════════════════════════════════
export function DropZone({ accept, onFile, busy, label = "Drop file here or click to browse" }) {
  const ref = useRef(null);
  const [dragOver, setDragOver] = useState(false);

  const handle = (file) => { if (file && onFile) onFile(file); };
  const onDrop = (e) => { e.preventDefault(); setDragOver(false); handle(e.dataTransfer.files[0]); };

  return (
    <div onClick={() => ref.current?.click()}
      onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
      onDragLeave={() => setDragOver(false)}
      onDrop={onDrop}
      style={{
        border: `2px dashed ${dragOver ? C.accent : C.border}`, borderRadius: 12,
        padding: "40px 20px", textAlign: "center", cursor: busy ? "wait" : "pointer",
        background: dragOver ? C.accentBg : C.surface, transition: "all 0.2s",
      }}>
      <input ref={ref} type="file" accept={accept} hidden onChange={(e) => handle(e.target.files[0])} />
      <div style={{ fontSize: 32, marginBottom: 8, opacity: 0.4 }}>{busy ? "⏳" : "📁"}</div>
      <div style={{ color: C.textSec, fontSize: 13 }}>{busy ? "Processing..." : label}</div>
      {accept && <div style={{ color: C.muted, fontSize: 11, marginTop: 4 }}>{accept}</div>}
    </div>
  );
}

// ═══ KPI CARD ═════════════════════════════════════════════
export function KPICard({ icon, label, value, color, sub }) {
  return (
    <div style={{
      flex: "1 1 180px", padding: 20, borderRadius: 12,
      background: C.surface, border: `1px solid ${C.border}`,
    }}>
      <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 12 }}>
        <span style={{ fontSize: 18 }}>{icon}</span>
        <span style={{ fontSize: 11, fontWeight: 600, textTransform: "uppercase", letterSpacing: 1, color: C.textSec }}>{label}</span>
      </div>
      <div style={{ fontSize: 28, fontWeight: 700, fontFamily: "'JetBrains Mono', monospace", color: color || C.text }}>
        {typeof value === "number" ? value.toLocaleString() : value}
      </div>
      {sub && <div style={{ marginTop: 8, fontSize: 12, color: C.textSec }}>{sub}</div>}
    </div>
  );
}

// ═══ STATUS BADGE ═════════════════════════════════════════
export function StatusBadge({ status }) {
  const map = {
    VALID: { bg: C.greenBg, color: C.green }, PASSED: { bg: C.greenBg, color: C.green },
    INVALID: { bg: C.failBg, color: C.fail }, FAILED: { bg: C.failBg, color: C.fail },
    FAILURE: { bg: C.failBg, color: C.fail },
    PENDING: { bg: C.warnBg, color: C.warn }, QUEUED: { bg: C.warnBg, color: C.warn },
    PROGRESS: { bg: C.blueBg, color: C.blue }, SUCCESS: { bg: C.greenBg, color: C.green },
    RECEIVED: { bg: C.blueBg, color: C.blue }, SUBMITTED: { bg: C.purpleBg, color: C.purple },
    OPEN: { bg: C.failBg, color: C.fail }, RESOLVED: { bg: C.greenBg, color: C.green },
    IN_PROGRESS: { bg: C.blueBg, color: C.blue },
  };
  const s = map[status] || { bg: C.surface, color: C.muted };
  return (
    <span style={{
      padding: "3px 10px", borderRadius: 6, fontSize: 11, fontWeight: 600,
      background: s.bg, color: s.color, fontFamily: "'JetBrains Mono', monospace",
    }}>{status}</span>
  );
}

// ═══ PAGE SHELL ═══════════════════════════════════════════
export function PageShell({ title, subtitle, children, actions }) {
  return (
    <div style={{ padding: 24, maxWidth: 1200 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 24 }}>
        <div>
          <h1 style={{ fontSize: 22, fontWeight: 700, margin: 0 }}>{title}</h1>
          {subtitle && <p style={{ color: C.textSec, fontSize: 13, margin: "4px 0 0" }}>{subtitle}</p>}
        </div>
        {actions && <div style={{ display: "flex", gap: 8 }}>{actions}</div>}
      </div>
      {children}
    </div>
  );
}

// ═══ TABLE ════════════════════════════════════════════════
export function DataTable({ columns, rows, onRowClick }) {
  return (
    <div style={{ borderRadius: 12, border: `1px solid ${C.border}`, overflow: "hidden" }}>
      <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
        <thead>
          <tr style={{ background: C.surface }}>
            {columns.map((col, i) => (
              <th key={i} style={{
                padding: "12px 16px", textAlign: "left", fontWeight: 600,
                fontSize: 11, textTransform: "uppercase", letterSpacing: 1, color: C.textSec,
                borderBottom: `1px solid ${C.border}`,
              }}>{col.label}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, ri) => (
            <tr key={ri} onClick={() => onRowClick?.(row)}
              style={{ cursor: onRowClick ? "pointer" : "default", borderBottom: `1px solid ${C.border}` }}
              onMouseOver={(e) => e.currentTarget.style.background = C.surface}
              onMouseOut={(e) => e.currentTarget.style.background = "transparent"}>
              {columns.map((col, ci) => (
                <td key={ci} style={{ padding: "10px 16px", color: C.text }}>
                  {col.render ? col.render(row) : row[col.key]}
                </td>
              ))}
            </tr>
          ))}
          {rows.length === 0 && (
            <tr><td colSpan={columns.length} style={{ padding: 40, textAlign: "center", color: C.muted }}>No data</td></tr>
          )}
        </tbody>
      </table>
    </div>
  );
}

// ═══ LOADING ══════════════════════════════════════════════
export function Loading() {
  return (
    <div style={{ display: "flex", justifyContent: "center", padding: 60 }}>
      <div style={{ textAlign: "center" }}>
        <div style={{ fontSize: 32, opacity: 0.3, marginBottom: 8 }} className="animate-pulse">⏳</div>
        <div style={{ color: C.muted, fontSize: 13 }}>Loading...</div>
      </div>
    </div>
  );
}
