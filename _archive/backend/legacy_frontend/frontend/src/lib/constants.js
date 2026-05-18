/**
 * Aarama Design System — tokens, colors, typography
 */
export const C = {
  bg: "#0B0F1A", surface: "#121829", card: "#161D30",
  border: "#1E2A45", borderLight: "#253352",
  text: "#E8EDF5", textSec: "#7A8BA8", muted: "#4A5A78",
  accent: "#00D4AA", accentBg: "#00D4AA18",
  blue: "#4A9EFF", blueBg: "#4A9EFF18",
  green: "#10b981", greenBg: "#10b98118",
  warn: "#FF9F43", warnBg: "#FF9F4318",
  fail: "#FF6B6B", failBg: "#FF6B6B18",
  purple: "#A78BFA", purpleBg: "#A78BFA18",
};

export const NAV_ITEMS = [
  { id: "dashboard",  path: "/",            icon: "📊", label: "Dashboard" },
  { id: "invoices",   path: "/invoices",    icon: "📄", label: "Invoices" },
  { id: "submit",     path: "/submit",      icon: "➕", label: "Submit" },
  { id: "ocr",        path: "/ocr",         icon: "📷", label: "OCR Upload" },
  { id: "bulk",       path: "/bulk",        icon: "📦", label: "Bulk CSV" },
  { id: "exceptions", path: "/exceptions",  icon: "⚠️", label: "Exceptions" },
  { id: "reports",    path: "/reports",      icon: "📑", label: "Reports" },
  { id: "tasks",      path: "/tasks",       icon: "⏱️", label: "Tasks" },
  { id: "analytics",  path: "/analytics",   icon: "📈", label: "Analytics" },
  { id: "vendors",    path: "/vendors",     icon: "🏢", label: "Vendors" },
  { id: "audit",      path: "/audit",       icon: "📋", label: "Audit Log" },
  { id: "compliance", path: "/compliance",  icon: "✅", label: "Compliance" },
  { id: "settings",   path: "/settings",    icon: "⚙️", label: "Settings" },
];
