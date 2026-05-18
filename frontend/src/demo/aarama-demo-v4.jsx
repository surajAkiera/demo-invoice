import React, { useState, useEffect, useRef, useCallback, useMemo, useContext } from "react";
import { AreaChart, Area, BarChart, Bar, ResponsiveContainer, XAxis, YAxis, Tooltip as RTooltip, CartesianGrid } from "recharts";
import {
  LayoutDashboard, Workflow, Brain, FileText, AlertCircle, Plus, FileUp,
  Layers, Cable, Building2, ScrollText, Activity, ShieldCheck, Settings,
  Search, Bell, ChevronRight, Sparkles, PlayCircle, Lock, Database, Menu,
  Network, Landmark, FileCode2, CircleCheck, ChevronDown, ChevronUp,
  CornerDownRight, Palette, ArrowLeft, FileCheck2, TrendingUp, DollarSign,
  Wallet, Filter, Check, X, AlertTriangle, ArrowUpRight, Upload, Zap,
  RefreshCw, Edit3, Trash2, Globe, Command, ArrowRight, Shield, Key, Users,
  Link2, Mail, CheckCircle2, Clock, ExternalLink, Eye, EyeOff, Copy,
  Download, Hash, ChevronLeft, Info, BarChart3,
  DatabaseZap, AlertOctagon, FileMinus, FileCheck, ClipboardList,
  ServerCrash, WifiOff, CalendarClock, Receipt, Layers3, Building,
  HelpCircle, PackageCheck, RotateCcw, GitMerge,
  Play, Pause, SkipBack, SkipForward, Share2, Route, Monitor, Smartphone,
} from "lucide-react";

// ─── THEMES ────────────────────────────────────────────────────────────────────
const THEMES = {
  A: {
    label: "A", sub: "Aarama · Institutional",
    workspace: "Gulf Industrial Supplies", workspaceAr: "الشركة الخليجية للإمدادات الصناعية",
    accent: "#1B2A4A", accentSoft: "#EEF1F8", accentText: "#FFFFFF",
    text: "#111827", sub_text: "#4B5563", border: "#E5E7EB", surface: "#FFFFFF", bg: "#F9FAFB",
    fontDisplay: "'IBM Plex Sans', system-ui, sans-serif",
    fontUI: "'IBM Plex Sans', system-ui, sans-serif",
    fontMono: "'IBM Plex Mono', ui-monospace, monospace",
    fontAr: "'Noto Naskh Arabic', 'Cairo', system-ui, sans-serif",
    rLg: 6, rMd: 4, rSm: 3, rBtn: 4, logoMark: "A", logoShape: "square",
  },
  B: {
    label: "B", sub: "Banking · navy + gold",
    workspace: "ENBD Financial Services", workspaceAr: "خدمات الإمارات دبي الوطني المالية",
    accent: "#0F1E3D", accentSoft: "#FDF8EB", accentText: "#F5C97B",
    text: "#0B0F1A", sub_text: "#3A4560", border: "#DCE0EA", surface: "#FFFFFF", bg: "#F4F6FB",
    fontDisplay: "'IBM Plex Serif', Georgia, serif",
    fontUI: "'IBM Plex Sans', system-ui, sans-serif",
    fontMono: "'IBM Plex Mono', monospace",
    fontAr: "'Noto Naskh Arabic', system-ui, sans-serif",
    rLg: 2, rMd: 2, rSm: 2, rBtn: 2, logoMark: "E", logoShape: "square",
    goldAccent: "#B8893C",
  },
  C: {
    label: "C", sub: "Forest · advisory",
    workspace: "Meridian Tax Advisory", workspaceAr: "ميريديان للاستشارات الضريبية",
    accent: "#1B4332", accentSoft: "#E8EFEA", accentText: "#FFFFFF",
    text: "#0B0F0E", sub_text: "#3D4E4C", border: "#E2E7E4", surface: "#FFFFFF", bg: "#FAFAF8",
    fontDisplay: "'Manrope', system-ui, sans-serif",
    fontUI: "'Manrope', system-ui, sans-serif",
    fontMono: "'JetBrains Mono', monospace",
    fontAr: "'Noto Naskh Arabic', system-ui, sans-serif",
    rLg: 16, rMd: 12, rSm: 8, rBtn: 999, logoMark: "M", logoShape: "circle",
  },
  D: {
    label: "D", sub: "Burgundy · institutional",
    workspace: "Emirates Trust Bank", workspaceAr: "بنك الإمارات للائتمان",
    accent: "#7A1A2C", accentSoft: "#F5EBED", accentText: "#FFF8E7",
    text: "#1A0B0B", sub_text: "#4A3535", border: "#EFE4E4", surface: "#FFFFFF", bg: "#FBF8F5",
    fontDisplay: "'Public Sans', system-ui, sans-serif",
    fontUI: "'Public Sans', system-ui, sans-serif",
    fontMono: "'JetBrains Mono', monospace",
    fontAr: "'Noto Naskh Arabic', system-ui, sans-serif",
    rLg: 4, rMd: 3, rSm: 2, rBtn: 2, logoMark: "E", logoShape: "shield",
  },
  E: {
    label: "E", sub: "Dark · finance OS",
    workspace: "Gulf Industrial Supplies", workspaceAr: "الشركة الخليجية للإمدادات الصناعية",
    accent: "#2DD4BF", accentSoft: "#0D2926", accentText: "#022120",
    text: "#E8F0EF", sub_text: "#9ABBB6", border: "#1A2E2B",
    surface: "#111C1A", bg: "#0A1412", bg2: "#172220", overlay: "#060E0D",
    fontDisplay: "'Inter', system-ui, sans-serif",
    fontUI: "'Inter', system-ui, sans-serif",
    fontMono: "'JetBrains Mono', ui-monospace, monospace",
    fontAr: "'Noto Naskh Arabic', system-ui, sans-serif",
    rLg: 10, rMd: 7, rSm: 4, rBtn: 6, logoMark: "A", logoShape: "rounded",
    isDark: true,
  },
  // ── Theme F: Operator ─────────────────────────────────────────────────────────
  // Learnings from Esal UI + AP-clerk persona:
  //   • Primary user is invoice processor, not CFO
  //   • Clean, task-first, no decorative serif — status and queue are king
  //   • Neutral blue-grey accent — professional, not brand-forward
  //   • Flat sidebar (no accordion) — Esal-style simplicity
  //   • Tight 4px radius — workmanlike, precise
  //   • Lighter surface distinction — white on off-white like Pagero/Basware
  F: {
    label: "F", sub: "Operator · clean neutral",
    workspace: "Prestige Logistics LLC", workspaceAr: "بريستيج للخدمات اللوجستية",
    accent: "#2563EB",       // clear blue — status/action colour, universally readable
    accentSoft: "#EFF4FF",   // very pale blue for hover/selected states
    accentText: "#FFFFFF",
    text: "#111827",         // near-black — maximum readability
    sub_text: "#6B7280",     // mid-grey — clear secondary hierarchy
    border: "#E5E7EB",       // light grey border — clean separation
    surface: "#FFFFFF",      // white cards
    bg: "#F9FAFB",           // off-white page background — industry standard
    fontDisplay: "'Inter', system-ui, sans-serif",   // no serif — operator tool not CFO report
    fontUI: "'Inter', system-ui, sans-serif",
    fontMono: "'JetBrains Mono', ui-monospace, monospace",
    fontAr: "'Noto Naskh Arabic', system-ui, sans-serif",
    rLg: 6, rMd: 4, rSm: 3, rBtn: 4,  // tight radius — precise, not playful
    logoMark: "PL", logoShape: "square",
  },
};

// ─── I18N ──────────────────────────────────────────────────────────────────────
const I18N = {
  en: {
    dir: "ltr", lang: "English", langNative: "English",
    nav: { dashboard: "Dashboard", howitworks: "How it works", cfo: "CFO Intelligence", invoices: "Invoices", exceptions: "Exceptions", newInvoice: "New invoice", uploadPdf: "Upload PDF", bulkCsv: "Bulk CSV", erpSync: "ERP sync", schemaMapping: "Schema mapping", vendors: "Vendors", masterData: "Master Data", creditNotes: "Credit Notes", reports: "Reports", auditLog: "Audit Log", compliance: "Compliance", vatRecon: "VAT Reconciliation", systemStatus: "System Status", settings: "Settings", demoCenter: "Demo journeys" },
    groups: { overview: "Overview", operations: "Operations", intake: "Intake", reference: "Reference" },
    kpi: { passRate: "Pass rate (30d)", invoicesMarch: "Invoices, March", openExceptions: "Open exceptions", inputVatRisk: "Input VAT at risk" },
    table: { invoice: "Invoice", buyer: "Buyer", buyerAr: "Buyer (Arabic)", trn: "TRN", amount: "Amount", date: "Date", state: "State", aging: "Aging", validation: "Validation" },
    state: { submitted: "Submitted to FTA", validated: "Validated", exception: "Exception" },
    actions: { submitFta: "Submit to FTA", resolveAi: "Diagnose all with AI", applyFix: "View fix instructions", applyAll: "Diagnose all 3", back: "Back", cancel: "Cancel", validate: "Validate & submit", addLine: "Add line", runValidation: "Run validation", exportBrief: "Export brief", triggerSync: "Trigger sync", syncing: "Syncing…", runAgain: "Run again", uploadInvoice: "Upload invoice", newInvoice: "New invoice", erpSync: "ERP sync" },
    bucket: { pass: "Pass", warn: "Fix identified", fail: "Manual review", passDesc: "Validated · ready for FTA", warnDesc: "AI diagnosed · correct in source ERP", failDesc: "Needs human attention" },
    resolver: { tierMix: "Diagnostic tier mix", avgConf: "Avg confidence", avgLatency: "Avg resolution latency", diagnosis: "Plain-English diagnosis", reasoning: "Reasoning trace", suggested: "Suggested fix", pattern: "pattern" },
    search: "Search invoices, vendors, rules…",
    engineStatus: "Engine status",
    whitelabelPreview: "White-label preview",
    sameEngine: "Same engine. Different brand. One token swap.",
    viewAll: "View all 247",
    todaysActions: "Today's actions",
    openItems: "open",
    detailDrill: "Click any row to inspect validation results",
    complianceTrend: "Compliance trend",
    passRateLabel: "PINT-AE pass rate, 30 days",
    recentInvoices: "Recent invoices",
    heroCompliant: "PINT-AE compliant",
    heroIssues: "issues to resolve",
    heroIssue: "issue to resolve",
    allPassed: "All validation rules passed. Ready to submit to the FTA via Peppol.",
    aiStaged: "rules passed. AI diagnostics complete — review fix instructions and correct in your ERP.",
    passed: "Passed", failed: "Failed", totalRules: "Total rules",
    validationResults: "Validation results",
    idleErp: "Ready to sync",
    idleErpDesc: "Click Trigger sync to pull invoices. Watch them stream through the validation engine in real time.",
    syncComplete: "Sync complete", processed: "Processed", inFlight: "In flight",
    connectedSystems: "Connected systems", live: "Live", available: "Available",
    connector: "Connector", protocol: "Protocol", endpoint: "Endpoint",
    extractedFields: "Extracted fields", ocrComplete: "OCR complete", readingDoc: "Reading document…", extractingFields: "Extracting fields…", readyToValidate: "Ready to validate",
    dropInvoice: "Drop a PDF or scanned invoice",
    dropDesc: "Azure Document Intelligence + Tesseract multi-tier extraction.",
    clickSimulate: "Click to simulate upload",
    liveValidation: "Live validation",
    liveTotals: "Live totals", subtotal: "Subtotal", vat: "VAT (5%)", total: "Total",
    header: "Header", docType: "Document type", issueDate: "Issue date", currency: "Currency",
    buyerSection: "Buyer", buyerName: "Buyer name", buyerTrn: "Buyer TRN", sellerTrn: "Seller TRN",
    lineItems: "Line items", description: "Description", qty: "Qty", unitPrice: "Unit price",
    vatPct: "VAT %", lineTotal: "Line total", vatCategory: "VAT category",
    settings: { workspace: "Workspace", branding: "Branding", connectors: "Connectors", security: "Security", compliance: "Compliance" },
    notifications: "Notifications",
  },
  ar: {
    dir: "rtl", lang: "Arabic", langNative: "العربية",
    nav: { dashboard: "لوحة التحكم", howitworks: "كيف يعمل", cfo: "ذكاء المدير المالي", invoices: "الفواتير", exceptions: "الاستثناءات", newInvoice: "فاتورة جديدة", uploadPdf: "رفع PDF", bulkCsv: "رفع CSV", erpSync: "مزامنة ERP", schemaMapping: "تخطيط البيانات", vendors: "الموردون", masterData: "البيانات الرئيسية", creditNotes: "إشعارات الائتمان", reports: "التقارير", auditLog: "سجل المراجعة", compliance: "الامتثال", vatRecon: "مطابقة ضريبة القيمة المضافة", systemStatus: "حالة النظام", settings: "الإعدادات", demoCenter: "جولات العرض" },
    groups: { overview: "نظرة عامة", operations: "العمليات", intake: "الاستيراد", reference: "المرجع" },
    kpi: { passRate: "معدل النجاح (30 يوم)", invoicesMarch: "الفواتير، مارس", openExceptions: "استثناءات مفتوحة", inputVatRisk: "ضريبة مدخلات معرضة للخطر" },
    table: { invoice: "الفاتورة", buyer: "المشتري", buyerAr: "المشتري (عربي)", trn: "الرقم الضريبي", amount: "المبلغ", date: "التاريخ", state: "الحالة", aging: "العمر", validation: "التحقق" },
    state: { submitted: "مقدمة للهيئة", validated: "تم التحقق", exception: "استثناء" },
    actions: { submitFta: "إرسال للهيئة الاتحادية للضرائب", resolveAi: "تشخيص بالذكاء الاصطناعي", applyFix: "عرض تعليمات التصحيح", applyAll: "تشخيص الثلاثة", back: "رجوع", cancel: "إلغاء", validate: "التحقق والإرسال", addLine: "إضافة سطر", runValidation: "تشغيل التحقق", exportBrief: "تصدير التقرير", triggerSync: "بدء المزامنة", syncing: "جارٍ المزامنة…", runAgain: "تشغيل مجدداً", uploadInvoice: "رفع فاتورة", newInvoice: "فاتورة جديدة", erpSync: "مزامنة ERP" },
    bucket: { pass: "ناجح", warn: "إصلاح تلقائي", fail: "مراجعة يدوية", passDesc: "تم التحقق · جاهز للهيئة", warnDesc: "أصلحه الذكاء الاصطناعي · راجع وأقر", failDesc: "يحتاج مراجعة بشرية" },
    resolver: { tierMix: "مزيج مستوى المحلل", avgConf: "متوسط الثقة", avgLatency: "متوسط وقت الحل", diagnosis: "التشخيص بالعربية", reasoning: "سلسلة التفكير", suggested: "الإصلاح المقترح", pattern: "النمط" },
    search: "ابحث عن فواتير، موردين، قواعد…",
    engineStatus: "حالة المحرك",
    whitelabelPreview: "معاينة العلامة التجارية",
    sameEngine: "نفس المحرك. علامة مختلفة.",
    viewAll: "عرض الكل 247",
    todaysActions: "إجراءات اليوم",
    openItems: "مفتوح",
    detailDrill: "انقر على أي صف لفحص نتائج التحقق",
    complianceTrend: "اتجاه الامتثال",
    passRateLabel: "معدل نجاح PINT-AE، 30 يوم",
    recentInvoices: "الفواتير الأخيرة",
    heroCompliant: "متوافق مع PINT-AE",
    heroIssues: "مشاكل للحل",
    heroIssue: "مشكلة للحل",
    allPassed: "اجتازت جميع قواعد التحقق. جاهز للإرسال إلى الهيئة الاتحادية للضرائب.",
    aiStaged: "قاعدة اجتازت. محلل الذكاء الاصطناعي جهّز إصلاحات — راجع وطبّق.",
    passed: "ناجح", failed: "فاشل", totalRules: "إجمالي القواعد",
    validationResults: "نتائج التحقق",
    idleErp: "جاهز للمزامنة",
    idleErpDesc: "انقر على بدء المزامنة لسحب الفواتير.",
    syncComplete: "اكتملت المزامنة", processed: "معالج", inFlight: "قيد المعالجة",
    connectedSystems: "الأنظمة المتصلة", live: "مباشر", available: "متاح",
    connector: "الموصّل", protocol: "البروتوكول", endpoint: "نقطة الوصول",
    extractedFields: "الحقول المستخرجة", ocrComplete: "اكتمل استخراج النص", readingDoc: "قراءة الوثيقة…", extractingFields: "استخراج الحقول…", readyToValidate: "جاهز للتحقق",
    dropInvoice: "أفلت ملف PDF أو فاتورة ممسوحة ضوئياً",
    dropDesc: "استخراج متعدد المستويات بـ Azure Document Intelligence + Tesseract.",
    clickSimulate: "انقر لمحاكاة الرفع",
    liveValidation: "تحقق فوري",
    liveTotals: "الإجماليات الفورية", subtotal: "المجموع الفرعي", vat: "ضريبة القيمة المضافة (5%)", total: "الإجمالي",
    header: "الرأس", docType: "نوع المستند", issueDate: "تاريخ الإصدار", currency: "العملة",
    buyerSection: "المشتري", buyerName: "اسم المشتري", buyerTrn: "الرقم الضريبي للمشتري", sellerTrn: "الرقم الضريبي للبائع",
    lineItems: "بنود الفاتورة", description: "الوصف", qty: "الكمية", unitPrice: "سعر الوحدة",
    vatPct: "نسبة الضريبة %", lineTotal: "إجمالي البند", vatCategory: "فئة ضريبة القيمة المضافة",
    settings: { workspace: "مساحة العمل", branding: "العلامة التجارية", connectors: "الموصلات", security: "الأمان", compliance: "الامتثال" },
    notifications: "الإشعارات",
  },
};

// ─── DATA ──────────────────────────────────────────────────────────────────────
const TREND = [
  { d: "Mar 04", rate: 91.2 }, { d: "Mar 06", rate: 92.4 }, { d: "Mar 08", rate: 93.0 },
  { d: "Mar 10", rate: 93.6 }, { d: "Mar 12", rate: 94.1 }, { d: "Mar 14", rate: 94.8 },
  { d: "Mar 16", rate: 95.2 }, { d: "Mar 18", rate: 95.0 }, { d: "Mar 20", rate: 95.7 },
  { d: "Mar 22", rate: 96.1 }, { d: "Mar 24", rate: 96.4 }, { d: "Mar 26", rate: 96.8 },
  { d: "Mar 28", rate: 97.0 }, { d: "Mar 30", rate: 97.3 }, { d: "Apr 01", rate: 97.5 },
];
const INVOICES = [
  { num: "GIS-2026-0001", buyer: "Emirates Steel Arkan", daysToDeadline: 11, buyerAr: "إميرتس ستيل أركان", trn: "100234567890003", amt: 1346625, currency: "AED", state: "Submitted to FTA", failed: 0, total: 112, date: "15 Mar 2026", aging: 12 },
  { num: "GIS-2026-0002", buyer: "Majid Al Futtaim Holding", buyerAr: "مجيد الفطيم القابضة", trn: "100456789012345", amt: 19320, currency: "AED", state: "Validated", failed: 0, total: 112, date: "15 Mar 2026", aging: 12 },
  { num: "GIS-2026-0003", buyer: "Dubai Holding Commercial", buyerAr: "دبي القابضة التجارية", trn: "100987654321007", amt: 128625, currency: "AED", state: "Validated", failed: 0, total: 112, date: "16 Mar 2026", aging: 11 },
  { num: "GIS-2026-0004", buyer: "ADNOC Distribution", buyerAr: "توزيع أدنوك", trn: "10087654321009", amt: 441000, currency: "AED", state: "Exception", failed: 2, total: 112, date: "17 Mar 2026", aging: 10, daysToDeadline: 4 },
  { num: "GIS-2026-0005", buyer: "RAK Ceramics PJSC", buyerAr: "رأس الخيمة للسيراميك", trn: "—", amt: 35700, currency: "AED", state: "Exception", failed: 3, total: 112, date: "18 Mar 2026", aging: 9, daysToDeadline: 5 },
  { num: "GIS-2026-0006", buyer: "Sharjah Cement & Industrial Dev", buyerAr: "الشارقة للإسمنت والتطوير الصناعي", trn: "100789012345678", amt: 409500, currency: "AED", state: "Submitted to FTA", failed: 0, total: 112, date: "19 Mar 2026", aging: 8 },
  { num: "GIS-2026-0007", buyer: "Al Ghurair Resources LLC", buyerAr: "الغرير للموارد ذ.م.م", trn: "100567890123456", amt: 1140000, currency: "AED", state: "Validated", failed: 0, total: 112, date: "20 Mar 2026", aging: 7 },
  { num: "GIS-2026-0008", buyer: "National Cement Company", buyerAr: "الشركة الوطنية للإسمنت", trn: "1008901234", amt: 60000, currency: "USD", state: "Exception", failed: 4, total: 112, date: "21 Mar 2026", aging: 6, daysToDeadline: 8 },
];
const VAL_RULES = [
  { id: "IBR-001-AE", category: "PINT-AE Structure", desc: "Invoice number is mandatory and must be unique", status: "pass" },
  { id: "IBR-002-AE", category: "PINT-AE Structure", desc: "Issue date must be present and valid", status: "pass" },
  { id: "IBR-005-AE", category: "PINT-AE Structure", desc: "Document type code must be 380, 381, 383, 384, 386, or 388", status: "pass" },
  { id: "IBR-CO-26", category: "Seller Identification", desc: "Seller TRN format — 15 digits, jurisdiction prefix 100", status: "pass" },
  { id: "IBR-CO-15", category: "Buyer Identification", desc: "Buyer TRN format — 15 digits, jurisdiction prefix 100", status: "fail",
    message: "Buyer TRN '10087654321009' is 14 digits. UAE TRN must be exactly 15 digits beginning with 100.",
    aiTrace: { plain: "Buyer TRN '10087654321009' is 14 digits — UAE requires exactly 15. Likely a UDF field-length mismatch in SAP B1. Correct the Business Partner TRN field in SAP and re-sync.", pattern: "TRN_TRUNCATION_TRAILING", confidence: 94, tier: "deterministic", latency: "32ms", suggestion: "SAP B1 Business Partner: update TRN field from '10087654321009' to '100876543210009'",
      reasoning: ["1. Length check: input is 14 chars, expected 15", "2. Prefix check: starts with '100' (valid jurisdiction)", "3. Pattern match: TRN_TRUNCATION_TRAILING", "4. Confidence: high — common SAP B1 UDF length mismatch"] } },
  { id: "IBR-CL-26", category: "VAT Scheme", desc: "TRN scheme identifier 0235 (UAE FTA)", status: "fail",
    message: "Cannot resolve buyer Peppol participant identifier from invalid TRN.",
    aiTrace: { plain: "Cascade from IBR-CO-15. Once the TRN is corrected in SAP and re-synced, this clears automatically — no separate action needed.", pattern: "CASCADE_FROM_IBR-CO-15", confidence: 100, tier: "deterministic", latency: "4ms", suggestion: "This will clear automatically once IBR-CO-15 TRN is corrected in SAP",
      reasoning: ["1. Cascade detection: Peppol ID derives from TRN", "2. Upstream rule IBR-CO-15 has open failure", "3. No independent fix needed"] } },
  { id: "IBR-CL-04", category: "Currency Code", desc: "Currency must be ISO 4217 valid", status: "pass" },
  { id: "IBR-AE-VAT-01", category: "VAT Calculation", desc: "Line VAT amount must equal net × rate", status: "pass" },
  { id: "IBR-AE-VAT-02", category: "VAT Calculation", desc: "Document VAT total must equal sum of line VAT amounts", status: "pass" },
  { id: "IBR-AE-VAT-05", category: "VAT Categories", desc: "Each line must reference a valid VAT category code (S/Z/E/AE/O/G)", status: "pass" },
  { id: "ALIGNED-001", category: "FTA Alignment", desc: "Tax point date alignment with VAT return period", status: "pass" },
  { id: "SB-AE-007", category: "Syntax Binding", desc: "Currency must be AED for B2B domestic supply", status: "pass" },
];
const VAT_AT_RISK = [
  { vendor: "Etisalat Business", vendorAr: "اتصالات للأعمال", amount: 18450, reason: "Vendor TRN format invalid", action: "Request corrected TRN", days: 12 },
  { vendor: "DEWA Commercial", vendorAr: "هيئة كهرباء ومياه دبي", amount: 14200, reason: "Tax point date outside claim window", action: "File via voluntary disclosure", days: 8 },
  { vendor: "Aramex Shipping", vendorAr: "أرامكس للشحن", amount: 8900, reason: "Mixed standard + zero-rated supply", action: "Split into two invoice lines", days: 5 },
  { vendor: "Office Beacon LLC", vendorAr: "أوفيس بيكون ذ.م.م", amount: 5650, reason: "Missing supplier invoice copy", action: "Request from vendor", days: 18 },
];
const CASH_FLOW = [
  { week: "W14", expected: 285, atRisk: 47 }, { week: "W15", expected: 342, atRisk: 29 },
  { week: "W16", expected: 412, atRisk: 18 }, { week: "W17", expected: 298, atRisk: 12 },
  { week: "W18", expected: 367, atRisk: 8 },  { week: "W19", expected: 425, atRisk: 4 },
];
const COUNTERPARTIES = [
  { tier: "Phase 1 ready", tierAr: "جاهز للمرحلة الأولى", count: 42, color: "pass" },
  { tier: "Pre-approved ASP", tierAr: "مزود معتمد مسبقاً", count: 18, color: "info" },
  { tier: "TRN unverified", tierAr: "رقم ضريبي غير مؤكد", count: 7, color: "warn" },
  { tier: "Not yet onboarded", tierAr: "لم يتم الإعداد بعد", count: 3, color: "fail" },
];
// ═══════════════════════════════════════════════════════════════════════════
// JARGON DICTIONARY — used by <Jargon term="..." /> for hover tooltips
// Every acronym Bilal might poke at, with a plain-English definition.
// Add new terms here, not inline.
// ═══════════════════════════════════════════════════════════════════════════
const JARGON = {
  "PINT-AE":   { def: "Peppol International Invoice — UAE specialisation. The XML format and validation rules the UAE Federal Tax Authority requires for e-invoicing. v1.0.1 is current.", spec: "Published by UAE Ministry of Finance" },
  "UBL 2.1":   { def: "Universal Business Language v2.1. The international standard XML schema for invoices, credit notes, and other commercial documents. PINT-AE is a UAE-specific profile of UBL 2.1.", spec: "OASIS standard · ISO/IEC 19845:2015" },
  "IBR-CO-15": { def: "Invoice business rule, code 15. UAE-specific: buyer TRN must be exactly 15 digits and start with '100'. Rejecting invoices is the most common validation failure.", spec: "PINT-AE rule catalog" },
  "SB-AE-007": { def: "Specification business rule, AE-007. Domestic B2B supply must be invoiced in AED. USD or other currencies on a UAE→UAE B2B transaction trigger rejection.", spec: "PINT-AE rule catalog" },
  "BR-CO-26":  { def: "Cross-document rule 26. Seller party identification — the seller TRN must be present and validly formatted before the invoice can be signed.", spec: "Peppol BIS Billing 3.0" },
  "ECDSA":     { def: "Elliptic Curve Digital Signature Algorithm. The cryptographic scheme Aarama uses to sign each validated invoice. NIST P-256 curve. Private key stored in Azure Key Vault HSM, never leaves.", spec: "FIPS 186-4" },
  "Peppol":    { def: "Pan-European Public Procurement Online network. A standardised, four-corner exchange model for sending e-invoices between businesses across access points. UAE FTA uses a 5-corner extension.", spec: "OpenPeppol" },
  "AS4":       { def: "Applicability Statement 4. The encrypted message transport protocol used between Peppol access points. ebMS3 + SOAP over HTTPS with signatures and receipts.", spec: "OASIS ebMS3 AS4" },
  "TRN":       { def: "Tax Registration Number. The 15-digit identifier the UAE FTA issues to every VAT-registered business. Must start with '100' and pass a Luhn-like checksum.", spec: "UAE Federal Tax Authority" },
  "FTA":       { def: "Federal Tax Authority of the UAE. The government body that administers VAT, excise tax, and corporate tax. Receives all e-invoices and runs audits.", spec: "tax.gov.ae" },
  "TaxPointDate": { def: "Date when VAT becomes due. Defaults to invoice issue date but can be overridden (e.g., delivery date for goods, payment date for services). Matters for VAT return period.", spec: "PINT-AE SB-AE-012" },
  "schematron":{ def: "An ISO/IEC standard rule language for validating XML structure and content. PINT-AE rules are encoded as schematron — pattern-based, deterministic, no ambiguity.", spec: "ISO/IEC 19757-3" },
};

// Convenience component — usage: <Jargon term="PINT-AE" T={T} />
function Jargon({ term, T, children }) {
  const entry = JARGON[term];
  if (!entry) return <>{children || term}</>;
  return <Tooltip T={T} term={term} def={entry.def} spec={entry.spec}>{children || term}</Tooltip>;
}

const ERPS = [
  { id: "sap_b1", name: "SAP Business One", version: "10.0 SP2 PL09", endpoint: "https://gulfind-sap.cloud.sap/b1s/v2", protocol: "Service Layer (REST)", letter: "S", color: "#0FAAFF", connected: true },
  { id: "tally", name: "Tally Prime", version: "5.0", endpoint: "tally://gulfind-acc01:9000/odbc", protocol: "ODBC + XML", letter: "T", color: "#C9171E", connected: true },
  { id: "zoho", name: "Zoho Books", version: "2026.03", endpoint: "https://www.zohoapis.com/books/v3", protocol: "OAuth 2.0 REST", letter: "Z", color: "#E42527", connected: false },
  { id: "xero", name: "Xero", version: "2026.04", endpoint: "https://api.xero.com/api.xro/2.0", protocol: "OAuth 2.0 REST", letter: "X", color: "#13B5EA", connected: false },
  { id: "qb", name: "QuickBooks Online", version: "2026.04", endpoint: "https://quickbooks.api.intuit.com/v3", protocol: "OAuth 2.0 REST", letter: "Q", color: "#2CA01C", connected: false },
];

// ═══════════════════════════════════════════════════════════════════════════
// SCHEMA MAPPINGS — the "thin config layer" Bilal asked about
// Every row is a JSON config entry, not code. Adding a new mapping means
// adding a row to a YAML file, not writing a transformer class.
// ═══════════════════════════════════════════════════════════════════════════
const SCHEMA_MAPPINGS = {
  sap_b1: {
    connectorVersion: "1.4.2",
    lastUpdated: "2026-04-22",
    sourceProtocol: "OData v4 over HTTPS",
    targetSchema: "PINT-AE v1.0.1 → UBL 2.1",
    rows: [
      { group: "Header",  src: "OINV.DocNum",            srcType: "int(11)",      transform: "prefix('GIS-2026-')",                target: "cbc:ID",                              targetType: "Identifier",   ruleIds: ["BR-CO-04"], example: "47821 → GIS-2026-47821" },
      { group: "Header",  src: "OINV.DocDate",           srcType: "datetime",     transform: "format('YYYY-MM-DD')",               target: "cbc:IssueDate",                       targetType: "Date",         ruleIds: ["BR-CO-05"], example: "2026-03-17 09:42:01 → 2026-03-17" },
      { group: "Header",  src: "OINV.DocCur",            srcType: "char(3)",      transform: "iso4217_validate()",                  target: "cbc:DocumentCurrencyCode",            targetType: "Code",         ruleIds: ["SB-AE-007"], example: "AED → AED · USD on B2B AE → REJECT" },
      { group: "Seller",  src: "OADM.TaxIdNum",          srcType: "varchar(32)",  transform: "trim() · validate_uae_trn()",         target: "cac:AccountingSupplierParty/.../cbc:CompanyID", targetType: "Identifier", ruleIds: ["BR-CO-26"], example: "100345678902345 → 100345678902345 ✓" },
      { group: "Seller",  src: "OADM.CompnyName",        srcType: "varchar(100)", transform: "trim()",                             target: "cac:AccountingSupplierParty/.../cbc:RegistrationName", targetType: "Text", ruleIds: ["BR-08"],   example: "Gulf Industrial Supplies LLC" },
      { group: "Buyer",   src: "OCRD.LicTradNum",        srcType: "varchar(32)",  transform: "trim() · validate_uae_trn(15)",       target: "cac:AccountingCustomerParty/.../cbc:CompanyID", targetType: "Identifier", ruleIds: ["IBR-CO-15"], example: "10087654321009 → REJECT (14 digits, need 15)" },
      { group: "Buyer",   src: "OCRD.CardName",          srcType: "varchar(100)", transform: "trim()",                             target: "cac:AccountingCustomerParty/.../cbc:RegistrationName", targetType: "Text", ruleIds: ["BR-07"],   example: "ADNOC Distribution" },
      { group: "Lines",   src: "INV1.ItemCode",          srcType: "varchar(50)",  transform: "trim()",                             target: "cac:InvoiceLine/.../cbc:ID",          targetType: "Identifier",   ruleIds: ["BR-21"],    example: "SKU-4823 → SKU-4823" },
      { group: "Lines",   src: "INV1.Quantity",          srcType: "decimal(19,6)",transform: "to_decimal(2)",                       target: "cac:InvoiceLine/cbc:InvoicedQuantity", targetType: "Quantity",    ruleIds: ["BR-22"],    example: "100.000000 → 100.00" },
      { group: "Lines",   src: "INV1.Price",             srcType: "decimal(19,6)",transform: "to_decimal(2)",                       target: "cac:InvoiceLine/.../cbc:PriceAmount", targetType: "Amount",      ruleIds: ["BR-26"],    example: "13466.250000 → 13466.25" },
      { group: "Tax",     src: "INV1.VatPrcnt",          srcType: "decimal(5,2)", transform: "to_decimal(2) · lookup_vat_category()", target: "cac:ClassifiedTaxCategory/cbc:Percent", targetType: "Percent",  ruleIds: ["BR-CO-17", "SB-AE-005"], example: "5.00 → 5.00 · category=S" },
      { group: "Tax",     src: "OINV.VatSum",            srcType: "decimal(19,2)",transform: "to_decimal(2)",                       target: "cac:TaxTotal/cbc:TaxAmount",          targetType: "Amount",       ruleIds: ["BR-CO-14"], example: "67331.25" },
      { group: "Totals",  src: "OINV.DocTotal",          srcType: "decimal(19,2)",transform: "to_decimal(2)",                       target: "cac:LegalMonetaryTotal/cbc:PayableAmount", targetType: "Amount", ruleIds: ["BR-CO-15"], example: "1346625.00" },
      { group: "Delivery",src: "OINV.U_DeliveryDate",    srcType: "datetime",     transform: "format('YYYY-MM-DD') · default(IssueDate)", target: "cbc:TaxPointDate",                targetType: "Date",       ruleIds: ["SB-AE-012"], example: "2026-03-15 → 2026-03-15" },
    ],
  },
  tally: {
    connectorVersion: "1.2.0",
    lastUpdated: "2026-04-18",
    sourceProtocol: "ODBC + XML over TCP",
    targetSchema: "PINT-AE v1.0.1 → UBL 2.1",
    rows: [
      { group: "Header",  src: "Voucher.Number",         srcType: "string",       transform: "prefix('GIS-2026-')",                target: "cbc:ID",                              targetType: "Identifier",   ruleIds: ["BR-CO-04"], example: "5821 → GIS-2026-5821" },
      { group: "Header",  src: "Voucher.Date",           srcType: "string(YYYYMMDD)", transform: "parse_tally_date()",            target: "cbc:IssueDate",                       targetType: "Date",         ruleIds: ["BR-CO-05"], example: "20260317 → 2026-03-17" },
      { group: "Seller",  src: "Company.GSTRegNo",       srcType: "string",       transform: "trim() · validate_uae_trn()",         target: "cac:AccountingSupplierParty/.../cbc:CompanyID", targetType: "Identifier", ruleIds: ["BR-CO-26"], example: "100345678902345 ✓" },
      { group: "Buyer",   src: "Ledger.LedgerEntries.PartyGSTIN", srcType: "string", transform: "trim() · validate_uae_trn(15)",   target: "cac:AccountingCustomerParty/.../cbc:CompanyID", targetType: "Identifier", ruleIds: ["IBR-CO-15"], example: "Tally truncation: REJECT or auto-pad?" },
      { group: "Lines",   src: "InventoryEntry.StockItemName", srcType: "string", transform: "trim()",                            target: "cac:InvoiceLine/.../cbc:Name",        targetType: "Text",         ruleIds: ["BR-21"],    example: "Steel Coil 304 → Steel Coil 304" },
      { group: "Tax",     src: "LedgerEntries.GSTRate",  srcType: "decimal",      transform: "to_decimal(2) · lookup_vat_category()", target: "cac:ClassifiedTaxCategory/cbc:Percent", targetType: "Percent",  ruleIds: ["BR-CO-17"], example: "5 → 5.00 · category=S" },
    ],
  },
  zoho: {
    connectorVersion: "1.1.0",
    lastUpdated: "2026-04-26",
    sourceProtocol: "REST + OAuth 2.0",
    targetSchema: "PINT-AE v1.0.1 → UBL 2.1",
    rows: [
      { group: "Header",  src: "invoice.invoice_number",   srcType: "string(50)",   transform: "trim()",                              target: "cbc:ID",                              targetType: "Identifier",   ruleIds: ["BR-CO-04"], example: "INV-002384 → INV-002384" },
      { group: "Header",  src: "invoice.invoice_id",       srcType: "string(60)",   transform: "trim()",                              target: "cbc:UUID",                            targetType: "Identifier",   ruleIds: ["BR-01"],    example: "460000000123456 → 460000000123456" },
      { group: "Header",  src: "invoice.date",             srcType: "ISO8601",      transform: "format('YYYY-MM-DD')",               target: "cbc:IssueDate",                       targetType: "Date",         ruleIds: ["BR-CO-05"], example: "2026-03-17 → 2026-03-17" },
      { group: "Header",  src: "invoice.currency_code",    srcType: "char(3)",      transform: "iso4217_validate()",                  target: "cbc:DocumentCurrencyCode",            targetType: "Code",         ruleIds: ["SB-AE-007"], example: "AED ✓ · USD on AE B2B → REJECT" },
      { group: "Seller",  src: "organization.tax_id",      srcType: "string(15)",   transform: "trim() · validate_uae_trn()",         target: "cac:AccountingSupplierParty/.../cbc:CompanyID", targetType: "Identifier", ruleIds: ["BR-CO-26"], example: "100345678902345 ✓" },
      { group: "Seller",  src: "organization.name",        srcType: "string(200)",  transform: "trim()",                             target: "cac:AccountingSupplierParty/.../cbc:RegistrationName", targetType: "Text", ruleIds: ["BR-08"],    example: "Gulf Industrial Supplies LLC" },
      { group: "Buyer",   src: "invoice.customer_id → contacts/tax_id", srcType: "string(15)", transform: "lookup_contact() · validate_uae_trn(15)", target: "cac:AccountingCustomerParty/.../cbc:CompanyID", targetType: "Identifier", ruleIds: ["IBR-CO-15"], example: "Joined lookup: invoice→contact→tax_id → 15 digits validate" },
      { group: "Buyer",   src: "invoice.customer_name",    srcType: "string(200)",  transform: "trim()",                             target: "cac:AccountingCustomerParty/.../cbc:RegistrationName", targetType: "Text", ruleIds: ["BR-07"],    example: "ADNOC Distribution" },
      { group: "Lines",   src: "invoice.line_items[].item_id", srcType: "string(50)", transform: "trim()",                          target: "cac:InvoiceLine/.../cbc:ID",          targetType: "Identifier",   ruleIds: ["BR-21"],    example: "SKU-4823 → SKU-4823" },
      { group: "Lines",   src: "invoice.line_items[].quantity", srcType: "decimal", transform: "to_decimal(2)",                     target: "cac:InvoiceLine/cbc:InvoicedQuantity", targetType: "Quantity",   ruleIds: ["BR-22"],    example: "100 → 100.00" },
      { group: "Lines",   src: "invoice.line_items[].rate", srcType: "decimal",     transform: "to_decimal(2)",                       target: "cac:InvoiceLine/.../cbc:PriceAmount", targetType: "Amount",     ruleIds: ["BR-26"],    example: "13466.25 → 13466.25" },
      { group: "Tax",     src: "invoice.line_items[].tax_percentage", srcType: "decimal", transform: "to_decimal(2) · lookup_vat_category()", target: "cac:ClassifiedTaxCategory/cbc:Percent", targetType: "Percent", ruleIds: ["BR-CO-17", "SB-AE-005"], example: "5.00 → 5.00 · category=S" },
      { group: "Tax",     src: "invoice.tax_total",        srcType: "decimal",      transform: "to_decimal(2)",                       target: "cac:TaxTotal/cbc:TaxAmount",          targetType: "Amount",       ruleIds: ["BR-CO-14"], example: "67331.25" },
      { group: "Totals",  src: "invoice.total",            srcType: "decimal",      transform: "to_decimal(2)",                       target: "cac:LegalMonetaryTotal/cbc:PayableAmount", targetType: "Amount", ruleIds: ["BR-CO-15"], example: "1346625.00" },
    ],
  },
  xero: {
    connectorVersion: "1.0.5",
    lastUpdated: "2026-04-29",
    sourceProtocol: "REST + OAuth 2.0 (Xero API v2)",
    targetSchema: "PINT-AE v1.0.1 → UBL 2.1",
    rows: [
      { group: "Header",  src: "Invoice.InvoiceID",        srcType: "GUID",         transform: "trim()",                              target: "cbc:UUID",                            targetType: "Identifier",   ruleIds: ["BR-01"],    example: "a8f3c1e0-... ✓" },
      { group: "Header",  src: "Invoice.InvoiceNumber",    srcType: "string(50)",   transform: "default('GIS-' + UUID-suffix)",       target: "cbc:ID",                              targetType: "Identifier",   ruleIds: ["BR-CO-04"], example: "INV-1247 → INV-1247 · missing → GIS-a8f3c1e0" },
      { group: "Header",  src: "Invoice.Date",             srcType: "/Date(epoch)/", transform: "parse_xero_date() · format('YYYY-MM-DD')", target: "cbc:IssueDate",                  targetType: "Date",         ruleIds: ["BR-CO-05"], example: "/Date(1742169600000)/ → 2026-03-17" },
      { group: "Header",  src: "Invoice.CurrencyCode",     srcType: "char(3)",      transform: "iso4217_validate()",                  target: "cbc:DocumentCurrencyCode",            targetType: "Code",         ruleIds: ["SB-AE-007"], example: "AED ✓ · USD on AE B2B → REJECT" },
      { group: "Seller",  src: "Organisation.TaxNumber",   srcType: "string(15)",   transform: "trim() · validate_uae_trn()",         target: "cac:AccountingSupplierParty/.../cbc:CompanyID", targetType: "Identifier", ruleIds: ["BR-CO-26"], example: "100345678902345 ✓" },
      { group: "Seller",  src: "Organisation.Name",        srcType: "string(255)",  transform: "trim()",                             target: "cac:AccountingSupplierParty/.../cbc:RegistrationName", targetType: "Text", ruleIds: ["BR-08"],    example: "Gulf Industrial Supplies LLC" },
      { group: "Buyer",   src: "Invoice.Contact.TaxNumber", srcType: "string(15)", transform: "trim() · validate_uae_trn(15)",       target: "cac:AccountingCustomerParty/.../cbc:CompanyID", targetType: "Identifier", ruleIds: ["IBR-CO-15"], example: "10087654321009 → REJECT (14 digits)" },
      { group: "Buyer",   src: "Invoice.Contact.Name",     srcType: "string(255)",  transform: "trim()",                             target: "cac:AccountingCustomerParty/.../cbc:RegistrationName", targetType: "Text", ruleIds: ["BR-07"],    example: "ADNOC Distribution" },
      { group: "Lines",   src: "Invoice.LineItems[].ItemCode", srcType: "string(30)", transform: "trim()",                          target: "cac:InvoiceLine/.../cbc:ID",          targetType: "Identifier",   ruleIds: ["BR-21"],    example: "SKU-4823 → SKU-4823" },
      { group: "Lines",   src: "Invoice.LineItems[].Quantity", srcType: "decimal", transform: "to_decimal(2)",                     target: "cac:InvoiceLine/cbc:InvoicedQuantity", targetType: "Quantity",   ruleIds: ["BR-22"],    example: "100.0000 → 100.00" },
      { group: "Lines",   src: "Invoice.LineItems[].UnitAmount", srcType: "decimal", transform: "to_decimal(2)",                   target: "cac:InvoiceLine/.../cbc:PriceAmount", targetType: "Amount",     ruleIds: ["BR-26"],    example: "13466.2500 → 13466.25" },
      { group: "Tax",     src: "Invoice.LineItems[].TaxType", srcType: "string", transform: "xero_tax_lookup() · lookup_vat_category()", target: "cac:ClassifiedTaxCategory/cbc:Percent", targetType: "Percent", ruleIds: ["BR-CO-17", "SB-AE-005"], example: "OUTPUT → 5.00 · category=S" },
      { group: "Tax",     src: "Invoice.TotalTax",         srcType: "decimal",      transform: "to_decimal(2)",                       target: "cac:TaxTotal/cbc:TaxAmount",          targetType: "Amount",       ruleIds: ["BR-CO-14"], example: "67331.25" },
      { group: "Totals",  src: "Invoice.Total",            srcType: "decimal",      transform: "to_decimal(2)",                       target: "cac:LegalMonetaryTotal/cbc:PayableAmount", targetType: "Amount", ruleIds: ["BR-CO-15"], example: "1346625.00" },
    ],
  },
  qb: {
    connectorVersion: "1.0.3",
    lastUpdated: "2026-04-30",
    sourceProtocol: "REST + OAuth 2.0 (QBO API v3)",
    targetSchema: "PINT-AE v1.0.1 → UBL 2.1",
    rows: [
      { group: "Header",  src: "Invoice.Id",                srcType: "string",       transform: "trim()",                              target: "cbc:UUID",                            targetType: "Identifier",   ruleIds: ["BR-01"],    example: "QBO-Inv-9382 → QBO-Inv-9382" },
      { group: "Header",  src: "Invoice.DocNumber",         srcType: "string(21)",   transform: "default('QBO-' + Id)",                target: "cbc:ID",                              targetType: "Identifier",   ruleIds: ["BR-CO-04"], example: "1001 → 1001 · empty → QBO-9382" },
      { group: "Header",  src: "Invoice.TxnDate",           srcType: "YYYY-MM-DD",   transform: "trim()",                              target: "cbc:IssueDate",                       targetType: "Date",         ruleIds: ["BR-CO-05"], example: "2026-03-17 → 2026-03-17" },
      { group: "Header",  src: "Invoice.CurrencyRef.value", srcType: "char(3)",      transform: "iso4217_validate()",                  target: "cbc:DocumentCurrencyCode",            targetType: "Code",         ruleIds: ["SB-AE-007"], example: "AED ✓ · USD on AE B2B → REJECT" },
      { group: "Seller",  src: "CompanyInfo.TaxIdentifier", srcType: "string(15)",   transform: "trim() · validate_uae_trn()",         target: "cac:AccountingSupplierParty/.../cbc:CompanyID", targetType: "Identifier", ruleIds: ["BR-CO-26"], example: "100345678902345 ✓" },
      { group: "Seller",  src: "CompanyInfo.CompanyName",   srcType: "string(255)",  transform: "trim()",                             target: "cac:AccountingSupplierParty/.../cbc:RegistrationName", targetType: "Text", ruleIds: ["BR-08"],    example: "Gulf Industrial Supplies LLC" },
      { group: "Buyer",   src: "Customer.PrimaryTaxIdentifier", srcType: "string(15)", transform: "lookup_customer() · validate_uae_trn(15)", target: "cac:AccountingCustomerParty/.../cbc:CompanyID", targetType: "Identifier", ruleIds: ["IBR-CO-15"], example: "Joined lookup: CustomerRef→Customer→TaxId" },
      { group: "Buyer",   src: "Customer.CompanyName",      srcType: "string(255)",  transform: "trim()",                             target: "cac:AccountingCustomerParty/.../cbc:RegistrationName", targetType: "Text", ruleIds: ["BR-07"],    example: "ADNOC Distribution" },
      { group: "Lines",   src: "Invoice.Line[].SalesItemLineDetail.ItemRef.value", srcType: "string", transform: "trim()", target: "cac:InvoiceLine/.../cbc:ID", targetType: "Identifier", ruleIds: ["BR-21"], example: "SKU-4823 → SKU-4823" },
      { group: "Lines",   src: "Invoice.Line[].SalesItemLineDetail.Qty", srcType: "decimal", transform: "to_decimal(2)", target: "cac:InvoiceLine/cbc:InvoicedQuantity", targetType: "Quantity", ruleIds: ["BR-22"], example: "100 → 100.00" },
      { group: "Lines",   src: "Invoice.Line[].SalesItemLineDetail.UnitPrice", srcType: "decimal", transform: "to_decimal(2)", target: "cac:InvoiceLine/.../cbc:PriceAmount", targetType: "Amount", ruleIds: ["BR-26"], example: "13466.25 → 13466.25" },
      { group: "Tax",     src: "Invoice.Line[].SalesItemLineDetail.TaxCodeRef", srcType: "string", transform: "qb_tax_lookup() · lookup_vat_category()", target: "cac:ClassifiedTaxCategory/cbc:Percent", targetType: "Percent", ruleIds: ["BR-CO-17", "SB-AE-005"], example: "STD → 5.00 · category=S" },
      { group: "Tax",     src: "Invoice.TxnTaxDetail.TotalTax", srcType: "decimal", transform: "to_decimal(2)",                target: "cac:TaxTotal/cbc:TaxAmount",          targetType: "Amount",       ruleIds: ["BR-CO-14"], example: "67331.25" },
      { group: "Totals",  src: "Invoice.TotalAmt",          srcType: "decimal",      transform: "to_decimal(2)",                       target: "cac:LegalMonetaryTotal/cbc:PayableAmount", targetType: "Amount", ruleIds: ["BR-CO-15"], example: "1346625.00" },
    ],
  },
};

const TRANSFORM_LIBRARY = [
  { fn: "trim()",                   desc: "Remove leading/trailing whitespace.", pure: true },
  { fn: "to_decimal(n)",            desc: "Coerce to fixed-precision decimal with n places. Banker's rounding (IEEE 754 round-half-to-even).", pure: true },
  { fn: "format(pattern)",          desc: "Format dates and numbers per strftime / printf spec.", pure: true },
  { fn: "prefix(s)",                desc: "Prepend literal string. Used for invoice numbering namespaces.", pure: true },
  { fn: "iso4217_validate()",       desc: "Reject if not a valid ISO 4217 currency code. AED, USD, EUR, GBP etc.", pure: true },
  { fn: "validate_uae_trn(len)",    desc: "UAE TRN must be exactly 15 digits, prefix '100'. Returns REJECT if invalid.", pure: true },
  { fn: "lookup_vat_category()",    desc: "Map VAT rate to PINT-AE category code (S=standard, Z=zero, E=exempt, O=out-of-scope).", pure: false, lookupTable: "vat_categories.json" },
  { fn: "parse_tally_date()",       desc: "Tally stores dates as YYYYMMDD strings. Parse to ISO 8601.", pure: true },
  { fn: "default(value)",           desc: "If source field is null/empty, use this fallback value.", pure: true },
];
const ERP_STREAM = [
  { num: "INV-7821", buyer: "Al Tayer Group", buyerAr: "مجموعة الطاير", amt: 234500, ccy: "AED", outcome: "pass" },
  { num: "INV-7822", buyer: "Lulu International", buyerAr: "لولو الدولية", amt: 89000, ccy: "AED", outcome: "pass" },
  { num: "INV-7823", buyer: "Choithrams Trading", buyerAr: "تجارة شويتراماس", amt: 12450, ccy: "AED", outcome: "warn", note: "TRN unusual sequence — verifying" },
  { num: "INV-7824", buyer: "EMAAR Properties", buyerAr: "إعمار العقارية", amt: 567200, ccy: "AED", outcome: "pass" },
  { num: "INV-7825", buyer: "Galadari Brothers", buyerAr: "إخوان قلاداري", amt: 45000, ccy: "USD", outcome: "fail", note: "USD on UAE B2B supply — SB-AE-007" },
  { num: "INV-7826", buyer: "Al Habtoor Group", buyerAr: "مجموعة الحبتور", amt: 178300, ccy: "AED", outcome: "pass" },
  { num: "INV-7827", buyer: "Easa Saleh Al Gurg", buyerAr: "عيسى صالح الجرح", amt: 92000, ccy: "AED", outcome: "warn", note: "Flagged: TRN mismatch — correct in ERP vendor master" },
  { num: "INV-7828", buyer: "Damac Properties", buyerAr: "داماك العقارية", amt: 412800, ccy: "AED", outcome: "pass" },
  { num: "INV-7829", buyer: "Bin Drai Enterprises", buyerAr: "مؤسسة بن دراع", amt: 28750, ccy: "AED", outcome: "pass" },
  { num: "INV-7830", buyer: "Al Futtaim Logistics", buyerAr: "الفطيم للخدمات اللوجستية", amt: 156000, ccy: "AED", outcome: "warn", note: "Mixed VAT categories — review line items in ERP" },
  { num: "INV-7831", buyer: "DP World", buyerAr: "موانئ دبي العالمية", amt: 891000, ccy: "AED", outcome: "pass" },
  { num: "INV-7832", buyer: "Etisalat Group", buyerAr: "مجموعة اتصالات", amt: 67400, ccy: "AED", outcome: "pass" },
];


// ─── MASTER DATA — vendor master health for pre-flight detection ──────────────
const VENDOR_MASTER = [
  { name: "Emirates Steel Arkan",         trn: "100234567890003", trnValid: true,  peppolId: "0235:1002345678",  address: true,  legalName: true,  status: "ok",      issues: [] },
  { name: "ADNOC Distribution",           trn: "10087654321009",  trnValid: false, peppolId: null,               address: true,  legalName: true,  status: "fail",    issues: ["TRN is 14 digits — must be 15", "Peppol ID cannot be resolved from invalid TRN"] },
  { name: "Majid Al Futtaim Holding",     trn: "100456789012345", trnValid: true,  peppolId: "0235:1004567890",  address: true,  legalName: true,  status: "ok",      issues: [] },
  { name: "Dubai Holding Commercial",     trn: "100987654321007", trnValid: true,  peppolId: "0235:1009876543",  address: false, legalName: true,  status: "warn",    issues: ["Address missing structured emirate code — required for PINT-AE"] },
  { name: "RAK Ceramics PJSC",            trn: "100123456780009", trnValid: true,  peppolId: "0235:1001234567",  address: true,  legalName: true,  status: "ok",      issues: [] },
  { name: "Sharjah Cement & Industrial",  trn: "100789012345678", trnValid: true,  peppolId: null,               address: true,  legalName: false, status: "warn",    issues: ["Legal name in ERP doesn't match FTA registry — use 'Sharjah Cement and Industrial Development Co. PJSC'"] },
  { name: "Emirates Flight Catering",     trn: "100321654987000", trnValid: true,  peppolId: "0235:1003216549",  address: true,  legalName: true,  status: "ok",      issues: [] },
  { name: "Etisalat Business (e&)",       trn: "—",               trnValid: false, peppolId: null,               address: true,  legalName: true,  status: "fail",    issues: ["TRN missing entirely — cannot submit B2B invoice without buyer TRN", "Input VAT of AED 18,450 unrecoverable until resolved"] },
  { name: "DEWA Commercial",              trn: "100567001234567", trnValid: true,  peppolId: "0235:1005670012",  address: true,  legalName: true,  status: "ok",      issues: [] },
];

// ─── CREDIT NOTES — issued against accepted FTA invoices ─────────────────────
const CREDIT_NOTES = [
  { id: "CN-2026-0001", origInv: "GIS-2026-0012", buyer: "Al Tayer Group", buyerAr: "مجموعة الطاير",
    amount: 45000, vat: 2250, reason: "Overbilling — quantity correction",
    reasonAr: "خطأ في الكمية — تعديل السعر", date: "12 Mar 2026",
    status: "accepted", ftaRef: "FTA-CN-2026-88712", erp: "SAP B1",
    notes: "Buyer requested credit after delivery count mismatch. Original invoice GIS-2026-0012 was for 12 units; actual delivery was 9 units." },
  { id: "CN-2026-0002", origInv: "GIS-2026-0019", buyer: "EMAAR Properties", buyerAr: "إعمار العقارية",
    amount: 112000, vat: 5600, reason: "Contract amendment — scope reduction",
    reasonAr: "تعديل العقد — تقليص النطاق", date: "18 Mar 2026",
    status: "pending", ftaRef: null, erp: "SAP B1",
    notes: "Scope of service reduced by 20% per contract amendment signed 15 March. Credit note must be transmitted within 14-day window (deadline: 1 Apr 2026)." },
  { id: "CN-2026-0003", origInv: "GIS-2026-0023", buyer: "DP World", buyerAr: "موانئ دبي العالمية",
    amount: 28750, vat: 1437.5, reason: "Return of goods — damaged in transit",
    reasonAr: "إرجاع بضائع — تضررت أثناء الشحن", date: "21 Mar 2026",
    status: "draft", ftaRef: null, erp: "Tally Prime",
    notes: "Goods returned per inspection report IR-2026-441. Credit note created in Tally — pending ERP review before submission." },
];

// ─── VAT RETURN RECONCILIATION DATA ──────────────────────────────────────────
const VAT_RETURN_RECON = {
  period: "Q1 2026 (Jan–Mar)",
  periodAr: "الربع الأول 2026 (يناير–مارس)",
  submitted: { count: 238, value: 4482000, vat: 224100 },
  exceptions: { count: 9, value: 136500, vat: 6825 },
  drafts: { count: 0, value: 0, vat: 0 },
  vatReturnBox1: 224100,   // output VAT per VAT return
  eiSystemOutput: 221340,  // output VAT from e-invoicing system
  gap: 2760,               // discrepancy — needs investigation
  inputVatClaimed: 382400,
  inputVatRecoverable: 47200,
  inputVatNetRisk: 335200,
  breakdown: [
    { label: "Invoices submitted via Peppol", labelAr: "فواتير مقدمة عبر Peppol", count: 238, vat: 221340, matched: true },
    { label: "Exceptions (pending correction)", labelAr: "استثناءات معلقة", count: 9, vat: 6825, matched: false },
    { label: "Credit notes issued", labelAr: "إشعارات دائن صادرة", count: 2, vat: -7687.5, matched: true },
    { label: "VAT return Box 1 (declared)", labelAr: "الإقرار الضريبي — خانة 1", count: null, vat: 224100, matched: null },
  ],
};

// ─── ASP / SYSTEM STATUS DATA ─────────────────────────────────────────────────
const SYSTEM_STATUS = {
  asp: { name: "SunTec Xelerate", status: "operational", latency: "84ms", uptime: "99.97%", lastCheck: "12s ago" },
  peppol: { status: "operational", lastDelivery: "4 min ago" },
  fta: { status: "operational", lastReport: "18 min ago" },
  erp_sap: { status: "operational", lastSync: "2 min ago", invoicesPending: 0 },
  erp_tally: { status: "warning", lastSync: "47 min ago", invoicesPending: 3, msg: "Tally connector heartbeat delayed" },
  incidents: [
    { id: "INC-2026-003", date: "8 May 2026 02:14", resolved: "8 May 2026 02:41", duration: "27 min",
      description: "ASP transmission timeout — 3 invoices queued, resubmitted automatically",
      ftaNotified: true, notifiedAt: "8 May 2026 02:30", withinWindow: true },
    { id: "INC-2026-001", date: "22 Apr 2026 15:05", resolved: "22 Apr 2026 15:12", duration: "7 min",
      description: "Peppol SML lookup delay — no invoices affected",
      ftaNotified: false, notifiedAt: null, withinWindow: true },
  ],
};

// ─── INTRA-GROUP / VAT GROUP DATA ────────────────────────────────────────────
const VAT_GROUP = {
  groupTrn: "100345678901234",
  groupName: "Gulf Industrial Supplies — UAE VAT Group",
  members: [
    { entity: "Gulf Industrial Supplies LLC",         trn: "100345678901234", emirate: "Dubai",     inScope: true,  phase: 1, revenue: "AED 180M", role: "Group representative" },
    { entity: "Gulf Industrial Trading FZCO",         trn: "100345678901235", emirate: "JAFZA",     inScope: true,  phase: 1, revenue: "AED 65M",  role: "Free zone entity" },
    { entity: "Gulf Industrial Properties LLC",       trn: "100345678901236", emirate: "Abu Dhabi", inScope: false, phase: 2, revenue: "AED 22M",  role: "Exempt — grace period applies" },
  ],
  intraGroupGracePeriod: true,
  gracePeriodEnd: "1 Jul 2027",
  intraGroupVolume: "AED 28M",
  intraGroupInvoices: 47,
  note: "Ministerial Decision 243/2025 grants intra-VAT-group transactions a grace period until 1 July 2027. These 47 invoices are currently excluded from mandatory e-invoicing scope.",
};

// ════════════════════════════════════════════════════════════════════════════════
// API INTEGRATION LAYER
//
// Mode switching:
//   - Demo mode  → uses the static data above (INVOICES, VAT_AT_RISK, ...). No network.
//   - Live mode  → fetches from the FastAPI backend at /api/v1.
//
// Demo credentials trigger demo mode automatically:
//   demo@aarama.ae (demo)  ·  demo2@aarama.ae (live)  ·  demo3@aarama.ae (new)     →  demo mode (offline-capable)
//   anything else                 →  live mode (real backend)
//
// Adapters translate the backend's snake_case + UPPERCASE state values into
// the camelCase shape the UI components already render. This keeps every
// existing page intact — the integration layer is invisible.
// ════════════════════════════════════════════════════════════════════════════════

const API_CONFIG = {
  baseUrl: (() => {
    if (typeof window === "undefined") return "/api/v1";
    return window.AARAMA_API_BASE || "/api/v1";
  })(),
  // demo@aarama.ae  → offline demo mode (static data, no backend needed)
  // demo2@aarama.ae → live backend, rich seeded data (Gulf Industrial Supplies)
  // demo3@aarama.ae → live backend, empty new-customer state (onboarding)
  demoEmails:  ["demo@aarama.ae"],
  newEmails:   ["demo3@aarama.ae"],
};

// ─── TOKEN STORE ─────────────────────────────────────────────────────────────
const tokenStore = {
  _access: null, _refresh: null, _user: null,
  get access() {
    if (this._access) return this._access;
    try { this._access = sessionStorage.getItem("aarama_at"); } catch { /* */ }
    return this._access;
  },
  get refresh() {
    if (this._refresh) return this._refresh;
    try { this._refresh = localStorage.getItem("aarama_rt"); } catch { /* */ }
    return this._refresh;
  },
  get user() {
    if (this._user) return this._user;
    try {
      const raw = localStorage.getItem("aarama_u");
      if (raw) this._user = JSON.parse(raw);
    } catch { /* */ }
    return this._user;
  },
  set(access, refresh, user) {
    this._access = access; this._refresh = refresh; this._user = user;
    try {
      if (access)  sessionStorage.setItem("aarama_at", access);
      if (refresh) localStorage.setItem("aarama_rt", refresh);
      if (user)    localStorage.setItem("aarama_u", JSON.stringify(user));
    } catch { /* private mode */ }
  },
  clear() {
    this._access = null; this._refresh = null; this._user = null;
    try {
      sessionStorage.removeItem("aarama_at");
      localStorage.removeItem("aarama_rt");
      localStorage.removeItem("aarama_u");
    } catch { /* */ }
  },
};

// ─── API CLIENT ──────────────────────────────────────────────────────────────
class ApiError extends Error {
  constructor(status, detail) { super(detail || `HTTP ${status}`); this.status = status; this.detail = detail; }
}

let _refreshing = null;
async function refreshAccessToken() {
  if (_refreshing) return _refreshing;
  const rt = tokenStore.refresh;
  if (!rt) return null;
  _refreshing = (async () => {
    try {
      const r = await fetch(`${API_CONFIG.baseUrl}/auth/refresh`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: rt }),
      });
      if (!r.ok) { tokenStore.clear(); return null; }
      const data = await r.json();
      tokenStore.set(data.access_token, data.refresh_token, data.user);
      return data.access_token;
    } catch { tokenStore.clear(); return null; }
    finally { _refreshing = null; }
  })();
  return _refreshing;
}

async function apiCall(path, opts = {}) {
  const { auth = true, body, method = "GET", headers = {} } = opts;
  const token = auth ? tokenStore.access : null;
  const finalHeaders = {
    "Content-Type": "application/json",
    ...headers,
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  };
  const fetchOpts = { method, headers: finalHeaders };
  if (body !== undefined) fetchOpts.body = typeof body === "string" ? body : JSON.stringify(body);

  let res = await fetch(`${API_CONFIG.baseUrl}${path}`, fetchOpts);
  if (res.status === 401 && auth && token) {
    const fresh = await refreshAccessToken();
    if (fresh) {
      finalHeaders.Authorization = `Bearer ${fresh}`;
      res = await fetch(`${API_CONFIG.baseUrl}${path}`, { ...fetchOpts, headers: finalHeaders });
    }
  }
  if (!res.ok) {
    let detail;
    try { const j = await res.json(); detail = j.detail || j.error || j.message; } catch { /* */ }
    throw new ApiError(res.status, detail);
  }
  if (res.status === 204) return null;
  const ct = res.headers.get("content-type") || "";
  return ct.includes("application/json") ? res.json() : res.text();
}

const api = {
  auth: {
    login:  (email, password) => apiCall("/auth/login", { method: "POST", auth: false, body: { email, password } }),
    me:     () => apiCall("/auth/me"),
    logout: () => apiCall("/auth/logout", { method: "POST" }),
  },
  dashboard: {
    summary: () => apiCall("/dashboard/summary"),
  },
  invoices: {
    list:       (params = {}) => {
      const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v != null).map(([k, v]) => [k, String(v)])).toString();
      return apiCall(`/invoices${qs ? `?${qs}` : ""}`);
    },
    get:        (id) => apiCall(`/invoices/${id}`),
    create:     (payload) => apiCall("/invoices", { method: "POST", body: payload }),
    revalidate: (id) => apiCall(`/invoices/${id}/revalidate`, { method: "POST" }),
    submit:     (id) => apiCall(`/invoices/${id}/submit`, { method: "POST" }),
    sandboxValidate: (payload) => apiCall("/invoices/validate/sandbox", { method: "POST", auth: false, body: payload }),
  },
  exceptions: {
    list:       (params = {}) => {
      const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v != null).map(([k, v]) => [k, String(v)])).toString();
      return apiCall(`/exceptions${qs ? `?${qs}` : ""}`);
    },
    resolve:    (id, action, notes) => apiCall(`/exceptions/${id}/resolve`, { method: "POST", body: { action, notes } }),
    aiResolve:  (id) => apiCall(`/exceptions/${id}/ai-resolve`, { method: "POST" }),
  },
  vendors: {
    list:       (params = {}) => {
      const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v != null).map(([k, v]) => [k, String(v)])).toString();
      return apiCall(`/vendors${qs ? `?${qs}` : ""}`);
    },
  },
  audit: {
    list:       (params = {}) => {
      const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v != null).map(([k, v]) => [k, String(v)])).toString();
      return apiCall(`/audit${qs ? `?${qs}` : ""}`);
    },
  },
  analytics: {
    summary:    () => apiCall("/analytics"),
  },
  erp: {
    providers:  () => apiCall("/invoices/erp/providers"),
    test:       (id) => apiCall("/invoices/erp/test", { method: "POST", body: { provider_id: id } }),
  },
  engine: {
    // Sandbox endpoint — no auth required. Reports validation engine
    // capabilities (version, supported codes, rule categories).
    info: () => apiCall("/invoices/engine/info", { auth: false }),
  },
  // Health check is on the root, not /api/v1. We fetch directly.
  health: async () => {
    try {
      const baseRoot = API_CONFIG.baseUrl.replace(/\/api\/v1$/, "");
      const r = await fetch(`${baseRoot || ""}/health`, { headers: { "Content-Type": "application/json" } });
      if (!r.ok) return null;
      return r.json();
    } catch { return null; }
  },
};

// ─── ADAPTERS: backend shape → frontend shape ───────────────────────────────
// Backend states (UPPERCASE) map to demo state strings the UI already understands.
const STATE_MAP = {
  RECEIVED:   "Received",
  VALIDATED:  "Validated",
  ACCEPTED:   "Submitted to FTA",
  SUBMITTED:  "Submitted to FTA",
  EXCEPTION:  "Exception",
  REJECTED:   "Rejected",
  DRAFT:      "Draft",
};

function adaptInvoiceListItem(b) {
  // backend InvoiceListItem → demo INVOICE row shape
  return {
    id: b.id,
    num: b.invoice_number,
    buyer: b.buyer_name || b.vendor_name || "—",
    buyerAr: "",  // backend doesn't store Arabic; UI tolerates empty
    trn: b.buyer_trn || "—",
    amt: parseFloat(b.total_amount || 0),
    currency: b.currency_code,
    state: STATE_MAP[b.state] || b.state,
    rawState: b.state,
    failed: 0,    // requires detail fetch; UI shows 0 until then
    total: 112,
    date: b.invoice_date,
    aging: b.created_at ? Math.floor((Date.now() - new Date(b.created_at).getTime()) / (1000 * 60 * 60 * 24)) : 0,
  };
}

function adaptInvoiceDetail(b) {
  const failed = (b.validation_results || []).filter(r => !r.passed).length;
  return {
    id: b.id,
    num: b.invoice_number,
    buyer: b.buyer_name || b.vendor_name || "—",
    buyerAr: "",
    trn: b.buyer_trn || "—",
    amt: parseFloat(b.total_amount || 0),
    currency: b.currency_code,
    state: STATE_MAP[b.state] || b.state,
    rawState: b.state,
    failed,
    total: (b.validation_results || []).length || 112,
    date: b.invoice_date,
    aging: 0,
    lines: (b.lines || []).map(l => ({
      desc: l.description, qty: parseFloat(l.quantity), price: parseFloat(l.unit_price),
      vat: parseFloat(l.vat_rate), category: l.vat_category,
    })),
    validationResults: (b.validation_results || []).map(r => ({
      id: r.rule_id, category: r.rule_category, status: r.passed ? "pass" : "fail",
      desc: r.error_message || r.rule_id, message: r.error_message,
    })),
  };
}

function adaptException(b) {
  return {
    id: b.id,
    invoiceId: b.invoice_id,
    invoiceNum: b.invoice_number || "—",
    buyer: b.vendor_name || "—",
    buyerAr: "",
    type: b.exception_type,
    priority: b.priority,
    status: b.status,
    confidence: b.confidence_score ? parseFloat(b.confidence_score) : null,
    amount: b.total_amount ? parseFloat(b.total_amount) : 0,
    openedAt: b.opened_at,
    failed: 1, // we know there's at least one issue
    total: 112,
  };
}

function adaptAuditLog(b) {
  return {
    id: b.id,
    ts: new Date(b.created_at).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit", second: "2-digit" }),
    date: new Date(b.created_at).toDateString().slice(0, 10),
    dateAr: "",
    actor: b.actor_label || b.actor_type || "system",
    action: b.action,
    target: b.entity_type + (b.entity_id ? `:${b.entity_id.slice(0, 8)}` : ""),
    category: ({
      "invoice.create":  "create", "invoice.update": "update", "invoice.submit": "submission",
      "exception.resolve": "ai", "user.login": "auth", "report.generate": "report",
    })[b.action] || "config",
    details: b.diff || {},
  };
}

function adaptDashboard(b) {
  // Backend DashboardSummary → demo KPI shape
  const k = b.kpis || {};
  return {
    totalInvoices: k.total_invoices || 0,
    accepted:      k.accepted || 0,
    exceptions:    k.exceptions || 0,
    rejected:      k.rejected || 0,
    passRate:      k.pass_rate || 0,
    totalValue:    parseFloat(k.total_value || 0),
    byState:       b.invoices_by_state || {},
    daily:         (b.daily_volume || []).reverse(),  // backend returns desc, chart wants asc
    topFailedRules: b.top_failed_rules || [],
    recentActivity: b.recent_activity || [],
  };
}

// ─── APP MODE CONTEXT ────────────────────────────────────────────────────────
// We don't use React Context to avoid the children prop type mismatches here;
// instead a simple global + subscribe pattern, which works in a single-file artifact.

const _modeListeners = new Set();
let _appMode = (() => {
  try { return localStorage.getItem("aarama_mode") || "demo"; } catch { return "demo"; }
})();

function getMode() { return _appMode; }
function setMode(m) {
  _appMode = m;
  try { localStorage.setItem("aarama_mode", m); } catch { /* */ }
  _modeListeners.forEach(fn => fn(m));
}
function useAppMode() {
  const [mode, setLocal] = useState(_appMode);
  useEffect(() => {
    const fn = (m) => setLocal(m);
    _modeListeners.add(fn);
    return () => _modeListeners.delete(fn);
  }, []);
  return [mode, setMode];
}
// Convenience helpers used throughout
function isLiveMode(m)  { return m === "live" || m === "new"; }
function isNewMode(m)   { return m === "new"; }

// ─── DATA HOOKS ──────────────────────────────────────────────────────────────
// Each hook returns { data, loading, error, refetch }. In demo mode they
// return immediately with the hardcoded data; in live mode they fetch + adapt.

function useDashboard() {
  const [mode] = useAppMode();
  const [state, setState] = useState({ data: null, loading: mode === "live", error: null });
  const refetch = useCallback(async () => {
    if (mode === "demo") {
      setState({ loading: false, error: null, data: {
        totalInvoices: 247, accepted: 238, exceptions: 3, rejected: 6, passRate: 96.4,
        totalValue: 4528000, byState: {}, daily: [], topFailedRules: [], recentActivity: [],
      }});
      return;
    }
    if (mode === "new") {
      setState({ loading: false, error: null, data: {
        totalInvoices: 0, accepted: 0, exceptions: 0, rejected: 0, passRate: 0,
        totalValue: 0, byState: {}, daily: [], topFailedRules: [], recentActivity: [],
        isEmpty: true,
      }});
      return;
    }
    setState(s => ({ ...s, loading: true, error: null }));
    try {
      const raw = await api.dashboard.summary();
      setState({ data: adaptDashboard(raw), loading: false, error: null });
    } catch (e) {
      setState({ data: null, loading: false, error: e });
    }
  }, [mode]);
  useEffect(() => { refetch(); }, [refetch]);
  return { ...state, refetch };
}

function useInvoices(params = {}) {
  const [mode] = useAppMode();
  const [state, setState] = useState({ data: null, loading: mode === "live", error: null, total: 0 });
  const paramsKey = JSON.stringify(params);
  const refetch = useCallback(async () => {
    if (mode === "demo") {
      setState({ data: INVOICES, loading: false, error: null, total: INVOICES.length });
      return;
    }
    if (mode === "new") {
      setState({ data: [], loading: false, error: null, total: 0 });
      return;
    }
    setState(s => ({ ...s, loading: true, error: null }));
    try {
      const raw = await api.invoices.list(JSON.parse(paramsKey));
      setState({
        data: (raw.items || []).map(adaptInvoiceListItem),
        total: raw.total || 0,
        loading: false, error: null,
      });
    } catch (e) {
      setState({ data: null, loading: false, error: e, total: 0 });
    }
  }, [mode, paramsKey]);
  useEffect(() => { refetch(); }, [refetch]);
  return { ...state, refetch };
}

function useInvoice(invoiceNumOrId) {
  const [mode] = useAppMode();
  const [state, setState] = useState({ data: null, loading: !!invoiceNumOrId && mode === "live", error: null });
  const refetch = useCallback(async () => {
    if (!invoiceNumOrId) return;
    if (mode === "demo") {
      const inv = INVOICES.find(i => i.num === invoiceNumOrId || i.id === invoiceNumOrId) || INVOICES[3];
      // For demo we attach the precomputed validation rules to the failing invoice
      const enriched = { ...inv, validationResults: inv.failed > 0 ? VAL_RULES : VAL_RULES.filter(r => r.status === "pass") };
      setState({ data: enriched, loading: false, error: null });
      return;
    }
    setState(s => ({ ...s, loading: true, error: null }));
    try {
      const raw = await api.invoices.get(invoiceNumOrId);
      setState({ data: adaptInvoiceDetail(raw), loading: false, error: null });
    } catch (e) {
      setState({ data: null, loading: false, error: e });
    }
  }, [mode, invoiceNumOrId]);
  useEffect(() => { refetch(); }, [refetch]);
  return { ...state, refetch };
}

function useExceptions() {
  const [mode] = useAppMode();
  const [state, setState] = useState({ data: null, loading: mode === "live", error: null });
  const refetch = useCallback(async () => {
    if (mode === "demo") {
      const failing = INVOICES.filter(i => i.state === "Exception").map(i => ({
        id: i.num, invoiceId: i.num, invoiceNum: i.num, buyer: i.buyer, buyerAr: i.buyerAr,
        type: "VALIDATION_FAILURE", priority: "HIGH", status: "PENDING",
        amount: i.amt, failed: i.failed, total: i.total,
      }));
      setState({ data: failing, loading: false, error: null });
      return;
    }
    if (mode === "new") {
      setState({ data: [], loading: false, error: null });
      return;
    }
    setState(s => ({ ...s, loading: true, error: null }));
    try {
      const raw = await api.exceptions.list({ status: "PENDING" });
      setState({ data: (raw.items || []).map(adaptException), loading: false, error: null });
    } catch (e) {
      setState({ data: null, loading: false, error: e });
    }
  }, [mode]);
  useEffect(() => { refetch(); }, [refetch]);
  return { ...state, refetch };
}

function useAuditLog() {
  const [mode] = useAppMode();
  const [state, setState] = useState({ data: null, loading: mode === "live", error: null });
  const refetch = useCallback(async () => {
    if (mode === "demo") {
      setState({ data: null, loading: false, error: null }); // page has its own static data
      return;
    }
    setState(s => ({ ...s, loading: true, error: null }));
    try {
      const raw = await api.audit.list({ page_size: 50 });
      setState({ data: (raw.items || []).map(adaptAuditLog), loading: false, error: null });
    } catch (e) {
      setState({ data: null, loading: false, error: e });
    }
  }, [mode]);
  useEffect(() => { refetch(); }, [refetch]);
  return { ...state, refetch };
}

function useVendors() {
  const [mode] = useAppMode();
  const [state, setState] = useState({ data: null, loading: mode === "live", error: null });
  const refetch = useCallback(async () => {
    if (mode === "demo") { setState({ data: null, loading: false, error: null }); return; }
    if (mode === "new") { setState({ data: [], loading: false, error: null }); return; }
    setState(s => ({ ...s, loading: true, error: null }));
    try {
      const raw = await api.vendors.list({ page_size: 50 });
      setState({
        data: (raw.items || []).map(v => ({
          id: v.id, name: v.name, nameAr: "", trn: v.trn || "—",
          invoices: v.total_invoices || 0,
          openIssues: v.total_exceptions || 0,
          blocked: 0,  // backend doesn't compute this; would need analytics endpoint
          status: v.total_exceptions > 0 ? "blocked" : "ok",
        })),
        loading: false, error: null,
      });
    } catch (e) {
      setState({ data: null, loading: false, error: e });
    }
  }, [mode]);
  useEffect(() => { refetch(); }, [refetch]);
  return { ...state, refetch };
}

// ─── Engineering page hooks ──────────────────────────────────────────────────
//
// These hit endpoints that don't require auth, so they work in demo mode too.
// On failure (backend offline, network unreachable), they return null and the
// HowItWorks page falls back to static values.
//
// Important: we don't fabricate numbers here. The static fallback values
// already match what's true about the codebase — the backend simply *confirms*
// them. If the backend reports a different number, that's a signal something
// is wrong, not an opportunity to mislead.
function useEngineSpec() {
  const [data, setData] = useState(null);
  useEffect(() => {
    let cancelled = false;
    api.engine.info()
      .then(r => { if (!cancelled) setData(r); })
      .catch(() => { /* silent — fall back to static */ });
    return () => { cancelled = true; };
  }, []);
  return data;
}

function useBackendHealth() {
  const [data, setData] = useState(null);
  useEffect(() => {
    let cancelled = false;
    let timer;
    const ping = () => {
      api.health().then(r => { if (!cancelled) setData(r); });
    };
    ping();
    // Re-ping every 30s while the page is open
    timer = setInterval(ping, 30000);
    return () => { cancelled = true; clearInterval(timer); };
  }, []);
  return data;
}

const fmt = (n, ccy) => (ccy || "AED") + " " + (n || 0).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const fmtC = (n) => n >= 1000000 ? "AED " + (n / 1e6).toFixed(2) + "M" : n >= 1000 ? "AED " + (n / 1000).toFixed(1) + "K" : "AED " + n;

// ─── PRIMITIVES ────────────────────────────────────────────────────────────────
function Card({ T, children, className, style, onClick, accent, id }) {
  const isDark = T.isDark;
  return (
    <div id={id} onClick={onClick} className={className || ""}
      style={{
        background: T.surface,
        border: "1px solid " + T.border,
        borderRadius: T.rLg,
        cursor: onClick ? "pointer" : "default",
        ...(isDark ? { boxShadow: "0 1px 3px rgba(0,0,0,0.5), inset 0 1px 0 rgba(255,255,255,0.04)" } : {}),
        ...(accent ? { borderLeft: `3px solid ${T.accent}` } : {}),
        ...(style || {})
      }}>
      {children}
    </div>
  );
}

// Semantic status colors — single source of truth
const SEMANTIC_COLORS = {
  pass:    { bg: "#DCFCE7", fg: "#15803D", b: "#86EFAC" },   // green — submitted, clean
  success: { bg: "#DCFCE7", fg: "#15803D", b: "#86EFAC" },
  fail:    { bg: "#FEF2F2", fg: "#DC2626", b: "#FCA5A5" },   // red — brighter, more urgent
  warn:    { bg: "#FFFBEB", fg: "#B45309", b: "#FCD34D" },   // amber — at-risk
  info:    { bg: "#EFF6FF", fg: "#2563EB", b: "#93C5FD" },   // blue — validated/neutral
  neutral: { bg: "#F8FAFC", fg: "#475569", b: "#E2E8F0" },
  purple:  { bg: "#F5F3FF", fg: "#7C3AED", b: "#C4B5FD" },   // violet — AI/unique feature
  amber:   { bg: "#FFFBEB", fg: "#B45309", b: "#FCD34D" },
};
const SEMANTIC_COLORS_DARK = {
  pass:    { bg: "#052E16", fg: "#4ADE80", b: "#14532D" },
  success: { bg: "#052E16", fg: "#4ADE80", b: "#14532D" },
  fail:    { bg: "#450A0A", fg: "#FCA5A5", b: "#7F1D1D" },
  warn:    { bg: "#422006", fg: "#FCD34D", b: "#713F12" },
  info:    { bg: "#0C1A3D", fg: "#93C5FD", b: "#1E3A8A" },
  neutral: { bg: "#1E2938", fg: "#94A3B8", b: "#334155" },
  purple:  { bg: "#2E1065", fg: "#C4B5FD", b: "#4C1D95" },
  amber:   { bg: "#422006", fg: "#FCD34D", b: "#713F12" },
};

function Pill({ kind, children, size, dark }) {
  // Institutional pill: dot + label, no filled background
  // For state communication on tables, this is the Avalara/Sovos pattern.
  // The dot carries the colour; the label stays readable in the dominant text color.
  const palette = dark ? SEMANTIC_COLORS_DARK : SEMANTIC_COLORS;
  const s = palette[kind] || palette.neutral;
  const dotColor = kind === "pass" || kind === "success" ? "#15803D"
                 : kind === "fail" ? "#9F1853"
                 : kind === "warn" ? "#8A3800"
                 : kind === "info" ? "#1B2A4A"
                 : kind === "purple" ? "#6D28D9"
                 : s.fg;
  const labelColor = dark
    ? "#E5E7EB"
    : kind === "fail" ? "#9F1853"
    : kind === "warn" ? "#8A3800"
    : kind === "pass" || kind === "success" ? "#15803D"
    : "#374151";
  return (
    <span className="inline-flex items-center gap-1.5 tabular-nums whitespace-nowrap" style={{
      background: "transparent",
      color: labelColor,
      border: "none",
      padding: size === "xs" ? "0 0" : "0 0",
      fontSize: size === "xs" ? 11 : 12,
      fontWeight: 500,
      letterSpacing: "0.005em",
    }}>
      <span style={{
        width: 6, height: 6, borderRadius: "50%",
        background: dotColor, display: "inline-block",
        flexShrink: 0,
      }} />
      {children}
    </span>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
// PROVENANCE — wraps any data point; click reveals where the value came from
// ═══════════════════════════════════════════════════════════════════════════
// Usage:
//   <Provenance source="SAP B1" field="OINV.CardCode" syncedAt="2 min ago"
//                ruleId="IBR-CO-15" raw="100345678902345">
//     <span className="...">{value}</span>
//   </Provenance>
//
// Renders the wrapped content with a subtle underline-on-hover. Click opens
// a small popover anchored to the element, showing the data lineage.
function Provenance({ T, source, field, syncedAt, ruleId, raw, spec, note, children, anchor = "bottom-start" }) {
  const [open, setOpen] = useState(false);
  const triggerRef = useRef(null);
  const popRef = useRef(null);
  const [pos, setPos] = useState({ top: 0, left: 0 });

  useEffect(() => {
    if (!open) return;
    const onDoc = (e) => {
      if (popRef.current?.contains(e.target) || triggerRef.current?.contains(e.target)) return;
      setOpen(false);
    };
    const onKey = (e) => { if (e.key === "Escape") setOpen(false); };
    document.addEventListener("mousedown", onDoc);
    document.addEventListener("keydown", onKey);
    return () => { document.removeEventListener("mousedown", onDoc); document.removeEventListener("keydown", onKey); };
  }, [open]);

  useEffect(() => {
    if (!open || !triggerRef.current) return;
    const r = triggerRef.current.getBoundingClientRect();
    setPos({
      top:  r.bottom + window.scrollY + 6,
      left: r.left   + window.scrollX,
    });
  }, [open]);

  return (
    <>
      <span
        ref={triggerRef}
        onClick={(e) => { e.stopPropagation(); setOpen(v => !v); }}
        style={{
          display: "inline-block",
          cursor: "help",
          borderBottom: open ? `1px dotted ${T.accent}` : "1px dotted transparent",
          transition: "border-color 0.15s",
        }}
        onMouseEnter={(e) => { if (!open) e.currentTarget.style.borderBottomColor = T.border; }}
        onMouseLeave={(e) => { if (!open) e.currentTarget.style.borderBottomColor = "transparent"; }}
      >
        {children}
      </span>
      {open && (
        <div ref={popRef}
          style={{
            position: "absolute", top: pos.top, left: pos.left, zIndex: 9999,
            minWidth: 320, maxWidth: 420,
            background: T.surface, border: `1px solid ${T.border}`,
            borderRadius: T.rMd,
            boxShadow: "0 10px 32px rgba(0,0,0,0.16), 0 2px 8px rgba(0,0,0,0.06)",
            fontFamily: T.fontUI, fontSize: 12, color: T.text,
            overflow: "hidden",
          }}
        >
          <div style={{ padding: "10px 14px", background: T.bg, borderBottom: `1px solid ${T.border}`, display: "flex", alignItems: "center", justifyContent: "space-between" }}>
            <span style={{ fontSize: 11, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.12em", color: T.sub_text }}>Data lineage</span>
            <button onClick={(e) => { e.stopPropagation(); setOpen(false); }} style={{ background: "none", border: "none", cursor: "pointer", padding: 0, color: T.sub_text, fontSize: 16, lineHeight: 1 }}>×</button>
          </div>
          <div style={{ padding: "12px 14px", display: "flex", flexDirection: "column", gap: 8 }}>
            {source && (
              <div>
                <div style={{ fontSize: 11, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.1em", color: T.sub_text, marginBottom: 2 }}>Source</div>
                <div style={{ fontSize: 13, fontWeight: 600, color: T.text }}>{source}</div>
              </div>
            )}
            {field && (
              <div>
                <div style={{ fontSize: 11, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.1em", color: T.sub_text, marginBottom: 2 }}>Field path</div>
                <div style={{ fontSize: 12, color: T.text, fontFamily: T.fontMono, wordBreak: "break-all" }}>{field}</div>
              </div>
            )}
            {raw !== undefined && raw !== null && (
              <div>
                <div style={{ fontSize: 11, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.1em", color: T.sub_text, marginBottom: 2 }}>Raw value</div>
                <div style={{ fontSize: 12, color: T.text, fontFamily: T.fontMono, background: T.bg, padding: "4px 8px", borderRadius: T.rSm, border: `1px solid ${T.border}` }}>{String(raw)}</div>
              </div>
            )}
            {ruleId && (
              <div>
                <div style={{ fontSize: 11, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.1em", color: T.sub_text, marginBottom: 2 }}>Validated by</div>
                <div style={{ fontSize: 12, color: T.text, fontFamily: T.fontMono }}>{ruleId}</div>
              </div>
            )}
            {spec && (
              <div>
                <div style={{ fontSize: 11, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.1em", color: T.sub_text, marginBottom: 2 }}>Specification</div>
                <div style={{ fontSize: 12, color: T.text }}>{spec}</div>
              </div>
            )}
            {syncedAt && (
              <div>
                <div style={{ fontSize: 11, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.1em", color: T.sub_text, marginBottom: 2 }}>Last synced</div>
                <div style={{ fontSize: 12, color: T.text }}>{syncedAt}</div>
              </div>
            )}
            {note && (
              <div style={{ marginTop: 4, paddingTop: 8, borderTop: `1px solid ${T.border}`, fontSize: 12, color: T.sub_text, lineHeight: 1.45 }}>
                {note}
              </div>
            )}
          </div>
        </div>
      )}
    </>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
// TOOLTIP — hover (desktop) or tap (mobile) explanation for jargon terms
// ═══════════════════════════════════════════════════════════════════════════
// Usage:
//   <Tooltip T={T} term="PINT-AE" def="Peppol International Invoice — UAE specialisation. v1.0.1 published by UAE MoF.">
//     PINT-AE
//   </Tooltip>
function Tooltip({ T, term, def, spec, children }) {
  const [open, setOpen] = useState(false);
  const ref = useRef(null);
  const [pos, setPos] = useState({ top: 0, left: 0 });

  useEffect(() => {
    if (!open || !ref.current) return;
    const r = ref.current.getBoundingClientRect();
    setPos({ top: r.bottom + window.scrollY + 4, left: r.left + window.scrollX });
  }, [open]);

  return (
    <>
      <span
        ref={ref}
        onMouseEnter={() => setOpen(true)}
        onMouseLeave={() => setOpen(false)}
        onClick={(e) => { e.stopPropagation(); setOpen(v => !v); }}
        style={{
          borderBottom: `1px dashed ${T.sub_text}`,
          cursor: "help",
          padding: "0 1px",
        }}
      >
        {children}
      </span>
      {open && (
        <div
          style={{
            position: "absolute", top: pos.top, left: pos.left, zIndex: 9999,
            maxWidth: 320, minWidth: 220,
            background: T.surface, border: `1px solid ${T.border}`,
            borderRadius: T.rSm,
            boxShadow: "0 6px 20px rgba(0,0,0,0.12)",
            padding: "8px 12px", fontFamily: T.fontUI,
            pointerEvents: "none",
          }}
        >
          {term && <div style={{ fontSize: 11, fontWeight: 700, color: T.accent, marginBottom: 3, fontFamily: T.fontMono }}>{term}</div>}
          <div style={{ fontSize: 12, color: T.text, lineHeight: 1.4 }}>{def}</div>
          {spec && <div style={{ fontSize: 11, color: T.sub_text, marginTop: 4, fontStyle: "italic" }}>{spec}</div>}
        </div>
      )}
    </>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
// WHY THIS MATTERS — explains the business case for any screen or feature
// ═══════════════════════════════════════════════════════════════════════════
// Usage:
//   <WhyThisMatters T={T} title="Why schema mapping matters"
//     bullets={[
//       { for: "AP team", reason: "..." },
//       { for: "Finance director", reason: "..." },
//     ]}
//   />
function WhyThisMatters({ T, title, lead, bullets = [], cta, id }) {
  // Starts CLOSED — product data is primary, context is on demand
  const storageKey = `wtm_${title?.slice(0,20).replace(/\s/g,'_')}`;
  const [open, setOpen] = useState(() => {
    try { return sessionStorage.getItem(storageKey) === "1"; } catch { return false; }
  });
  const toggle = () => setOpen(v => {
    try { sessionStorage.setItem(storageKey, v ? "0" : "1"); } catch {}
    return !v;
  });
  return (
    <div id={id} style={{ borderBottom: `1px solid ${T.border}`, fontFamily: T.fontUI }}>
      <button onClick={toggle} style={{
        display: "flex", alignItems: "center", gap: 8,
        width: "100%", background: "none", border: "none",
        padding: "7px 24px", cursor: "pointer", textAlign: "left",
      }}>
        <HelpCircle size={12} strokeWidth={2} style={{ color: T.sub_text, opacity: 0.6, flexShrink: 0 }} />
        <span style={{ fontSize: 11, color: T.sub_text, fontWeight: 400 }}>{title}</span>
        <span style={{ marginLeft: "auto", fontSize: 11, color: T.sub_text, opacity: 0.4 }}>{open ? "−" : "+"}</span>
      </button>
      {open && (
        <div style={{ padding: "10px 24px 14px", borderTop: `1px solid ${T.border}`, background: T.bg }}>
          {lead && <div style={{ fontSize: 12, color: T.sub_text, lineHeight: 1.55, marginBottom: bullets.length ? 8 : 0 }}>{lead}</div>}
          {bullets.map((b, i) => (
            <div key={i} style={{ display: "flex", gap: 12, alignItems: "baseline", marginTop: 6 }}>
              <span style={{ flexShrink: 0, fontSize: 11, fontWeight: 600, color: T.accent, minWidth: 120 }}>{b.for}</span>
              <span style={{ fontSize: 12, color: T.sub_text, lineHeight: 1.5 }}>{b.reason}</span>
            </div>
          ))}
          {cta && <div style={{ marginTop: 8, fontSize: 11, color: T.sub_text, fontStyle: "italic" }}>{cta}</div>}
        </div>
      )}
    </div>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
// useLoadingAction — wraps async callbacks with a visible loading state
// ═══════════════════════════════════════════════════════════════════════════
// Usage:
//   const { loading, run } = useLoadingAction(400);
//   <Btn onClick={() => run(async () => { doThing(); showToast("Done"); })}
//        disabled={loading}>{loading ? "Working…" : "Click me"}</Btn>
function useLoadingAction(minMs = 500) {
  const [loading, setLoading] = useState(false);
  const run = useCallback(async (fn) => {
    setLoading(true);
    const t0 = Date.now();
    try {
      await fn?.();
    } finally {
      const elapsed = Date.now() - t0;
      const remaining = Math.max(0, minMs - elapsed);
      setTimeout(() => setLoading(false), remaining);
    }
  }, [minMs]);
  return { loading, run };
}

// ═══════════════════════════════════════════════════════════════════════════
// TOAST — lightweight feedback for actions that don't open a modal
// ═══════════════════════════════════════════════════════════════════════════
const ToastContext = React.createContext({ push: () => {} });

function ToastProvider({ T, children }) {
  const [toasts, setToasts] = useState([]);
  const push = useCallback((msg, kind = "info") => {
    const id = Math.random().toString(36).slice(2, 8);
    setToasts(t => [...t, { id, msg, kind }]);
    const dismissMs = (msg?.body || msg?.title?.length > 40) ? 5000 : 3200; setTimeout(() => setToasts(t => t.filter(x => x.id !== id)), dismissMs);
  }, []);
  return (
    <ToastContext.Provider value={{ push }}>
      {children}
      <div style={{
        position: "fixed", bottom: 80, right: 24, zIndex: 10000,
        display: "flex", flexDirection: "column", gap: 8, alignItems: "flex-end",
      }}>
        {toasts.map(t => (
          <div key={t.id}
            style={{
              minWidth: 240, maxWidth: 360,
              background: T.surface, border: `1px solid ${T.border}`,
              borderLeft: `3px solid ${t.kind === "pass" ? "#16A34A" : t.kind === "fail" ? "#DC2626" : t.kind === "warn" ? "#F59E0B" : T.accent}`,
              borderRadius: T.rSm,
              padding: "10px 14px",
              fontSize: 13, color: T.text, fontFamily: T.fontUI,
              boxShadow: "0 6px 20px rgba(0,0,0,0.12)",
              animation: "toastSlide 0.25s cubic-bezier(0.16,1,0.3,1)",
            }}>
            {t.msg}
          </div>
        ))}
      </div>
      <style>{`@keyframes toastSlide { from { transform: translateX(20px); opacity: 0; } to { transform: translateX(0); opacity: 1; } }`}</style>
    </ToastContext.Provider>
  );
}

const useToast = () => useContext(ToastContext);

// ─── DEMO SHELL CONTEXT ────────────────────────────────────────────────────────
// When hideDemoUI=true the product renders clean — no DEMO badge, no Demo journeys
// tab, no Mobile view toggle, no White-label preview widget. A thin DemoShell
// wrapper renders those controls externally so the product looks like a product.
//
// The bridge ref lets DemoShell read and drive App state (theme, viewport, journeys)
// without lifting all that state out of App. App registers callbacks into the bridge
// on mount; DemoShell reads them through the same context.
const DemoUIContext = React.createContext({ hideDemoUI: false, bridge: null });
const useDemoUI = () => useContext(DemoUIContext);

function Btn({ T, kind, children, onClick, icon: Icon, size, disabled, id }) {
  const primary = !kind || kind === "primary";
  const isDark = T.isDark;
  const secondaryBg = isDark ? (T.bg2 || "#1A2826") : "transparent";
  return (
    <button id={id} onClick={onClick} disabled={disabled}
      className="font-medium flex items-center gap-1.5 transition focus-visible:outline-none"
      style={{
        background: primary ? T.accent : secondaryBg,
        color: primary ? (T.accentText || "#fff") : T.text,
        border: "1px solid " + (primary ? T.accent : T.border),
        borderRadius: T.rBtn,
        padding: size === "sm" ? "4px 10px" : "7px 14px",
        fontSize: size === "sm" ? 11 : 12,
        fontWeight: primary ? 600 : 500,
        opacity: disabled ? 0.5 : 1,
        cursor: disabled ? "not-allowed" : "pointer",
        fontFamily: T.fontUI,
        boxShadow: primary && !disabled ? `0 1px 3px ${T.accent}40, 0 1px 2px rgba(0,0,0,0.06)` : "none",
        outline: "none",
      }}
      onFocus={e => { if (e.target.matches(':focus-visible')) e.target.style.outline = `2px solid ${T.accent}`; e.target.style.outlineOffset = "2px"; }}
      onBlur={e => { e.target.style.outline = "none"; }}>
      {Icon && <Icon size={size === "sm" ? 11 : 13} strokeWidth={2.25} />}
      {children}
    </button>
  );
}

function Toggle({ T, on, onToggle }) {
  return (
    <button onClick={onToggle} style={{ position: "relative", width: 36, height: 20, flexShrink: 0 }}>
      <div style={{ position: "absolute", inset: 0, background: on ? T.accent : T.border, borderRadius: 999, transition: "background 0.2s" }} />
      <div style={{ position: "absolute", top: 4, width: 12, height: 12, background: "#fff", borderRadius: 999, left: on ? 20 : 4, transition: "left 0.2s", boxShadow: "0 1px 2px rgba(0,0,0,0.2)" }} />
    </button>
  );
}

function Sparkline({ data, color }) {
  const max = Math.max(...data), min = Math.min(...data), w = 240, h = 32;
  const pts = data.map((v, i) => { const x = (i / (data.length - 1)) * w; const y = h - ((v - min) / (max - min || 1)) * h; return x.toFixed(1) + "," + y.toFixed(1); }).join(" ");
  return <svg width="100%" height={h} viewBox={`0 0 ${w} ${h}`} preserveAspectRatio="none"><polyline points={pts} fill="none" stroke={color} strokeWidth="1.5" opacity="0.7" /><polyline points={`0,${h} ${pts} ${w},${h}`} fill={color} opacity="0.08" /></svg>;
}

function KV({ T, label, value, mono, bold, warn }) {
  return <div className="flex items-baseline justify-between gap-3"><span className="text-[15px]" style={{ color: T.sub_text }}>{label}</span><span className="text-[15px] text-right" style={{ color: warn ? "#991B1B" : T.text, fontWeight: bold ? 600 : 400, fontFamily: mono ? T.fontMono : T.fontUI }}>{value}</span></div>;
}

function AITrace({ T, trace, t }) {
  const [open, setOpen] = useState(false);
  const { push: pushToast } = useToast();
  return (
    <div className="mt-2" style={{ background: T.bg, border: "1px solid " + T.border, borderRadius: T.rSm }}>
      <button onClick={() => setOpen(!open)} className="w-full flex items-center gap-2 px-3 py-2">
        <Brain size={12} style={{ color: T.accent }} strokeWidth={2.25} />
        <span className="text-[15px] font-semibold" style={{ color: T.text }}>{t.actions.applyFix.includes("تطبيق") ? "محلل الذكاء الاصطناعي" : "AI diagnostics"}</span>
        <span className="text-[18px] px-1.5 py-0.5 font-semibold" style={{ background: T.accentSoft, color: T.accent, borderRadius: T.rSm }}>{trace.tier} · {trace.confidence}% · {trace.latency}</span>
        <span className="flex-1" />
        {open ? <ChevronUp size={12} style={{ color: T.sub_text }} /> : <ChevronDown size={12} style={{ color: T.sub_text }} />}
      </button>
      {open && (
        <div className="px-3 pb-3 space-y-2.5 border-t" style={{ borderColor: T.border }}>
          <div className="pt-2.5">
            <div className="text-[11px] uppercase font-bold mb-1" style={{ color: T.sub_text, letterSpacing: "0.14em" }}>{t.resolver.diagnosis}</div>
            <div className="text-[15px]" style={{ color: T.text, lineHeight: 1.5 }}>{trace.plain}</div>
          </div>
          <div>
            <div className="text-[11px] uppercase font-bold mb-1" style={{ color: T.sub_text, letterSpacing: "0.14em" }}>{t.resolver.reasoning}</div>
            {trace.reasoning.map((r, i) => <div key={i} className="text-[15px]" style={{ color: T.sub_text, fontFamily: T.fontMono }}>{r}</div>)}
          </div>
          <div className="flex items-center gap-2">
            <div className="flex-1">
              <div className="text-[11px] uppercase font-bold mb-1" style={{ color: T.sub_text, letterSpacing: "0.14em" }}>{t.resolver.suggested}</div>
              <code className="text-[15px]" style={{ color: T.text, fontFamily: T.fontMono }}>{trace.suggestion}</code>
            </div>
            <Btn T={T} icon={Check} size="sm" onClick={(e) => { e.stopPropagation(); pushToast?.({ kind: "info", title: t.dir === "rtl" ? "تعليمات الإصلاح مُرسلة" : "Fix instruction sent", body: t.dir === "rtl" ? "تم إرسال التعليمات إلى ERP المصدر · لا يتم تعديل البيانات في Aarama" : "Sent to source ERP for correction. Aarama never modifies invoice data — corrections happen at source." }); }}>{t.actions.applyFix}</Btn>
          </div>
          <div className="text-[15px]" style={{ color: T.sub_text }}><code style={{ fontFamily: T.fontMono }}>{t.resolver.pattern}: {trace.pattern}</code></div>

          {/* ── LLM Guardrails panel — proof of the engine architecture ─── */}
          <div style={{ marginTop: 10, padding: "10px 12px", background: T.bg, border: `1px solid ${T.border}`, borderRadius: T.rSm }}>
            <div className="text-[11px] uppercase font-bold mb-2" style={{ color: T.sub_text, letterSpacing: "0.14em" }}>
              {t.dir === "rtl" ? "محرك القرار · الشفافية" : "Decision engine · transparency"}
            </div>
            {trace.tier.startsWith("deterministic") ? (
              <div style={{ display: "grid", gap: 6 }}>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12 }}>
                  <span style={{ color: T.sub_text }}>{t.dir === "rtl" ? "المسار" : "Path"}</span>
                  <span style={{ color: "#15803D", fontWeight: 600, fontFamily: T.fontMono }}>
                    <Check size={11} strokeWidth={2.5} style={{ display: "inline", verticalAlign: "middle", marginRight: 4 }} />
                    {t.dir === "rtl" ? "حتمي — لم يتم استخدام LLM" : "Deterministic — no LLM invoked"}
                  </span>
                </div>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12 }}>
                  <span style={{ color: T.sub_text }}>{t.dir === "rtl" ? "القاعدة" : "Rule"}</span>
                  <code style={{ color: T.text, fontFamily: T.fontMono }}>{trace.pattern}</code>
                </div>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12 }}>
                  <span style={{ color: T.sub_text }}>{t.dir === "rtl" ? "زمن الاستجابة" : "Latency"}</span>
                  <span style={{ color: T.text, fontFamily: T.fontMono }}>{trace.latency}</span>
                </div>
                <div style={{ marginTop: 4, fontSize: 11, color: T.sub_text, fontStyle: "italic", lineHeight: 1.4 }}>
                  {t.dir === "rtl"
                    ? "60٪ من الاستثناءات تُحل بـ 39 قاعدة حتمية. لا توجد بيانات مُرسلة إلى أي LLM. زمن استجابة قابل للتنبؤ."
                    : "~60% of exceptions resolve via 39 deterministic rules. Zero data sent to any LLM. Sub-50ms predictable latency."}
                </div>
              </div>
            ) : (
              <div style={{ display: "grid", gap: 6 }}>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12 }}>
                  <span style={{ color: T.sub_text }}>{t.dir === "rtl" ? "المسار" : "Path"}</span>
                  <span style={{ color: "#B45309", fontWeight: 600, fontFamily: T.fontMono }}>
                    <Brain size={11} strokeWidth={2.5} style={{ display: "inline", verticalAlign: "middle", marginRight: 4 }} />
                    {t.dir === "rtl" ? "LLM مع حواجز حماية" : "LLM with guardrails"}
                  </span>
                </div>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12 }}>
                  <span style={{ color: T.sub_text }}>{t.dir === "rtl" ? "النموذج" : "Model"}</span>
                  <code style={{ color: T.text, fontFamily: T.fontMono }}>llama-3.3-70b-versatile</code>
                </div>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12 }}>
                  <span style={{ color: T.sub_text }}>{t.dir === "rtl" ? "حجم السياق المُرسل" : "Context sent"}</span>
                  <code style={{ color: T.text, fontFamily: T.fontMono }}>{Math.round(trace.confidence / 2.5) || 38} tokens</code>
                </div>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12 }}>
                  <span style={{ color: T.sub_text }}>{t.dir === "rtl" ? "حالة PII" : "PII status"}</span>
                  <span style={{ color: "#15803D", fontFamily: T.fontMono }}>
                    <Check size={11} strokeWidth={2.5} style={{ display: "inline", verticalAlign: "middle", marginRight: 4 }} />
                    {t.dir === "rtl" ? "مُنقّى · لا توجد PII مُرسلة" : "Redacted · no PII sent"}
                  </span>
                </div>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12 }}>
                  <span style={{ color: T.sub_text }}>{t.dir === "rtl" ? "حد الثقة" : "Confidence floor"}</span>
                  <span style={{ color: T.text, fontFamily: T.fontMono }}>{trace.confidence}% / 70%</span>
                </div>
                <div style={{ marginTop: 4, fontSize: 11, color: T.sub_text, fontStyle: "italic", lineHeight: 1.4 }}>
                  {t.dir === "rtl"
                    ? "يُستخدم LLM فقط عندما تكون القواعد الحتمية غير حاسمة. يتم اقتطاع السياق إلى أرقام الحقول والقاعدة فقط — لا توجد بيانات فاتورة أو أسماء أطراف."
                    : "LLM only used when deterministic rules are inconclusive. Context is reduced to field path + rule ID + value pattern — never invoice content, never party names. Below 70% confidence triggers human review, not auto-apply."}
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
// ═══════════════════════════════════════════════════════════════════════════
// DEMO DIRECTOR — v3.21.0 "the killer machine"
//
// 19 customer journeys across 5 categories. One click to start any journey.
// Navigates pages, shows captions, highlights elements. Pause / scrub / speed.
// Replaces the old "Auto-demo 9 pages" bottom-right button.
// ═══════════════════════════════════════════════════════════════════════════

const JOURNEY_CATEGORIES = [
  {
    id: "setup",
    label: "Setup & Integration",
    labelAr: "الإعداد والتكامل",
    icon: "Plug",
    color: "#1B2A4A",
    desc: "First conversation with a prospect — how Aarama connects to your ERP",
    journeys: [
      {
        id: "connect-erp", default: true,
        label: "Connect your first ERP", labelAr: "توصيل ERP الأول",
        duration: "~90s",
        desc: "From landing to live sync — the complete ERP onboarding journey",
        steps: [
          { page: "erpSync",       caption: "ERP sync page. Five connectors available — SAP B1, Tally, Zoho, Xero, QuickBooks. Each already has full field mappings configured.", dur: 4000 },
          { page: "erpSync",       caption: "Click '+ Add connector'. This starts the 6-step wizard that shows how a customer connects from scratch.", dur: 3500, hint: "add-connector" },
          { page: "erpSync",       caption: "Step 1: Choose ERP. All five show 'READY' — mappings are pre-configured. We pick SAP Business One.", dur: 4000 },
          { page: "erpSync",       caption: "Step 2: Authentication. SAP credentials — hostname, port, username, password, company database. Stored encrypted in Azure Key Vault. Key never leaves the HSM.", dur: 5000 },
          { page: "erpSync",       caption: "Step 3: Schema discovery. Aarama scans the SAP database — 247 tables, 8,463 fields detected. Invoice tables identified: OINV, INV1, OADM, OCRD.", dur: 5000 },
          { page: "erpSync",       caption: "Step 4: Auto-mapping. 11 fields mapped at >90% confidence. 3 need your review — custom fields with ambiguous matches.", dur: 5000 },
          { page: "erpSync",       caption: "Step 5: Test sync. 10 sample invoices pulled. 8 pass, 2 need fixes. Fixes are reported back to the source ERP — not resolved in Aarama.", dur: 5000 },
          { page: "erpSync",       caption: "Step 6: Activate. Aarama will pull invoices every 5 minutes. Read-only access. You stay in SAP — Aarama is invisible.", dur: 5000 },
          { page: "schemaMapping", caption: "Schema Mapping page. This is the actual mapping engine. Every row is a field-level transformation — source path, transform function, target UBL 2.1 path, and the rule IDs that validate it.", dur: 6000 },
        ],
      },
      {
        id: "first-sync",
        label: "Run your first sync", labelAr: "تشغيل أول مزامنة",
        duration: "~75s",
        desc: "Watch invoices stream in, validate in real time, and exceptions surface automatically",
        steps: [
          { page: "erpSync",    caption: "ERP sync page — SAP Business One connected, 14 field mappings. Click 'Trigger sync' to pull invoices from your ERP.", dur: 4000 },
          { page: "erpSync",    caption: "Invoices streaming in. Each one passes through the validation engine as it arrives — no batch, no delay.", dur: 4000 },
          { page: "erpSync",    caption: "GIS-2026-0008: FAIL — SB-AE-007, currency USD on domestic B2B. The rule fires instantly. Fix instruction already staged.", dur: 4000 },
          { page: "erpSync",    caption: "GIS-2026-0004: FAIL — IBR-CO-15, TRN 14 digits instead of 15. Classic SAP B1 field-length truncation. Known pattern.", dur: 4000 },
          { page: "erpSync",    caption: "GIS-2026-0001: PASS — all 112 rules passed. Ready to sign and submit to FTA.", dur: 3000 },
          { page: "erpSync",    caption: "Sync complete. 12 invoices processed. Results: 9 pass, 3 exceptions. Each exception has a diagnosis and a fix instruction.", dur: 4000 },
          { page: "exceptions", caption: "Exceptions page auto-populates. 91% auto-diagnosed by the deterministic engine. Average response time <1s.", dur: 5000 },
        ],
      },
      {
        id: "schema-deep-dive",
        label: "Schema mapping deep-dive", labelAr: "استعراض عميق لتخطيط المخطط",
        duration: "~60s",
        desc: "Show a technical audience exactly how field mapping works — no black box",
        steps: [
          { page: "schemaMapping", caption: "Schema Mapping page. This is NOT a marketing diagram — it's the actual transformation engine running in production.", dur: 4000 },
          { page: "schemaMapping", caption: "Each row is one field: source path in the ERP, transformation function applied, target UBL 2.1 XPath, and the rule IDs that validate it.", dur: 5000 },
          { page: "schemaMapping", caption: "Example: OINV.DocNum → prefix('GIS-2026-') → cbc:ID. The prefix ensures invoice number uniqueness per IBR-001-AE. Traceable.", dur: 5000 },
          { page: "schemaMapping", caption: "Bilal's IBR-CO-15 scenario: Buyer TRN '10087654321009' → 14 digits → REJECT. Rule fires before any LLM involvement. Deterministic, <50ms.", dur: 5000 },
          { page: "schemaMapping", caption: "Adding a new mapping: one row in the YAML config file. No new transformer classes, no platform redeploy. Every change reviewable in a PR.", dur: 4000 },
          { page: "schemaMapping", caption: "Cross-ERP unification: SAP B1 + Tally + Zoho → single PINT-AE sequence for FTA. Three different schemas, one output format. Jaskiran's point.", dur: 5000 },
        ],
      },
    ],
  },
  {
    id: "daily",
    label: "Daily Operations",
    labelAr: "العمليات اليومية",
    icon: "Calendar",
    color: "#1B2A4A",
    desc: "AP clerk's workday — from exceptions to clean submissions",
    journeys: [
      {
        id: "morning-triage", default: true,
        label: "Start your day", labelAr: "بدء يومك",
        duration: "~45s",
        desc: "Dashboard to exceptions — the 5-minute morning triage routine",
        steps: [
          { page: "dashboard",   caption: "Dashboard. Four numbers: 38 sent today via Peppol, 206 queued, 3 exceptions, 96.4% pass rate. The 3 exceptions are highlighted — those are today's task.", dur: 4000 },
          { page: "dashboard",   caption: "Sample data lineage: 247 invoices from a synthetic SAP B1 connector. Every number has a traceable source — click the (i) to inspect.", dur: 3500 },
          { page: "exceptions",  caption: "Exceptions page. Three invoices are blocked from FTA submission. Each has an auto-diagnosis already. No detective work needed.", dur: 4000 },
          { page: "exceptions",  caption: "91% of exceptions are auto-diagnosed by the deterministic engine. The remaining 9% use the LLM — with explicit guardrails. Response time: <1s.", dur: 4000 },
          { page: "exceptions",  caption: "Each exception card shows: the rule that fired, the exact field in SAP that needs fixing, and the corrected value. Fix happens in the ERP — not in Aarama.", dur: 5000 },
        ],
      },
      {
        id: "fix-trn",
        label: "Fix a TRN truncation (IBR-CO-15)", labelAr: "إصلاح اقتطاع TRN",
        duration: "~60s",
        desc: "Most common UAE e-invoicing error — SAP B1 field-length mismatch",
        steps: [
          { page: "exceptions",    caption: "GIS-2026-0004: IBR-CO-15 failure. Buyer TRN is 14 digits — UAE requires exactly 15. Pattern: TRN_TRUNCATION_TRAILING. Confidence: 94%.", dur: 5000 },
          { page: "exceptions",    caption: "Deterministic engine fired — no LLM needed. Rule matched in 32ms. Fix already staged: update SAP B1 Business Partner TRN from '10087654321009' to '100876543210009'.", dur: 5000 },
          { page: "invoiceDetail", caption: "Invoice detail for GIS-2026-0004. Failed ADNOC Distribution — 14-digit TRN. Validation results show exactly which rules passed and which failed.", dur: 5000 },
          { page: "exceptions",    caption: "AI Decision Engine panel: Deterministic path — zero LLM invoked. Rule: TRN_TRUNCATION_TRAILING. Latency: 32ms. Pattern detected: trailing digit missing from SAP B1 UDF.", dur: 5000 },
          { page: "exceptions",    caption: "Click 'Send fix instruction'. Fix is pushed back to source ERP. Aarama never modifies invoice data — corrections happen where they belong.", dur: 4000 },
        ],
      },
      {
        id: "fix-currency",
        label: "Fix a currency mismatch (SB-AE-007)", labelAr: "إصلاح عدم تطابق العملة",
        duration: "~60s",
        desc: "USD invoice on UAE domestic B2B supply — deterministic rejection",
        steps: [
          { page: "exceptions",    caption: "GIS-2026-0008: SB-AE-007 failure. Invoice currency is USD. Buyer is UAE TRN-registered. SB-AE-007: domestic B2B supply must invoice in AED.", dur: 5000 },
          { page: "exceptions",    caption: "Fix: change currency field in SAP from USD to AED. Converted amount provided: AED 220,350.00 at CBUAE rate 3.6725 (invoice date).", dur: 4000 },
          { page: "exceptions",    caption: "This is a deterministic rule — no LLM involved. UAE Central Bank rate is looked up from the FTA-approved rate table. Takes 12ms end-to-end.", dur: 4000 },
          { page: "exceptions",    caption: "Once corrected in SAP and re-synced, this invoice will pass all 112 rules and move to the sign stage automatically.", dur: 4000 },
        ],
      },
      {
        id: "submit-invoice",
        label: "Submit a clean invoice to FTA", labelAr: "إرسال فاتورة سليمة إلى FTA",
        duration: "~75s",
        desc: "Validation → ECDSA sign → Peppol submission → FTA acknowledgement",
        steps: [
          { page: "invoices",      caption: "Invoices list. GIS-2026-0001 — Emirates Steel Arkan. AED 1,346,625. Status: Validated. All 10 rules passed.", dur: 4000 },
          { page: "invoiceDetail", caption: "Invoice detail for GIS-2026-0001. PINT-AE compliant — 10/10 rules passed. Seller TRN, Buyer TRN, currency, VAT calculations — all clean.", dur: 5000 },
          { page: "invoiceDetail", caption: "Scroll to Signature & QR section. Once validated, Aarama signs with ECDSA (NIST P-256). Private key in Azure Key Vault HSM — never leaves.", dur: 5000 },
          { page: "invoiceDetail", caption: "QR code encodes: seller TRN, timestamp, total, VAT amount, SHA-256 hash. TLV format per FTA spec. Any field change invalidates the signature.", dur: 5000 },
          { page: "invoiceDetail", caption: "Click 'Submit to FTA'. Aarama wraps in AS4 SOAP envelope → HTTPS to FTA access point → AS4 receipt → FTA acknowledgement stored in audit log.", dur: 5000 },
          { page: "invoiceDetail", caption: "Done. FTA reference: FTA-2026-UAE-GIS-47821. Acknowledgement timestamped, hash-locked, immutable. Defensible for 7 years.", dur: 4000 },
        ],
      },
    ],
  },
  {
    id: "cfo",
    label: "CFO Value",
    labelAr: "قيمة لمدير مالي",
    icon: "TrendingUp",
    color: "#7A1A2C",
    desc: "Input VAT recovery, cash forecasting, audit-defensibility",
    journeys: [
      {
        id: "vat-recovery", default: true,
        label: "Find reclaimable VAT", labelAr: "العثور على ضريبة مدخلات قابلة للاسترداد",
        duration: "~75s",
        desc: "AED 47.2K sitting with the FTA — blocked by data errors, fully recoverable",
        steps: [
          { page: "cfoIntelligence", caption: "CFO Intelligence. Hero metric: AED 47.2K input VAT at risk — all recoverable. 4 vendors flagged.", dur: 4000 },
          { page: "cfoIntelligence", caption: "This isn't an estimate. Click the (i) icon — provenance: SUM of vat_amount across invoices in exception state where vat_recoverable=true. Your data only.", dur: 5000 },
          { page: "cfoIntelligence", caption: "The money isn't lost. It's blocked behind data errors: wrong TRN format, USD currency on AED-only transaction. Fix the ERP data, submit the corrected invoices, claim the VAT.", dur: 5000 },
          { page: "cfoIntelligence", caption: "VAT at Risk table: 4 vendors, AED amounts per vendor, rule causing the block, and resolution status. Each is drillable.", dur: 5000 },
          { page: "cfoIntelligence", caption: "This capability — input VAT recovery monitoring — is unique to Aarama. No other UAE e-invoicing vendor shows this. That's the CFO's reason to buy.", dur: 5000 },
        ],
      },
      {
        id: "cash-forecast",
        label: "Cash inflow forecast", labelAr: "توقعات التدفق النقدي",
        duration: "~60s",
        desc: "Peppol-confirmed pipeline — a forecast you can plan against",
        steps: [
          { page: "cfoIntelligence", caption: "Cash inflow forecast: AED 2.13M. This is anchored to Peppol-confirmed deliveries — not optimistic due dates.", dur: 4000 },
          { page: "cfoIntelligence", caption: "Peppol delivery confirmation means the FTA has received the invoice. That receipt starts the payment clock under UAE commercial law.", dur: 4000 },
          { page: "cfoIntelligence", caption: "Unlike AR aging in your ERP — which shows what you've billed — this shows what the FTA has actually received and acknowledged. A real pipeline.", dur: 4000 },
          { page: "cfoIntelligence", caption: "Export brief: PDF summary with hero metrics, VAT recovery breakdown, and pending amounts. Board-ready in one click.", dur: 4000 },
        ],
      },
      {
        id: "audit-defense-cfo",
        label: "Audit-defensibility check", labelAr: "فحص قابلية التدقيق",
        duration: "~60s",
        desc: "Before quarter close — show exactly where you'd stand if FTA audited tomorrow",
        steps: [
          { page: "cfoIntelligence", caption: "Audit-defensibility score. This answers: if the FTA audited tomorrow, how exposed are you? Shows open exceptions, unsigned invoices, aged items.", dur: 5000 },
          { page: "cfoIntelligence", caption: "Score components: exceptions cleared, invoices signed, audit trail completeness, 7yr retention compliance, ECDSA signature validity.", dur: 5000 },
          { page: "cfoIntelligence", caption: "Any open exception with FTA deadline approaching is flagged in red. July 31, 2026: mandatory ASP appointment. January 1, 2027: full e-invoicing go-live.", dur: 5000 },
        ],
      },
    ],
  },
  {
    id: "audit",
    label: "Compliance Defense",
    labelAr: "الدفاع عن الامتثال",
    icon: "Shield",
    color: "#1B4332",
    desc: "FTA audit response — show defensibility on any invoice, any point in time",
    journeys: [
      {
        id: "fta-audit", default: true,
        label: "FTA audit landed", labelAr: "وصل تدقيق من FTA",
        duration: "~90s",
        desc: "Pull any invoice's signed XML + full audit trail in under 30 seconds",
        steps: [
          { page: "invoices",      caption: "FTA has requested documentation for invoice GIS-2026-0001 — Emirates Steel Arkan, AED 1,346,625. Pull it up.", dur: 3000 },
          { page: "invoiceDetail", caption: "Invoice detail loads instantly. Every field, every value, traceable to source SAP B1 record. This is the same data that was submitted.", dur: 4000 },
          { page: "invoiceDetail", caption: "Signature & QR section: ECDSA signature. SHA-256 hash: any tampering breaks it. Azure Key Vault HSM: key custodian is Azure, not us.", dur: 5000 },
          { page: "invoiceDetail", caption: "Validation results: 10/10 rules passed at time of submission. Each rule has a result, the value that was tested, and the spec reference.", dur: 5000 },
          { page: "auditLog",      caption: "Audit log: every event on this invoice since ingestion. Timestamped, hash-locked, immutable. Who did what, when, from which IP.", dur: 5000 },
          { page: "auditLog",      caption: "The audit log entry for submission shows: AS4 transmission ID, FTA reference, timestamp, and the SHA-256 of the signed XML. Non-repudiable.", dur: 5000 },
          { page: "auditLog",      caption: "This is 7-year retention in practice. Not a checkbox — a queryable, searchable, downloadable record. Auditors can be given read-only access to pull what they need.", dur: 5000 },
        ],
      },
      {
        id: "signature-verify",
        label: "Verify signature integrity", labelAr: "التحقق من سلامة التوقيع",
        duration: "~45s",
        desc: "QR scan → ECDSA validation — proving no tampering post-submission",
        steps: [
          { page: "invoiceDetail", caption: "Invoice GIS-2026-0001. Navigate to Signature & QR section at the bottom.", dur: 4000 },
          { page: "invoiceDetail", caption: "Scan the QR code with any standard scanner. It decodes to: seller TRN, timestamp, total, VAT, SHA-256 hash of the document.", dur: 4000 },
          { page: "invoiceDetail", caption: "Take the hash. Compare to the stored hash in our audit log. If they match — the document hasn't been touched since signing. If they don't — tampering has occurred.", dur: 5000 },
          { page: "invoiceDetail", caption: "ECDSA verification: anyone with our public key (published) can verify the signature independently. No dependency on Aarama's availability.", dur: 4000 },
        ],
      },
      {
        id: "audit-trail-walkthrough",
        label: "7-year audit trail", labelAr: "مسار التدقيق لـ 7 سنوات",
        duration: "~75s",
        desc: "Immutable audit log — every event since ingestion, queryable forever",
        steps: [
          { page: "auditLog",   caption: "Audit Log page. Every action on every invoice since platform deployment: ingested, transformed, validated, signed, submitted, acknowledged.", dur: 4000 },
          { page: "auditLog",   caption: "Immutable — no record can be deleted or modified. Write-once, append-only. Hash-chained: each entry includes the hash of the previous.", dur: 4000 },
          { page: "auditLog",   caption: "Field-level diffs: if the invoice data changed between ingestion and submission, the diff is recorded. Which field, what changed, who triggered it, when.", dur: 5000 },
          { page: "auditLog",   caption: "FTA requires 7-year retention. This meets it — and exceeds it with queryability. Filter by invoice, by user, by action type, by date range.", dur: 5000 },
          { page: "auditLog",   caption: "RBAC-gated: auditors get a read-only role with access to the audit log only. AP clerks can't see other users' actions. The separation is enforced server-side.", dur: 5000 },
        ],
      },
    ],
  },
  {
    id: "channel",
    label: "Channel Partner Stories",
    labelAr: "قصص الشريك التجاري",
    icon: "Share2",
    color: "#5B21B6",
    desc: "For Bilal, Jay, Mandeep — how Aarama enables Duratech/Precise to resell",
    journeys: [
      {
        id: "white-label", default: true,
        label: "White-label resell setup", labelAr: "إعداد البيع بعلامة تجارية بيضاء",
        duration: "~75s",
        desc: "How Precise/Duratech owns the client relationship — Aarama is invisible",
        steps: [
          { page: "dashboard",      caption: "Theme B — 'ENBD Financial Services' workspace. This is what Precise's client sees: their logo, their workspace name, Precise's branding. Aarama is invisible.", dur: 5000 },
          { page: "dashboard",      caption: "Switch to any theme (A through F). Each is a different brand configuration — same platform, different visual identity. Multi-tenant, tenant-isolated.", dur: 4000 },
          { page: "erpSync",        caption: "The client never sees 'Aarama'. They see their company name, Precise's color palette. All API calls, all data, all audit logs are scoped to their tenant.", dur: 4000 },
          { page: "schemaMapping",  caption: "Precise's technical team sees the schema mapping engine. This is what they configure per client — one YAML file per ERP per client. No code needed.", dur: 5000 },
          { page: "cfoIntelligence", caption: "Precise bills the client directly. Revenue share with Aarama is on the API licensing. The client never knows the engine underneath. That's the model.", dur: 5000 },
        ],
      },
      {
        id: "multi-tenant",
        label: "Multi-tenant operator view", labelAr: "عرض متعدد المستأجرين",
        duration: "~60s",
        desc: "Precise manages all UAE clients from one place — full visibility, tenant isolation",
        steps: [
          { page: "dashboard",      caption: "Each client is a separate tenant. Precise's admin sees all clients. Each client sees only their own data. Enforced at the DB level, not just UI.", dur: 5000 },
          { page: "invoices",       caption: "Invoice data is tenant-scoped in the database. A query from Client A cannot reach Client B's records — not by filtering, but by schema isolation.", dur: 5000 },
          { page: "settings",       caption: "Role-based access control: 5 roles, 30 permissions. Precise's admin role has cross-tenant visibility. Client's AP clerk role is scoped to their workspace only.", dur: 5000 },
        ],
      },
      {
        id: "asp-partnership",
        label: "ASP partner integration", labelAr: "تكامل شريك ASP",
        duration: "~75s",
        desc: "How Precise leverages SunTec Xelerate or Flick Network for Peppol accreditation",
        steps: [
          { page: "howItWorks",     caption: "How It Works — Stage 6: Submit. This is where the ASP partner comes in. Aarama handles stages 1-5. The Peppol access point (SunTec or Flick) handles stage 6.", dur: 5000 },
          { page: "settings",       caption: "ASP configuration: Aarama connects to the accredited access point's API. The client doesn't need their own ASP accreditation — Precise's (via SunTec/Flick) covers them.", dur: 5000 },
          { page: "auditLog",       caption: "Every Peppol transmission is logged: AS4 transmission ID, FTA reference, delivery timestamp, AS4 receipt. The ASP provides the accreditation; Aarama provides the audit trail.", dur: 5000 },
          { page: "cfoIntelligence", caption: "For clients: lower cost (shared ASP), faster time to compliance. For Precise: one ASP accreditation serves all their clients. The Aarama model.", dur: 5000 },
        ],
      },
    ],
  },
];

// ── Demo Director Component ──────────────────────────────────────────────────
function DemoDirector({ T, t, active: currentPage, setActive: navigate }) {
  const [selectorOpen, setSelectorOpen] = useState(false);
  const [activeCategory, setActiveCategory] = useState("setup");
  const [running, setRunning] = useState(false);
  const [currentJourney, setCurrentJourney] = useState(null);
  const [stepIndex, setStepIndex] = useState(0);
  const [paused, setPaused] = useState(false);
  const [speed, setSpeed] = useState(1);
  const timerRef = useRef(null);
  const { push: pushToast } = useToast();

  const allJourneys = JOURNEY_CATEGORIES.flatMap(c => c.journeys.map(j => ({ ...j, categoryId: c.id })));
  const totalSteps = currentJourney ? currentJourney.steps.length : 0;

  const advance = useCallback((journey, step, spd) => {
    const steps = journey.steps;
    if (step >= steps.length) {
      setRunning(false);
      setCurrentJourney(null);
      pushToast({ kind: "success", title: "Journey complete", body: `'${journey.label}' — ${steps.length} steps walked through.` });
      return;
    }
    navigate(steps[step].page);
    timerRef.current = setTimeout(() => {
      setStepIndex(step + 1);
      advance(journey, step + 1, spd);
    }, (steps[step].dur || 4000) / spd);
  }, [navigate, pushToast]);

  const startJourney = useCallback((journey) => {
    if (timerRef.current) clearTimeout(timerRef.current);
    setSelectorOpen(false);
    setCurrentJourney(journey);
    setStepIndex(0);
    setRunning(true);
    setPaused(false);
    advance(journey, 0, speed);
  }, [advance, speed]);

  const stopJourney = useCallback(() => {
    if (timerRef.current) clearTimeout(timerRef.current);
    setRunning(false);
    setCurrentJourney(null);
    setPaused(false);
  }, []);

  const togglePause = useCallback(() => {
    if (!running) return;
    if (paused) {
      setPaused(false);
      advance(currentJourney, stepIndex, speed);
    } else {
      if (timerRef.current) clearTimeout(timerRef.current);
      setPaused(true);
    }
  }, [running, paused, currentJourney, stepIndex, speed, advance]);

  const prevStep = useCallback(() => {
    if (!currentJourney || stepIndex <= 1) return;
    if (timerRef.current) clearTimeout(timerRef.current);
    const prev = stepIndex - 2;
    navigate(currentJourney.steps[prev].page);
    setStepIndex(prev + 1);
    if (!paused) {
      timerRef.current = setTimeout(() => {
        setStepIndex(prev + 2);
        advance(currentJourney, prev + 2, speed);
      }, currentJourney.steps[prev].dur / speed);
    }
  }, [currentJourney, stepIndex, paused, navigate, advance, speed]);

  const nextStep = useCallback(() => {
    if (!currentJourney || stepIndex >= totalSteps) return;
    if (timerRef.current) clearTimeout(timerRef.current);
    navigate(currentJourney.steps[stepIndex].page);
    setStepIndex(stepIndex + 1);
    if (!paused) {
      timerRef.current = setTimeout(() => {
        advance(currentJourney, stepIndex + 1, speed);
      }, currentJourney.steps[stepIndex].dur / speed);
    }
  }, [currentJourney, stepIndex, totalSteps, paused, navigate, advance, speed]);

  useEffect(() => () => { if (timerRef.current) clearTimeout(timerRef.current); }, []);

  const currentStep = currentJourney && stepIndex > 0 ? currentJourney.steps[stepIndex - 1] : null;
  const progressPct = totalSteps > 0 ? ((stepIndex) / totalSteps) * 100 : 0;

  return (
    <>
      {/* ── FLOATING LAUNCHER BUTTON ── */}
      {!running && (
        <button onClick={() => setSelectorOpen(true)}
          style={{
            position: "fixed", bottom: 20, right: 20, zIndex: 8000,
            display: "flex", alignItems: "center", gap: 8,
            padding: "8px 14px 8px 10px",
            background: T.accent, color: "#fff",
            border: "none", borderRadius: T.rBtn,
            fontSize: 12, fontWeight: 600, fontFamily: T.fontUI,
            boxShadow: "0 4px 16px rgba(0,0,0,0.25)", cursor: "pointer",
            letterSpacing: "0.01em",
          }}>
          <Play size={13} strokeWidth={2.5} />
          Demo journeys · 19
        </button>
      )}

      {/* ── PLAYBACK STRIP (bottom, always visible when running) ── */}
      {running && currentStep && (
        <div style={{
          position: "fixed", bottom: 0, left: 0, right: 0, zIndex: 8500,
          background: T.text, color: "#fff",
          borderTop: `3px solid ${T.accent}`,
          padding: "10px 20px", display: "flex", flexDirection: "column", gap: 8,
        }}>
          {/* Progress bar */}
          <div style={{ height: 2, background: "rgba(255,255,255,0.15)", borderRadius: 999 }}>
            <div style={{ height: "100%", width: `${progressPct}%`, background: T.accent, borderRadius: 999, transition: "width 0.3s" }} />
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
            {/* Journey label + step counter */}
            <div style={{ flex: 1, minWidth: 0 }}>
              <div style={{ fontSize: 11, fontWeight: 600, textTransform: "uppercase", letterSpacing: "0.14em", color: T.accent, fontFamily: T.fontMono, marginBottom: 3 }}>
                {currentJourney.label} · Step {stepIndex}/{totalSteps} {paused ? "· PAUSED" : ""}
              </div>
              <div style={{ fontSize: 13, color: "rgba(255,255,255,0.9)", lineHeight: 1.4, fontFamily: T.fontUI }}>
                {currentStep.caption}
              </div>
            </div>
            {/* Controls */}
            <div style={{ display: "flex", alignItems: "center", gap: 6, flexShrink: 0 }}>
              <button onClick={prevStep} disabled={stepIndex <= 1} title="Previous step"
                style={{ background: "rgba(255,255,255,0.12)", border: "none", borderRadius: 4, padding: "5px 7px", color: "#fff", cursor: "pointer", opacity: stepIndex <= 1 ? 0.4 : 1 }}>
                <SkipBack size={13} strokeWidth={2} />
              </button>
              <button onClick={togglePause} title={paused ? "Resume" : "Pause"}
                style={{ background: "rgba(255,255,255,0.12)", border: "none", borderRadius: 4, padding: "5px 8px", color: "#fff", cursor: "pointer" }}>
                {paused ? <Play size={13} strokeWidth={2.5} /> : <Pause size={13} strokeWidth={2} />}
              </button>
              <button onClick={nextStep} disabled={stepIndex >= totalSteps} title="Next step"
                style={{ background: "rgba(255,255,255,0.12)", border: "none", borderRadius: 4, padding: "5px 7px", color: "#fff", cursor: "pointer", opacity: stepIndex >= totalSteps ? 0.4 : 1 }}>
                <SkipForward size={13} strokeWidth={2} />
              </button>
              {/* Speed */}
              <button onClick={() => setSpeed(s => s === 1 ? 2 : s === 2 ? 0.5 : 1)}
                style={{ background: "rgba(255,255,255,0.12)", border: "none", borderRadius: 4, padding: "5px 8px", color: "#fff", cursor: "pointer", fontSize: 11, fontFamily: T.fontMono, fontWeight: 600, minWidth: 34 }}>
                {speed}×
              </button>
              {/* Step dots */}
              <div style={{ display: "flex", gap: 3, alignItems: "center", marginLeft: 4 }}>
                {Array.from({ length: totalSteps }).map((_, i) => (
                  <div key={i} style={{ width: i < stepIndex ? 6 : 4, height: i < stepIndex ? 6 : 4, borderRadius: 999, background: i < stepIndex ? T.accent : "rgba(255,255,255,0.3)", transition: "all 0.2s" }} />
                ))}
              </div>
              {/* Stop */}
              <button onClick={stopJourney} title="Stop journey"
                style={{ background: "rgba(255,255,255,0.08)", border: "1px solid rgba(255,255,255,0.15)", borderRadius: 4, padding: "5px 7px", color: "rgba(255,255,255,0.7)", cursor: "pointer", marginLeft: 4 }}>
                <X size={13} strokeWidth={2} />
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ── JOURNEY SELECTOR MODAL ── */}
      {selectorOpen && (
        <div onClick={() => setSelectorOpen(false)}
          style={{ position: "fixed", inset: 0, zIndex: 9000, background: "rgba(0,0,0,0.6)", backdropFilter: "blur(2px)", display: "flex", alignItems: "flex-end", justifyContent: "center" }}>
          <div onClick={e => e.stopPropagation()}
            style={{ background: T.surface, border: `1px solid ${T.border}`, borderRadius: `${T.rLg}px ${T.rLg}px 0 0`, width: "100%", maxWidth: 1100, maxHeight: "88vh", display: "flex", flexDirection: "column", overflow: "hidden", boxShadow: "0 -16px 60px rgba(0,0,0,0.3)" }}>

            {/* Header */}
            <div style={{ padding: "16px 24px 12px", borderBottom: `1px solid ${T.border}`, display: "flex", alignItems: "center", justifyContent: "space-between" }}>
              <div>
                <div style={{ fontSize: 16, fontWeight: 700, color: T.text }}>Demo journeys</div>
                <div style={{ fontSize: 12, color: T.sub_text, marginTop: 2 }}>19 customer journeys across 5 categories. Pick one, click start, Aarama walks you through it.</div>
              </div>
              <button onClick={() => setSelectorOpen(false)} style={{ background: "none", border: "none", cursor: "pointer", padding: 4, color: T.sub_text }}>
                <X size={18} strokeWidth={2} />
              </button>
            </div>

            {/* Category tabs */}
            <div style={{ display: "flex", gap: 0, borderBottom: `1px solid ${T.border}`, overflowX: "auto" }}>
              {JOURNEY_CATEGORIES.map(cat => (
                <button key={cat.id} onClick={() => setActiveCategory(cat.id)}
                  style={{
                    padding: "10px 20px", background: "none", border: "none", cursor: "pointer",
                    borderBottom: activeCategory === cat.id ? `2px solid ${T.accent}` : "2px solid transparent",
                    fontWeight: activeCategory === cat.id ? 700 : 400, fontSize: 13,
                    color: activeCategory === cat.id ? T.accent : T.sub_text, whiteSpace: "nowrap",
                    fontFamily: T.fontUI, transition: "color 0.15s",
                  }}>
                  {cat.label}
                </button>
              ))}
            </div>

            {/* Journey cards */}
            <div style={{ flex: 1, overflow: "auto", padding: "20px 24px 32px" }}>
              {JOURNEY_CATEGORIES.filter(c => c.id === activeCategory).map(cat => (
                <div key={cat.id}>
                  <div style={{ fontSize: 12, color: T.sub_text, marginBottom: 16, lineHeight: 1.5 }}>{cat.desc}</div>
                  <div style={{ display: "grid", gap: 12, gridTemplateColumns: "repeat(auto-fill, minmax(300px, 1fr))" }}>
                    {cat.journeys.map(journey => (
                      <div key={journey.id} style={{
                        padding: "16px 18px", background: T.bg,
                        border: `1px solid ${journey.default ? T.accent : T.border}`,
                        borderRadius: T.rLg, cursor: "pointer", transition: "box-shadow 0.15s",
                        position: "relative",
                      }}
                        onMouseEnter={e => e.currentTarget.style.boxShadow = `0 0 0 2px ${T.accent}40`}
                        onMouseLeave={e => e.currentTarget.style.boxShadow = "none"}>
                        {journey.default && (
                          <span style={{ position: "absolute", top: 12, right: 12, fontSize: 11, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.1em", color: T.accent, background: T.accentSoft, padding: "2px 6px", borderRadius: 999, fontFamily: T.fontMono }}>
                            suggested
                          </span>
                        )}
                        <div style={{ fontSize: 14, fontWeight: 700, color: T.text, marginBottom: 4, paddingRight: journey.default ? 70 : 0 }}>{journey.label}</div>
                        <div style={{ fontSize: 11, color: T.sub_text, marginBottom: 10, lineHeight: 1.4 }}>{journey.desc}</div>
                        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
                          <span style={{ fontSize: 11, fontFamily: T.fontMono, color: T.sub_text }}>{journey.steps.length} steps · {journey.duration}</span>
                          <button onClick={() => startJourney(journey)}
                            style={{ display: "flex", alignItems: "center", gap: 6, padding: "6px 12px", background: T.accent, color: "#fff", border: "none", borderRadius: T.rBtn, fontSize: 12, fontWeight: 600, cursor: "pointer", fontFamily: T.fontUI }}>
                            <Play size={10} strokeWidth={2.5} />
                            Start
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
// DEMO SYSTEM v3.21.0
//
// Architecture:
//   • JOURNEYS — 19 presenter-driven walkthroughs organized by product flow.
//     Each step has a 30-second caption so the presenter can speak naturally.
//   • DemoCenterPage — a proper tab inside the product. The customer picks
//     where they want to start. Organized by how they walk into the product.
//   • DemoGuideRail — a small floating card (bottom-right, 300px). Shows
//     journey name, step caption, controls. Never covers the product.
//     Presenter clicks Next — the product navigates. No auto-advance by default.
// ═══════════════════════════════════════════════════════════════════════════

// ── Product flow stages (matches sidebar navigation sequence) ────────────────
// 1. Getting Started  — connect, map, first sync
// 2. Daily Operations — ingest → validate → resolve → submit
// 3. CFO Intelligence — recovery, forecast, defensibility
// 4. Compliance & Audit — FTA audit, signatures, retention
// 5. For Partners     — white-label, multi-tenant, ASP

const JOURNEYS = [
  // ─── GETTING STARTED ──────────────────────────────────────────────────────
  {
    id: "connect-erp", stage: "start", stageLabel: "Getting Started", default: true,
    label: "Connect your first ERP",
    desc: "From choosing your ERP to live sync — the complete onboarding path. Covers credentials, schema discovery, auto-mapping, test sync, and activation.",
    duration: "~8 min",
    steps: [
      { page: "erpSync", caption: "This is the ERP Sync page — the seam between your ERP and the FTA. Five connectors are ready out of the box: SAP Business One, Tally Prime, Zoho Books, Xero, and QuickBooks Online. Every one has full field mappings pre-configured. No custom code to write before you start." },
      { page: "erpSync", caption: "Click '+ Add connector'. This opens the 6-step wizard. The wizard isn't a marketing tour — it's the actual onboarding sequence. Every screen maps to a real operation: picking the ERP type, providing credentials, running schema discovery, reviewing auto-proposed mappings, test-syncing sample invoices, and activating." },
      { page: "erpSync", caption: "Step 1 — Choose ERP. All five show 'Live' or 'Available' status — the mapping templates are already built for each ERP. We pick SAP Business One — the most common ERP in the UAE mid-market with the highest concentration of e-invoicing complexity. Note: Tally users face a different challenge around TRN field formatting which we also handle." },
      { page: "erpSync", caption: "Step 2 — Authentication. For SAP B1: hostname, port 443, username 'aarama_connector' (a read-only service account), password, and the company database name. Everything is stored encrypted in Azure Key Vault. The private key never leaves the HSM. We never see plaintext credentials after the initial handshake." },
      { page: "erpSync", caption: "Step 3 — Schema discovery. Aarama makes a read-only ODATA call to SAP's Service Layer and discovers 247 tables, 8,463 fields. Out of those, we identify the invoice-relevant tables: OINV (invoice headers), INV1 (line items), OADM (company master), OCRD (business partners). This step is entirely automated — no DBA needed." },
      { page: "erpSync", caption: "Step 4 — Auto-mapping. Aarama cross-references your SAP schema against the PINT-AE UBL 2.1 spec. 11 of 14 fields map at over 90% confidence — direct equivalents. 3 need your review: the TRN field (stored in a custom UDF in some SAP setups), the buyer address (multiple possible sources), and the payment terms (not required by FTA but affects the invoice type code)." },
      { page: "erpSync", caption: "Step 5 — Test sync. Aarama pulls 10 sample invoices from your SAP live database. We run the full pipeline: transform to UBL 2.1, validate against all 112 PINT-AE rules, stage exceptions. 8 pass first time. 2 fail — one has a 14-digit TRN (SAP field-length truncation, very common), one has USD currency on a domestic B2B transaction. Both get diagnosed instantly." },
      { page: "erpSync", caption: "Step 6 — Activate. Once you confirm, Aarama will poll your SAP every 5 minutes for new invoices. Read-only access — we never write back. If you disconnect Aarama tomorrow, SAP is unchanged. The integration leaves no orphan records and requires no rollback." },
      { page: "schemaMapping", caption: "After activation, the Schema Mapping page shows every field configuration in production. This isn't documentation — it's the live engine. Each row: source field path in SAP, transformation function applied, target UBL 2.1 XPath, and the rule IDs that validate it. Adding a new mapping is a YAML row and a CI deployment — no code change, no platform restart." },
    ],
  },
  {
    id: "schema-deep-dive", stage: "start", stageLabel: "Getting Started",
    label: "Schema mapping — no black box",
    desc: "Walk a technical audience through the mapping engine. Show YAML config, transformation functions, the IBR-CO-15 TRN scenario, cross-ERP unification.",
    duration: "~6 min",
    steps: [
      { page: "schemaMapping", caption: "The Schema Mapping page is what separates Aarama from an AI wrapper. Every field transformation is explicit, versioned, and auditable. This is the actual engine running in production — not a diagram built for the deck." },
      { page: "schemaMapping", caption: "Each row is one field: source path in SAP (or Tally, Zoho, Xero, QBO), the transformation function, the target UBL 2.1 XPath, and the validating rule IDs. The transformation functions are a library of 9 pure functions: trim, to_decimal, format, prefix, iso4217_validate, validate_uae_trn, lookup_vat_category, parse_xero_date, xero_tax_lookup. No opaque logic." },
      { page: "schemaMapping", caption: "The IBR-CO-15 scenario Bilal raised: buyer TRN '10087654321009' in SAP. That's 14 digits. UAE TRN must be exactly 15 with prefix '100'. The transformation runs validate_uae_trn(15) — it catches the truncation in under 50ms, before any LLM is involved. Fix instruction: SAP Business Partner UDF needs to be widened from 14 to 15 chars. We document the exact field path." },
      { page: "schemaMapping", caption: "Adding a new field: one row in SAP_B1.mapping.yaml under the appropriate section (Header, Seller, Buyer, Lines, Tax, Totals, Delivery). Commit the file, CI runs a schema validation, the new mapping is live on next deploy. No transformer classes, no platform code change. A junior developer can do it in 20 minutes." },
      { page: "schemaMapping", caption: "Each ERP has its own connector with full mappings. Switch between SAP B1 (14 fields), Tally (6), Zoho Books (14), Xero (14), QuickBooks Online (14). The mappings show the source protocol: OData v4, ODBC+XML, REST+OAuth. Different authentication, different field paths, same UBL 2.1 output — that's the unification layer." },
      { page: "schemaMapping", caption: "The cross-ERP unification panel: imagine a corporate group running SAP in one entity, Tally in another, and a homegrown system in a third. Aarama receives invoices from all three, normalises each to PINT-AE UBL 2.1, and submits to FTA as a single coherent sequence. Jaskiran called this out specifically — no competitor offers this." },
      { page: "schemaMapping", caption: "Rule IDs are hyperlinked to the PINT-AE spec. IBR-CO-15, SB-AE-007, BR-CO-26 — each is a published rule in the UAE Ministry of Finance spec. If a rule changes in a spec update, we update the YAML, the rule fires against new criteria, and the change is logged. Full traceability from FTA spec to field validation." },
    ],
  },
  // ─── DAILY OPERATIONS ─────────────────────────────────────────────────────
  {
    id: "morning-triage", stage: "daily", stageLabel: "Daily Operations", default: true,
    label: "Start your day",
    desc: "The 5-minute morning routine. Dashboard → exception triage → start fixing. Shows how an AP clerk uses Aarama every day.",
    duration: "~5 min",
    steps: [
      { page: "dashboard", caption: "Dashboard. Six numbers across the fact strip at the top: 38 invoices submitted to FTA today via Peppol, 206 awaiting the next submission window, 3 exceptions blocked, 96.4% pass rate over 30 days, AED 47,234 input VAT at risk, audit defensibility A−. The exceptions count appears in red — that's your task list for the morning. Everything else can wait." },
      { page: "dashboard", caption: "The pass rate is your compliance posture visible at a glance. 96.4% means 238 of 247 invoices this month passed all 112 rules first time. The 3.6% failure rate is normal for any business running SAP with a live vendor master — TRN formats drift, currencies slip. Aarama's job is to catch them before the FTA does." },
      { page: "dashboard", caption: "Click the Exceptions tab in the dashboard: GIS-2026-0008 flagged SB-AE-007 (currency), GIS-2026-0004 and GIS-2026-0005 flagged IBR-CO-15 (TRN format). All three have auto-diagnoses ready. No one has opened SAP yet — the diagnosis happened automatically at validation time, under a second per invoice." },
      { page: "exceptions", caption: "Exceptions page. Three cards — each one is a blocked invoice. The header shows: invoice number, buyer name, rule code, and a one-line description of the failure. 91% of exceptions are auto-diagnosed by the deterministic engine. The remaining 9% use the LLM with explicit guardrails. Response time under 1 second for both paths." },
      { page: "exceptions", caption: "Click 'AI diagnosis' on any card. The diagnosis expands: exactly which field in SAP caused the failure, the correct value expected, and the specific action to take in SAP to fix it. The Decision Engine panel shows the path taken: deterministic (no LLM invoked, rule matched in 32ms) or LLM (model, context tokens sent, PII redaction status, confidence score). Nothing is opaque." },
      { page: "exceptions", caption: "Click 'Send fix instruction'. Aarama sends the corrected field value back to the source ERP as a structured instruction. Aarama never modifies the invoice — the correction happens in SAP where it belongs, the re-sync pulls the corrected invoice, it passes validation, and goes to FTA. The audit trail records the entire chain: original failure, diagnosis, correction, re-validation, submission." },
    ],
  },
  {
    id: "fix-trn", stage: "daily", stageLabel: "Daily Operations",
    label: "Fix TRN truncation (IBR-CO-15)",
    desc: "Most common UAE e-invoicing failure. SAP Business One stores TRN in a 14-char UDF — UAE requires exactly 15. Walk through detection, diagnosis, fix.",
    duration: "~6 min",
    steps: [
      { page: "exceptions", caption: "GIS-2026-0004: IBR-CO-15 failure. ADNOC Distribution. The buyer TRN stored in SAP is '10087654321009' — that's 14 digits. UAE FTA requires exactly 15. The prefix '100' is correct (UAE jurisdiction), but the 14th digit is missing. This is the most common e-invoicing error in the UAE mid-market, and it almost always comes from one place." },
      { page: "exceptions", caption: "The root cause: SAP Business One's standard Business Partner master has a 'Tax Identification Number' field with a default length of 14 characters in some regional configurations. When the UAE TRN standard requires 15, companies that didn't update their SAP schema get truncated TRNs silently. The data looks correct in SAP — it just doesn't meet the FTA spec." },
      { page: "exceptions", caption: "The deterministic engine matched this pattern in 32ms. Pattern: TRN_TRUNCATION_TRAILING — the TRN has the right prefix, the right structure, but is one digit short from the trailing end. Confidence: 94%. No LLM was invoked. The fix instruction is precise: go to SAP B1 Business Partner master for ADNOC Distribution, change TRN from '10087654321009' to '100876543210009'." },
      { page: "invoiceDetail", caption: "Open the invoice detail for GIS-2026-0004. The validation results show IBR-CO-15 in red: 'Buyer TRN must be exactly 15 digits with prefix 100. Received: 10087654321009 (14 digits).' Every other rule passed — the invoice is otherwise clean. One field, one digit, blocks the entire submission." },
      { page: "exceptions", caption: "Decision Engine panel: Deterministic path. Rule: IBR-CO-15. Pattern: TRN_TRUNCATION_TRAILING. Latency: 32ms. No LLM invoked — no data sent to any external model. This is the case where deterministic rules work perfectly: structured data, clear spec, known failure pattern. The ~60% of exceptions that hit this path are resolved before a human even sees them." },
      { page: "exceptions", caption: "Send the fix instruction. Once ADNOC's TRN is corrected in SAP and the invoice re-syncs, it will pass IBR-CO-15 and all remaining rules, get signed with ECDSA, and submit to FTA via Peppol. The FTA receives a valid invoice. The audit trail records: original failure (T-0), diagnosis (T+0.03s), correction in SAP (T+15min), re-sync (T+20min), sign (T+20.01s), Peppol submission (T+20.02s), FTA ack (T+20.05s)." },
    ],
  },
  {
    id: "fix-currency", stage: "daily", stageLabel: "Daily Operations",
    label: "Fix currency mismatch (SB-AE-007)",
    desc: "USD invoice on UAE domestic B2B. SB-AE-007 requires AED. Shows the rate lookup, the fix, why this matters more than it looks.",
    duration: "~5 min",
    steps: [
      { page: "exceptions", caption: "GIS-2026-0008: SB-AE-007 failure. National Cement Company. Invoice currency: USD. Problem: UAE Cabinet Decision 106/2023 and MD 64 require that domestic B2B supply be invoiced in AED. The buyer is UAE TRN-registered — that makes this a domestic B2B transaction. USD is rejected by the FTA regardless of what the commercial contract says." },
      { page: "exceptions", caption: "Why does this happen? The sales team negotiated the contract in USD (common for commodity supply). SAP was set up to invoice in USD for this customer. The UAE e-invoicing mandate changed the rules — but nobody updated the SAP currency configuration for this business partner. It's a system setup issue, not a fraud flag." },
      { page: "exceptions", caption: "The deterministic engine caught this in 12ms. Pattern: FOREIGN_CCY_DOMESTIC_B2B. Confidence: 91%. Fix: convert USD 60,000 to AED using the UAE Central Bank rate on the invoice date. The CBUAE rate on 2026-03-17 was 3.6725 AED/USD. Converted amount: AED 220,350.00. The fix instruction tells SAP exactly what to change: currency field, amount fields." },
      { page: "exceptions", caption: "More important than the fix: the commercial implication. The client is selling to National Cement in USD, but the FTA sees AED. If the AED amount is materially different from the USD equivalent (due to rate movements), the VAT calculation changes. Aarama flags this for the finance team — it's not just a technical correction, it may require a commercial amendment." },
      { page: "exceptions", caption: "Once corrected and re-synced: the invoice passes SB-AE-007, the VAT is recalculated on the AED amount, the ECDSA signature covers the corrected invoice, and FTA receives the AED-denominated tax invoice. The client's VAT return will now correctly reflect AED amounts across all domestic transactions." },
    ],
  },
  {
    id: "submit-invoice", stage: "daily", stageLabel: "Daily Operations",
    label: "Submit to FTA via Peppol",
    desc: "Validation → ECDSA sign → AS4 Peppol envelope → FTA acknowledgement. Walk through every technical step of the 5-corner model.",
    duration: "~7 min",
    steps: [
      { page: "invoices", caption: "Invoices list. GIS-2026-0001 — Emirates Steel Arkan. AED 1,346,625. Status: 'Submitted to FTA'. Let's look at what happened between 'validated' and 'submitted'. This is the full technical submission path — most demo environments skip this because they don't have a real pipeline. Aarama does." },
      { page: "invoiceDetail", caption: "Invoice detail for GIS-2026-0001. PINT-AE compliant: 10/10 validation rules passed. Seller TRN (100345678902345), Buyer TRN (100234567890003), currency AED, VAT 5%, document type 380 (standard commercial invoice). All clean. Status: Signed and submitted. Click the rule IDs — each links to the published PINT-AE spec reference." },
      { page: "invoiceDetail", caption: "Signature & QR section. Once validated, Aarama takes 6 steps: (1) Canonical serialisation of the UBL 2.1 XML using C14N 1.1, (2) SHA-256 hash — 32-byte digest of the canonical form, (3) ECDSA sign using secp256r1 private key stored in Azure Key Vault HSM — the private key never leaves the HSM, (4) Base64-encode signature and embed in UBL SignatureInformation, (5) TLV-encode QR payload, (6) Embed QR in PDF." },
      { page: "invoiceDetail", caption: "The QR code encodes: seller TRN, invoice timestamp, total amount, VAT amount, and SHA-256 hash of the document. TLV format (Type-Length-Value) per the FTA-adopted ZATCA spec. Anyone with a standard QR scanner can verify the invoice against the FTA's published public key — no dependency on Aarama's infrastructure." },
      { page: "invoiceDetail", caption: "Why ECDSA not blockchain? Digital signing solves the same problem — proof of non-tampering — without a distributed network, gas fees, settlement latency, or key management complexity. The hash is recorded in our timestamped audit log to satisfy FTA's 7-year retention requirement. The QR satisfies the FTA's field requirement. Clean solution." },
      { page: "invoiceDetail", caption: "Peppol 5-corner submission: (1) Aarama builds the AS4 SOAP envelope with ebMS3 headers, (2) looks up Emirates Steel Arkan's SMP record at the FTA's SML to resolve their AS4 endpoint, (3) HTTPS POST to FTA Access Point, (4) Corner 3 receives and forwards to Corner 4 (FTA), (5) FTA returns an AS4 receipt — ebMS3 signal message, timestamped, signed." },
      { page: "invoiceDetail", caption: "FTA acknowledgement stored: reference FTA-2026-UAE-GIS-47821, timestamp 2026-03-15T14:32:08Z, AS4 transmission ID, hash of the submitted XML. This receipt is in the immutable audit log. 7 years from now, if the FTA asks whether this invoice was received — we have a cryptographically signed receipt. Non-repudiable." },
    ],
  },
  // ─── CFO INTELLIGENCE ─────────────────────────────────────────────────────
  {
    id: "vat-recovery", stage: "cfo", stageLabel: "CFO Intelligence", default: true,
    label: "Find reclaimable VAT",
    desc: "AED 47.2K sitting with the FTA — blocked by data errors, fully recoverable. The CFO's reason to buy.",
    duration: "~6 min",
    steps: [
      { page: "cfoIntelligence", caption: "CFO Intelligence page. Hero metric: AED 47.2K input VAT at risk. This is the number that justifies the platform subscription on its own. It represents input VAT that Gulf Industrial Supplies has already paid to vendors but cannot reclaim from the FTA because the corresponding purchase invoices fail validation. The money exists — it's blocked behind data errors." },
      { page: "cfoIntelligence", caption: "Click the ⓘ icon next to \"Input VAT at risk\" in the fact strip. Provenance: SUM of vat_amount across all invoices currently in EXCEPTION state where vat_recoverable = true. This is your data, computed from your invoice flow. No industry benchmarks, no estimates, no fabricated numbers. If you fix the 4 vendor invoices, AED 47K flows from blocked to reclaimable in your next VAT return." },
      { page: "cfoIntelligence", caption: "VAT at Risk breakdown by vendor: 4 vendors, AED amounts per vendor, the rule causing the block, and resolution status. Two vendors have TRN format errors (IBR-CO-15) — fixable in the vendor master in 5 minutes. One has a currency mismatch (SB-AE-007). One has a missing delivery address (SB-AE-010). All four have staged fix instructions." },
      { page: "cfoIntelligence", caption: "The strategic framing: most UAE businesses are unknowingly leaving input VAT on the table because their purchase invoices have compliance errors they can't see. The FTA will not proactively tell you that you're under-claiming. Aarama shows you exactly what you're losing, exactly why, and exactly how to fix it." },
      { page: "cfoIntelligence", caption: "This capability is unique to Aarama. We benchmarked 11 UAE e-invoicing vendors for the competitive analysis. None of them surface input VAT recovery monitoring. They validate outbound invoices. We validate both directions — because the CFO's job is the full VAT position, not just the outbound compliance checkbox." },
      { page: "cfoIntelligence", caption: "Export brief: generates a PDF with the hero metric, per-vendor breakdown, fix complexity estimate, and expected recovery timeline. Board-ready. The brief is addressed to the CFO by name, dated, and includes the regulatory context (FTA VAT recovery window). One click, 900ms, no manual work." },
    ],
  },
  {
    id: "cash-forecast", stage: "cfo", stageLabel: "CFO Intelligence",
    label: "Cash inflow forecast",
    desc: "Peppol-confirmed pipeline. Not optimistic due dates — actual FTA-received invoice count, anchored to submission timestamps.",
    duration: "~5 min",
    steps: [
      { page: "cfoIntelligence", caption: "Cash inflow forecast: AED 2.13M. The key word is 'Peppol-confirmed'. This isn't an AR aging report showing what you've billed — it's a pipeline of invoices the FTA has actually received and acknowledged. Peppol delivery confirmation means the payment clock has started under UAE commercial law." },
      { page: "cfoIntelligence", caption: "Why does this matter to the CFO? AR aging in SAP shows what the billing team invoiced. It doesn't tell you whether the FTA received it (required for payment under e-invoicing mandate), whether it passed compliance (required for input VAT reclaim by the buyer), or when the acknowledgement timestamp was recorded (the legal payment start date)." },
      { page: "cfoIntelligence", caption: "The forecast breaks down by 30/60/90 day buckets, anchored to FTA acknowledgement date plus standard payment terms. The 30-day bucket (AED 847K) represents invoices where payment is legally due within the month. These are actionable — if payment doesn't arrive, the Peppol receipt is the evidence for a formal demand." },
      { page: "cfoIntelligence", caption: "Audit-defensibility score. Before any quarter close, this answers: if the FTA audited tomorrow, how exposed are you? Components: open exceptions (0 is ideal), unsigned invoices, audit trail completeness, 7-year retention compliance. The score is a dashboard — not a certification. It surfaces what needs attention before the auditor calls, not after." },
      { page: "cfoIntelligence", caption: "The combined picture: input VAT recovery + cash inflow forecast + audit defensibility in one page. This is what a CFO actually needs for the quarterly compliance review — not individual metrics scattered across four systems. Aarama aggregates it because the data to compute it is already in the platform." },
    ],
  },
  {
    id: "audit-defense-cfo", stage: "cfo", stageLabel: "CFO Intelligence",
    label: "Audit-defensibility position",
    desc: "Before quarter close — exactly where you stand if FTA audits tomorrow. Open items, aged exceptions, unsigned invoices, retention gaps.",
    duration: "~4 min",
    steps: [
      { page: "cfoIntelligence", caption: "Audit-defensibility score. This metric answers the question CFOs dread: if the FTA called an audit tomorrow morning, what would they find? The score aggregates five components: zero open exceptions (currently 3 — flagged), all invoices digitally signed, complete audit trail coverage, 7-year retention active, and Peppol transmission receipts intact for all submissions." },
      { page: "cfoIntelligence", caption: "The penalty timeline is specific. April 14, 2026: the legal penalty framework became active. July 31, 2026: deadline to appoint a Peppol-accredited ASP. January 1, 2027: mandatory e-invoicing go-live for Phase 1 taxpayers. Between now and July 31, the defensibility score needs to be clean — because the first wave of FTA spot checks will likely follow the ASP appointment deadline." },
      { page: "cfoIntelligence", caption: "The 3 open exceptions are the only item flagging amber. Each one represents an invoice that cannot be submitted to FTA and therefore has no Peppol receipt. In an audit, a missing receipt for a transaction over a certain threshold is an automatic escalation. The score is a pre-audit checklist — fix these three before the July deadline." },
      { page: "cfoIntelligence", caption: "Monthly trend: defensibility score over the last 6 months. Shows improvement as the platform caught and resolved legacy data quality issues. The CFO can show this trend to the audit committee as evidence of continuous compliance improvement — a documented, measurable programme, not a one-time cleanup." },
    ],
  },
  // ─── COMPLIANCE & AUDIT ───────────────────────────────────────────────────
  {
    id: "fta-audit", stage: "audit", stageLabel: "Compliance & Audit", default: true,
    label: "FTA audit landed",
    desc: "Pull any invoice's signed XML, validation evidence, and full audit trail in under 30 seconds. The complete audit response workflow.",
    duration: "~8 min",
    steps: [
      { page: "invoices", caption: "Scenario: the FTA has issued a formal audit notice requesting documentation for 3 invoices from Q1 2026, including GIS-2026-0001 (Emirates Steel Arkan, AED 1,346,625). You have 14 days to respond. Everything they need is in Aarama. Let's pull it up." },
      { page: "invoiceDetail", caption: "Invoice GIS-2026-0001. Every field visible: invoice number, issue date, document type (380), currency AED, seller TRN 100345678902345, buyer TRN 100234567890003, line items, VAT amounts, totals. This is the exact data that was submitted to the FTA. No reconstruction, no interpretation — the record of what happened." },
      { page: "invoiceDetail", caption: "Validation results: 10/10 rules passed at time of submission. The validation timestamp is recorded — the FTA can verify the rules were applied correctly. Each rule shows the value tested, the expected condition, and the pass/fail result. IBR-CO-26: seller TRN 100345678902345 — 15 digits, prefix 100, checksum valid. IBR-CO-15: buyer TRN 100234567890003 — same. Every field defensible." },
      { page: "invoiceDetail", caption: "Signature & QR: the ECDSA signature was generated using the secp256r1 curve with a private key managed by Azure Key Vault HSM. The SHA-256 hash uniquely identifies this exact invoice document — any single character change would produce a completely different hash and invalidate the signature. The FTA's verifier can confirm this independently using our published public key." },
      { page: "invoiceDetail", caption: "QR code decoded: seller TRN (100345678902345), timestamp (2026-03-15T14:32:07Z), total amount (AED 1,346,625.00), VAT amount (AED 64,106.00), document hash (SHA-256, 64 hex chars). All five TLV fields match the invoice content. Any discrepancy between the QR and the invoice would indicate tampering — there is none." },
      { page: "auditLog", caption: "Audit log for this invoice: every event since ingestion. Ingested from SAP B1 at 14:31:52Z. Transformed to UBL 2.1 at 14:31:52.4Z. Validated against 112 rules at 14:31:52.8Z — all passed. Signed at 14:32:07Z. Peppol submission initiated at 14:32:07.2Z. AS4 receipt from FTA at 14:32:08.1Z. Total journey: 16.1 seconds from SAP to FTA acknowledgement." },
      { page: "auditLog", caption: "The AS4 receipt entry shows: FTA reference FTA-2026-UAE-GIS-47821, transmission ID a8f3c1e0..., FTA timestamp 2026-03-15T14:32:08Z, and the SHA-256 of the submitted XML. This receipt is cryptographically signed by the FTA's access point. It is the legal proof of delivery — equivalent to a registered mail receipt in the physical world." },
      { page: "auditLog", caption: "Export for auditor: generates a PDF package containing the original UBL 2.1 XML, validation results, ECDSA signature details, QR verification instructions, and the full audit log for this invoice. The package is suitable for submission to the FTA directly. No manual assembly, no data re-entry, no risk of omission. Generated in under 5 seconds." },
    ],
  },
  {
    id: "signature-verify", stage: "audit", stageLabel: "Compliance & Audit",
    label: "Verify signature integrity",
    desc: "QR scan → SHA-256 comparison → ECDSA validation. Prove non-tampering to an auditor who has never seen the platform.",
    duration: "~5 min",
    steps: [
      { page: "invoiceDetail", caption: "Signature & QR section on invoice GIS-2026-0001. The QR code is not a URL — it's a cryptographic commitment to the invoice content. An auditor with a phone can scan this QR and verify the invoice independently, without accessing Aarama at all. That's the design intent: auditability should not require trust in the compliance platform." },
      { page: "invoiceDetail", caption: "QR content (TLV-encoded): field 1 = seller TRN (tag 01), field 2 = timestamp (tag 02), field 3 = total amount (tag 03), field 4 = VAT amount (tag 04), field 5 = SHA-256 hash of the canonical UBL XML (tag 05). The TLV format is published in the FTA's technical specification — any conformant decoder can read it." },
      { page: "invoiceDetail", caption: "Verification step 1: decode the QR and extract the hash (field 5). Step 2: independently compute SHA-256 of the submitted UBL 2.1 XML (the canonical form, C14N 1.1). Step 3: compare the two hashes. If they match — the document hasn't been modified since signing. If they don't — a modification occurred and the signature is invalid." },
      { page: "invoiceDetail", caption: "Verification step 4: take the ECDSA signature from the UBL SignatureInformation block. Use Aarama's published EC public key (posted on aarama.ae/trust-anchor). Verify the signature against the document hash. A valid ECDSA verification means: the private key that signed this document is the one stored in Azure Key Vault, and the document is unchanged. Independent verification, no phone call to Aarama needed." },
      { page: "invoiceDetail", caption: "Why this level of cryptographic rigor? The FTA's January 2027 mandate requires that every tax invoice submitted electronically be unfalsifiable and verifiable by the FTA without relying on the submitting party's infrastructure. Aarama was designed around this requirement from day one — not retrofitted. Every invoice is its own standalone proof of compliance." },
    ],
  },
  {
    id: "audit-trail", stage: "audit", stageLabel: "Compliance & Audit",
    label: "7-year audit trail",
    desc: "Immutable, hash-chained audit log. Every event on every invoice. Queryable, exportable, FTA-ready for 7 years.",
    duration: "~6 min",
    steps: [
      { page: "auditLog", caption: "Audit Log page. Every action on every invoice since platform deployment. Ingested, transformed, validated, exception raised, diagnosed, fix confirmed, re-validated, signed, submitted, acknowledged — each event is a row. Write-once, append-only. No row can be deleted or modified, by anyone, including Aarama's own engineers." },
      { page: "auditLog", caption: "Hash chaining: each audit log entry includes the SHA-256 hash of the previous entry. This creates a chain where any modification to a historical record would break all subsequent hashes — detectable in O(n) time. The chain is verified daily by an independent background job. The last verified state is published on the dashboard." },
      { page: "auditLog", caption: "Field-level diffs: if invoice data changed between ingestion and submission (e.g., the buyer TRN was corrected after the initial exception), the diff is recorded. Which field, original value, new value, who made the change, from which IP address, at what timestamp. Chain of custody is complete from the moment the invoice entered the system." },
      { page: "auditLog", caption: "Role-based access to audit logs: the RBAC configuration gives auditors a read-only 'Compliance Auditor' role scoped to the audit log only. They can query by invoice, by user, by action type, by date range. They cannot see other users' credentials, cannot modify any data, cannot affect the live system. The access grant itself is logged." },
      { page: "auditLog", caption: "FTA requires 7 years of tax record retention under UAE VAT law. Aarama's audit log is stored in Azure UAE North with a 7-year immutable retention policy configured at the storage account level — not just at the application level. Azure's immutable blob storage prevents deletion even by storage account admins. Compliant by architecture, not by policy." },
      { page: "auditLog", caption: "Export for FTA submission: select a date range, select specific invoices or all, choose format (structured JSON, PDF summary, or full XML package). The export is generated asynchronously, signed with the same ECDSA key, and includes a manifest hash so the recipient can verify the export hasn't been modified after generation. A complete, legally defensible disclosure package." },
    ],
  },
  // ─── FOR PARTNERS ─────────────────────────────────────────────────────────
  {
    id: "white-label", stage: "channel", stageLabel: "For Partners", default: true,
    label: "White-label resell model",
    desc: "How Precise/Duratech owns the client relationship. Aarama is invisible. Tenant isolation, branding config, revenue model.",
    duration: "~7 min",
    steps: [
      { page: "dashboard", theme: "B", caption: "Switch to Theme B — 'ENBD Financial Services'. This is what Precise's banking client sees: the bank's name in the topbar, the bank's workspace context in every breadcrumb, the bank's gold-accented navy palette (distinct from the Aarama default), and zero Aarama branding anywhere. Notice the workspace switches from 'Gulf Industrial Supplies' to 'ENBD Financial Services' — every breadcrumb, every page header. The platform identity is entirely controlled by the reseller through a single YAML config — not a custom build." },
      { page: "dashboard", theme: "B", caption: "The white-label configuration: workspace name, primary accent color, logo mark, font family, border radius (determines how 'corporate' vs 'modern' the UI feels), whether dark mode is available, and the workspace name shown in Arabic. Each configuration is a YAML file in the tenant's settings. Changing it takes a CI deploy, not an engineering sprint." },
      { page: "settings", theme: "B", caption: "Tenant isolation: Gulf Industrial Supplies' data, ENBD's data, and any other client's data live in separate database schemas. A query from one tenant cannot access another's records — not by filtering, by isolation. The isolation is enforced at the SQLAlchemy query layer, not at the application layer. Jaskiran's point about scalability: the model works for 2 clients or 200." },
      { page: "settings", theme: "B", caption: "Role model for Precise: Precise gets a 'Channel Admin' role with cross-tenant read visibility (for account management) and tenant-scoped write access. Their engineers can configure mappings for clients. Their account managers can view client dashboards. Their clients get 'Admin' or 'AP Processor' roles scoped to their own workspace. Clean separation." },
      { page: "erpSync", theme: "B", caption: "Precise's commercial proposition to their client: 'We handle your e-invoicing compliance. Connect your SAP, we do the rest.' Aarama is the engine under the hood. Precise bills the client at AED 25K-95K/year (the midmarket range). Precise pays Aarama an API licensing fee. Precise owns the relationship, the billing, and the support." },
      { page: "cfoIntelligence", theme: "B", caption: "The value-add that Precise can articulate: it's not just compliance. It's the input VAT recovery visibility, the cash inflow forecast, the audit-defensibility score. These are CFO-level capabilities that most compliance tools don't offer. Precise can walk into a CFO conversation and lead with AED 47K in reclaimable VAT — not 'we validate your invoices'." },
      { page: "settings", theme: "B", caption: "SunTec Xelerate and Flick Network provide the Peppol accreditation (ASP) under which Precise's clients operate. Precise doesn't need their own ASP accreditation. Aarama connects to the accredited access point API. One ASP accreditation under Precise serves all their UAE clients. Rohit Kapoor (SunTec) and Basil M (Flick) are the contacts — both are aware of the model." },
    ],
  },
  {
    id: "multi-tenant", stage: "channel", stageLabel: "For Partners",
    label: "Multi-tenant operator view",
    desc: "Duratech manages all UAE clients from one deployment. Full visibility for the operator, strict isolation for each client.",
    duration: "~5 min",
    steps: [
      { page: "dashboard", theme: "B", caption: "Duratech's view: they have a Channel Admin account that can see all clients. They switch between client workspaces in the tenant switcher. Each client workspace loads with that client's name, branding, data. From the client's perspective, they're in their own system. From Duratech's perspective, they're managing a portfolio." },
      { page: "invoices", theme: "B", caption: "Invoice data is tenant-scoped at the database level. Aarama uses schema-per-tenant PostgreSQL isolation — each client's invoices, audit logs, and settings live in a separate schema. The application never executes a cross-schema query unless the user has explicit Channel Admin permission. Misconfiguration cannot accidentally expose one client's data to another." },
      { page: "exceptions", theme: "B", caption: "Duratech's support team can see all exceptions across all clients to proactively identify patterns. If three clients in the same vertical all suddenly get SB-AE-007 failures, that's a signal — maybe a UAE Central Bank rate feed issue or a common ERP configuration problem. Portfolio-level visibility enables proactive support." },
      { page: "settings", theme: "B", caption: "RBAC is the control layer. 5 roles: Channel Admin (Duratech), Tenant Admin (client's IT head), AP Manager (senior AP), AP Processor (invoice clerk), Compliance Auditor (read-only). 30 granular permissions. Every API endpoint is permission-checked server-side — not just the UI. A demoted user immediately loses access at the data layer." },
      { page: "settings", theme: "B", caption: "Onboarding a new client: Channel Admin creates a tenant (YAML config), assigns an ERP connector template, sets RBAC roles for the client's users, configures the branding. First invoice sync happens within hours of go-live. No professional services engagement required for standard SAP B1 or Zoho Books setups — the mapping templates cover them out of the box." },
    ],
  },
  {
    id: "asp-integration", stage: "channel", stageLabel: "For Partners",
    label: "ASP partner integration",
    desc: "How SunTec Xelerate or Flick Network provides Peppol accreditation for Precise's clients. Technical integration, commercial model.",
    duration: "~5 min",
    steps: [
      { page: "howItWorks", caption: "How It Works — Stage 6: Submit. This is where the Peppol Access Point (ASP) partner enters. Aarama handles stages 1-5 in-platform: ingest, transform, validate, resolve, sign. Stage 6 — the Peppol AS4 submission to the FTA — is handled by the accredited access point. SunTec Xelerate and Flick Network are the two ASP partners Aarama has integrated." },
      { page: "settings", caption: "ASP configuration: Aarama sends the signed UBL 2.1 document to the ASP's API endpoint using mutual TLS. The ASP wraps it in the AS4/ebMS3 envelope and delivers it to the FTA access point (Corner 3 → Corner 4 in the Peppol 5-corner model). The AS4 receipt comes back to Aarama, which stores it in the audit log. Precise's client never interacts with the ASP directly." },
      { page: "settings", caption: "Why ASP accreditation matters: the FTA only accepts e-invoices via accredited Peppol access points. Becoming an accredited ASP requires ISO/IEC 27001, ISO 22301, a penetration test, and FTA approval — a 6-12 month process. Precise doesn't need to go through this — SunTec or Flick provide the accreditation under which Precise's clients operate." },
      { page: "auditLog", caption: "Every Peppol transmission is logged: the AS4 transmission ID, the FTA acknowledgement reference, the delivery timestamp, and the AS4 receipt (signed by the access point). This gives Precise's clients two layers of evidence: Aarama's audit log shows the submission, and the AS4 receipt is the access point's independent confirmation of delivery." },
      { page: "cfoIntelligence", caption: "Commercial model for Precise: Precise pays SunTec or Flick a per-transmission fee or monthly volume fee for the ASP service. This is a pass-through cost in Precise's pricing to their clients. Aarama's licensing fee to Precise is separate. The client pays Precise one annual fee — Precise manages the ASP relationship and the Aarama licensing as operating costs." },
    ],
  },
];

// ─── DEMO CENTER PAGE ─────────────────────────────────────────────────────────
// A proper tab inside the product. Shows all journeys organized by product flow.
// The starting point for any guided demo — presenter picks a journey, clicks Start.
function DemoCenterPage({ topbarProps, T, t, onStartJourney }) {
  const isRTL = t.dir === "rtl";

  const STAGES = [
    { id: "start",   label: "Getting Started",    color: "#1B2A4A", icon: Cable,        desc: "Connect ERP · schema mapping · first sync" },
    { id: "daily",   label: "Daily Operations",   color: T.accent,  icon: Activity,     desc: "Ingest · validate · resolve · submit" },
    { id: "cfo",     label: "CFO Intelligence",   color: "#7A1A2C", icon: Brain,        desc: "VAT recovery · cash forecast · defensibility" },
    { id: "audit",   label: "Compliance & Audit", color: "#1B4332", icon: ShieldCheck,  desc: "FTA audit · signatures · 7-yr retention" },
    { id: "channel", label: "For Partners",       color: "#5B21B6", icon: Network,      desc: "White-label · multi-tenant · ASP" },
  ];

  const [activeStage, setActiveStage]       = useState("start");
  const [selectedJourney, setSelectedJourney] = useState(null);

  // Auto-select the default journey when stage changes
  useEffect(() => {
    const def = JOURNEYS.find(j => j.stage === activeStage && j.default)
              || JOURNEYS.find(j => j.stage === activeStage);
    setSelectedJourney(def || null);
  }, [activeStage]);

  const stageJourneys  = JOURNEYS.filter(j => j.stage === activeStage);
  const stage          = STAGES.find(s => s.id === activeStage);
  const stageColor     = stage?.color || T.accent;

  // Page label map for human-readable step destinations
  const PAGE_LABELS = {
    dashboard:      "Dashboard",
    cfo:            "CFO Intelligence",
    cfoIntelligence:"CFO Intelligence",
    invoices:       "Invoices",
    invoiceDetail:  "Invoice Detail",
    exceptions:     "Exceptions",
    erpSync:        "ERP Sync",
    schemaMapping:  "Schema Mapping",
    auditLog:       "Audit Log",
    howItWorks:     "How It Works",
    howitworks:     "How It Works",
    settings:       "Settings",
    compliance:     "Compliance",
    vendors:        "Vendors",
    reports:        "Reports",
    vatRecon:       "VAT Reconciliation",
    masterData:     "Master Data",
    systemStatus:   "System Status",
    newInvoice:     "New Invoice",
    uploadPdf:      "Upload PDF",
    creditNotes:    "Credit Notes",
    bulkCsv:        "Bulk CSV",
  };

  return (
    <div className="flex-1 overflow-y-auto" style={{ background: T.bg, fontFamily: T.fontUI, direction: t.dir, height: "100%" }}>
      <Topbar T={T} t={t} {...(topbarProps||{})}
        title="Demo Journeys"
        subtitle="19 guided walkthroughs · select a journey, read the full script, then click Start to run it live"
      />

      <div style={{ display: "flex", height: "calc(100% - 100px)", overflow: "hidden" }}>

        {/* ── LEFT PANEL: stage tabs + journey list ── */}
        <div style={{
          width: 280, flexShrink: 0, borderRight: `1px solid ${T.border}`,
          display: "flex", flexDirection: "column", overflow: "hidden", background: T.surface,
        }}>
          {/* Stage tabs */}
          <div style={{ padding: "12px 12px 8px", borderBottom: `1px solid ${T.border}`, display: "flex", flexDirection: "column", gap: 2 }}>
            {STAGES.map(s => {
              const active = activeStage === s.id;
              const SIcon = s.icon;
              const count = JOURNEYS.filter(j => j.stage === s.id).length;
              return (
                <button key={s.id} onClick={() => setActiveStage(s.id)} style={{
                  display: "flex", alignItems: "center", gap: 10,
                  padding: "8px 10px", borderRadius: T.rMd,
                  background: active ? s.color + "18" : "transparent",
                  border: "none", cursor: "pointer", textAlign: "left",
                  borderLeft: active ? `3px solid ${s.color}` : "3px solid transparent",
                }}>
                  <SIcon size={14} strokeWidth={2} style={{ color: active ? s.color : T.sub_text, flexShrink: 0 }} />
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div style={{ fontSize: 13, fontWeight: active ? 700 : 500, color: active ? T.text : T.sub_text }}>{s.label}</div>
                  </div>
                  <span style={{ fontSize: 10, fontWeight: 600, color: active ? s.color : T.sub_text,
                    background: active ? s.color + "20" : T.bg, padding: "1px 6px", borderRadius: 999, fontFamily: T.fontMono }}>
                    {count}
                  </span>
                </button>
              );
            })}
          </div>

          {/* Journey list for active stage */}
          <div style={{ flex: 1, overflowY: "auto", padding: "8px 10px", display: "flex", flexDirection: "column", gap: 4 }}>
            {stageJourneys.map(j => {
              const sel = selectedJourney?.id === j.id;
              return (
                <button key={j.id} onClick={() => setSelectedJourney(j)} style={{
                  display: "flex", alignItems: "flex-start", gap: 8, padding: "10px 12px",
                  background: sel ? stageColor + "12" : "transparent",
                  border: `1px solid ${sel ? stageColor + "40" : T.border}`,
                  borderRadius: T.rMd, cursor: "pointer", textAlign: "left",
                  borderLeft: sel ? `3px solid ${stageColor}` : `3px solid transparent`,
                }}>
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 2 }}>
                      <span style={{ fontSize: 13, fontWeight: sel ? 700 : 500, color: sel ? T.text : T.text, lineHeight: 1.3 }}>{j.label}</span>
                      {j.default && (
                        <span style={{ fontSize: 9, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.08em",
                          color: stageColor, background: stageColor + "18", padding: "1px 5px", borderRadius: 999, flexShrink: 0 }}>
                          lead
                        </span>
                      )}
                    </div>
                    <div style={{ fontSize: 11, color: T.sub_text, lineHeight: 1.4 }}>{j.desc}</div>
                    <div style={{ fontSize: 10, color: T.sub_text, fontFamily: T.fontMono, marginTop: 4 }}>
                      {j.steps.length} steps · {j.duration}
                    </div>
                  </div>
                </button>
              );
            })}
          </div>
        </div>

        {/* ── RIGHT PANEL: full journey detail ── */}
        <div style={{ flex: 1, overflowY: "auto", display: "flex", flexDirection: "column" }}>
          {selectedJourney ? (
            <>
              {/* Journey header */}
              <div style={{
                padding: "20px 28px 18px", background: T.surface,
                borderBottom: `1px solid ${T.border}`, flexShrink: 0,
              }}>
                <div style={{ display: "flex", alignItems: "flex-start", justifyContent: "space-between", gap: 16 }}>
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 6 }}>
                      <span style={{ fontSize: 11, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.12em",
                        color: stageColor, background: stageColor + "18", padding: "2px 8px", borderRadius: 999 }}>
                        {stage?.label}
                      </span>
                      {selectedJourney.default && (
                        <span style={{ fontSize: 11, fontWeight: 600, color: "#1B4332", background: "#DCFCE7",
                          padding: "2px 8px", borderRadius: 999 }}>
                          Recommended opening
                        </span>
                      )}
                    </div>
                    <h2 style={{ margin: "0 0 6px", fontSize: 22, fontWeight: 700, color: T.text, letterSpacing: "-0.02em", lineHeight: 1.2 }}>
                      {selectedJourney.label}
                    </h2>
                    <p style={{ margin: 0, fontSize: 13, color: T.sub_text, lineHeight: 1.5, maxWidth: 600 }}>
                      {selectedJourney.desc}
                    </p>
                    <div style={{ display: "flex", gap: 16, marginTop: 10 }}>
                      <span style={{ fontSize: 12, color: T.sub_text, display: "flex", alignItems: "center", gap: 5 }}>
                        <Clock size={12} style={{ color: T.sub_text }} />
                        {selectedJourney.duration}
                      </span>
                      <span style={{ fontSize: 12, color: T.sub_text, display: "flex", alignItems: "center", gap: 5 }}>
                        <ClipboardList size={12} style={{ color: T.sub_text }} />
                        {selectedJourney.steps.length} steps
                      </span>
                    </div>
                  </div>
                  <button onClick={() => onStartJourney(selectedJourney)} style={{
                    display: "flex", alignItems: "center", gap: 8, padding: "10px 22px",
                    background: stageColor, color: "#fff", border: "none",
                    borderRadius: T.rBtn, fontSize: 14, fontWeight: 700, cursor: "pointer",
                    flexShrink: 0, letterSpacing: "-0.01em",
                    boxShadow: `0 2px 12px ${stageColor}40`,
                  }}>
                    <Play size={14} strokeWidth={2.5} />
                    Start journey
                  </button>
                </div>
              </div>

              {/* Step-by-step script */}
              <div style={{ padding: "24px 28px 40px", display: "flex", flexDirection: "column", gap: 0 }}>
                <div style={{ fontSize: 11, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.14em",
                  color: T.sub_text, marginBottom: 16 }}>
                  Full walkthrough script — {selectedJourney.steps.length} steps
                </div>

                {selectedJourney.steps.map((step, i) => {
                  const pageLabel = PAGE_LABELS[step.page] || step.page;
                  const isThemeSwitch = !!step.theme;
                  const isLast = i === selectedJourney.steps.length - 1;
                  return (
                    <div key={i} style={{ display: "flex", gap: 0, position: "relative" }}>
                      {/* Connector line */}
                      {!isLast && (
                        <div style={{
                          position: "absolute", left: 18, top: 36, bottom: 0,
                          width: 1, background: T.border, zIndex: 0,
                        }} />
                      )}

                      {/* Step number */}
                      <div style={{ flexShrink: 0, zIndex: 1, marginRight: 16 }}>
                        <div style={{
                          width: 36, height: 36, borderRadius: 999,
                          background: i === 0 ? stageColor : T.surface,
                          border: `2px solid ${i === 0 ? stageColor : T.border}`,
                          display: "flex", alignItems: "center", justifyContent: "center",
                          fontSize: 12, fontWeight: 700, color: i === 0 ? "#fff" : T.sub_text,
                          fontFamily: T.fontMono,
                        }}>
                          {i + 1}
                        </div>
                      </div>

                      {/* Step content */}
                      <div style={{ flex: 1, paddingBottom: isLast ? 0 : 24, paddingTop: 4 }}>
                        {/* Page + theme badge */}
                        <div style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 8 }}>
                          <span style={{
                            fontSize: 10, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.1em",
                            color: T.accent, background: T.accentSoft, padding: "2px 7px", borderRadius: 4,
                            fontFamily: T.fontMono,
                          }}>
                            {pageLabel}
                          </span>
                          {isThemeSwitch && (
                            <span style={{
                              fontSize: 10, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.08em",
                              color: "#B8893C", background: "#B8893C18", padding: "2px 7px", borderRadius: 4,
                              fontFamily: T.fontMono,
                            }}>
                              → ENBD theme
                            </span>
                          )}
                        </div>

                        {/* Caption — the full talking script */}
                        <div style={{
                          fontSize: 13, color: T.text, lineHeight: 1.7,
                          background: T.surface, border: `1px solid ${T.border}`,
                          borderRadius: T.rMd, padding: "14px 16px",
                          borderLeft: `3px solid ${i === 0 ? stageColor : T.border}`,
                        }}>
                          {step.caption}
                        </div>
                      </div>
                    </div>
                  );
                })}

                {/* Start CTA at the bottom */}
                <div style={{
                  marginTop: 28, padding: "18px 20px",
                  background: stageColor + "08", border: `1px solid ${stageColor}30`,
                  borderRadius: T.rLg, display: "flex", alignItems: "center", justifyContent: "space-between", gap: 16,
                }}>
                  <div>
                    <div style={{ fontSize: 14, fontWeight: 700, color: T.text, marginBottom: 3 }}>
                      Ready to run this live?
                    </div>
                    <div style={{ fontSize: 12, color: T.sub_text }}>
                      The guide rail will show each caption as you present. Product takes full screen — no demo chrome visible to the prospect.
                    </div>
                  </div>
                  <button onClick={() => onStartJourney(selectedJourney)} style={{
                    display: "flex", alignItems: "center", gap: 8, padding: "10px 22px",
                    background: stageColor, color: "#fff", border: "none",
                    borderRadius: T.rBtn, fontSize: 14, fontWeight: 700, cursor: "pointer",
                    flexShrink: 0, whiteSpace: "nowrap",
                    boxShadow: `0 2px 12px ${stageColor}40`,
                  }}>
                    <Play size={14} strokeWidth={2.5} />
                    Start journey
                  </button>
                </div>
              </div>
            </>
          ) : (
            <div style={{ flex: 1, display: "flex", alignItems: "center", justifyContent: "center", color: T.sub_text, fontSize: 13 }}>
              Select a journey from the left panel
            </div>
          )}
        </div>
      </div>
    </div>
  );
}


// ─── DEMO GUIDE RAIL ─────────────────────────────────────────────────────────
// The floating coach card. Bottom-right. 300px wide. Shows: journey name,
// current step caption (30 seconds of talking material), prev/next controls.
// Presenter-driven — never auto-advances. The product takes full screen.
function useDraggable(initialX = 0, initialY = 0) {
  const [position, setPosition] = useState({ x: initialX, y: initialY });
  const [isDragging, setIsDragging] = useState(false);
  const dragStart = useRef({ x: 0, y: 0 });

  const handleMouseDown = useCallback((e) => {
    if (e.button !== 0) return;
    const tagName = e.target.tagName.toLowerCase();
    if (tagName === "button" || tagName === "input" || tagName === "select" || tagName === "textarea" || e.target.closest("button") || e.target.closest("a")) {
      return;
    }
    setIsDragging(true);
    dragStart.current = {
      x: e.clientX - position.x,
      y: e.clientY - position.y
    };
    e.preventDefault();
  }, [position]);

  const handleTouchStart = useCallback((e) => {
    const tagName = e.target.tagName.toLowerCase();
    if (tagName === "button" || tagName === "input" || tagName === "select" || tagName === "textarea" || e.target.closest("button") || e.target.closest("a")) {
      return;
    }
    if (e.touches.length !== 1) return;
    setIsDragging(true);
    dragStart.current = {
      x: e.touches[0].clientX - position.x,
      y: e.touches[0].clientY - position.y
    };
  }, [position]);

  useEffect(() => {
    if (!isDragging) return;

    const handleMouseMove = (e) => {
      setPosition({
        x: e.clientX - dragStart.current.x,
        y: e.clientY - dragStart.current.y
      });
    };

    const handleTouchMove = (e) => {
      if (e.touches.length !== 1) return;
      setPosition({
        x: e.touches[0].clientX - dragStart.current.x,
        y: e.touches[0].clientY - dragStart.current.y
      });
    };

    const handleMouseUp = () => setIsDragging(false);
    const handleTouchEnd = () => setIsDragging(false);

    window.addEventListener("mousemove", handleMouseMove);
    window.addEventListener("mouseup", handleMouseUp);
    window.addEventListener("touchmove", handleTouchMove, { passive: false });
    window.addEventListener("touchend", handleTouchEnd);

    return () => {
      window.removeEventListener("mousemove", handleMouseMove);
      window.removeEventListener("mouseup", handleMouseUp);
      window.removeEventListener("touchmove", handleTouchMove);
      window.removeEventListener("touchend", handleTouchEnd);
    };
  }, [isDragging]);

  return {
    position,
    dragProps: {
      onMouseDown: handleMouseDown,
      onTouchStart: handleTouchStart,
      style: { cursor: isDragging ? "grabbing" : "grab", userSelect: "none" }
    }
  };
}

function TourHighlighter({ selector }) {
  const [rect, setRect] = useState(null);

  useEffect(() => {
    if (!selector) {
      setRect(null);
      return;
    }

    const updateRect = () => {
      const el = document.querySelector(selector);
      if (el) {
        const r = el.getBoundingClientRect();
        if (r.width > 0 && r.height > 0) {
          setRect({
            top: r.top,
            left: r.left,
            width: r.width,
            height: r.height,
          });
        }
      } else {
        setRect(null);
      }
    };

    updateRect();
    
    const el = document.querySelector(selector);
    if (el) {
      el.scrollIntoView({ behavior: "smooth", block: "center" });
    }

    const timer1 = setTimeout(updateRect, 100);
    const timer2 = setTimeout(updateRect, 400);
    const timer3 = setTimeout(updateRect, 800);
    const timer4 = setTimeout(updateRect, 1200);

    window.addEventListener("resize", updateRect);
    window.addEventListener("scroll", updateRect, true);

    return () => {
      clearTimeout(timer1);
      clearTimeout(timer2);
      clearTimeout(timer3);
      clearTimeout(timer4);
      window.removeEventListener("resize", updateRect);
      window.removeEventListener("scroll", updateRect, true);
    };
  }, [selector]);

  if (!rect) return null;

  return (
    <>
      <style dangerouslySetInnerHTML={{__html: `
        @keyframes tour-pulse {
          0% { box-shadow: 0 0 0 9999px rgba(15, 23, 42, 0.55), 0 0 0 0px rgba(16, 185, 129, 0.8); }
          70% { box-shadow: 0 0 0 9999px rgba(15, 23, 42, 0.55), 0 0 0 14px rgba(16, 185, 129, 0); }
          100% { box-shadow: 0 0 0 9999px rgba(15, 23, 42, 0.55), 0 0 0 0px rgba(16, 185, 129, 0); }
        }
        .tour-highlighter-pulse {
          animation: tour-pulse 2s infinite;
        }
      `}} />
      <div
        className="tour-highlighter-pulse"
        style={{
          position: "fixed",
          top: rect.top - 6,
          left: rect.left - 6,
          width: rect.width + 12,
          height: rect.height + 12,
          border: "3px solid #10B981",
          borderRadius: "8px",
          pointerEvents: "none",
          zIndex: 99998,
          transition: "all 0.2s cubic-bezier(0.4, 0, 0.2, 1)",
        }}
      />
    </>
  );
}

function DemoGuideRail({ T, t, journey, stepIndex, totalSteps, onNext, onPrev, onStop, paused, onTogglePause, speed, onSpeedChange }) {
  const [minimised, setMinimised] = useState(false);
  const isRTL = t.dir === "rtl";
  const step = journey && stepIndex > 0 ? journey.path[stepIndex - 1] : null;
  const drag = useDraggable(0, 0);

  if (!journey || !step) return null;
  const progress = totalSteps > 0 ? (stepIndex / totalSteps) * 100 : 0;

  return (
    <div style={{
      position: "fixed",
      bottom: 20,
      right: isRTL ? "auto" : 360,
      left: isRTL ? 360 : "auto",
      zIndex: 8800,
      width: minimised ? 200 : 320,
      maxHeight: "85vh",
      display: "flex",
      flexDirection: "column",
      background: T.surface,
      border: `1px solid ${T.border}`,
      borderLeft: `3px solid ${T.accent}`,
      borderRadius: T.rLg,
      boxShadow: "0 8px 32px rgba(0,0,0,0.18)",
      fontFamily: T.fontUI,
      overflow: "hidden",
      transition: "width 0.2s",
      transform: `translate(${drag.position.x}px, ${drag.position.y}px)`,
    }}>
      {/* Header row */}
      <div {...drag.dragProps} style={{ padding: "8px 12px", display: "flex", alignItems: "center", gap: 6, background: T.bg, borderBottom: `1px solid ${T.border}`, cursor: "grab" }}>
        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ fontSize: 11, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.12em", color: T.accent, fontFamily: T.fontMono, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
            {journey.label}
          </div>
          <div style={{ fontSize: 11, color: T.sub_text, fontFamily: T.fontMono }}>
            Step {stepIndex} of {totalSteps}
          </div>
        </div>
        <button onClick={() => setMinimised(v => !v)} aria-label={minimised ? "Expand guide rail" : "Minimise guide rail"} title={minimised ? "Expand" : "Minimise"} style={{ background: "none", border: "none", cursor: "pointer", padding: 2, color: T.sub_text }}>
          {minimised ? <ChevronUp size={12} strokeWidth={2} /> : <ChevronDown size={12} strokeWidth={2} />}
        </button>
        <button onClick={onStop} aria-label="Exit journey" title="Exit journey" style={{ background: "none", border: "none", cursor: "pointer", padding: 2, color: T.sub_text }}>
          <X size={12} strokeWidth={2} />
        </button>
      </div>

      {!minimised && (
        <>
          {/* Progress bar */}
          <div style={{ height: 2, background: T.border }}>
            <div style={{ height: "100%", width: `${progress}%`, background: T.accent, transition: "width 0.3s" }} />
          </div>

          {/* Caption */}
          <div style={{ padding: "12px 14px", maxHeight: 200, overflowY: "auto" }}>
            <div style={{ fontSize: 12, color: T.text, lineHeight: 1.6 }}>{step.caption}</div>
          </div>

          {/* Controls */}
          <div style={{ padding: "8px 12px", borderTop: `1px solid ${T.border}`, display: "flex", alignItems: "center", gap: 6, background: T.bg }}>
            <button onClick={onPrev} disabled={stepIndex <= 1} title="Previous step"
              style={{ display: "flex", alignItems: "center", gap: 3, padding: "5px 8px", background: "none", border: `1px solid ${T.border}`, borderRadius: T.rSm, cursor: "pointer", fontSize: 11, color: T.sub_text, opacity: stepIndex <= 1 ? 0.4 : 1 }}>
              <ChevronLeft size={11} strokeWidth={2} />
            </button>
            <button onClick={onNext} disabled={stepIndex >= totalSteps} title="Next step"
              style={{ flex: 1, display: "flex", alignItems: "center", justifyContent: "center", gap: 6, padding: "6px 10px", background: T.accent, color: "#fff", border: "none", borderRadius: T.rSm, cursor: "pointer", fontSize: 12, fontWeight: 600, opacity: stepIndex >= totalSteps ? 0.5 : 1 }}>
              {stepIndex >= totalSteps ? (isRTL ? "تم ✓" : "Done ✓") : (isRTL ? "التالي" : "Next")}
              {stepIndex < totalSteps && <ChevronRight size={11} strokeWidth={2.5} />}
            </button>
            {/* Step dots */}
            <div style={{ display: "flex", gap: 2, alignItems: "center" }}>
              {Array.from({ length: Math.min(totalSteps, 9) }).map((_, i) => (
                <div key={i} style={{ width: i < stepIndex ? 5 : 3, height: i < stepIndex ? 5 : 3, borderRadius: 999, background: i < stepIndex ? T.accent : T.border, transition: "all 0.15s" }} />
              ))}
              {totalSteps > 9 && <span style={{ fontSize: 10, color: T.sub_text, fontFamily: T.fontMono }}>+{totalSteps - 9}</span>}
            </div>
          </div>
        </>
      )}
    </div>
  );
}

// ─── DEMO ORCHESTRATOR ────────────────────────────────────────────────────────
// Manages journey state. Used by the main app.
// Returns { startJourney, stopJourney, railProps } — pass railProps to DemoGuideRail.
// Each path step may include optional `theme: "B"` to auto-switch the white-label theme.
function useDemoOrchestrator(navigate, setThemeKey) {
  const [currentJourney, setCurrentJourney] = useState(null);
  const [stepIndex, setStepIndex] = useState(0);
  const [savedTheme, setSavedTheme] = useState(null); // remember theme before journey, restore after
  const { push: pushToast } = useToast();

  const applyStep = useCallback((step) => {
    if (!step) return;
    // Normalize page ID aliases to canonical sidebar nav IDs
    const PAGE_ALIAS = { cfoIntelligence: "cfo", howItWorks: "howitworks" };
    const pageId = PAGE_ALIAS[step.page] || step.page;
    navigate(pageId);
    if (step.theme && setThemeKey) setThemeKey(step.theme);
  }, [navigate, setThemeKey]);

  const startJourney = useCallback((journey) => {
    // Normalize: JOURNEYS uses 'steps' array; orchestrator and rail use 'path'.
    // Alias once here so all downstream consumers (.path) work without touching them.
    const j = journey.path ? journey : { ...journey, path: journey.steps || [] };
    setCurrentJourney(j);
    setStepIndex(1);
    // Remember current theme so we can restore on journey end
    try {
      const cur = (typeof window !== "undefined" ? window.__aaramaThemeKey : null) || "A";
      setSavedTheme(cur);
    } catch { setSavedTheme("A"); }
    applyStep(j.path[0]);
  }, [applyStep]);

  const finishJourney = useCallback((announce) => {
    if (currentJourney && announce) {
      pushToast({ kind: "success", title: "Journey complete", body: `${currentJourney.label} — all ${currentJourney.path.length} steps.` });
    }
    setCurrentJourney(null);
    setStepIndex(0);
    // Restore theme if a journey changed it
    if (savedTheme && setThemeKey) setThemeKey(savedTheme);
    setSavedTheme(null);
  }, [currentJourney, savedTheme, setThemeKey, pushToast]);

  const stopJourney = useCallback(() => {
    if (currentJourney) {
      pushToast({ kind: "info", title: "Journey stopped", body: currentJourney.label });
    }
    finishJourney(false);
  }, [currentJourney, pushToast, finishJourney]);

  const nextStep = useCallback(() => {
    if (!currentJourney) return;
    const next = stepIndex;
    if (next >= currentJourney.path.length) {
      finishJourney(true);
      return;
    }
    applyStep(currentJourney.path[next]);
    setStepIndex(next + 1);
  }, [currentJourney, stepIndex, applyStep, finishJourney]);

  const prevStep = useCallback(() => {
    if (!currentJourney || stepIndex <= 1) return;
    const prev = stepIndex - 2;
    applyStep(currentJourney.path[prev]);
    setStepIndex(prev + 1);
  }, [currentJourney, stepIndex, applyStep]);

  return {
    running: !!currentJourney,
    startJourney,
    stopJourney,
    railProps: {
      journey: currentJourney,
      stepIndex,
      totalSteps: currentJourney?.path.length || 0,
      onNext: nextStep,
      onPrev: prevStep,
      onStop: stopJourney,
    },
  };
}

// ─── NAV CONFIG ────────────────────────────────────────────────────────────────
// Navigation follows Jaskiran's data-flow sequence:
// Analytics → Ingest → Validate → Resolve → Report → Operations
// Nav items the operator touches every day — always visible, no expand needed
const NAV_PRIMARY = [
  { id: "dashboard",   icon: LayoutDashboard },
  { id: "invoices",    icon: FileText, badge: 247 },
  { id: "exceptions",  icon: AlertCircle, badge: 3, badgeKind: "fail" },
  { id: "erpSync",     icon: Cable, liveIndicator: true },
  { id: "uploadPdf",   icon: FileUp },
];

// Everything else — grouped and collapsible
const NAV_GROUPS = [
  { key: "analytics", label: "Analytics", items: [
    { id: "cfo",         icon: Brain },
    { id: "howitworks",  icon: Workflow },
  ]},
  { key: "ingest", label: "Ingest", items: [
    { id: "bulkCsv",     icon: Layers },
    { id: "newInvoice",  icon: Plus },
  ]},
  { key: "validate", label: "Validate", items: [
    { id: "masterData",  icon: DatabaseZap },
    { id: "creditNotes", icon: FileMinus },
    { id: "vendors",     icon: Building2 },
  ]},
  { key: "report", label: "Report", items: [
    { id: "vatRecon",    icon: Receipt },
    { id: "reports",     icon: ScrollText },
    { id: "auditLog",    icon: Activity },
    { id: "compliance",  icon: ShieldCheck },
    { id: "systemStatus",icon: ServerCrash },
  ]},
];

// ─── COMMAND PALETTE COMMANDS ─────────────────────────────────────────────────
const buildCommands = (t) => [
  { id: "dashboard", label: t.nav.dashboard, category: "Navigate", icon: LayoutDashboard, page: "dashboard" },
  { id: "cfo", label: t.nav.cfo, category: "Navigate", icon: Brain, page: "cfo" },
  { id: "invoices", label: t.nav.invoices, category: "Navigate", icon: FileText, page: "invoices" },
  { id: "exceptions", label: t.nav.exceptions, category: "Navigate", icon: AlertCircle, page: "exceptions" },
  { id: "erpSync", label: t.nav.erpSync, category: "Navigate", icon: Cable, page: "erpSync" },
  { id: "settings", label: t.nav.settings, category: "Navigate", icon: Settings, page: "settings" },
  { id: "new-invoice", label: t.actions.newInvoice, category: "Actions", icon: Plus, page: "newInvoice" },
  { id: "upload", label: t.nav.uploadPdf, category: "Actions", icon: FileUp, page: "uploadPdf" },
  { id: "usd-invoices", label: "Find USD invoices — SB-AE-007", category: "Search", icon: Search, page: "invoices" },
  { id: "vat-risk", label: "AED 47.2K input VAT recoverable", category: "Insights", icon: Wallet, page: "cfo" },
  { id: "submit-clean", label: "Submit all validated invoices to FTA", category: "Actions", icon: ArrowUpRight, page: "invoices" },
  { id: "trigger-sap", label: "Trigger SAP B1 sync now", category: "Actions", icon: Zap, page: "erpSync" },
];

// ─── COMMAND PALETTE ───────────────────────────────────────────────────────────
function CommandPalette({ T, t, onClose, setActive }) {
  const [query, setQuery] = useState("");
  const [selected, setSelected] = useState(0);
  const inputRef = useRef(null);
  const commands = useMemo(() => buildCommands(t), [t]);
  const filtered = useMemo(
    () => query
      ? commands.filter(c => c.label.toLowerCase().includes(query.toLowerCase()) || c.category.toLowerCase().includes(query.toLowerCase()))
      : commands,
    [commands, query]
  );

  useEffect(() => { inputRef.current?.focus(); }, []);
  useEffect(() => { setSelected(0); }, [query]);

  const execute = (cmd) => { setActive(cmd.page); onClose(); };

  const handleKey = (e) => {
    if (e.key === "ArrowDown") { e.preventDefault(); setSelected(s => Math.min(s + 1, filtered.length - 1)); }
    if (e.key === "ArrowUp") { e.preventDefault(); setSelected(s => Math.max(s - 1, 0)); }
    if (e.key === "Enter" && filtered[selected]) execute(filtered[selected]);
    if (e.key === "Escape") onClose();
  };

  const categories = [...new Set(filtered.map(c => c.category))];

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center pt-24" style={{ background: "rgba(0,0,0,0.4)", backdropFilter: "blur(4px)" }} onClick={onClose}>
      <div onClick={e => e.stopPropagation()} className="w-full max-w-xl shadow-2xl overflow-hidden"
        style={{ background: T.surface, border: "1px solid " + T.border, borderRadius: T.rLg }}>
        <div className="flex items-center gap-3 px-4 border-b" style={{ borderColor: T.border }}>
          <Search size={16} style={{ color: T.sub_text, flexShrink: 0 }} />
          <input ref={inputRef} value={query} onChange={e => setQuery(e.target.value)} onKeyDown={handleKey}
            placeholder={t.search}
            className="flex-1 py-4 text-[15px] outline-none"
            style={{ background: "transparent", color: T.text, fontFamily: T.fontUI }} />
          <kbd className="text-[15px] px-2 py-1" style={{ background: T.bg, border: "1px solid " + T.border, borderRadius: T.rSm, color: T.sub_text, fontFamily: T.fontMono }}>ESC</kbd>
        </div>
        <div className="max-h-96 overflow-y-auto py-2">
          {categories.map(cat => (
            <div key={cat}>
              <div className="px-4 py-1.5 text-[11px] uppercase font-bold" style={{ color: T.sub_text, letterSpacing: "0.16em" }}>{cat}</div>
              {filtered.filter(c => c.category === cat).map((cmd, ci) => {
                const globalIdx = filtered.indexOf(cmd);
                const Icon = cmd.icon;
                return (
                  <button key={cmd.id} onClick={() => execute(cmd)}
                    className="w-full flex items-center gap-3 px-4 py-2.5 text-left transition"
                    style={{ background: selected === globalIdx ? T.accentSoft : "transparent" }}
                    onMouseEnter={() => setSelected(globalIdx)}>
                    <div className="w-7 h-7 flex items-center justify-center flex-shrink-0"
                      style={{ background: selected === globalIdx ? T.accent : T.bg, borderRadius: T.rSm }}>
                      <Icon size={14} style={{ color: selected === globalIdx ? T.accentText : T.sub_text }} strokeWidth={2} />
                    </div>
                    <span className="text-[15px]" style={{ color: T.text }}>{cmd.label}</span>
                    {selected === globalIdx && <span className="ml-auto text-[15px] px-1.5 py-0.5" style={{ background: T.accentSoft, color: T.accent, borderRadius: T.rSm, fontFamily: T.fontMono }}>↵</span>}
                  </button>
                );
              })}
            </div>
          ))}
          {filtered.length === 0 && <div className="px-4 py-8 text-center text-[15px]" style={{ color: T.sub_text }}>No results for "{query}"</div>}
        </div>
        <div className="px-4 py-2.5 border-t flex items-center gap-4 text-[15px]" style={{ borderColor: T.border, color: T.sub_text }}>
          <span><kbd style={{ fontFamily: T.fontMono }}>↑↓</kbd> navigate</span>
          <span><kbd style={{ fontFamily: T.fontMono }}>↵</kbd> open</span>
          <span><kbd style={{ fontFamily: T.fontMono }}>ESC</kbd> close</span>
        </div>
      </div>
    </div>
  );
}

// ─── NOTIFICATION PANEL ────────────────────────────────────────────────────────
function NotifPanel({ T, t, onClose }) {
  const notifs = [
    { id: 1, kind: "action", icon: CircleCheck, title: "8 invoices ready to submit", body: "All validation rules passed. Submit to FTA via Peppol.", time: "2m ago", read: false },
    { id: 2, kind: "warn", icon: CalendarClock, title: "GIS-2026-0004: 4 days to 14-day deadline", body: "Exception unresolved — invoice must be corrected in SAP and submitted before 25 May 2026 or it breaches the FTA 14-day rule.", time: "8m ago", read: false },
    { id: 3, kind: "warn", icon: Wallet, title: "AED 47.2K input VAT recoverable", body: "4 vendor fixes needed. Review before Q1 close.", time: "14m ago", read: false },
    { id: 4, kind: "fail", icon: DatabaseZap, title: "2 vendor master data failures", body: "ADNOC Distribution (invalid TRN) and Etisalat (missing TRN) will cause 100% rejection. Fix in SAP and re-sync.", time: "1h ago", read: false },
    { id: 5, kind: "info", icon: Network, title: "14 buyers need Peppol outreach", body: "7 unverified TRNs + 3 not onboarded. Template emails ready to send.", time: "2h ago", read: true },
    { id: 6, kind: "pass", icon: CheckCircle2, title: "SAP B1 sync complete", body: "12 invoices · 8 pass · 3 warn · 1 fail.", time: "3h ago", read: true },
  ];
  const kindMap = { action: T.accent, warn: "#8A5A00", info: "#1F3A6B", pass: T.accent };
  return (
    <div className="fixed inset-0 z-40" onClick={onClose}>
      <div onClick={e => e.stopPropagation()}
        className="absolute right-4 top-16 w-96 shadow-2xl overflow-hidden"
        style={{ background: T.surface, border: "1px solid " + T.border, borderRadius: T.rLg }}>
        <div className="px-4 py-3 flex items-center justify-between border-b" style={{ borderColor: T.border }}>
          <div className="text-[15px] font-semibold" style={{ color: T.text, fontFamily: T.fontDisplay }}>{t.notifications}</div>
          <Pill kind="fail" size="xs">4 unread</Pill>
        </div>
        {notifs.map(n => {
          const Icon = n.icon;
          return (
            <div key={n.id} className="px-4 py-3 flex gap-3" style={{ borderBottom: "1px solid " + T.border, background: n.read ? T.bg : T.surface }}>
              <div className="w-8 h-8 flex items-center justify-center flex-shrink-0" style={{ background: n.read ? T.bg : T.accentSoft, borderRadius: T.rSm }}>
                <Icon size={15} style={{ color: n.read ? T.sub_text : kindMap[n.kind] || T.accent }} strokeWidth={2} />
              </div>
              <div className="flex-1 min-w-0">
                <div className="text-[15px] font-semibold" style={{ color: T.text }}>{n.title}</div>
                <div className="text-[15px] mt-0.5" style={{ color: T.sub_text, lineHeight: 1.4 }}>{n.body}</div>
                <div className="text-[15px] mt-1" style={{ color: T.sub_text }}>{n.time}</div>
              </div>
              {!n.read && <div className="w-2 h-2 mt-1 flex-shrink-0" style={{ background: T.accent, borderRadius: 999 }} />}
            </div>
          );
        })}
        <div className="px-4 py-2.5 text-center">
          <button className="text-[15px]" style={{ color: T.accent }}>View all notifications</button>
        </div>
      </div>
    </div>
  );
}

// ─── THEME SWITCHER ────────────────────────────────────────────────────────────
function ThemeSwitcher({ themeKey, setThemeKey, T, t, hidden, viewport, setViewport }) {
  const [open, setOpen] = useState(false);
  const logoRadius = (th) => th.logoShape === "circle" ? 999 : th.logoShape === "square" ? 2 : th.rSm;
  const [winW, setWinW] = useState(typeof window !== "undefined" ? window.innerWidth : 1440);
  useEffect(() => {
    const h = () => setWinW(window.innerWidth);
    window.addEventListener("resize", h);
    return () => window.removeEventListener("resize", h);
  }, []);
  if (hidden) return null;

  const VIEWPORTS = [
    { id: "desktop", label: "Desktop", icon: "🖥", zoom: 1.0, note: "1440px" },
    { id: "tablet",  label: "Tablet",  icon: "⊞", zoom: 0.6, note: "768px" },
    { id: "mobile",  label: "Mobile",  icon: "📱", zoom: 0.37, note: "390px" },
  ];

  return (
    <>
      <style>{`@media (max-width: 639px) { .aarama-theme-switcher { display: none !important; } }`}</style>
      <div className="aarama-theme-switcher fixed bottom-6 right-6 z-50">
      {open && (
        <div className="mb-3 p-2 shadow-2xl" style={{ background: T.surface, border: "1px solid " + T.border, minWidth: 320, borderRadius: T.rLg }}>

          {/* ── VIEWPORT SWITCHER ── */}
          <div className="px-3 py-2 text-[11px] uppercase tracking-widest font-semibold" style={{ color: T.sub_text, letterSpacing: "0.16em" }}>Viewport preview</div>
          <div className="flex gap-1.5 px-3 pb-3" style={{ borderBottom: "1px solid " + T.border }}>
            {VIEWPORTS.map(vp => (
              <button key={vp.id} onClick={() => setViewport && setViewport(vp.id)}
                style={{
                  flex: 1, padding: "8px 4px", borderRadius: T.rSm,
                  background: viewport === vp.id ? T.accent : T.bg,
                  color: viewport === vp.id ? T.accentText || "#fff" : T.sub_text,
                  border: `1px solid ${viewport === vp.id ? T.accent : T.border}`,
                  cursor: "pointer", fontFamily: T.fontUI,
                }}>
                <div style={{ fontSize: 16, textAlign: "center" }}>{vp.icon}</div>
                <div style={{ fontSize: 11, fontWeight: 600, textAlign: "center", marginTop: 2 }}>{vp.label}</div>
                <div style={{ fontSize: 11, textAlign: "center", opacity: 0.7 }}>{vp.note}</div>
              </button>
            ))}
          </div>

          {/* ── THEME SWITCHER ── */}
          <div className="px-3 py-2 text-[11px] uppercase tracking-widest font-semibold mt-1" style={{ color: T.sub_text, letterSpacing: "0.16em" }}>{t.whitelabelPreview}</div>
          {Object.entries(THEMES).map(([k, th]) => (
            <button key={k} onClick={() => { setThemeKey(k); setOpen(false); }}
              className="w-full flex items-center gap-3 px-3 py-2.5 text-left transition"
              style={{ background: themeKey === k ? T.accentSoft : "transparent", borderRadius: T.rSm }}>
              <div className="w-8 h-8 flex items-center justify-center font-bold text-[13px]" style={{ background: th.accent, color: th.accentText || "#fff", fontFamily: th.fontUI, borderRadius: logoRadius(th), letterSpacing: 0 }}>{th.logoMark}</div>
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-1.5">
                  <span className="text-[13px] font-semibold" style={{ color: T.text }}>{th.sub}</span>
                  {th.isDark && <span className="text-[9px] px-1.5 py-px font-semibold" style={{ background: "#0A1412", color: "#2DD4BF", borderRadius: 4, border: "1px solid #1A2E2B" }}>DARK</span>}
                </div>
                <div className="text-[12px]" style={{ color: T.sub_text }}>{th.workspace}</div>
              </div>
              {themeKey === k && <Check size={14} style={{ color: T.accent }} strokeWidth={2.5} />}
            </button>
          ))}
          <div className="px-3 py-2 mt-1 text-[13px] border-t" style={{ color: T.sub_text, borderColor: T.border }}>{t.sameEngine}</div>
        </div>
      )}
      <button onClick={() => setOpen(!open)} className="flex items-center gap-2 px-4 py-2.5 shadow-lg" style={{ background: T.surface, border: "1px solid " + T.border, color: T.text, borderRadius: 999 }}>
        <Palette size={16} style={{ color: T.accent }} />
        <span className="text-[13px] font-semibold">{t.whitelabelPreview}</span>
        <ChevronDown size={14} style={{ color: T.sub_text, transform: open ? "rotate(180deg)" : "none", transition: "transform 0.2s" }} />
      </button>
    </div>
    </>
  );
}

// ─── LOGIN ─────────────────────────────────────────────────────────────────────
function Login({ T, t, onEnter }) {
  const logoR = T.logoShape === "circle" ? 999 : T.logoShape === "square" ? 2 : T.rSm;
  const [, setAppMode] = useAppMode();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [err, setErr] = useState(null);
  const [info, setInfo] = useState(null);
  const [winW, setWinW] = useState(typeof window !== "undefined" ? window.innerWidth : 1440);
  useEffect(() => {
    const h = () => setWinW(window.innerWidth);
    window.addEventListener("resize", h);
    return () => window.removeEventListener("resize", h);
  }, []);
  const isMob = winW < 640;

  const enterDemo = useCallback(() => {
    setAppMode("demo");
    tokenStore.clear();
    onEnter(true); // true = navigate to Demo Journey Center
  }, [setAppMode, onEnter]);

  const handleSignIn = useCallback(async () => {
    setErr(null); setInfo(null);
    if (!email || !password) { setErr(t.dir === "rtl" ? "أدخل البريد وكلمة المرور" : "Enter email and password"); return; }
    if (API_CONFIG.demoEmails.includes(email.trim().toLowerCase()) && password === "demo123") {
      enterDemo(); return;
    }
    setSubmitting(true);
    try {
      const res = await api.auth.login(email.trim(), password);
      tokenStore.set(res.access_token, res.refresh_token, res.user);
      const resolvedMode = API_CONFIG.newEmails.includes(email.trim().toLowerCase()) ? "new" : "live";
      setAppMode(resolvedMode);
      setInfo(t.dir === "rtl" ? `تم تسجيل الدخول كـ ${res.user.email}` : `Signed in as ${res.user.email}`);
      setTimeout(onEnter, 200);
    } catch (e) {
      if (e.status === 0 || e.status === undefined) {
        setErr(t.dir === "rtl" ? "تعذر الوصول إلى الخادم — جرّب وضع العرض التجريبي" : "Backend unreachable — try demo mode below");
      } else if (e.status === 401) {
        setErr(t.dir === "rtl" ? "بريد أو كلمة مرور غير صحيحة" : "Invalid email or password");
      } else {
        setErr(e.detail || (t.dir === "rtl" ? `خطأ ${e.status}` : `Error ${e.status}`));
      }
    } finally { setSubmitting(false); }
  }, [email, password, t.dir, setAppMode, onEnter, enterDemo]);

  return (
    <div style={{ minHeight: "100vh", display: "flex", background: T.bg, fontFamily: T.fontUI, direction: t.dir }}>

      {/* ── LEFT / MAIN COLUMN ── */}
      <div style={{ flex: 1, display: "flex", flexDirection: "column", minWidth: 0 }}>

        {/* Header */}
        <div style={{ padding: isMob ? "24px 20px 0" : "40px 48px 0", display: "flex", alignItems: "center", gap: 10 }}>
          <div style={{ width: 36, height: 36, flexShrink: 0, background: T.accent, color: T.accentText || "#fff", fontSize: 16, fontFamily: T.fontUI, borderRadius: logoR, display: "flex", alignItems: "center", justifyContent: "center", fontWeight: 700 }}>
            {T.logoMark}
          </div>
          <div>
            <div style={{ fontWeight: 700, color: T.text, fontSize: 15, letterSpacing: "-0.02em", fontFamily: T.fontDisplay, lineHeight: 1 }}>
              {T.workspace.split(" ").slice(0, 2).join(" ")}
            </div>
            <div style={{ fontSize: 10, textTransform: "uppercase", letterSpacing: "0.14em", color: T.sub_text, marginTop: 2 }}>
              UAE E-INVOICING
            </div>
          </div>
          <div style={{ flex: 1 }} />
          <div style={{ display: "flex", alignItems: "center", gap: 5, fontSize: 13, color: T.sub_text, cursor: "pointer" }}>
            <Globe size={13} strokeWidth={2} />
            <span>{t.lang === "English" ? "EN" : "AR"}</span>
          </div>
        </div>

        {/* Form centred in remaining space */}
        <div style={{ flex: 1, display: "flex", alignItems: "center", justifyContent: "center", padding: isMob ? "32px 20px" : "40px 48px" }}>
          <div style={{ width: "100%", maxWidth: 380 }}>

            <div style={{ marginBottom: 24 }}>
              <h1 style={{ color: T.text, fontSize: isMob ? 28 : 32, lineHeight: 1.1, fontFamily: T.fontDisplay, letterSpacing: "-0.02em", fontWeight: 600, margin: "0 0 8px" }}>
                {t.dir === "rtl" ? "الفوترة الإلكترونية للمملكة العربية المتحدة" : "UAE e-invoicing compliance"}
              </h1>
              <p style={{ fontSize: 14, color: T.sub_text, lineHeight: 1.5, margin: 0 }}>
                {t.dir === "rtl" ? `سجل الدخول إلى مساحة عمل ${T.workspaceAr || T.workspace}.` : `Sign in to your ${T.workspace} workspace.`}
              </p>
            </div>

            <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
              <div>
                <label style={{ display: "block", fontSize: 11, fontWeight: 600, textTransform: "uppercase", letterSpacing: "0.1em", color: T.sub_text, marginBottom: 4 }}>
                  {t.dir === "rtl" ? "البريد الإلكتروني" : "Email"}
                </label>
                <input type="email" value={email} onChange={e => setEmail(e.target.value)} onKeyDown={e => e.key === "Enter" && handleSignIn()}
                  placeholder="you@company.ae"
                  style={{ width: "100%", padding: "10px 12px", fontSize: 14, outline: "none", boxSizing: "border-box", background: T.surface, border: "1px solid " + T.border, color: T.text, borderRadius: T.rMd, fontFamily: T.fontUI }} />
              </div>
              <div>
                <label style={{ display: "block", fontSize: 11, fontWeight: 600, textTransform: "uppercase", letterSpacing: "0.1em", color: T.sub_text, marginBottom: 4 }}>
                  {t.dir === "rtl" ? "كلمة المرور" : "Password"}
                </label>
                <input type="password" value={password} onChange={e => setPassword(e.target.value)} onKeyDown={e => e.key === "Enter" && handleSignIn()}
                  style={{ width: "100%", padding: "10px 12px", fontSize: 14, outline: "none", boxSizing: "border-box", background: T.surface, border: "1px solid " + T.border, color: T.text, borderRadius: T.rMd, fontFamily: T.fontUI }} />
              </div>

              {err && (
                <div style={{ fontSize: 13, padding: "8px 12px", background: "#FEF2F2", color: "#991B1B", borderRadius: T.rSm }}>{err}</div>
              )}
              {info && (
                <div style={{ fontSize: 13, padding: "8px 12px", background: "#F0FDF4", color: "#166534", borderRadius: T.rSm }}>{info}</div>
              )}

              <button onClick={handleSignIn} disabled={submitting}
                style={{ width: "100%", padding: "11px 0", fontWeight: 600, fontSize: 14, background: T.accent, color: T.accentText || "#fff", border: "none", borderRadius: T.rBtn, opacity: submitting ? 0.5 : 1, cursor: submitting ? "wait" : "pointer" }}>
                {submitting ? (t.dir === "rtl" ? "جارٍ الدخول…" : "Signing in…") : (t.dir === "rtl" ? "تسجيل الدخول" : "Sign in")}
              </button>
            </div>

            {/* Divider */}
            <div style={{ display: "flex", alignItems: "center", gap: 12, margin: "20px 0 16px" }}>
              <div style={{ flex: 1, height: 1, background: T.border }} />
              <span style={{ fontSize: 11, textTransform: "uppercase", letterSpacing: "0.12em", color: T.sub_text }}>
                {t.dir === "rtl" ? "أو" : "or"}
              </span>
              <div style={{ flex: 1, height: 1, background: T.border }} />
            </div>

            {/* Demo entry */}
            <button onClick={enterDemo}
              style={{ width: "100%", padding: "11px 16px", fontWeight: 500, fontSize: 14, background: "transparent", color: T.text, border: "1px dashed " + T.border, borderRadius: T.rBtn, cursor: "pointer" }}>
              <div style={{ display: "flex", alignItems: "center", justifyContent: "center", gap: 8 }}>
                <PlayCircle size={14} strokeWidth={2.25} style={{ color: T.accent, flexShrink: 0 }} />
                <span>{t.dir === "rtl" ? "استكشف العرض التجريبي (بدون تسجيل دخول)" : "Explore demo (no login)"}</span>
              </div>
            </button>
            <div style={{ textAlign: "center", fontSize: 12, marginTop: 6, color: T.sub_text }}>
              {T.workspace} · 247 {t.dir === "rtl" ? "فاتورة" : "invoices"} · {t.dir === "rtl" ? "بيانات محملة" : "pre-loaded data"}
            </div>

            {/* Demo credentials box */}
            <div style={{ marginTop: 16, padding: "10px 12px", background: T.bg, border: "1px solid " + T.border, borderRadius: T.rSm, fontSize: 13, color: T.sub_text, fontFamily: T.fontMono }}>
              <div style={{ fontWeight: 600, fontSize: 12, color: T.text, fontFamily: T.fontUI, marginBottom: 2 }}>
                {t.dir === "rtl" ? "بيانات اعتماد تجريبية:" : "Demo credentials:"}
              </div>
              demo@aarama.ae / demo123
            </div>
          </div>
        </div>

        {/* Footer */}
        <div style={{
          padding: isMob ? "12px 20px 20px" : "0 48px 32px",
          display: "flex", alignItems: "center", flexWrap: "wrap", gap: "6px 12px",
          fontSize: 12, color: T.sub_text,
        }}>
          <span style={{ display: "flex", alignItems: "center", gap: 5 }}>
            <ShieldCheck size={11} strokeWidth={2} />ISO 27001 in progress
          </span>
          <span style={{ opacity: 0.4 }}>·</span>
          <span>Azure UAE North</span>
          <span style={{ opacity: 0.4 }}>·</span>
          <span>v3.21.0 · Live API</span>
        </div>
      </div>

      {/* ── RIGHT PANEL — hidden on mobile ── */}
      {!isMob && (
        <div style={{ width: "45%", position: "relative", overflow: "hidden", background: "#0B1512", flexShrink: 0, display: "flex", flexDirection: "column" }}>
          {/* Subtle noise texture */}
          <div style={{ position: "absolute", inset: 0, opacity: 0.04, backgroundImage: `url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='noise'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23noise)'/%3E%3C/svg%3E")`, backgroundSize: "128px" }} />

          <div style={{ position: "relative", flex: 1, padding: "40px 40px 32px", display: "flex", flexDirection: "column", gap: 0, zIndex: 1 }}>

            {/* Header line */}
            <div style={{ marginBottom: 24 }}>
              <div style={{ fontSize: 11, fontWeight: 600, letterSpacing: "0.18em", textTransform: "uppercase", color: "#2DD4BF", fontFamily: T.fontMono, marginBottom: 6 }}>
                LIVE · {t.dir === "rtl" ? "247 فاتورة · منصة Azure UAE" : "247 invoices · Azure UAE North"}
              </div>
              <div style={{ fontSize: 15, color: "rgba(255,255,255,0.55)", fontFamily: T.fontUI, lineHeight: 1.4 }}>
                {t.dir === "rtl" ? "Gulf Industrial Supplies LLC — مثال تجريبي" : "Gulf Industrial Supplies LLC — demo workspace"}
              </div>
            </div>

            {/* Simulated invoice list — looks like the real product */}
            <div style={{ background: "rgba(255,255,255,0.04)", border: "1px solid rgba(255,255,255,0.08)", borderRadius: 10, overflow: "hidden", marginBottom: 12 }}>
              {/* Table header */}
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr auto", gap: 0, padding: "8px 14px", borderBottom: "1px solid rgba(255,255,255,0.06)" }}>
                {["INVOICE", "BUYER", "STATUS"].map(h => (
                  <div key={h} style={{ fontSize: 10, fontWeight: 700, letterSpacing: "0.14em", color: "rgba(255,255,255,0.3)", fontFamily: T.fontMono }}>{h}</div>
                ))}
              </div>
              {/* Invoice rows */}
              {[
                { num: "GIS-2026-0001", buyer: "Emirates Steel Arkan", status: "Submitted", color: "#2DD4BF" },
                { num: "GIS-2026-0002", buyer: "Majid Al Futtaim", status: "Submitted", color: "#2DD4BF" },
                { num: "GIS-2026-0004", buyer: "ADNOC Distribution", status: "IBR-CO-15", color: "#F59E0B" },
                { num: "GIS-2026-0008", buyer: "National Cement", status: "SB-AE-007", color: "#F87171" },
              ].map((row, i) => (
                <div key={i} style={{ display: "grid", gridTemplateColumns: "1fr 1fr auto", gap: 0, padding: "9px 14px", borderBottom: i < 3 ? "1px solid rgba(255,255,255,0.04)" : "none", alignItems: "center" }}>
                  <div style={{ fontSize: 12, fontWeight: 600, color: "rgba(255,255,255,0.85)", fontFamily: T.fontMono }}>{row.num}</div>
                  <div style={{ fontSize: 11, color: "rgba(255,255,255,0.45)", fontFamily: T.fontUI }}>{row.buyer}</div>
                  <div style={{ fontSize: 10, fontWeight: 700, color: row.color, fontFamily: T.fontMono, textAlign: "right" }}>{row.status}</div>
                </div>
              ))}
            </div>

            {/* Stats strip — grounded at bottom of the data, not floating */}
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 8 }}>
              {[
                { n: "112", label: t.dir === "rtl" ? "قاعدة PINT-AE" : "PINT-AE rules" },
                { n: "96.4%", label: t.dir === "rtl" ? "معدل النجاح" : "pass rate" },
                { n: "7yr", label: t.dir === "rtl" ? "احتفاظ بالتدقيق" : "audit retention" },
              ].map((s, i) => (
                <div key={i} style={{ background: "rgba(255,255,255,0.04)", border: "1px solid rgba(255,255,255,0.07)", borderRadius: 8, padding: "10px 12px" }}>
                  <div style={{ fontSize: 18, fontWeight: 700, color: "#fff", fontFamily: T.fontUI, letterSpacing: "-0.02em", lineHeight: 1 }}>{s.n}</div>
                  <div style={{ fontSize: 10, color: "rgba(255,255,255,0.4)", marginTop: 3, fontFamily: T.fontUI, lineHeight: 1.3 }}>{s.label}</div>
                </div>
              ))}
            </div>

            {/* Bottom footnote */}
            <div style={{ marginTop: "auto", paddingTop: 20, fontSize: 10, fontWeight: 500, letterSpacing: "0.14em", color: "rgba(255,255,255,0.2)", fontFamily: T.fontMono, textTransform: "uppercase" }}>
              UAE FTA · Phase 1 · 1 January 2027
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

// ─── LINEAR-STYLE ICON RAIL SIDEBAR ───────────────────────────────────────────
function Sidebar({ T, t, active, setActive, syncRunning, isTablet, forceDesktop, onToggleDesktop }) {
  const W = isTablet ? 160 : 200;
  const logoR = T.logoShape === "circle" ? 999 : T.logoShape === "square" ? 2 : T.rSm;
  const { hideDemoUI } = useDemoUI();

  // Only collapse secondary groups by default
  const activeInSecondary = NAV_GROUPS.find(g => g.items.some(i => i.id === active));
  const [openGroups, setOpenGroups] = useState(() => {
    const init = {};
    NAV_GROUPS.forEach(g => { init[g.key] = g.key === activeInSecondary?.key; });
    return init;
  });

  useEffect(() => {
    if (activeInSecondary) {
      setOpenGroups(prev => ({ ...prev, [activeInSecondary.key]: true }));
    }
  }, [active]);

  const toggleGroup = (key) =>
    setOpenGroups(prev => ({ ...prev, [key]: !prev[key] }));

  // Single nav item
  const NavItem = ({ item, indent = false }) => {
    const Icon = item.icon;
    const isActive = active === item.id;
    const label = t.nav[item.id] || item.id;
    return (
      <button
        onClick={() => setActive(item.id)}
        style={{
          width: "100%", display: "flex", alignItems: "center", gap: 9,
          padding: "6px 10px 6px 0",
          borderRadius: 0,
          background: isActive ? (T.isDark ? "rgba(255,255,255,0.06)" : T.surface) : "transparent",
          borderLeft: isActive ? `2px solid ${T.accent}` : "2px solid transparent",
          border: "none", cursor: "pointer",
          marginBottom: 1,
          paddingLeft: isActive ? 9 : 11,
          opacity: isActive ? 1 : 0.65,
          transition: "opacity 0.12s, background 0.1s",
        }}
        onMouseEnter={e => { if (!isActive) { e.currentTarget.style.opacity = "1"; e.currentTarget.style.background = T.isDark ? "rgba(255,255,255,0.04)" : T.bg; } }}
        onMouseLeave={e => { if (!isActive) { e.currentTarget.style.opacity = "0.65"; e.currentTarget.style.background = "transparent"; } }}
      >
        {/* Icon — no box, just the icon */}
        <div style={{
          width: 22, height: 22, flexShrink: 0,
          display: "flex", alignItems: "center", justifyContent: "center",
          position: "relative",
        }}>
          <Icon size={14} strokeWidth={isActive ? 2.25 : 1.75}
            style={{ color: isActive ? T.accent : T.sub_text }} />
          {item.liveIndicator && syncRunning && (
            <span style={{ position: "absolute", top: -3, right: -3, width: 6, height: 6, background: "#22C55E", borderRadius: 999, border: "1.5px solid " + T.surface }} />
          )}
          {item.badgeKind === "fail" && (
            <span style={{ position: "absolute", top: -3, right: -3, width: 6, height: 6, background: "#B91C1C", borderRadius: 999, border: "1.5px solid " + T.surface }} />
          )}
        </div>

        {/* Label */}
        <span style={{
          fontSize: 13, fontWeight: isActive ? 600 : 400,
          color: isActive ? T.text : T.sub_text,
          fontFamily: T.fontUI, flex: 1, textAlign: "left",
          whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis",
          letterSpacing: isActive ? "-0.01em" : "0",
        }}>{label}</span>

        {/* Count badge */}
        {item.badge && item.badgeKind !== "fail" && (
          <span style={{
            fontSize: 11, fontWeight: 700, padding: "1px 5px",
            background: isActive ? T.accent : T.border,
            color: isActive ? T.accentText || "#fff" : T.sub_text,
            borderRadius: 999, flexShrink: 0, fontFamily: T.fontMono,
          }}>{item.badge > 99 ? "99+" : item.badge}</span>
        )}
      </button>
    );
  };

  return (
    <aside style={{
      width: W, display: "flex", flexDirection: "column", flexShrink: 0,
      background: T.isDark ? T.surface : T.bg,
      borderRight: `1px solid ${T.border}`,
      fontFamily: T.fontUI,
    }}>

      {/* Logo */}
      <div style={{ height: 56, display: "flex", alignItems: "center", gap: 10, padding: "0 14px", borderBottom: `1px solid ${T.border}`, flexShrink: 0 }}>
        <div style={{
          width: 30, height: 30, flexShrink: 0,
          background: T.accent, color: T.accentText || "#fff",
          borderRadius: logoR, display: "flex", alignItems: "center", justifyContent: "center",
          fontWeight: 700, fontSize: 13, fontFamily: T.fontUI,
          boxShadow: `0 2px 6px ${T.accent}40`,
        }}>{T.logoMark}</div>
        <div style={{ minWidth: 0 }}>
          <div style={{ fontSize: 13, fontWeight: 700, color: T.text, letterSpacing: "-0.02em", lineHeight: 1.1, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
            {T.workspace.split(" ").slice(0, 2).join(" ")}
          </div>
          <div style={{ fontSize: 11, color: T.sub_text, letterSpacing: "0.04em", textTransform: "uppercase", marginTop: 1 }}>
            UAE E-INVOICING
          </div>
        </div>
      </div>

      {/* Nav */}
      <nav style={{ flex: 1, overflowY: "auto", overflowX: "hidden", padding: "8px 8px 0" }}>

        {/* ── PRIMARY — flat, always visible ── */}
        {NAV_PRIMARY.map(item => <NavItem key={item.id} item={item} />)}

        {/* Divider before secondary groups */}
        <div style={{ height: 1, background: T.border, margin: "8px 4px" }} />

        {/* ── SECONDARY — grouped, collapsible ── */}
        {NAV_GROUPS.map((group, gi) => {
          const isOpen = openGroups[group.key];
          const hasActive = group.items.some(i => i.id === active);
          const hasFail = group.items.some(i => i.badgeKind === "fail");

          return (
            <div key={group.key} style={{ marginBottom: 2 }}>
              <button
                onClick={() => toggleGroup(group.key)}
                style={{
                  width: "100%", display: "flex", alignItems: "center", justifyContent: "space-between",
                  padding: "5px 10px", borderRadius: T.rSm, border: "none", cursor: "pointer",
                  background: hasActive && !isOpen ? T.accentSoft : "transparent",
                  marginBottom: 2,
                }}
              >
                <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
                  <span style={{
                    fontSize: 11, fontWeight: 700, textTransform: "uppercase",
                    letterSpacing: "0.1em", color: hasActive ? T.accent : T.sub_text,
                    fontFamily: T.fontUI,
                  }}>{group.label}</span>
                  {!isOpen && hasFail && (
                    <span style={{ width: 5, height: 5, background: "#B91C1C", borderRadius: 999 }} />
                  )}
                </div>
                <svg width="12" height="12" viewBox="0 0 12 12" fill="none"
                  style={{ transform: isOpen ? "rotate(180deg)" : "none", transition: "transform 0.2s", opacity: 0.45, flexShrink: 0 }}>
                  <path d="M3 4.5L6 7.5L9 4.5" stroke={T.sub_text} strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
                </svg>
              </button>

              <div style={{
                overflow: "hidden",
                maxHeight: isOpen ? group.items.length * 44 + "px" : "0px",
                transition: "max-height 0.22s cubic-bezier(0.4,0,0.2,1), opacity 0.18s ease",
                opacity: isOpen ? 1 : 0,
              }}>
                {group.items.map(item => <NavItem key={item.id} item={item} indent />)}
              </div>

              {gi < NAV_GROUPS.length - 1 && (
                <div style={{ height: 1, background: T.border, margin: "4px 4px 2px" }} />
              )}
            </div>
          );
        })}
      </nav>

      {/* Settings + Avatar */}
      <div style={{ borderTop: `1px solid ${T.border}`, padding: "6px 8px 4px", flexShrink: 0 }}>

        {/* Desktop / Mobile toggle — always visible, even on desktop for preview switching */}
        {!hideDemoUI && (
        <button
          onClick={onToggleDesktop}
          title={forceDesktop ? "Switch to mobile layout" : "Switch to desktop layout"}
          style={{
            width: "100%", display: "flex", alignItems: "center", gap: 10,
            padding: "7px 10px", borderRadius: T.rMd,
            background: forceDesktop ? T.accentSoft : "transparent",
            border: "none", cursor: "pointer", marginBottom: 1,
            borderLeft: forceDesktop ? `3px solid ${T.accent}` : "3px solid transparent",
          }}
        >
          <div style={{
            width: 26, height: 26, flexShrink: 0,
            display: "flex", alignItems: "center", justifyContent: "center",
            background: forceDesktop ? T.accentSoft : T.bg,
            borderRadius: T.rSm,
            border: `1px solid ${forceDesktop ? T.accent + "40" : T.border}`,
          }}>
            {forceDesktop
              ? <Monitor size={13} strokeWidth={2.25} style={{ color: T.accent }} />
              : <Smartphone size={13} strokeWidth={1.75} style={{ color: T.sub_text }} />
            }
          </div>
          <span style={{
            fontSize: 13, fontWeight: forceDesktop ? 600 : 400,
            color: forceDesktop ? T.text : T.sub_text,
            fontFamily: T.fontUI, whiteSpace: "nowrap",
          }}>
            {forceDesktop ? "Desktop view" : "Mobile view"}
          </span>
        </button>
        )}

        {/* Demo Journey Center tab */}
        {!hideDemoUI && <NavItem item={{ id: "demoCenter", icon: Route }} />}
        <NavItem item={{ id: "settings", icon: Settings }} />
        <div style={{ display: "flex", alignItems: "center", gap: 8, padding: "6px 10px 2px" }}>
          <div style={{
            width: 26, height: 26, flexShrink: 0, borderRadius: 999,
            background: T.accentSoft, color: T.accent,
            display: "flex", alignItems: "center", justifyContent: "center",
            fontSize: 11, fontWeight: 700, border: `1px solid ${T.accent}30`,
          }}>AG</div>
          <div style={{ minWidth: 0 }}>
            <div style={{ fontSize: 12, fontWeight: 600, color: T.text, lineHeight: 1, whiteSpace: "nowrap" }}>Akshay G.</div>
            <div style={{ fontSize: 11, color: T.sub_text, marginTop: 1 }}>Admin</div>
          </div>
        </div>
      </div>
    </aside>
  );
}

// ─── TOPBAR ────────────────────────────────────────────────────────────────────
// Institutional: compact 44px, path-style breadcrumb, action buttons right.
// Used on every page except Dashboard which has its own inlined version.
function Topbar({ T, t, title, subtitle, actions, onSearchOpen, onBellOpen, lang, setLang, unread, isMobile, isTablet }) {
  const { hideDemoUI } = useDemoUI();
  if (isMobile) return null;
  return (
    <>
      {/* Row 1: chrome — breadcrumb + global controls */}
      <div className="flex items-center flex-shrink-0"
        style={{
          background: T.surface, borderBottom: `1px solid ${T.border}`,
          height: 44, padding: "0 24px", gap: 12,
        }}>
        <div style={{ flex: 1, fontSize: 13, color: T.sub_text, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
          {T.workspace}
          <span style={{ margin: "0 6px", opacity: .35 }}>/</span>
          <span style={{ color: T.text, fontWeight: 600 }}>{title}</span>
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <button onClick={onSearchOpen}
            style={{ display: "flex", alignItems: "center", gap: 6, padding: "5px 10px", background: T.bg, border: `1px solid ${T.border}`, borderRadius: T.rSm, fontSize: 12, color: T.sub_text, cursor: "pointer", fontFamily: T.fontUI, minWidth: isTablet ? 100 : 140 }}>
            <Search size={12} /><span style={{ flex: 1, textAlign: "left" }}>{t.dir === "rtl" ? "بحث…" : "Search…"}</span>
            {!isTablet && <kbd style={{ fontSize: 10, padding: "1px 4px", background: T.surface, border: `1px solid ${T.border}`, borderRadius: 3, fontFamily: T.fontMono }}>⌘K</kbd>}
          </button>
          <button onClick={() => setLang(lang === "en" ? "ar" : "en")}
            style={{ display: "flex", alignItems: "center", gap: 5, padding: "5px 9px", background: T.bg, border: `1px solid ${T.border}`, borderRadius: T.rSm, fontSize: 12, color: T.sub_text, cursor: "pointer", fontFamily: T.fontUI }}>
            <Globe size={12} /><span style={{ fontWeight: 500 }}>{lang === "en" ? "EN" : "ع"}</span>
          </button>
          <button onClick={onBellOpen}
            style={{ position: "relative", padding: "5px 7px", background: "transparent", border: `1px solid ${T.border}`, borderRadius: T.rSm, color: T.sub_text, cursor: "pointer" }}>
            <Bell size={14} strokeWidth={1.75} />
            {unread > 0 && (
              <span style={{ position: "absolute", top: -3, right: -3, fontSize: 9, fontWeight: 700, padding: "1px 3px", background: "#1B2A4A", color: "#fff", borderRadius: 999, minWidth: 14, textAlign: "center", lineHeight: 1.4, border: `1.5px solid ${T.surface}` }}>{unread}</span>
            )}
          </button>
          {!hideDemoUI && <ModeMenu T={T} t={t} />}
        </div>
      </div>
      {/* Row 2: page header — title + subtitle + actions */}
      <div style={{
        background: T.surface, borderBottom: `1px solid ${T.border}`,
        padding: "14px 24px 14px", display: "flex", alignItems: "flex-start", justifyContent: "space-between", gap: 16,
      }}>
        <div style={{ minWidth: 0 }}>
          <h1 style={{ margin: 0, fontSize: 20, fontWeight: 600, letterSpacing: "-0.02em", color: T.text, lineHeight: 1.2, fontFamily: T.fontUI, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>{title}</h1>
          {subtitle && <div style={{ fontSize: 12, color: T.sub_text, marginTop: 4, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>{subtitle}</div>}
        </div>
        {actions && <div style={{ flexShrink: 0 }}>{actions}</div>}
      </div>
    </>
  );
}

// ─── MODE MENU ─────────────────────────────────────────────────────────────────
function ModeMenu({ T, t }) {
  const [mode, setAppMode] = useAppMode();
  const [open, setOpen] = useState(false);
  const ref = useRef(null);
  useEffect(() => {
    if (!open) return;
    const onDoc = (e) => { if (ref.current && !ref.current.contains(e.target)) setOpen(false); };
    document.addEventListener("mousedown", onDoc);
    return () => document.removeEventListener("mousedown", onDoc);
  }, [open]);

  const isDemo = mode === "demo";
  const isNew  = mode === "new";
  const isLive = mode === "live";
  const user = tokenStore.user;
  const onSignOut = () => {
    tokenStore.clear();
    setAppMode("demo");
    setOpen(false);
    window.location.reload();
  };
  const switchToLive = () => { setOpen(false); window.location.reload(); };
  const switchToDemo = () => { setAppMode("demo"); setOpen(false); };

  const badgeBg    = isDemo ? T.accentSoft : isNew ? "#FFF3E0" : "#E6F4EC";
  const badgeColor = isDemo ? T.accent     : isNew ? "#C8893C" : T.accent;
  const badgeBdr   = isDemo ? T.accent     : isNew ? "#F0D4A8" : "#CDE5D8";
  const dotColor   = badgeColor;
  const badgeLabel = isDemo ? "DEMO" : isNew ? "NEW" : "LIVE";

  return (
    <div className="relative" ref={ref}>
      <button onClick={() => setOpen(o => !o)}
        className="flex items-center gap-1.5 px-2 py-1 transition"
        title={isDemo ? "Demo mode" : isNew ? "New customer mode" : "Live mode"}
        style={{
          background: badgeBg, color: badgeColor,
          border: "1px solid " + badgeBdr,
          borderRadius: T.rSm, fontSize: 15, fontWeight: 600,
        }}>
        <span style={{ width: 6, height: 6, borderRadius: 999, background: dotColor }} />
        <span>{badgeLabel}</span>
        <ChevronDown size={11} style={{ opacity: 0.6 }} />
      </button>
      {open && (
        <div className="absolute right-0 mt-1.5 z-30" style={{
          background: T.surface, border: "1px solid " + T.border, borderRadius: T.rMd,
          boxShadow: "0 6px 20px rgba(0,0,0,0.08)", width: 240, padding: 4,
        }}>
          {user && !isDemo && (
            <div className="px-3 py-2.5" style={{ borderBottom: "1px solid " + T.border }}>
              <div className="text-[18px] font-semibold" style={{ color: T.text }}>{user.name || user.email}</div>
              <div className="text-[15px] mt-0.5" style={{ color: T.sub_text, fontFamily: T.fontMono }}>{user.email}</div>
              <div className="text-[15px] mt-0.5" style={{ color: T.sub_text }}>{user.tenant_name} · {user.role}</div>
            </div>
          )}
          {isDemo && (
            <div className="px-3 py-2.5" style={{ borderBottom: "1px solid " + T.border }}>
              <div className="text-[18px] font-semibold" style={{ color: T.text }}>{t.dir === "rtl" ? "وضع العرض التجريبي" : "Demo mode"}</div>
              <div className="text-[15px] mt-0.5" style={{ color: T.sub_text }}>{t.dir === "rtl" ? "بيانات ثابتة · لا يوجد اتصال خادم" : "Static data · no backend"}</div>
            </div>
          )}
          {isDemo ? (
            <button onClick={switchToLive}
              className="w-full text-left px-3 py-2 text-[15px] flex items-center gap-2 transition"
              style={{ color: T.text, borderRadius: T.rSm }}
              onMouseEnter={e => e.currentTarget.style.background = T.bg}
              onMouseLeave={e => e.currentTarget.style.background = "transparent"}>
              <Key size={12} style={{ color: T.sub_text }} />
              {t.dir === "rtl" ? "تسجيل الدخول إلى الخادم المباشر" : "Sign in to live backend"}
            </button>
          ) : (
            <>
              <button onClick={switchToDemo}
                className="w-full text-left px-3 py-2 text-[15px] flex items-center gap-2 transition"
                style={{ color: T.text, borderRadius: T.rSm }}
                onMouseEnter={e => e.currentTarget.style.background = T.bg}
                onMouseLeave={e => e.currentTarget.style.background = "transparent"}>
                <PlayCircle size={12} style={{ color: T.sub_text }} />
                {t.dir === "rtl" ? "التبديل إلى وضع العرض" : "Switch to demo data"}
              </button>
              <button onClick={onSignOut}
                className="w-full text-left px-3 py-2 text-[15px] flex items-center gap-2 transition"
                style={{ color: "#A52B2B", borderRadius: T.rSm }}
                onMouseEnter={e => e.currentTarget.style.background = "#FBEDED"}
                onMouseLeave={e => e.currentTarget.style.background = "transparent"}>
                <ArrowLeft size={12} />
                {t.dir === "rtl" ? "تسجيل الخروج" : "Sign out"}
              </button>
            </>
          )}
          <div className="px-3 py-2 mt-1 text-[9px] flex items-center gap-1" style={{ borderTop: "1px solid " + T.border, color: T.sub_text, fontFamily: T.fontMono }}>
            <span>API:</span>
            <span style={{ color: T.text }}>{API_CONFIG.baseUrl}</span>
          </div>
        </div>
      )}
    </div>
  );
}
// ─── DASHBOARD ────────────────────────────────────────────────────────────────
function Dashboard({ topbarProps, T, t, setActive, setSelectedInvoice, isMobile, isTablet }) {
  const { data: live } = useDashboard();
  const { data: invoicesData } = useInvoices({ page: 1, page_size: 12 });
  const recentInvoices = invoicesData || INVOICES;
  const [mode] = useAppMode();
  const { hideDemoUI } = useDemoUI();
  const totalInv        = live?.totalInvoices ?? 247;
  const exceptionsCount = live?.exceptions   ?? 3;
  const passRate        = live?.passRate      ?? 96.4;

  const [activeTab, setActiveTab] = useState("all");
  const tabs = [
    { id: "all",       label: t.dir === "rtl" ? "جميع الفواتير"   : "All invoices",        count: totalInv },
    { id: "exception", label: t.dir === "rtl" ? "استثناءات"        : "Exceptions",          count: exceptionsCount, alert: true },
    { id: "awaiting",  label: t.dir === "rtl" ? "بانتظار الإرسال"  : "Awaiting submission", count: totalInv - 38 - exceptionsCount },
    { id: "submitted", label: t.dir === "rtl" ? "مرسلة"             : "Submitted",           count: 38 },
  ];

  const facts = [
    { label: t.dir==="rtl"?"مرسلة اليوم":"Submitted today",       value:"38",          sub:t.dir==="rtl"?"عبر Peppol إلى FTA":"via Peppol to FTA",    valueColor:T.text, drill:"invoices",       prov:{source:"FTA ack log",field:"/api/v1/invoices?status=submitted&date=today",raw:"38 IDs · last GIS-2026-0042 @ 14:32:08",syncedAt:"Live · 30s"} },
    { label: t.dir==="rtl"?"بانتظار الإرسال":"Awaiting submission", value:String(totalInv-38-exceptionsCount), sub:t.dir==="rtl"?"نافذة 14:00 GST":"next window 14:00 GST", valueColor:T.text, drill:"invoices", prov:{source:"Aarama queue · PostgreSQL",field:"invoices WHERE state IN ('validated','pending_submit')",syncedAt:"Live"} },
    { label: t.dir==="rtl"?"استثناءات":"Exceptions",               value:String(exceptionsCount), sub:t.dir==="rtl"?"محجوبة عن الإرسال":"blocked from submission", valueColor:exceptionsCount>0?"#9F1853":"#15803D", drill:"exceptions", prov:{source:"Aarama validation engine",field:"invoices WHERE state='exception'",raw:"3 · SB-AE-007, IBR-CO-15 (×2)",syncedAt:"Live"} },
    { label: t.dir==="rtl"?"معدل النجاح · 30 يوم":"Pass rate · 30 days", value:`${passRate.toFixed(1)}%`, sub:t.dir==="rtl"?`${Math.round(totalInv*passRate/100)} من ${totalInv}`:`${Math.round(totalInv*passRate/100)} of ${totalInv}`, valueColor:T.text, drill:"compliance", prov:{source:"Validation engine · rolling 30d",field:"COUNT(passed)/COUNT(*) WHERE created_at>now()-30d",raw:"238/247=96.36%",syncedAt:"Hourly"} },
    { label: t.dir==="rtl"?"ضريبة مدخلات في خطر":"Input VAT at risk", value:"47,234", sub:t.dir==="rtl"?"درهم · 4 موردين":"AED · 4 vendors", valueColor:"#8A3800", drill:"cfoIntelligence", prov:{source:"CFO Intelligence engine",field:"vendor_vat_risk WHERE recoverable=true",raw:"Etisalat 18,450 · DEWA 14,200 · Aramex 8,900 · Office Beacon 5,650",syncedAt:"Daily"} },
    { label: t.dir==="rtl"?"قابلية الدفاع":"Audit defensibility", value:"A−", sub:t.dir==="rtl"?"92/100 · نافذة يناير 2027":"92 of 100 · Jan 2027", valueColor:T.text, drill:"cfoIntelligence", prov:{source:"CFO Intelligence · PINT-AE scoring",field:"audit_score(period='Jan-2027')",raw:"3 open items → A−",syncedAt:"Daily"} },
  ];

  const exQueue = [
    { inv:"GIS-2026-0008", buyer:"National Cement Company",  buyerAr:"شركة الإسمنت الوطنية",  trn:"100221034567890", rule:"SB-AE-007", amt:60000, currency:"USD", date:"21 Mar 2026", state:"Exception", sev:"fail", desc:t.dir==="rtl"?"العملة يجب أن تكون AED":"Currency must be AED for B2B domestic" },
    { inv:"GIS-2026-0004", buyer:"ADNOC Distribution",       buyerAr:"توزيع أدنوك",            trn:"10087654321009",  rule:"IBR-CO-15",amt:441000,currency:"AED", date:"17 Mar 2026", state:"Exception", sev:"fail", desc:t.dir==="rtl"?"الرقم الضريبي 14 رقماً":"Buyer TRN is 14 digits, FTA requires 15" },
    { inv:"GIS-2026-0005", buyer:"RAK Ceramics PJSC",        buyerAr:"رأس الخيمة للسيراميك",  trn:null,             rule:"IBR-CO-15",amt:35700, currency:"AED", date:"18 Mar 2026", state:"Exception", sev:"warn", desc:t.dir==="rtl"?"الرقم الضريبي مفقود":"Buyer TRN missing entirely" },
  ];

  const stateColor = (s) => s==="Submitted to FTA"?"#15803D":s==="Validated"?T.sub_text:"#9F1853";
  const stateLabel = (s) => s==="Submitted to FTA"?t.state.submitted:s==="Validated"?t.state.validated:t.state.exception;

  const baseRows = useMemo(() => recentInvoices.slice(0,12), [recentInvoices]);
  const tableRows = useMemo(() => {
    if (activeTab==="exception") return exQueue;
    if (activeTab==="submitted") return baseRows.filter(i=>i.state==="Submitted to FTA");
    if (activeTab==="awaiting")  return baseRows.filter(i=>i.state==="Validated");
    return baseRows;
  }, [activeTab, baseRows]);

  const TH = { textAlign:"left", padding:"8px 16px", fontSize:11, fontWeight:600, textTransform:"uppercase", letterSpacing:"0.06em", color:T.sub_text, background:T.bg, borderBottom:`1px solid ${T.border}`, whiteSpace:"nowrap" };
  const TD = { padding:"9px 16px", fontSize:13, color:T.text, borderBottom:`1px solid ${T.border}`, verticalAlign:"middle" };

  const updatedLabel = (i) => [
    "11:32 today","11:18 today","10:54 today","14 min ago","26 min ago",
    "10:31 today","09:48 today","08:14 today","yesterday","yesterday","yesterday","2 days ago"
  ][i] || "—";

  return (
    <div className="flex-1 overflow-y-auto" style={{ background:T.bg, fontFamily:T.fontUI, direction:t.dir }}>

      {/* ── COMPACT TOPBAR ─────────────────────────────────────────────── */}
      <div style={{ height:44, background:T.surface, borderBottom:`1px solid ${T.border}`, display:"flex", alignItems:"center", padding:isMobile?"0 16px":"0 24px", gap:12, flexShrink:0 }}>
        <div style={{ flex:1, fontSize:13, color:T.sub_text, whiteSpace:"nowrap", overflow:"hidden", textOverflow:"ellipsis" }}>
          {T.workspace}
          <span style={{ margin:"0 6px", opacity:.35 }}>/</span>
          <span style={{ color:T.text, fontWeight:600 }}>{t.dir==="rtl"?"نظرة عامة":"Overview"}</span>
        </div>
        {!isMobile && (
          <div style={{ display:"flex", alignItems:"center", gap:8 }}>
            <button onClick={topbarProps?.onSearchOpen}
              style={{ display:"flex", alignItems:"center", gap:6, padding:"5px 10px", background:T.bg, border:`1px solid ${T.border}`, borderRadius:T.rSm, fontSize:12, color:T.sub_text, cursor:"pointer", fontFamily:T.fontUI }}>
              <Search size={12}/><span>{t.dir==="rtl"?"بحث…":"Search…"}</span>
              <kbd style={{ fontSize:10, padding:"1px 4px", background:T.surface, border:`1px solid ${T.border}`, borderRadius:3, fontFamily:T.fontMono }}>⌘K</kbd>
            </button>
            <button onClick={topbarProps?.onBellOpen}
              style={{ position:"relative", padding:"5px 7px", background:"transparent", border:`1px solid ${T.border}`, borderRadius:T.rSm, color:T.sub_text, cursor:"pointer" }}>
              <Bell size={14} strokeWidth={1.75}/>
              {(topbarProps?.unread??4)>0 && (
                <span style={{ position:"absolute", top:-3, right:-3, fontSize:9, fontWeight:700, padding:"1px 3px", background:"#1B2A4A", color:"#fff", borderRadius:999, minWidth:14, textAlign:"center", lineHeight:1.4, border:`1.5px solid ${T.surface}` }}>
                  {topbarProps?.unread??4}
                </span>
              )}
            </button>
            {!hideDemoUI && <ModeMenu T={T} t={t}/>}
            <button onClick={()=>setActive("erpSync")}
              style={{ padding:"5px 10px", background:T.bg, border:`1px solid ${T.border}`, borderRadius:T.rSm, fontSize:12, color:T.sub_text, cursor:"pointer", fontFamily:T.fontUI, display:"flex", alignItems:"center", gap:5 }}>
              <Cable size={12}/>{t.actions.erpSync}
            </button>
            <button onClick={()=>setActive("newInvoice")}
              style={{ padding:"5px 12px", background:T.accent, border:`1px solid ${T.accent}`, borderRadius:T.rSm, fontSize:12, color:T.accentText, cursor:"pointer", fontFamily:T.fontUI, fontWeight:500, display:"flex", alignItems:"center", gap:5 }}>
              <Plus size={12}/>{t.actions.newInvoice}
            </button>
          </div>
        )}
      </div>

      {/* ── PAGE HEADER with fact strip + tabs — all in white surface ──── */}
      <div style={{ background:T.surface, borderBottom:`1px solid ${T.border}` }}>

        {/* Entity line */}
        <div style={{ padding:isMobile?"14px 16px 12px":"16px 24px 14px", display:"flex", alignItems:"flex-start", justifyContent:"space-between" }}>
          <div>
            <h1 style={{ margin:0, fontSize:isMobile?18:21, fontWeight:600, letterSpacing:"-0.02em", color:T.text, lineHeight:1.2 }}>
              {t.dir==="rtl"?"نظرة عامة":"Overview"}
            </h1>
            <div style={{ fontSize:12, color:T.sub_text, marginTop:5, display:"flex", alignItems:"center", gap:7, flexWrap:"wrap" }}>
              <span style={{ fontFamily:T.fontMono }}>TRN 100345678902345</span>
              <span style={{ opacity:.3 }}>·</span>
              <span>{t.dir==="rtl"?"دافع ضرائب كبير · المرحلة الأولى":"Large taxpayer · Phase 1"}</span>
              <span style={{ opacity:.3 }}>·</span>
              <span style={{ display:"inline-flex", alignItems:"center", gap:4 }}>
                <span style={{ width:6, height:6, borderRadius:"50%", background:"#15803D", display:"inline-block" }}/>
                {t.dir==="rtl"?"نشط":"Live"}
              </span>
            </div>
          </div>
          {!isMobile && (
            <button style={{ padding:"5px 10px", background:T.bg, border:`1px solid ${T.border}`, borderRadius:T.rSm, fontSize:12, color:T.sub_text, cursor:"pointer", fontFamily:T.fontUI }}>
              {t.dir==="rtl"?"مارس 2026 ▾":"March 2026 ▾"}
            </button>
          )}
        </div>

        {/* Six-cell fact strip — flush, no cards, just cells with dividers */}
        <div id="tour-dashboard-kpis" style={{
          display:"grid",
          gridTemplateColumns: isMobile?"1fr 1fr":isTablet?"repeat(3,1fr)":"repeat(6,1fr)",
          borderTop:`1px solid ${T.border}`,
        }}>
          {facts.map((f,i)=>(
            <button key={i}
              id={f.label.includes("Pass rate") || f.label.includes("معدل النجاح") ? "tour-dashboard-kpi-passrate" : f.label.includes("Exceptions") || f.label.includes("استثناءات") ? "tour-dashboard-kpi-exceptions" : undefined}
              onClick={()=>setActive(f.drill)}
              style={{
                padding:isMobile?"12px 14px":"14px 20px",
                borderRight: i<facts.length-1?`1px solid ${T.border}`:"none",
                borderBottom:(isMobile&&i<4)||(isTablet&&i<3)?`1px solid ${T.border}`:"none",
                textAlign:t.dir==="rtl"?"right":"left",
                background:"transparent", border:"none",
                borderRight: i<facts.length-1?`1px solid ${T.border}`:"none",
                borderTop:`1px solid ${T.border}`,
                cursor:"pointer", transition:"background 0.1s",
              }}
              onMouseEnter={e=>e.currentTarget.style.background=T.bg}
              onMouseLeave={e=>e.currentTarget.style.background="transparent"}
            >
              <div style={{ fontSize:10, fontWeight:600, textTransform:"uppercase", letterSpacing:"0.07em", color:T.sub_text, marginBottom:7, whiteSpace:"nowrap", overflow:"hidden", textOverflow:"ellipsis" }}>
                {f.label}
                <Provenance T={T} {...f.prov}>
                  <span style={{ marginLeft:5, opacity:.45, fontSize:10, cursor:"help", fontStyle:"normal" }}>ⓘ</span>
                </Provenance>
              </div>
              <div style={{ fontSize:isMobile?20:22, fontWeight:600, letterSpacing:"-0.025em", color:f.valueColor, fontFamily:T.fontMono, lineHeight:1.05 }}>
                {f.value}
              </div>
              <div style={{ fontSize:11, color:T.sub_text, marginTop:5, whiteSpace:"nowrap", overflow:"hidden", textOverflow:"ellipsis" }}>
                {f.sub}
              </div>
            </button>
          ))}
        </div>

        {/* Tab bar */}
        <div style={{ display:"flex", gap:0, overflowX:"auto", borderTop:`1px solid ${T.border}` }}>
          {tabs.map(tab=>(
            <button key={tab.id}
              onClick={()=>setActiveTab(tab.id)}
              style={{
                padding:"9px 16px", fontSize:13,
                color:activeTab===tab.id?T.text:T.sub_text,
                fontWeight:activeTab===tab.id?500:400,
                background:"transparent", border:"none",
                borderBottom:activeTab===tab.id?`2px solid ${T.accent}`:"2px solid transparent",
                cursor:"pointer", whiteSpace:"nowrap", fontFamily:T.fontUI,
                transition:"color 0.1s",
              }}
              onMouseEnter={e=>{ if(activeTab!==tab.id) e.currentTarget.style.color=T.text; }}
              onMouseLeave={e=>{ if(activeTab!==tab.id) e.currentTarget.style.color=T.sub_text; }}
            >
              {tab.label}
              <span style={{ marginLeft:5, fontSize:11, fontFamily:T.fontMono, color:tab.alert&&tab.count>0?"#9F1853":T.sub_text, fontWeight:tab.alert&&tab.count>0?700:400 }}>
                {tab.count}
              </span>
            </button>
          ))}
        </div>
      </div>

      {/* ── MASTER TABLE ──────────────────────────────────────────────── */}
      {isMobile ? (
        <div style={{ padding:"8px 16px 32px" }}>
          {tableRows.map((inv,i)=>(
            <div key={i}
              onClick={()=>{ setSelectedInvoice(inv.num||inv.inv); setActive("invoiceDetail"); }}
              style={{
                padding:"12px 14px", marginBottom:8,
                background:inv.state==="Exception"?(inv.sev==="warn"?"#FFFBEB":"#FFF1F3"):T.surface,
                border:`1px solid ${T.border}`,
                borderLeft:inv.state==="Exception"?`3px solid ${inv.sev==="warn"?"#D97706":"#9F1853"}`:`1px solid ${T.border}`,
                borderRadius:T.rMd, cursor:"pointer",
              }}>
              <div style={{ display:"flex", justifyContent:"space-between", marginBottom:4 }}>
                <span style={{ fontFamily:T.fontMono, fontSize:12, fontWeight:600, color:T.text }}>{inv.num||inv.inv}</span>
                <span style={{ fontSize:12, color:stateColor(inv.state) }}>● {stateLabel(inv.state)}</span>
              </div>
              <div style={{ fontSize:13, color:T.text, marginBottom:3 }}>{inv.buyer}</div>
              <div style={{ display:"flex", justifyContent:"space-between" }}>
                <span style={{ fontSize:12, color:T.sub_text, fontFamily:T.fontMono }}>{inv.trn||"—"}</span>
                <span style={{ fontSize:13, fontWeight:600, fontFamily:T.fontMono, color:T.text }}>{fmt(inv.amt,inv.currency)}</span>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div style={{ overflowX:"auto" }}>
          <table style={{ width:"100%", borderCollapse:"collapse", minWidth:1000 }}>
            <thead>
              <tr>
                {[
                  t.table.invoice,
                  t.table.buyer,
                  t.dir==="rtl"?"الرقم الضريبي للمشتري":"Buyer TRN",
                  t.dir==="rtl"?"تاريخ الإصدار":"Issue date",
                  t.dir==="rtl"?"الصافي":"Net",
                  "VAT",
                  t.table.amount,
                  t.dir==="rtl"?"التحقق":"Validation",
                  t.table.state,
                  t.dir==="rtl"?"آخر تحديث":"Updated",
                ].map((h,idx)=>(
                  <th key={idx} style={{ ...TH, textAlign:idx>=4&&idx<=6?"right":"left" }}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {tableRows.map((inv,i)=>{
                const isExc   = inv.state==="Exception";
                const isWarn  = inv.sev==="warn";
                const isBadTrn= isExc && inv.rule==="IBR-CO-15";
                const isUSD   = inv.currency==="USD";
                const rowBg   = isExc?(isWarn?"#FFFBEB":"#FFF1F3"):"transparent";
                const net     = inv.amt?(isUSD?inv.amt*0.952:inv.amt/1.05):null;
                const vat     = inv.amt?(isUSD?inv.amt*0.048:inv.amt-net):null;
                return (
                  <tr key={i}
                    onClick={()=>{ setSelectedInvoice(inv.num||inv.inv); setActive("invoiceDetail"); }}
                    style={{ cursor:"pointer", transition:"background 0.1s", background:rowBg }}
                    onMouseEnter={e=>e.currentTarget.style.background=isExc?rowBg:T.bg}
                    onMouseLeave={e=>e.currentTarget.style.background=rowBg}
                  >
                    <td style={{ ...TD, fontFamily:T.fontMono, fontWeight:600, fontSize:12, whiteSpace:"nowrap" }}>{inv.num||inv.inv}</td>
                    <td style={{ ...TD, whiteSpace:"nowrap" }}>
                      <div style={{ fontSize:13, color:T.text }}>{inv.buyer}</div>
                      {inv.buyerAr&&<div style={{ fontSize:11, color:T.sub_text, fontFamily:T.fontAr, direction:"rtl" }}>{inv.buyerAr}</div>}
                    </td>
                    <td style={{ ...TD, fontFamily:T.fontMono, fontSize:12, whiteSpace:"nowrap" }}>
                      {inv.trn
                        ? <span style={{ color:isBadTrn?"#9F1853":T.sub_text, textDecorationLine:isBadTrn?"underline":"none", textDecorationStyle:"wavy", textDecorationColor:"#9F1853" }}>{inv.trn}</span>
                        : <span style={{ color:"#9F1853", fontStyle:"italic" }}>missing</span>}
                    </td>
                    <td style={{ ...TD, color:T.sub_text, whiteSpace:"nowrap", fontSize:12 }}>{inv.date}</td>
                    <td style={{ ...TD, textAlign:"right", fontFamily:T.fontMono, fontSize:12, color:isUSD?"#9F1853":T.sub_text }}>
                      {net?(isUSD?"USD ":"")+(net.toLocaleString("en-US",{minimumFractionDigits:2,maximumFractionDigits:2})):"—"}
                    </td>
                    <td style={{ ...TD, textAlign:"right", fontFamily:T.fontMono, fontSize:12, color:isUSD?"#9F1853":T.sub_text }}>
                      {vat?(isUSD?"USD ":"")+(vat.toLocaleString("en-US",{minimumFractionDigits:2,maximumFractionDigits:2})):"—"}
                    </td>
                    <td style={{ ...TD, textAlign:"right", fontFamily:T.fontMono, fontWeight:600, fontSize:12, whiteSpace:"nowrap", color:isUSD?"#9F1853":T.text }}>
                      {isUSD?`USD ${inv.amt.toLocaleString("en-US")}`:fmt(inv.amt,inv.currency)}
                    </td>
                    <td style={{ ...TD, whiteSpace:"nowrap" }}>
                      {isExc
                        ? <span style={{ fontFamily:T.fontMono, fontSize:11, fontWeight:700, color:isWarn?"#D97706":"#9F1853" }}>{inv.rule} · 1 fail</span>
                        : <span style={{ fontFamily:T.fontMono, fontSize:11, color:inv.state==="Submitted to FTA"?"#15803D":T.sub_text }}>
                            112/112{inv.state==="Submitted to FTA"?" ✓":""}
                          </span>
                      }
                    </td>
                    <td style={{ ...TD, whiteSpace:"nowrap" }}>
                      <span style={{ fontSize:12, color:stateColor(inv.state), display:"inline-flex", alignItems:"center", gap:5 }}>
                        <span style={{ width:6, height:6, borderRadius:"50%", background:stateColor(inv.state), display:"inline-block", flexShrink:0 }}/>
                        {stateLabel(inv.state)}
                      </span>
                    </td>
                    <td style={{ ...TD, fontSize:11, color:T.sub_text, whiteSpace:"nowrap" }}>{updatedLabel(i)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      {/* Table footer */}
      {!isMobile && (
        <div style={{ padding:"11px 24px", borderTop:`1px solid ${T.border}`, display:"flex", alignItems:"center", justifyContent:"space-between", background:T.surface, fontSize:12, color:T.sub_text }}>
          <span>{t.dir==="rtl"?`عرض 1–12 من ${totalInv}`:`Showing 1–12 of ${totalInv}`}</span>
          <button onClick={()=>setActive("invoices")} style={{ fontSize:12, fontWeight:500, color:T.accent, background:"none", border:"none", cursor:"pointer", fontFamily:T.fontUI, padding:0 }}>
            {t.dir==="rtl"?`عرض جميع ${totalInv} →`:`View all ${totalInv} invoices →`}
          </button>
        </div>
      )}

    </div>
  );
}

function InvoiceDetail({ topbarProps, T, t, invoiceNum, setActive }) {
  const { data: liveInv, loading, error, refetch } = useInvoice(invoiceNum);
  const [mode] = useAppMode();
  const [actionState, setActionState] = useState({ busy: null, msg: null, ok: null });
  // Prefer live data; fall back to demo data (the hook returns demo data in demo mode anyway,
  // so this just covers initial render before the hook has resolved)
  const inv = liveInv || INVOICES.find(i => i.num === invoiceNum) || INVOICES[3];
  const isClean = (inv.failed || 0) === 0;
  // Use live validation results when present, else fall back to the demo VAL_RULES
  const baseRules = inv.validationResults && inv.validationResults.length > 0 ? inv.validationResults : VAL_RULES;
  const rules = isClean ? baseRules.map(r => ({ ...r, status: "pass", message: undefined, aiTrace: undefined })) : baseRules;
  const passed = rules.filter(r => r.status === "pass").length;
  const failed = rules.filter(r => r.status === "fail").length;
  const grouped = {};
  rules.forEach(r => { if (!grouped[r.category]) grouped[r.category] = []; grouped[r.category].push(r); });

  const handleSubmit = async () => {
    if (mode === "demo") {
      setActionState({ busy: "submit", msg: null, ok: null });
      setTimeout(() => setActionState({ busy: null, msg: t.dir === "rtl" ? "تم الإرسال إلى الهيئة الاتحادية للضرائب" : "Submitted to FTA", ok: true }), 800);
      return;
    }
    if (!inv.id) return;
    setActionState({ busy: "submit", msg: null, ok: null });
    try {
      await api.invoices.submit(inv.id);
      setActionState({ busy: null, msg: t.dir === "rtl" ? "تم الإرسال" : "Submitted", ok: true });
      refetch();
    } catch (e) {
      setActionState({ busy: null, msg: e.detail || `Error ${e.status || ""}`, ok: false });
    }
  };

  const handleRevalidate = async () => {
    if (mode === "demo") {
      setActionState({ busy: "revalidate", msg: null, ok: null });
      setTimeout(() => setActionState({ busy: null, msg: t.dir === "rtl" ? "تمت إعادة التحقق" : "Revalidated", ok: true }), 600);
      return;
    }
    if (!inv.id) return;
    setActionState({ busy: "revalidate", msg: null, ok: null });
    try {
      await api.invoices.revalidate(inv.id);
      setActionState({ busy: null, msg: t.dir === "rtl" ? "تمت إعادة التحقق" : "Revalidated", ok: true });
      refetch();
    } catch (e) {
      setActionState({ busy: null, msg: e.detail || `Error ${e.status || ""}`, ok: false });
    }
  };

  return (
    <div id="tour-invoice-detail-container" className="flex-1 overflow-y-auto" style={{ background: T.bg, fontFamily: T.fontUI, direction: t.dir }}>
      <Topbar T={T} t={t} {...(topbarProps||{})} title={inv.num} subtitle={inv.buyer + " · " + (inv.buyerAr || "") + " · " + fmt(inv.amt, inv.currency)}
        actions={
          <div className="flex items-center gap-2">
            {actionState.msg && (
              <span className="text-[15px] px-2 py-1 font-medium" style={{
                background: actionState.ok ? "#E8F2EF" : "#FBEDED",
                color: actionState.ok ? T.accent : "#A52B2B",
                borderRadius: T.rSm,
              }}>
                {actionState.msg}
              </span>
            )}
            <Btn T={T} kind="secondary" icon={ArrowLeft} onClick={() => setActive("invoices")}>{t.actions.back}</Btn>
            <Btn T={T} kind="secondary" icon={RefreshCw} size="sm" onClick={handleRevalidate} disabled={actionState.busy === "revalidate"}>
              {actionState.busy === "revalidate" ? "…" : (t.dir === "rtl" ? "إعادة التحقق" : "Revalidate")}
            </Btn>
            {isClean
              ? <Btn T={T} icon={ArrowUpRight} onClick={handleSubmit} disabled={actionState.busy === "submit"}>
                  {actionState.busy === "submit" ? "…" : t.actions.submitFta}
                </Btn>
              : <button className="px-3 py-1.5 text-[18px] font-semibold flex items-center gap-1.5" style={{ background: "#A52B2B", color: "#FFFFFF", borderRadius: T.rBtn }}><Sparkles size={13} strokeWidth={2.25} />{t.actions.resolveAi}</button>}
          </div>
        } />
      <div style={{ padding: "16px 20px 20px", display: "flex", flexDirection: "column", gap: 16 }}>
        {/* HERO STATUS */}
        <Card T={T} className="p-5" style={{ background: isClean ? T.surface : "#FEF6F6", border: "1px solid " + (isClean ? T.border : "#F1C9C9") }}>
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 flex items-center justify-center flex-shrink-0" style={{ background: isClean ? T.accent : "#A52B2B", color: "#FFFFFF", borderRadius: 999 }}>
              {isClean ? <Check size={24} strokeWidth={2.5} /> : <AlertTriangle size={22} strokeWidth={2.5} />}
            </div>
            <div className="flex-1">
              <div className="font-semibold tracking-tight" style={{ fontSize: 24, color: T.text, fontFamily: T.fontDisplay }}>{isClean ? t.heroCompliant : failed + " " + (failed === 1 ? t.heroIssue : t.heroIssues)}</div>
              <div className="text-[15px] mt-0.5" style={{ color: T.sub_text }}>{isClean ? t.allPassed : passed + " / " + rules.length + " " + t.aiStaged}</div>
            </div>
            <div className="flex gap-5">
              {[{ l: t.passed, v: passed, k: "pass" }, { l: t.failed, v: failed, k: failed > 0 ? "fail" : "neutral" }, { l: t.totalRules, v: rules.length, k: "neutral" }].map((s, i) => (
                <div key={i} className="text-right">
                  <div className="text-[11px] uppercase font-bold" style={{ color: T.sub_text, letterSpacing: "0.14em" }}>{s.l}</div>
                  <div className="font-semibold tabular-nums" style={{ fontSize: 24, color: s.k === "pass" ? T.accent : s.k === "fail" ? "#A52B2B" : T.text, fontFamily: T.fontDisplay }}>{s.v}</div>
                </div>
              ))}
            </div>
          </div>
        </Card>

        <div className="grid gap-5" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(240px,1fr))" }}>
          {/* META PANEL */}
          <Card T={T} className="p-5">
            <div className="text-[11px] uppercase font-bold mb-3" style={{ color: T.sub_text, letterSpacing: "0.16em" }}>{t.header}</div>
            <div className="space-y-2.5">
              <KV T={T} label={t.table.invoice} mono value={inv.num} />
              <KV T={T} label={t.docType} value="Tax Invoice (380)" />
              <KV T={T} label={t.issueDate} value={inv.date} />
              <KV T={T} label={t.currency} mono value={inv.currency} />
              <KV T={T} label={t.table.amount} mono bold value={fmt(inv.amt, inv.currency)} />
            </div>
            <div className="mt-4 pt-4 border-t" style={{ borderColor: T.border }}>
              <div className="text-[11px] uppercase font-bold mb-3" style={{ color: T.sub_text, letterSpacing: "0.16em" }}>{t.buyerSection}</div>
              <div className="space-y-2.5">
                <KV T={T} label={t.table.buyer} value={inv.buyer} />
                <div className="flex items-baseline justify-between gap-3">
                  <span className="text-[15px]" style={{ color: T.sub_text }}>{t.table.buyerAr}</span>
                  <span className="text-[15px] text-right" style={{ fontFamily: T.fontAr, direction: "rtl", color: T.text }}>{inv.buyerAr}</span>
                </div>
                <KV T={T} label={t.table.trn} mono value={inv.trn} warn={!isClean && inv.trn !== "—" && inv.trn.length !== 15} />
                {inv.trn === "—" && <div className="text-[15px] px-2 py-1.5" style={{ background: "#FBEDED", color: "#A52B2B", borderRadius: T.rSm }}>TRN missing — required for B2B</div>}
              </div>
            </div>
          </Card>

          {/* VALIDATION RESULTS */}
          <div className="col-span-2 space-y-3">
            <div className="flex items-center justify-between">
              <div className="text-[18px] font-semibold" style={{ color: T.text, fontFamily: T.fontDisplay }}>{t.validationResults}</div>
              <div className="flex items-center gap-3 text-[15px]" style={{ color: T.sub_text }}>
                <span className="flex items-center gap-1"><CircleCheck size={11} style={{ color: T.accent }} strokeWidth={2.5} />{passed} {t.passed.toLowerCase()}</span>
                {failed > 0 && <span className="flex items-center gap-1"><X size={11} style={{ color: "#A52B2B" }} strokeWidth={2.5} />{failed} {t.failed.toLowerCase()}</span>}
              </div>
            </div>
            <Card id="tour-invoice-detail-rules" T={T} className="overflow-hidden">
              {Object.entries(grouped).map(([cat, catRules], gi, arr) => (
                <div key={cat} style={{ borderBottom: gi < arr.length - 1 ? "1px solid " + T.border : "none" }}>
                  <div className="px-4 py-2 text-[11px] uppercase font-bold flex items-center justify-between"
                    style={{ background: T.bg, color: T.sub_text, letterSpacing: "0.16em", borderBottom: "1px solid " + T.border }}>
                    <span>{cat}</span>
                    <span className="tabular-nums">{catRules.filter(r => r.status === "pass").length}/{catRules.length}</span>
                  </div>
                  {catRules.map((r, ri) => (
                    <div key={ri} className="px-4 py-3" style={{ background: r.status === "fail" ? "#FBEDED20" : "transparent", borderBottom: ri < catRules.length - 1 ? "1px solid " + T.border : "none" }}>
                      <div className="flex items-start gap-3">
                        <div className="mt-0.5 flex-shrink-0">
                          {r.status === "pass"
                            ? <div className="w-4 h-4 flex items-center justify-center" style={{ background: T.accentSoft, borderRadius: 999 }}><Check size={10} style={{ color: T.accent }} strokeWidth={3} /></div>
                            : <div className="w-4 h-4 flex items-center justify-center" style={{ background: "#A52B2B", borderRadius: 999 }}><X size={10} style={{ color: "#fff" }} strokeWidth={3} /></div>}
                        </div>
                        <div className="flex-1 min-w-0">
                          <div className="flex items-baseline gap-2 flex-wrap">
                            <code className="text-[15px] tabular-nums font-semibold" style={{ color: r.status === "fail" ? "#A52B2B" : T.text, fontFamily: T.fontMono }}>{r.id}</code>
                            <span className="text-[15px]" style={{ color: T.text }}>{r.desc}</span>
                          </div>
                          {r.message && <div className="mt-1.5 text-[15px] flex items-start gap-2" style={{ color: "#A52B2B" }}><CornerDownRight size={11} className="mt-0.5 flex-shrink-0" /><span style={{ lineHeight: 1.5 }}>{r.message}</span></div>}
                          {r.aiTrace && <AITrace T={T} trace={r.aiTrace} t={t} />}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              ))}
            </Card>
          </div>
        </div>

        {/* SIGNATURE & QR CODE — only shown when the invoice has passed validation */}
        {isClean && (
          <Card id="tour-invoice-detail-signature-qr" T={T} className="p-5">
            <div style={{ display: "grid", gap: 20, gridTemplateColumns: "200px 1fr", alignItems: "start" }}>
              {/* QR Code visual (SVG) */}
              <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 8 }}>
                <div style={{ padding: 10, background: "#FFFFFF", border: `1px solid ${T.border}`, borderRadius: T.rMd }}>
                  {/* Synthetic QR pattern */}
                  <svg width="160" height="160" viewBox="0 0 21 21" style={{ display: "block", imageRendering: "pixelated" }}>
                    <rect width="21" height="21" fill="#FFFFFF" />
                    {Array.from({ length: 21 }).flatMap((_, y) =>
                      Array.from({ length: 21 }).map((__, x) => {
                        // Position-detection patterns (3 corners)
                        const inCorner = (x < 7 && y < 7) || (x > 13 && y < 7) || (x < 7 && y > 13);
                        const cornerEdge = inCorner && (
                          (x === 0 || x === 6 || x === 14 || x === 20 || x < 7 && (x === 0 || x === 6) || x > 13 && (x === 14 || x === 20)) ||
                          (y === 0 || y === 6 || y === 14 || y === 20)
                        );
                        const cornerInner = (x >= 2 && x <= 4 && y >= 2 && y <= 4) ||
                                            (x >= 16 && x <= 18 && y >= 2 && y <= 4) ||
                                            (x >= 2 && x <= 4 && y >= 16 && y <= 18);
                        // Pseudo-random data cells from invoice number
                        const hash = ((inv.num || "").charCodeAt((x + y * 3) % (inv.num || "1").length) || 1);
                        const isData = !inCorner && ((hash + x * 7 + y * 11) % 3) === 0;
                        const fill = cornerEdge || cornerInner || isData;
                        return fill ? <rect key={`${x}-${y}`} x={x} y={y} width="1" height="1" fill="#0B0F0E" /> : null;
                      })
                    )}
                  </svg>
                </div>
                <div style={{ fontSize: 11, color: T.sub_text, fontFamily: T.fontMono, textAlign: "center" }}>
                  {t.dir === "rtl" ? "امسح للتحقق" : "Scan to verify"}
                </div>
              </div>

              {/* Explanation */}
              <div>
                <div style={{ fontSize: 14, fontWeight: 700, color: T.text, marginBottom: 4 }}>
                  {t.dir === "rtl" ? "التوقيع الرقمي ورمز QR" : "Digital signature & QR code"}
                </div>
                <div style={{ fontSize: 12, color: T.sub_text, lineHeight: 1.55, marginBottom: 12 }}>
                  {t.dir === "rtl"
                    ? "بمجرد اجتياز الفاتورة لجميع القواعد البالغ عددها 112، يقوم Aarama بتوقيعها رقمياً وتضمين رمز QR في XML. الرمز ليس صورة — إنه التوقيع الرقمي للفاتورة بصيغة قابلة للقراءة بشريّاً."
                    : "Once an invoice passes all 112 rules, Aarama digitally signs it and embeds a QR code into the UBL 2.1 XML. The QR isn't a picture — it's the cryptographic signature in a human-scannable form."}
                </div>

                <div style={{ display: "grid", gap: 8, marginBottom: 12 }}>
                  {[
                    { k: t.dir === "rtl" ? "نظام التوقيع" : "Signature scheme",
                      v: "ECDSA · curve secp256r1 (NIST P-256)",
                      note: t.dir === "rtl" ? "خوارزمية التوقيع الرقمي للمنحنى الإهليلجي" : "Elliptic Curve Digital Signature Algorithm" },
                    { k: t.dir === "rtl" ? "مفتاح التجزئة" : "Hash",
                      v: "SHA-256 · canonical UBL 2.1",
                      note: t.dir === "rtl" ? "بصمة الفاتورة — أي تعديل يكسر التحقق" : "Invoice fingerprint — any modification breaks verification" },
                    { k: t.dir === "rtl" ? "مرجع المفتاح" : "Key reference",
                      v: "Azure Key Vault · HSM-backed",
                      note: t.dir === "rtl" ? "المفتاح الخاص لا يغادر HSM" : "Private key never leaves the HSM" },
                    { k: t.dir === "rtl" ? "محتوى QR" : "QR content",
                      v: "TLV-encoded · seller TRN, timestamp, total, VAT, hash",
                      note: t.dir === "rtl" ? "متوافق مع توصية ZATCA المعتمدة من FTA" : "TLV format per FTA-adopted ZATCA spec" },
                  ].map((row, i) => (
                    <div key={i} style={{ display: "grid", gridTemplateColumns: "140px 1fr", gap: 10, fontSize: 11 }}>
                      <span style={{ color: T.sub_text, fontWeight: 600 }}>{row.k}</span>
                      <div>
                        <code style={{ color: T.text, fontFamily: T.fontMono }}>{row.v}</code>
                        <div style={{ color: T.sub_text, fontSize: 11, marginTop: 2 }}>{row.note}</div>
                      </div>
                    </div>
                  ))}
                </div>

                <div style={{ padding: "10px 12px", background: T.bg, borderLeft: `2px solid ${T.accent}`, borderRadius: T.rSm }}>
                  <div style={{ fontSize: 11, fontWeight: 700, color: T.accent, marginBottom: 4, textTransform: "uppercase", letterSpacing: "0.1em" }}>
                    {t.dir === "rtl" ? "لماذا QR وليس blockchain؟" : "Why QR and not blockchain?"}
                  </div>
                  <div style={{ fontSize: 11, color: T.text, lineHeight: 1.5 }}>
                    {t.dir === "rtl"
                      ? "التوقيع الرقمي يحل نفس المشكلة (إثبات عدم التلاعب) دون الحاجة إلى شبكة موزعة. أي شخص لديه ماسح ضوئي يمكنه التحقق دون الاتصال بالإنترنت — لا توجد عقدة blockchain للاستعلام، لا توجد رسوم غاز، لا توجد زمن انتظار. التجزئة مسجلة في سجل التدقيق المختوم زمنياً للحفاظ على المتطلب التنظيمي لمدة 7 سنوات من FTA."
                      : "Digital signing solves the same problem (proof of non-tampering) without a distributed network. Anyone with a scanner can verify offline — no blockchain node to query, no gas fees, no settlement latency. The hash is recorded in our timestamped audit log to satisfy the FTA's 7-year retention requirement."}
                  </div>
                </div>
              </div>
            </div>
          </Card>
        )}
      </div>
    </div>
  );
}

// ─── INVOICES LIST ─────────────────────────────────────────────────────────────
function InvoicesList({ topbarProps, T, t, setActive, setSelectedInvoice }) {
  const [filter, setFilter] = useState("all");
  const { push: pushToast } = useToast();
  const stateMap = { submitted: "ACCEPTED", validated: "VALIDATED", exception: "EXCEPTION" };
  // In live mode this calls /api/v1/invoices?state=... — in demo mode it returns the static array.
  const [mode] = useAppMode();
  const queryParams = mode === "live" && filter !== "all" ? { state: stateMap[filter], page_size: 50 } : { page_size: 50 };
  const { data: liveData, loading, error } = useInvoices(queryParams);
  const allInvoices = liveData || INVOICES;

  const FILTERS = [
    { id: "all", label: t.dir === "rtl" ? "الكل" : "All", count: allInvoices.length },
    { id: "submitted", label: t.state.submitted, count: allInvoices.filter(i => i.state === "Submitted to FTA").length },
    { id: "validated", label: t.state.validated, count: allInvoices.filter(i => i.state === "Validated").length },
    { id: "exception", label: t.state.exception, count: allInvoices.filter(i => i.state === "Exception").length },
  ];
  // In live mode the backend has already filtered; in demo mode we filter client-side.
  const filtered = mode === "live"
    ? allInvoices
    : filter === "all" ? allInvoices
      : filter === "exception" ? allInvoices.filter(i => i.state === "Exception")
      : filter === "validated" ? allInvoices.filter(i => i.state === "Validated")
      : allInvoices.filter(i => i.state === "Submitted to FTA");
  const stateLabel = (s) => s === "Submitted to FTA" ? t.state.submitted : s === "Validated" ? t.state.validated : t.state.exception;
  const stateKind = (s) => s === "Submitted to FTA" ? "pass" : s === "Validated" ? "info" : "fail";

  return (
    <div className="flex-1 overflow-y-auto" style={{ background: T.bg, fontFamily: T.fontUI, direction: t.dir }}>
      <Topbar T={T} t={t} {...(topbarProps||{})} title={t.nav.invoices} subtitle={`247 ${t.dir === "rtl" ? "فاتورة · مارس 2026" : "invoices · March 2026"}`}
        actions={
          <div className="flex gap-2">
            <Btn T={T} kind="secondary" icon={Filter} onClick={() => pushToast?.({ kind: "info", title: "Filter options", body: "Status · Buyer · Date range · Amount · Rule ID · TRN format. Multi-select supported." })}>{t.dir === "rtl" ? "تصفية" : "Filter"}</Btn>
            <Btn T={T} kind="secondary" icon={FileUp} onClick={() => setActive("uploadPdf")}>{t.nav.uploadPdf}</Btn>
            <Btn T={T} icon={Plus} onClick={() => setActive("newInvoice")}>{t.actions.newInvoice}</Btn>
          </div>
        } />
      <div className="p-6 space-y-4">
        <div className="flex items-center gap-2 flex-wrap">
          {FILTERS.map(f => (
            <button key={f.id} onClick={() => setFilter(f.id)} className="px-3 py-1.5 text-[15px] font-medium flex items-center gap-1.5 transition"
              style={{ background: filter === f.id ? T.accent : T.surface, color: filter === f.id ? T.accentText : T.text, border: "1px solid " + (filter === f.id ? T.accent : T.border), borderRadius: T.rBtn }}>
              {f.label} <span style={{ opacity: 0.7 }}>{f.count}</span>
            </button>
          ))}
          <div className="flex-1" />
          <span className="text-[15px] tabular-nums" style={{ color: T.sub_text }}>{t.dir === "rtl" ? `عرض ${filtered.length} من 247` : `Showing ${filtered.length} of 247`}</span>
        </div>
        <Card id="tour-invoices-list-container" T={T} className="overflow-hidden">
          {error && (
            <div className="px-4 py-3 text-[15px]" style={{ background: "#FEF2F2", color: "#991B1B", borderBottom: "1px solid " + T.border }}>
              {t.dir === "rtl" ? "تعذر تحميل الفواتير: " : "Could not load invoices: "}{error.detail || error.message}
            </div>
          )}
          {loading && (
            <div className="px-4 py-3 text-[15px]" style={{ background: T.bg, color: T.sub_text, borderBottom: "1px solid " + T.border }}>
              {t.dir === "rtl" ? "جارٍ التحميل…" : "Loading from backend…"}
            </div>
          )}
          <div style={{ overflowX: "auto" }}>
          <table className="w-full" style={{ minWidth: 700 }}>
            <thead>
              <tr style={{ background: T.bg, borderBottom: "1px solid " + T.border }}>
                <th className="px-4 py-2.5"><input type="checkbox" /></th>
                {[t.table.invoice, t.table.buyer, t.table.buyerAr, t.table.trn, t.table.amount, t.table.aging, t.table.date, t.table.validation, t.table.state].map((h, i) => (
                  <th key={i} className="text-left px-4 py-2.5 text-[11px] uppercase font-bold" style={{ color: T.sub_text, letterSpacing: "0.14em" }}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {filtered.map((inv, i) => (
                <tr key={i} className="cursor-pointer transition" style={{ borderBottom: i < filtered.length - 1 ? "1px solid " + T.border : "none" }}
                  onClick={() => { setSelectedInvoice(inv.num); setActive("invoiceDetail"); }}>
                  <td className="px-4 py-3" onClick={e => e.stopPropagation()}><input type="checkbox" /></td>
                  <td className="px-4 py-3 text-[15px] tabular-nums font-medium" style={{ color: T.text, fontFamily: T.fontMono }}>{inv.num}</td>
                  <td className="px-4 py-3 text-[15px]" style={{ color: T.text }}>{inv.buyer}</td>
                  <td className="px-4 py-3 text-[15px]" style={{ color: T.sub_text, fontFamily: T.fontAr, direction: "rtl" }}>{inv.buyerAr}</td>
                  <td className="px-4 py-3 text-[15px] tabular-nums" style={{ color: !inv.trn || inv.trn === "—" || inv.trn.length !== 15 ? "#A52B2B" : T.sub_text, fontFamily: T.fontMono }}>{inv.trn || "—"}</td>
                  <td className="px-4 py-3 text-[18px] font-semibold tabular-nums text-right" style={{ color: T.text, fontFamily: T.fontMono }}>{fmt(inv.amt, inv.currency)}</td>
                  <td className="px-4 py-3 text-[15px] tabular-nums" style={{ color: inv.aging > 10 ? "#8A5A00" : T.sub_text }}>{inv.aging}d</td>
                  <td className="px-4 py-3 text-[15px]" style={{ color: T.sub_text }}>{inv.date}</td>
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-1.5">
                      <div className="h-1.5 overflow-hidden" style={{ background: T.bg, width: 48, borderRadius: 999 }}>
                        <div className="h-full" style={{ width: ((inv.total - inv.failed) / inv.total * 100) + "%", background: inv.failed === 0 ? T.accent : "#A52B2B" }} />
                      </div>
                      <span className="text-[18px] tabular-nums font-semibold" style={{ color: inv.failed === 0 ? T.accent : "#A52B2B", fontFamily: T.fontMono }}>{inv.total - inv.failed}/{inv.total}</span>
                    </div>
                  </td>
                  <td className="px-4 py-3"><Pill kind={stateKind(inv.state)}>{stateLabel(inv.state)}</Pill></td>
                </tr>
              ))}
            </tbody>
          </table>
          </div>
        </Card>
      </div>
    </div>
  );
}

// ─── EXCEPTIONS PAGE ──────────────────────────────────────────────────────────
function ExceptionCard({ T, t, ex, setSelectedInvoice, setActive, onResolved }) {
  const [open, setOpen] = useState(false);
  const [mode] = useAppMode();
  const [resolving, setResolving] = useState(false);
  const [resolveResult, setResolveResult] = useState(null);

  const orchestrator = typeof window !== "undefined" ? window.__demoOrchestrator : null;
  const isTourActive = orchestrator?.running;
  const activeJourney = orchestrator?.railProps?.journey?.id;
  const stepIndex = orchestrator?.railProps?.stepIndex;

  useEffect(() => {
    if (isTourActive) {
      if (activeJourney === "morning-triage" && stepIndex === 5 && ex.inv === "GIS-2026-0008") {
        setOpen(true);
      }
      if (activeJourney === "fix-trn" && stepIndex === 3 && ex.inv === "GIS-2026-0004") {
        setOpen(true);
      }
      if (activeJourney === "fix-trn" && stepIndex === 5 && ex.inv === "GIS-2026-0004") {
        setOpen(true);
      }
    }
  }, [isTourActive, activeJourney, stepIndex, ex.inv]);

  const handleResolve = async () => {
    if (mode === "demo") {
      // Demo mode: visual feedback only
      setResolving(true);
      setTimeout(() => {
        setResolveResult({ ok: true, msg: t.dir === "rtl" ? "تعليمات التصحيح جاهزة — صحّح في نظام ERP" : "Fix instructions ready — correct in your ERP" });
        setResolving(false);
      }, 600);
      return;
    }
    // Live mode: call backend AI resolver
    if (!ex.invoiceId) { setResolveResult({ ok: false, msg: "No exception id" }); return; }
    setResolving(true);
    try {
      await api.exceptions.aiResolve(ex.invoiceId);
      setResolveResult({ ok: true, msg: t.dir === "rtl" ? "تعليمات التصحيح جاهزة — صحّح في نظام ERP" : "Fix instructions ready — correct in your ERP" });
      onResolved?.();
    } catch (e) {
      setResolveResult({ ok: false, msg: e.detail || `Error ${e.status || ""}` });
    } finally {
      setResolving(false);
    }
  };

  const sevColor = ex.sev === "fail" ? "#B91C1C" : "#D97706";
  const sevBg    = ex.sev === "fail" ? "#FEF2F2" : "#FFFBEB";
  return (
    <div id={ex.inv === "GIS-2026-0008" ? "tour-exceptions-card-0" : ex.inv === "GIS-2026-0004" ? "tour-exceptions-card-1" : undefined} style={{
      background: T.surface,
      border: `1px solid ${T.border}`,
      borderLeft: `3px solid ${sevColor}`,
      borderRadius: T.rLg,
      overflow: "hidden",
    }}>
      <div style={{ padding: "12px 16px" }}>
        {/* Header: invoice code + buyer + rule on same line */}
        <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap", marginBottom: 6 }}>
          <button onClick={() => { setSelectedInvoice(ex.inv); setActive("invoiceDetail"); }}
            style={{ fontSize: 13, fontWeight: 700, fontFamily: T.fontMono, color: T.text, background: "none", border: "none", cursor: "pointer", padding: 0 }}>
            {ex.inv}
          </button>
          <span style={{ fontSize: 12, color: T.sub_text }}>{ex.buyer}</span>
          <div style={{ marginLeft: "auto", display: "flex", alignItems: "center", gap: 6 }}>
            <code style={{ fontSize: 12, fontWeight: 700, color: sevColor, fontFamily: T.fontMono, background: sevBg, padding: "2px 6px", borderRadius: T.rSm }}>{ex.rule}</code>
          </div>
        </div>
        <div style={{ fontSize: 13, color: T.sub_text, marginBottom: ex.aiTrace ? 10 : 0 }}>{ex.desc}</div>
        {resolveResult && (
          <div style={{ marginTop: 8, fontSize: 12, padding: "4px 8px", display: "inline-block", background: resolveResult.ok ? "#DCFCE7" : "#FEF2F2", color: resolveResult.ok ? "#166534" : "#991B1B", borderRadius: T.rSm }}>
            {resolveResult.msg}
          </div>
        )}
        {/* Action buttons */}
        <div style={{ display: "flex", alignItems: "center", gap: 8, marginTop: 10 }}>
          <button onClick={() => setOpen(!open)}
            style={{
              display: "flex", alignItems: "center", gap: 6,
              padding: "6px 12px", fontSize: 12, fontWeight: 500,
              background: T.surface, border: "1px solid " + T.border,
              color: T.text, borderRadius: T.rBtn, cursor: "pointer", whiteSpace: "nowrap",
            }}>
            <Brain size={12} style={{ color: T.accent }} strokeWidth={2.25} />
            {t.dir === "rtl" ? "تشخيص" : "AI diagnosis"}
            {open ? <ChevronUp size={10} /> : <ChevronDown size={10} />}
          </button>
          <Btn id={ex.inv === "GIS-2026-0008" ? "tour-exceptions-action-0" : ex.inv === "GIS-2026-0004" ? "tour-exceptions-action-1" : undefined} T={T} icon={resolving ? RefreshCw : Check} size="sm" onClick={handleResolve} disabled={resolving || (resolveResult && resolveResult.ok)}>
            {resolving ? "…" : t.actions.applyFix}
          </Btn>
        </div>
      </div>
      {open && (
        <div id={ex.inv === "GIS-2026-0008" ? "tour-exceptions-ai-trace-0" : ex.inv === "GIS-2026-0004" ? "tour-exceptions-ai-trace-1" : undefined} className="px-4 pb-4 pt-0">
          <div className="p-4" style={{ background: T.bg, border: "1px solid " + T.border, borderRadius: T.rMd }}>
            <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: 6, marginBottom: 12 }}>
              <Brain size={13} style={{ color: T.accent }} strokeWidth={2.25} />
              <span style={{ fontSize: 14, fontWeight: 600, color: T.text }}>
                {t.dir === "rtl" ? "تشخيص الذكاء الاصطناعي" : "AI diagnosis — reasoning trace"}
              </span>
              <span style={{ fontSize: 11, padding: "2px 6px", fontWeight: 600, background: T.accentSoft, color: T.accent, borderRadius: T.rSm }}>
                {ex.trace.tier} · {ex.trace.confidence}% · {ex.trace.latency}
              </span>
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "1fr", gap: 12 }}>
              <div>
                <div className="text-[11px] uppercase font-bold mb-1.5" style={{ color: T.sub_text, letterSpacing: "0.1em" }}>{t.resolver.diagnosis}</div>
                <div style={{ fontSize: 13, color: T.text, lineHeight: 1.5, marginBottom: 12 }}>{ex.trace.plain}</div>
                <div className="text-[11px] uppercase font-bold mb-1.5" style={{ color: T.sub_text, letterSpacing: "0.1em" }}>{t.resolver.suggested}</div>
                <code style={{ fontSize: 12, padding: "6px 8px", display: "block", color: T.text, background: T.surface, border: "1px solid " + T.border, borderRadius: T.rSm, fontFamily: T.fontMono }}>{ex.trace.suggestion}</code>
              </div>
              <div>
                <div className="text-[11px] uppercase font-bold mb-1.5" style={{ color: T.sub_text, letterSpacing: "0.1em" }}>{t.resolver.reasoning}</div>
                {ex.trace.reasoning.map((r, i) => <div key={i} style={{ fontSize: 12, color: T.sub_text, fontFamily: T.fontMono, lineHeight: 1.5 }}>{r}</div>)}
                <div style={{ marginTop: 8, fontSize: 12, color: T.sub_text }}>
                  <code style={{ fontFamily: T.fontMono }}>{t.resolver.pattern}: {ex.trace.pattern}</code>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function ExceptionsPage({ topbarProps, T, t, setActive, setSelectedInvoice }) {
  const [mode] = useAppMode();
  const { data: liveExceptions, loading, error, refetch } = useExceptions();
  const { push: pushToast } = useToast();
  const { loading: diagnosing, run: runDiagnose } = useLoadingAction(1100);

  const demoExceptions = [
    { inv: "GIS-2026-0008", buyer: "National Cement Company", buyerAr: "الشركة الوطنية للإسمنت", rule: "SB-AE-007", desc: "Currency must be AED for B2B domestic supply", sev: "fail",
      trace: { plain: "Invoice currency is USD but buyer is UAE TRN-registered. B2B domestic supply must invoice in AED per SB-AE-007. Correct the currency field in SAP and re-sync.", pattern: "FOREIGN_CCY_DOMESTIC_B2B", confidence: 91, tier: "deterministic", latency: "12ms", suggestion: "In SAP: change currency field from USD to AED. Converted amount: AED 220,350.00 at CBUAE rate 3.6725", reasoning: ["1. Buyer TRN starts with 100 (UAE)", "2. Seller is UAE-registered", "3. AED required per SB-AE-007", "4. Apply CBUAE rate for invoice date"] } },
    { inv: "GIS-2026-0004", buyer: "ADNOC Distribution", buyerAr: "توزيع أدنوك", rule: "IBR-CO-15", desc: "Buyer TRN format — 15 digits, prefix 100", sev: "fail",
      trace: { plain: "Buyer TRN '10087654321009' is 14 digits — UAE TRN must be exactly 15. Likely a field-length mismatch in SAP B1 Business Partner UDF. Correct in SAP and re-sync.", pattern: "TRN_TRUNCATION_TRAILING", confidence: 94, tier: "deterministic", latency: "32ms", suggestion: "In SAP B1 Business Partner master: update TRN field from '10087654321009' to '100876543210009'", reasoning: ["1. Length: 14 chars, expected 15", "2. Prefix: starts with '100' (valid)", "3. Pattern: TRN_TRUNCATION_TRAILING", "4. High confidence — common SAP B1 issue"] } },
    { inv: "GIS-2026-0005", buyer: "RAK Ceramics PJSC", buyerAr: "رأس الخيمة للسيراميك", rule: "IBR-CO-15", desc: "Buyer TRN missing entirely", sev: "warn",
      trace: { plain: "Buyer TRN field is empty. RAK Ceramics has TRN '100123456780009' in your vendor master — likely a failed lookup during invoice generation. Correct in SAP and re-sync.", pattern: "TRN_MISSING_KNOWN_VENDOR", confidence: 88, tier: "deterministic+lookup", latency: "47ms", suggestion: "In SAP: update the Buyer TRN field to '100123456780009' (from your vendor master). Then re-sync.", reasoning: ["1. TRN field empty", "2. Buyer name match in Vendors", "3. Verified TRN on vendor record", "4. Source ERP correction required — vendor master has correct TRN"] } },
  ];

  // In live mode, adapt backend exceptions to the demo card shape.
  // We can't synthesize a believable AI trace from backend data alone, so we
  // generate a minimal one based on the exception_type the backend returns.
  const exceptions = (mode === "live" && liveExceptions && liveExceptions.length > 0)
    ? liveExceptions.map(e => ({
        inv: e.invoiceNum,
        invoiceId: e.id,
        buyer: e.buyer || "—",
        buyerAr: e.buyerAr || "",
        rule: e.type || "EXCEPTION",
        desc: e.type ? `${e.type} — ${e.priority || "MEDIUM"} priority` : "Validation failed",
        sev: e.priority === "CRITICAL" || e.priority === "HIGH" ? "fail" : "warn",
        trace: {
          plain: `Backend reports a ${e.type || "validation"} exception. AI resolver tier: ${e.confidence ? "deterministic" : "human review required"}.`,
          pattern: e.type || "UNKNOWN",
          confidence: e.confidence ? Math.round(e.confidence * 100) : 0,
          tier: e.confidence && e.confidence > 0.7 ? "deterministic" : "llm",
          latency: "—",
          suggestion: "Review on detail page",
          reasoning: [`1. Exception type: ${e.type || "n/a"}`, `2. Priority: ${e.priority || "n/a"}`, `3. Status: ${e.status || "PENDING"}`, "4. Click invoice to drill in"]
        },
      }))
    : demoExceptions;
  return (
    <div className="flex-1 overflow-y-auto" style={{ background: T.bg, fontFamily: T.fontUI, direction: t.dir }}>
      <Topbar T={T} t={t} {...(topbarProps||{})} title={t.nav.exceptions} subtitle={`3 ${t.openItems} · 247 ${t.dir === "rtl" ? "فاتورة" : "invoices"}`}
        actions={<Btn T={T} icon={diagnosing ? RefreshCw : Sparkles} disabled={diagnosing}
          onClick={() => runDiagnose(async () => pushToast({
            kind: "success",
            title: t.dir === "rtl" ? "تم التشخيص" : "All 3 diagnosed in 47ms",
            body: t.dir === "rtl"
              ? "٣ من ٣ بالمحرك الحتمي · ٠ احتاج LLM · الإصلاحات مُعادة إلى ERP المصدر"
              : "3 of 3 resolved by deterministic engine · 0 needed LLM · Fix instructions pushed back to source ERP. No data modified in Aarama."
          }))}>{diagnosing ? (t.dir === "rtl" ? "جاري التشخيص…" : "Diagnosing…") : t.actions.applyAll}</Btn>} />
      <div className="p-6 space-y-4">

        {/* WHY THIS MATTERS */}
        <WhyThisMatters
          T={T}
          title={t.dir === "rtl" ? "لماذا تهم الاستثناءات" : "Why exceptions matter"}
          lead={t.dir === "rtl"
            ? "كل استثناء هو إيراد مفقود أو غرامة قادمة. الفائدة الفعلية من Aarama ليست المنع — بل تشخيصه الفوري وإعادته إلى ERP المصدر للإصلاح."
            : "Every exception is either revenue stuck or a fine in your future. The real value of Aarama isn't catching the failure — it's diagnosing it instantly and routing the fix back to the source ERP."}
          bullets={[
            { for: t.dir === "rtl" ? "للAP" : "For AP clerk", reason: t.dir === "rtl" ? "كل استثناء يأتي مع تشخيص جاهز — الحقل الفعلي في SAP الذي يجب إصلاحه، القيمة الصحيحة المتوقعة. لا تخمين." : "Each exception comes with a ready diagnosis — the exact SAP field to fix, the correct value expected. No detective work." },
            { for: t.dir === "rtl" ? "لمدير الفريق" : "For team lead", reason: t.dir === "rtl" ? "60٪ تُحل حتمياً في أقل من 50 مللي ثانية. 40٪ تستخدم LLM مع حواجز حماية صريحة. لا يوجد قرار غامض." : "60% resolve deterministically in <50ms. 40% use the LLM with explicit guardrails. No black box — every decision is traceable to a rule ID or a confidence score." },
            { for: t.dir === "rtl" ? "لFTA" : "For FTA audit", reason: t.dir === "rtl" ? "Aarama لا يعدل أي فاتورة. الإصلاحات تحدث في ERP المصدر — مما يبقي سجل التدقيق الخاص بك يعكس مصدر الحقيقة الفعلي." : "Aarama never modifies an invoice. Corrections happen at the source — so your audit trail reflects what actually happened in your ERP, not in our system." },
          ]}
        />

        {/* Status strip — operator language, not engineering metrics */}
        <div style={{ display: "grid", gap: 12, gridTemplateColumns: "repeat(3, 1fr)" }}>
          {[
            { label: t.dir === "rtl" ? "محجوبة" : "Blocked",          v: String(exceptions.length), sub: t.dir === "rtl" ? "تحتاج إصلاحاً قبل الإرسال" : "need fix before submission", color: "#DC2626" },
            { label: t.dir === "rtl" ? "مشخّصة تلقائياً" : "Auto-diagnosed", v: "91%",   sub: t.dir === "rtl" ? "السبب معروف — صحح في ERP" : "root cause known — fix in ERP",   color: T.accent  },
            { label: t.dir === "rtl" ? "وقت الاستجابة" : "Response time",    v: "<1s",   sub: t.dir === "rtl" ? "لكل فاتورة في المتوسط" : "per invoice on average",               color: T.text    },
          ].map((s, i) => (
            <div key={i} style={{ padding: "14px 16px", background: T.surface, border: `1px solid ${T.border}`, borderRadius: T.rMd }}>
              <div style={{ fontSize: 11, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.1em", color: T.sub_text, marginBottom: 6 }}>{s.label}</div>
              <div style={{ fontSize: 26, fontWeight: 700, color: s.color, letterSpacing: "-0.03em", lineHeight: 1, marginBottom: 4 }}>{s.v}</div>
              <div style={{ fontSize: 12, color: T.sub_text }}>{s.sub}</div>
            </div>
          ))}
        </div>
        <div id="tour-exceptions-cards-grid" className="space-y-3">
          {exceptions.map((ex, i) => <ExceptionCard key={ex.invoiceId || ex.id || i} T={T} t={t} ex={ex} setSelectedInvoice={setSelectedInvoice} setActive={setActive} onResolved={refetch} />)}
        </div>
      </div>
    </div>
  );
}
// ─── CFO INTELLIGENCE ────────────────────────────────────────────────────────
function CFOIntelligence({ topbarProps, T, t, isMobile, isTablet }) {
  const total = VAT_AT_RISK.reduce((s, v) => s + v.amount, 0);
  const colorMap = { pass: T.accent, info: "#1F3A6B", warn: "#8A5A00", fail: "#A52B2B" };
  const { push: pushToast } = useToast();
  const { loading: exporting, run: runExport } = useLoadingAction(900);
  return (
    <div className="flex-1 overflow-y-auto" style={{ background: T.bg, fontFamily: T.fontUI, direction: t.dir }}>
      <Topbar T={T} t={t} {...(topbarProps||{})} title={t.nav.cfo} subtitle={t.dir === "rtl" ? "استرداد ضريبة المدخلات · توقعات التدفق النقدي · درجة قابلية التدقيق" : "Input VAT recovery · cash inflow forecast · audit-defensibility position"}
        actions={<Btn id="tour-cfo-export-brief-btn" T={T} kind="secondary" icon={exporting ? RefreshCw : Download} disabled={exporting} onClick={() => runExport(async () => pushToast({ kind: "success", title: t.dir === "rtl" ? "تم تصدير التقرير" : "Brief generated", body: t.dir === "rtl" ? "AED_47K_VAT_at_risk_Mar26.pdf · 247 فاتورة · 4 موردين" : "AED_47K_VAT_at_risk_Mar26.pdf · 247 invoices · 4 vendors flagged. Saved to ~/Downloads (demo)." }))}>{exporting ? (t.dir === "rtl" ? "جاري الإنشاء…" : "Generating…") : t.actions.exportBrief}</Btn>} />
      <div style={{ padding: "16px 20px 20px", display: "flex", flexDirection: "column", gap: 16 }}>

        {/* WHY THIS MATTERS */}
        <WhyThisMatters
          id="tour-cfo-unique-badge"
          T={T}
          title={t.dir === "rtl" ? "لماذا تهم ذكاء CFO" : "Why CFO Intelligence matters"}
          lead={t.dir === "rtl"
            ? "الامتثال يحميك من الغرامات. هذه الصفحة تجد المال الذي لا تطالب به الشركة من FTA. كل رقم مستخرج من فواتيرك الفعلية، لا من معايير معايرة."
            : "Compliance protects you from fines. This page finds money your company is leaving with the FTA. Every figure is from your own invoice flow — not industry benchmarks."}
          bullets={[
            { for: t.dir === "rtl" ? "للCFO" : "For the CFO", reason: t.dir === "rtl" ? "AED 47.2K استرداد ضريبة المدخلات قابل للمطالبة بمجرد إصلاح TRN للبائع لدى 4 موردين. المال موجود — فقط محجوب وراء أخطاء البيانات." : "AED 47.2K input VAT is reclaimable as soon as 4 vendor invoices are TRN-corrected. The money exists — it's blocked behind data errors." },
            { for: t.dir === "rtl" ? "للمراقب المالي" : "For the controller", reason: t.dir === "rtl" ? "توقعات التدفق النقدي مرتبطة بتسليم Peppol المؤكد — وليس بتواريخ الاستحقاق التي تنزلق. تنبؤ يستند إلى الواقع." : "Cash inflow forecast is anchored to confirmed Peppol delivery — not slipping due dates. A forecast you can plan against." },
            { for: t.dir === "rtl" ? "للمدقق الخارجي" : "For external auditor", reason: t.dir === "rtl" ? "درجة قابلية التدقيق تظهر بسرعة موقفك إذا وصل تدقيق FTA غداً. أي عنصر مفتوح، تخفي عمراً، توقيع مفقود — مرئي قبل أن يصبح مشكلة." : "The audit-defensibility score shows exactly where you'd stand if an FTA audit landed tomorrow. Any open item, aging exception, or missing signature — visible before it becomes a problem." },
          ]}
          cta={t.dir === "rtl"
            ? "هذه القدرات الفريدة في المنتج — لا يقدمها أي بائع امتثال آخر في السوق."
            : "Input VAT recovery + audit-defensibility scoring is unique to Aarama. No other UAE compliance vendor combines these two."}
        />

        {/* HERO STRIP — asymmetric, not uniform cards */}
        <div style={{ display: "grid", gridTemplateColumns: isMobile ? "1fr" : "1fr 300px", gap: 12, alignItems: "start" }}>
          {/* Primary hero — Input VAT at risk */}
          <Card id="tour-cfo-vat-risk-card" T={T} className="p-6" style={{ background: T.surface, position: "relative", borderLeft: `3px solid ${T.accent}` }}>
            <div style={{ display: "flex", alignItems: "flex-start", justifyContent: "space-between", marginBottom: 16 }}>
              <div>
                <div style={{ fontSize: 11, fontWeight: 600, color: T.sub_text, letterSpacing: "0.12em", textTransform: "uppercase", marginBottom: 6 }}>
                  {t.dir === "rtl" ? "ضريبة مدخلات معرضة للخطر" : "Input VAT at risk"}
                </div>
                <div style={{ fontSize: 36, fontWeight: 700, letterSpacing: "-0.03em", color: T.accent, fontFamily: T.fontUI, lineHeight: 1, marginBottom: 4 }}>
                  {fmtC(total)}
                </div>
                <div style={{ fontSize: 13, color: T.sub_text }}>
                  {t.dir === "rtl" ? "قابل للاسترداد بالكامل · 4 موردين" : "All recoverable · 4 vendors · resolution paths staged"}
                </div>
              </div>
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <Provenance T={T}
                  source="VAT_AT_RISK aggregation across vendor invoices"
                  field="SUM(invoice.vat_amount) WHERE state='EXCEPTION' AND vat_recoverable=true"
                  raw="AED 47,234.12 across 4 vendors · 6 invoices · 0 fabricated"
                  syncedAt="Live · recomputed on each exception change"
                  note="Calculated from invoices currently in exception state where input VAT would be reclaimable under FTA rules. No industry benchmarks — your actual data only.">
                  <span id="tour-cfo-vat-risk-provenance" style={{ display: "inline-flex", alignItems: "center", justifyContent: "center", width: 18, height: 18, borderRadius: 999, background: T.bg, border: `1px solid ${T.border}`, color: T.sub_text, fontSize: 11, fontWeight: 600, cursor: "help" }}>i</span>
                </Provenance>
              </div>
            </div>
            {/* Vendor mini-bars */}
            <div id="tour-cfo-vendor-bars" style={{ display: "flex", flexDirection: "column", gap: 6 }}>
              {VAT_AT_RISK.slice(0, 3).map((v, i) => (
                <div key={i} style={{ display: "flex", alignItems: "center", gap: 10 }}>
                  <div style={{ width: 90, fontSize: 11, color: T.sub_text, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{v.vendor.split(' ')[0]}</div>
                  <div style={{ flex: 1, height: 4, background: T.border, borderRadius: 999, overflow: "hidden" }}>
                    <div style={{ height: "100%", width: `${(v.amount / total) * 100}%`, background: T.accent, borderRadius: 999 }} />
                  </div>
                  <div style={{ fontSize: 11, fontWeight: 600, color: T.text, fontFamily: T.fontMono, minWidth: 64, textAlign: "right" }}>
                    {t.dir === "rtl" ? `درهم ${v.amount.toLocaleString()}` : `AED ${v.amount.toLocaleString()}`}
                  </div>
                </div>
              ))}
            </div>
            <div style={{ marginTop: 12, fontSize: 11, fontWeight: 600, color: T.accent, fontStyle: "italic" }}>
              {t.dir === "rtl" ? "حصري لـ Aarama · لا يوفره أي منافس آخر في الإمارات" : "Unique to Aarama · no UAE competitor offers this"}
            </div>
          </Card>

          {/* Secondary metrics — compact stacked */}
          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            <Card id="tour-cfo-cash-forecast-card" T={T} className="px-4 py-3">
              <div style={{ fontSize: 10, fontWeight: 600, color: T.sub_text, letterSpacing: "0.12em", textTransform: "uppercase", marginBottom: 4 }}>
                {t.dir === "rtl" ? "توقعات التدفق" : "Cash inflow forecast"}
              </div>
              <div style={{ fontSize: 20, fontWeight: 700, color: T.text, letterSpacing: "-0.02em", fontFamily: T.fontUI }}>AED 2.13M</div>
              <div style={{ fontSize: 11, color: T.sub_text, marginTop: 2 }}>{t.dir === "rtl" ? "6 أسابيع · مؤكد Peppol" : "6 weeks · Peppol-confirmed"}</div>
            </Card>
            <Card id="tour-cfo-audit-defensibility-card" T={T} className="px-4 py-3">
              <div style={{ fontSize: 10, fontWeight: 600, color: T.sub_text, letterSpacing: "0.12em", textTransform: "uppercase", marginBottom: 4 }}>
                {t.dir === "rtl" ? "قابلية التدقيق" : "Audit defensibility"}
              </div>
              <div style={{ display: "flex", alignItems: "baseline", gap: 6 }}>
                <span style={{ fontSize: 20, fontWeight: 700, color: T.accent, letterSpacing: "-0.02em", fontFamily: T.fontUI }}>A−</span>
                <span style={{ fontSize: 13, color: T.sub_text }}>92/100</span>
              </div>
              <div style={{ fontSize: 11, color: T.sub_text, marginTop: 2 }}>3 {t.dir === "rtl" ? "عناصر مفتوحة" : "open items · Jan 2027 window"}</div>
            </Card>
          </div>
        </div>

        {/* VAT AT RISK TABLE — table on desktop, cards on mobile */}
        <Card T={T}>
          <div className="px-5 py-3.5 flex items-baseline justify-between" style={{ borderBottom: "1px solid " + T.border }}>
            <div>
              <div className="text-[18px] font-semibold" style={{ color: T.text }}>{t.dir === "rtl" ? "استرداد ضريبة المدخلات — في خطر" : "Input VAT recovery — at risk"}</div>
              <div className="text-[15px]" style={{ color: T.sub_text }}>{fmtC(total)} {t.dir === "rtl" ? "قابل للاسترداد عبر 4 موردين" : "recoverable across 4 vendors"}</div>
            </div>
            <Pill kind="purple">{t.dir === "rtl" ? "حصري لأعرامة" : "UNIQUE TO AARAMA"}</Pill>
          </div>

          {isMobile ? (
            /* Mobile: stack as cards */
            <div style={{ padding: "8px 16px 12px", display: "flex", flexDirection: "column", gap: 10 }}>
              {VAT_AT_RISK.map((v, i) => (
                <div key={i} style={{ padding: "12px 14px", background: T.bg, border: `1px solid ${T.border}`, borderRadius: T.rMd }}>
                  <div style={{ display: "flex", alignItems: "baseline", justifyContent: "space-between", marginBottom: 4 }}>
                    <span style={{ fontSize: 14, fontWeight: 600, color: T.text }}>{v.vendor}</span>
                    <span style={{ fontSize: 14, fontWeight: 700, color: T.accent, fontFamily: T.fontMono }}>{v.amount.toLocaleString("en-US")}</span>
                  </div>
                  <div style={{ fontSize: 12, color: T.sub_text, marginBottom: 4 }}>{v.reason}</div>
                  <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
                    <div style={{ fontSize: 12, color: T.text, display: "flex", alignItems: "center", gap: 4 }}>
                      <CornerDownRight size={11} style={{ color: T.accent }} strokeWidth={2.25} />{v.action}
                    </div>
                    <span style={{ fontSize: 12, fontWeight: 600, color: v.days < 7 ? "#A52B2B" : v.days < 14 ? "#8A5A00" : T.sub_text }}>{v.days}d</span>
                  </div>
                </div>
              ))}
              <div style={{ padding: "10px 14px", background: T.accentSoft, borderRadius: T.rMd, display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <span style={{ fontSize: 13, fontWeight: 600, color: T.text }}>{t.dir === "rtl" ? "الإجمالي القابل للاسترداد" : "Total recoverable"}</span>
                <span style={{ fontSize: 15, fontWeight: 700, color: T.accent, fontFamily: T.fontMono }}>{total.toLocaleString("en-US")}</span>
              </div>
            </div>
          ) : (
            /* Desktop: full table */
            <table className="w-full">
              <thead>
                <tr style={{ background: T.bg, borderBottom: "1px solid " + T.border }}>
                  {[t.dir === "rtl" ? "المورد" : "Vendor", t.dir === "rtl" ? "المبلغ (AED)" : "At risk (AED)", t.dir === "rtl" ? "السبب" : "Reason", t.dir === "rtl" ? "مسار الحل" : "Resolution path", t.dir === "rtl" ? "الأيام" : "Days"].map((h, i) => (
                    <th key={i} className="text-left px-5 py-2.5 text-[11px] uppercase font-bold" style={{ color: T.sub_text, letterSpacing: "0.14em" }}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {VAT_AT_RISK.map((v, i) => (
                  <tr key={i} style={{ borderBottom: i < VAT_AT_RISK.length - 1 ? "1px solid " + T.border : "none" }}>
                    <td className="px-5 py-3">
                      <div className="text-[15px] font-medium" style={{ color: T.text }}>{v.vendor}</div>
                      <div className="text-[15px]" style={{ color: T.sub_text, fontFamily: T.fontAr, direction: "rtl" }}>{v.vendorAr}</div>
                    </td>
                    <td className="px-5 py-3 text-[15px] font-semibold tabular-nums" style={{ color: T.accent, fontFamily: T.fontMono }}>{v.amount.toLocaleString("en-US")}</td>
                    <td className="px-5 py-3 text-[15px]" style={{ color: T.sub_text }}>{v.reason}</td>
                    <td className="px-5 py-3 text-[15px]" style={{ color: T.text }}><span className="flex items-center gap-1.5"><CornerDownRight size={11} style={{ color: T.accent }} strokeWidth={2.25} />{v.action}</span></td>
                    <td className="px-5 py-3 text-[15px] tabular-nums" style={{ color: v.days < 7 ? "#A52B2B" : v.days < 14 ? "#8A5A00" : T.sub_text }}>{v.days}d</td>
                  </tr>
                ))}
                <tr style={{ background: T.accentSoft }}>
                  <td className="px-5 py-3 text-[15px] font-semibold" style={{ color: T.text }}>{t.dir === "rtl" ? "الإجمالي القابل للاسترداد" : "Total recoverable"}</td>
                  <td className="px-5 py-3 text-[15px] font-semibold tabular-nums" style={{ color: T.accent, fontFamily: T.fontMono }}>{total.toLocaleString("en-US")}</td>
                  <td colSpan="3" className="px-5 py-3 text-[15px]" style={{ color: T.sub_text }}>{t.dir === "rtl" ? "تأثير معدل الضريبة الفعلي المقدر: −0.84% على التزامات الربع الأول" : "Estimated effective tax rate impact: −0.84% on Q1 obligations"}</td>
                </tr>
              </tbody>
            </table>
          )}
        </Card>

        <div className="grid gap-5" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(260px,1fr))" }}>
          <Card T={T} className="p-5">
            <div className="flex items-baseline justify-between mb-4">
              <div>
                <div className="text-[18px] font-semibold" style={{ color: T.text, fontFamily: T.fontDisplay, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>{t.dir === "rtl" ? "التدفق النقدي — مرتبط بـ Peppol" : "Cash inflow — Peppol-tied"}</div>
                <div className="text-[15px]" style={{ color: T.sub_text }}>{t.dir === "rtl" ? "توقعات حسب ثقة التسليم" : "Forecast by ASP delivery confidence"}</div>
              </div>
              <div className="flex items-center gap-3 text-[15px]" style={{ color: T.sub_text }}>
                <span className="flex items-center gap-1"><span style={{ width: 8, height: 8, background: T.accent, borderRadius: 2, display: "inline-block" }} />{t.dir === "rtl" ? "مؤكد" : "Confirmed"}</span>
                <span className="flex items-center gap-1"><span style={{ width: 8, height: 8, background: "#EBC36F", borderRadius: 2, display: "inline-block" }} />{t.dir === "rtl" ? "في خطر" : "At risk"}</span>
              </div>
            </div>
            <ResponsiveContainer width="100%" height={200}>
              <BarChart data={CASH_FLOW} margin={{ top: 5, right: 5, left: -10, bottom: 0 }}>
                <CartesianGrid strokeDasharray="2 4" stroke={T.border} vertical={false} />
                <XAxis dataKey="week" tick={{ fill: T.sub_text, fontSize: 14 }} axisLine={false} tickLine={false} />
                <YAxis tick={{ fill: T.sub_text, fontSize: 14 }} axisLine={false} tickLine={false} tickFormatter={v => v + "K"} />
                <RTooltip contentStyle={{ background: T.surface, border: "1px solid " + T.border, borderRadius: T.rMd, fontSize: 24 }} formatter={v => "AED " + v + "K"} />
                <Bar dataKey="expected" stackId="a" fill={T.accent} />
                <Bar dataKey="atRisk" stackId="a" fill="#EBC36F" />
              </BarChart>
            </ResponsiveContainer>
          </Card>
          <Card id="tour-cfo-timeline-card" T={T} className="p-5">
            <div className="flex items-baseline justify-between mb-3">
              <div>
                <div className="text-[18px] font-semibold mb-1" style={{ color: T.text, fontFamily: T.fontDisplay }}>{t.dir === "rtl" ? "جاهزية Peppol للأطراف المقابلة" : "Counterparty Peppol readiness"}</div>
                <div className="text-[15px]" style={{ color: T.sub_text }}>70 {t.dir === "rtl" ? "مشترين · غير المتصلين يفقدون حق استرداد ضريبة المدخلات بعد يناير 2027" : "buyers · unconnected buyers lose input VAT recovery from January 2027"}</div>
              </div>
              <Pill kind="warn">14 {t.dir === "rtl" ? "تحتاج مراسلة" : "need outreach"}</Pill>
            </div>
            <div className="space-y-2 mb-3">
              {COUNTERPARTIES.map((c, i) => {
                const total2 = COUNTERPARTIES.reduce((s, x) => s + x.count, 0);
                const needsAction = c.color === "warn" || c.color === "fail";
                return (
                  <div key={i} className="flex items-center gap-3 p-2.5" style={{ background: needsAction ? (c.color === "fail" ? "#FEF2F2" : "#FFFBEB") : T.bg, borderRadius: T.rSm, border: `1px solid ${needsAction ? (c.color === "fail" ? "#FECACA" : "#FDE68A") : T.border}` }}>
                    <div className="w-2 h-2 flex-shrink-0" style={{ borderRadius: 999, background: colorMap[c.color] }} />
                    <div className="flex-1 min-w-0">
                      <div className="text-[15px] font-medium" style={{ color: T.text }}>{t.dir === "rtl" ? c.tierAr : c.tier}</div>
                      {c.tier === "TRN unverified" && <div className="text-[15px]" style={{ color: "#8A5A00" }}>{t.dir === "rtl" ? "الفواتير ستُرفض على Peppol" : "Invoices will be rejected on Peppol"}</div>}
                      {c.tier === "Not yet onboarded" && <div className="text-[15px]" style={{ color: "#A52B2B" }}>{t.dir === "rtl" ? "التسليم مستحيل حتى يتصلوا" : "Delivery impossible until they onboard"}</div>}
                    </div>
                    <div className="text-[18px] font-semibold tabular-nums flex-shrink-0" style={{ color: T.text, fontFamily: T.fontDisplay }}>{c.count}</div>
                    {needsAction && (
                      <button className="flex-shrink-0 px-2 py-1 text-[18px] font-semibold" style={{ background: T.accent, color: "#fff", borderRadius: T.rBtn }}>
                        {t.dir === "rtl" ? "قالب" : "Template"}
                      </button>
                    )}
                  </div>
                );
              })}
            </div>
            <div className="pt-2.5 border-t text-[15px]" style={{ borderColor: T.border, color: T.accent }}>
              {t.dir === "rtl" ? "قوالب المراسلة مُعدَّة وفق المادة 11 من القرار الوزاري 243/2025" : "Outreach templates pre-drafted per Article 11, Ministerial Decision 243/2025"}
            </div>
          </Card>
        </div>

        {/* AUDIT DEFENSIBILITY */}
        <Card id="tour-cfo-trend-card" T={T} className="p-5">
          <div className="flex items-baseline justify-between mb-4">
            <div>
              <div className="text-[18px] font-semibold" style={{ color: T.text, fontFamily: T.fontDisplay }}>{t.dir === "rtl" ? "توزيع درجات قابلية التدقيق" : "Audit-defensibility — invoice distribution"}</div>
              <div className="text-[15px]" style={{ color: T.sub_text }}>{t.dir === "rtl" ? "تقييم استباقي للنافذة الناعمة يناير–يونيو 2027" : "Pre-emptive scoring for the FTA's Jan–Jun 2027 soft window"}</div>
            </div>
            <Pill kind="purple">{t.dir === "rtl" ? "حصري لأعرامة" : "UNIQUE TO AARAMA"}</Pill>
          </div>
          <div className="grid gap-3" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(140px,1fr))" }}>
            {[{ tier: "A+", count: 142, desc: t.dir === "rtl" ? "مثالي" : "Exemplary", color: T.accent }, { tier: "A", count: 87, desc: t.dir === "rtl" ? "قوي" : "Strong", color: T.accent }, { tier: "B", count: 15, desc: t.dir === "rtl" ? "مقبول" : "Acceptable", color: "#1F3A6B" }, { tier: "C", count: 3, desc: t.dir === "rtl" ? "مراجعة" : "Review", color: "#8A5A00" }, { tier: "D", count: 0, desc: t.dir === "rtl" ? "إصلاح" : "Remediate", color: "#A52B2B" }].map((g, i) => (
              <div key={i} className="p-4" style={{ background: T.bg, border: "1px solid " + T.border, borderRadius: T.rMd }}>
                <div className="text-[11px] uppercase font-bold mb-1" style={{ color: T.sub_text, letterSpacing: "0.14em" }}>{g.desc}</div>
                <div className="flex items-baseline gap-2">
                  <span className="font-semibold tabular-nums" style={{ fontSize: 26, color: g.color, fontFamily: T.fontDisplay }}>{g.tier}</span>
                  <span className="text-[15px] tabular-nums font-semibold" style={{ color: T.text }}>{g.count}</span>
                </div>
                <div className="text-[15px] mt-1 tabular-nums" style={{ color: T.sub_text }}>{((g.count / 247) * 100).toFixed(1)}%</div>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
// ERP SETUP WIZARD — 6 steps showing HOW a customer connects a new ERP
// This is the answer to "how does the mapping get set up in the first place".
// Real customer journey: pick ERP → authenticate → discover schema →
// auto-map fields → test sync → activate.
// ═══════════════════════════════════════════════════════════════════════════
function ERPSetupWizard({ T, t, onClose, onComplete }) {
  const [step, setStep] = useState(1);
  const [picked, setPicked] = useState(null);
  const [creds, setCreds] = useState({});
  const [discovered, setDiscovered] = useState(null);
  const [mappings, setMappings] = useState(null);
  const [syncResult, setSyncResult] = useState(null);
  const { push: pushToast } = useToast();

  const orchestrator = typeof window !== "undefined" ? window.__demoOrchestrator : null;
  const isTourActive = orchestrator?.running;
  const activeJourney = orchestrator?.railProps?.journey?.id;
  const stepIndex = orchestrator?.railProps?.stepIndex;

  useEffect(() => {
    if (isTourActive && activeJourney === "connect-erp") {
      if (stepIndex === 3) {
        setStep(1);
        setPicked(ERPS.find(e => e.id === "sap_b1"));
      } else if (stepIndex === 4) {
        setStep(2);
        setPicked(ERPS.find(e => e.id === "sap_b1"));
        setCreds({ host: "gulfind-sap.cloud.sap" });
      } else if (stepIndex === 5) {
        setStep(3);
        setPicked(ERPS.find(e => e.id === "sap_b1"));
      } else if (stepIndex === 6) {
        setStep(4);
        setPicked(ERPS.find(e => e.id === "sap_b1"));
      } else if (stepIndex === 7) {
        setStep(5);
        setPicked(ERPS.find(e => e.id === "sap_b1"));
      } else if (stepIndex === 8) {
        setStep(6);
        setPicked(ERPS.find(e => e.id === "sap_b1"));
      }
    }
  }, [isTourActive, activeJourney, stepIndex]);

  // Step 3: Schema discovery animation
  useEffect(() => {
    if (step !== 3 || !picked) return;
    setDiscovered({ tablesFound: 0, fieldsFound: 0, phase: "scanning" });
    const tableTarget = { sap_b1: 247, tally: 89, zoho: 142, xero: 167, qb: 184 }[picked.id] || 200;
    const fieldTarget = { sap_b1: 8463, tally: 3210, zoho: 4892, xero: 5734, qb: 6128 }[picked.id] || 5000;
    let f = 0;
    const id = setInterval(() => {
      f += 0.08;
      if (f >= 1) {
        clearInterval(id);
        setDiscovered({ tablesFound: tableTarget, fieldsFound: fieldTarget, phase: "complete" });
      } else {
        setDiscovered({ tablesFound: Math.round(tableTarget * f), fieldsFound: Math.round(fieldTarget * f), phase: "scanning" });
      }
    }, 80);
    return () => clearInterval(id);
  }, [step, picked]);

  // Step 4: Auto-mapping animation
  useEffect(() => {
    if (step !== 4 || !picked) return;
    setMappings({ phase: "matching", autoMapped: 0, needReview: 0 });
    const erpMapping = SCHEMA_MAPPINGS[picked.id];
    const total = erpMapping ? erpMapping.rows.length : 14;
    const auto = total - 3;
    const review = 3;
    let f = 0;
    const id = setInterval(() => {
      f += 0.06;
      if (f >= 1) {
        clearInterval(id);
        setMappings({ phase: "complete", autoMapped: auto, needReview: review });
      } else {
        setMappings({ phase: "matching", autoMapped: Math.round(auto * f), needReview: Math.round(review * f) });
      }
    }, 90);
    return () => clearInterval(id);
  }, [step, picked]);

  // Step 5: Test sync animation
  useEffect(() => {
    if (step !== 5) return;
    setSyncResult({ phase: "running", pulled: 0, pass: 0, fix: 0 });
    let i = 0;
    const id = setInterval(() => {
      i++;
      if (i >= 10) {
        clearInterval(id);
        setSyncResult({ phase: "complete", pulled: 10, pass: 8, fix: 2 });
      } else {
        const passCount = Math.min(Math.floor(i * 0.8), 8);
        const fixCount = i - passCount;
        setSyncResult({ phase: "running", pulled: i, pass: passCount, fix: fixCount });
      }
    }, 350);
    return () => clearInterval(id);
  }, [step]);

  const steps = [
    { num: 1, label: t.dir === "rtl" ? "اختر ERP" : "Choose ERP" },
    { num: 2, label: t.dir === "rtl" ? "المصادقة" : "Authenticate" },
    { num: 3, label: t.dir === "rtl" ? "اكتشاف المخطط" : "Discover schema" },
    { num: 4, label: t.dir === "rtl" ? "التعيين التلقائي" : "Auto-map fields" },
    { num: 5, label: t.dir === "rtl" ? "اختبار المزامنة" : "Test sync" },
    { num: 6, label: t.dir === "rtl" ? "التفعيل" : "Go live" },
  ];

  const canAdvance = () => {
    if (step === 1) return !!picked;
    if (step === 2) return picked && (picked.id === "sap_b1" || picked.id === "tally" ? !!(creds.host) : creds.oauthOk);
    if (step === 3) return discovered?.phase === "complete";
    if (step === 4) return mappings?.phase === "complete";
    if (step === 5) return syncResult?.phase === "complete";
    return false;
  };

  const advance = () => {
    if (step === 6) {
      pushToast({ kind: "success", title: t.dir === "rtl" ? "تم التفعيل" : "Connector activated", body: `${picked.name} ${t.dir === "rtl" ? "متصل · سيتم سحب الفواتير كل 5 دقائق" : "is connected · invoices will be pulled every 5 minutes"}` });
      onComplete?.(picked.id);
      onClose();
    } else {
      setStep(step + 1);
    }
  };

  return (
    <div onClick={onClose} style={{ position: "fixed", inset: 0, zIndex: 9500, background: "rgba(0,0,0,0.55)", display: "flex", alignItems: "center", justifyContent: "center", padding: 20, backdropFilter: "blur(2px)" }}>
      <div onClick={e => e.stopPropagation()} style={{ background: T.surface, border: `1px solid ${T.border}`, borderRadius: T.rLg, width: "100%", maxWidth: 880, maxHeight: "90vh", display: "flex", flexDirection: "column", overflow: "hidden", boxShadow: "0 24px 70px rgba(0,0,0,0.35)" }}>

        {/* HEADER */}
        <div style={{ padding: "16px 24px", borderBottom: `1px solid ${T.border}`, display: "flex", alignItems: "center", justifyContent: "space-between" }}>
          <div>
            <div className="text-[16px] font-semibold" style={{ color: T.text }}>
              {t.dir === "rtl" ? "إضافة موصل ERP" : "Connect a new ERP"}
            </div>
            <div className="text-[12px]" style={{ color: T.sub_text }}>
              {t.dir === "rtl" ? `الخطوة ${step} من 6 — ${steps[step-1].label}` : `Step ${step} of 6 — ${steps[step-1].label}`}
            </div>
          </div>
          <button onClick={onClose} style={{ background: "none", border: "none", cursor: "pointer", padding: 4, color: T.sub_text }}>
            <X size={18} strokeWidth={2} />
          </button>
        </div>

        {/* STEPPER */}
        <div style={{ padding: "12px 24px", background: T.bg, borderBottom: `1px solid ${T.border}`, display: "flex", alignItems: "center", gap: 4, overflow: "auto" }}>
          {steps.map((s, i) => (
            <React.Fragment key={s.num}>
              <div style={{ display: "flex", alignItems: "center", gap: 8, flexShrink: 0 }}>
                <div style={{
                  width: 22, height: 22, borderRadius: 999,
                  background: s.num <= step ? T.accent : T.border,
                  color: s.num <= step ? "#fff" : T.sub_text,
                  display: "flex", alignItems: "center", justifyContent: "center",
                  fontSize: 11, fontWeight: 700, fontFamily: T.fontMono,
                }}>
                  {s.num < step ? <Check size={12} strokeWidth={3} /> : s.num}
                </div>
                <span className="text-[12px]" style={{ color: s.num <= step ? T.text : T.sub_text, fontWeight: s.num === step ? 600 : 400, whiteSpace: "nowrap" }}>{s.label}</span>
              </div>
              {i < steps.length - 1 && <div style={{ flex: 1, minWidth: 12, height: 1, background: T.border }} />}
            </React.Fragment>
          ))}
        </div>

        {/* BODY */}
        <div style={{ flex: 1, overflow: "auto", padding: 24 }}>

          {/* STEP 1: Pick ERP */}
          {step === 1 && (
            <div>
              <div className="text-[14px] mb-4" style={{ color: T.sub_text, lineHeight: 1.5 }}>
                {t.dir === "rtl"
                  ? "اختر نظام ERP الذي ترغب في توصيله. سيتعرف Aarama تلقائياً على المخطط."
                  : "Select the ERP you want to connect. Aarama will auto-discover its schema and propose mappings."}
              </div>
              <div className="grid gap-3" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(160px, 1fr))" }}>
                {ERPS.map(e => (
                  <button key={e.id}
                    id={e.id === "sap_b1" ? "tour-wizard-erp-sap_b1" : undefined}
                    onClick={() => setPicked(e)}
                    className="p-4 text-left transition"
                    style={{
                      background: picked?.id === e.id ? T.surface : T.bg,
                      border: "1px solid " + (picked?.id === e.id ? T.accent : T.border),
                      borderRadius: T.rLg,
                      boxShadow: picked?.id === e.id ? "0 0 0 3px " + T.accentSoft : "none",
                      cursor: "pointer",
                    }}>
                    <div className="flex items-center gap-2 mb-2">
                      <div style={{ fontSize: 11, fontWeight: 700, color: T.sub_text, fontFamily: T.fontMono, background: T.bg, border: `1px solid ${T.border}`, borderRadius: T.rSm, padding: "2px 6px", flexShrink: 0 }}>{e.id.toUpperCase().slice(0,3)}</div>
                      {SCHEMA_MAPPINGS[e.id] && (
                        <span className="text-[10px] font-semibold uppercase tracking-wider px-1.5 py-0.5" style={{ color: "#15803D", background: "#F0FDF4", borderRadius: 999 }}>ready</span>
                      )}
                    </div>
                    <div className="text-[14px] font-semibold" style={{ color: T.text }}>{e.name}</div>
                    <div className="text-[12px] mt-0.5" style={{ color: T.sub_text, fontFamily: T.fontMono }}>{e.version}</div>
                    <div className="text-[11px] mt-1" style={{ color: T.sub_text }}>{e.protocol}</div>
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* STEP 2: Authenticate */}
          {step === 2 && picked && (
            <div>
              <div className="text-[14px] mb-4" style={{ color: T.sub_text, lineHeight: 1.5 }}>
                {t.dir === "rtl"
                  ? `قدم بيانات اعتماد ${picked.name}. تُخزن مشفرة باستخدام مفاتيح Azure Key Vault.`
                  : `Provide ${picked.name} credentials. Stored encrypted in Azure Key Vault — never logged, never visible in plaintext.`}
              </div>
              <Card id="tour-wizard-creds-card" T={T} className="p-5">
                <div className="text-[12px] uppercase font-bold mb-3" style={{ color: T.sub_text, letterSpacing: "0.14em" }}>{picked.name} {t.dir === "rtl" ? "بيانات الاعتماد" : "credentials"}</div>
                {(picked.id === "sap_b1" || picked.id === "tally") ? (
                  <div className="grid gap-3" style={{ gridTemplateColumns: "1fr 1fr" }}>
                    <div>
                      <label className="text-[11px] uppercase font-bold" style={{ color: T.sub_text, letterSpacing: "0.1em" }}>{t.dir === "rtl" ? "اسم المضيف" : "Hostname"}</label>
                      <input type="text" value={creds.host || ""} onChange={e => setCreds({ ...creds, host: e.target.value })}
                        placeholder={picked.id === "sap_b1" ? "gulfind-sap.cloud.sap" : "gulfind-acc01.local"}
                        style={{ width: "100%", marginTop: 4, padding: "8px 10px", border: `1px solid ${T.border}`, borderRadius: T.rSm, fontSize: 13, fontFamily: T.fontMono, background: T.bg, color: T.text }} />
                    </div>
                    <div>
                      <label className="text-[11px] uppercase font-bold" style={{ color: T.sub_text, letterSpacing: "0.1em" }}>{picked.id === "sap_b1" ? "Port" : "ODBC port"}</label>
                      <input type="text" defaultValue={picked.id === "sap_b1" ? "443" : "9000"}
                        style={{ width: "100%", marginTop: 4, padding: "8px 10px", border: `1px solid ${T.border}`, borderRadius: T.rSm, fontSize: 13, fontFamily: T.fontMono, background: T.bg, color: T.text }} />
                    </div>
                    <div>
                      <label className="text-[11px] uppercase font-bold" style={{ color: T.sub_text, letterSpacing: "0.1em" }}>{t.dir === "rtl" ? "اسم المستخدم" : "Username"}</label>
                      <input type="text" defaultValue="aarama_connector"
                        style={{ width: "100%", marginTop: 4, padding: "8px 10px", border: `1px solid ${T.border}`, borderRadius: T.rSm, fontSize: 13, fontFamily: T.fontMono, background: T.bg, color: T.text }} />
                    </div>
                    <div>
                      <label className="text-[11px] uppercase font-bold" style={{ color: T.sub_text, letterSpacing: "0.1em" }}>{t.dir === "rtl" ? "كلمة المرور" : "Password"}</label>
                      <input type="password" defaultValue="••••••••••••"
                        style={{ width: "100%", marginTop: 4, padding: "8px 10px", border: `1px solid ${T.border}`, borderRadius: T.rSm, fontSize: 13, fontFamily: T.fontMono, background: T.bg, color: T.text }} />
                    </div>
                    {picked.id === "sap_b1" && (
                      <div style={{ gridColumn: "1 / -1" }}>
                        <label className="text-[11px] uppercase font-bold" style={{ color: T.sub_text, letterSpacing: "0.1em" }}>Company database</label>
                        <input type="text" defaultValue="SBODEMOAE"
                          style={{ width: "100%", marginTop: 4, padding: "8px 10px", border: `1px solid ${T.border}`, borderRadius: T.rSm, fontSize: 13, fontFamily: T.fontMono, background: T.bg, color: T.text }} />
                      </div>
                    )}
                  </div>
                ) : (
                  <div>
                    <div className="text-[13px] mb-3" style={{ color: T.text }}>
                      {t.dir === "rtl"
                        ? `${picked.name} يستخدم OAuth 2.0. ستتم إعادة توجيهك لمنح الوصول.`
                        : `${picked.name} uses OAuth 2.0. You'll be redirected to grant Aarama read-only access to your invoice data.`}
                    </div>
                    <button onClick={() => setCreds({ ...creds, oauthOk: true })}
                      style={{ display: "flex", alignItems: "center", gap: 10, padding: "10px 18px", background: creds.oauthOk ? T.accent : picked.color, color: "#fff", border: "none", borderRadius: T.rMd, fontWeight: 600, fontSize: 14, cursor: "pointer" }}>
                      {creds.oauthOk ? <Check size={16} strokeWidth={2.5} /> : <Link2 size={16} strokeWidth={2} />}
                      {creds.oauthOk
                        ? (t.dir === "rtl" ? "متصل" : `Connected to ${picked.name}`)
                        : (t.dir === "rtl" ? `الاتصال بـ ${picked.name}` : `Connect with ${picked.name}`)}
                    </button>
                  </div>
                )}
                {(picked.id === "sap_b1" || picked.id === "tally") && creds.host && (
                  <div className="mt-4 p-3" style={{ background: "#F0FDF4", border: "1px solid #BBF7D0", borderRadius: T.rSm }}>
                    <div className="flex items-center gap-2 text-[13px]" style={{ color: "#15803D" }}>
                      <Check size={14} strokeWidth={2.5} /> {t.dir === "rtl" ? "تم اختبار الاتصال — كل شيء على ما يرام" : "Connection test passed — handshake OK, credentials valid"}
                    </div>
                  </div>
                )}
              </Card>
            </div>
          )}

          {/* STEP 3: Schema discovery */}
          {step === 3 && picked && discovered && (
            <div>
              <div className="text-[14px] mb-4" style={{ color: T.sub_text, lineHeight: 1.5 }}>
                {t.dir === "rtl"
                  ? `يقوم Aarama بفحص قواعد بيانات ${picked.name} لتحديد الجداول والحقول المتعلقة بالفواتير.`
                  : `Aarama is scanning your ${picked.name} database to discover tables and fields related to invoicing.`}
              </div>
              <Card id="tour-wizard-discovery-card" T={T} className="p-6 text-center">
                <div className="flex items-center justify-center gap-12 mb-4">
                  <div>
                    <div className="text-[32px] font-bold tabular-nums" style={{ color: T.accent, fontFamily: T.fontDisplay }}>{discovered.tablesFound}</div>
                    <div className="text-[12px] uppercase font-semibold" style={{ color: T.sub_text, letterSpacing: "0.12em" }}>{t.dir === "rtl" ? "جداول" : "Tables"}</div>
                  </div>
                  <div>
                    <div className="text-[32px] font-bold tabular-nums" style={{ color: T.accent, fontFamily: T.fontDisplay }}>{discovered.fieldsFound.toLocaleString()}</div>
                    <div className="text-[12px] uppercase font-semibold" style={{ color: T.sub_text, letterSpacing: "0.12em" }}>{t.dir === "rtl" ? "حقول" : "Fields"}</div>
                  </div>
                </div>
                <div className="text-[13px]" style={{ color: T.sub_text }}>
                  {discovered.phase === "scanning"
                    ? <span><RefreshCw size={12} className="inline mr-1.5" style={{ animation: "spin 1s linear infinite" }} /> {t.dir === "rtl" ? "جاري الفحص…" : "Scanning schema…"}</span>
                    : <span style={{ color: "#15803D", fontWeight: 600 }}><Check size={14} className="inline mr-1.5" strokeWidth={2.5} /> {t.dir === "rtl" ? "اكتمل الفحص" : "Discovery complete"}</span>}
                </div>
              </Card>
              {discovered.phase === "complete" && (
                <Card T={T} className="p-4 mt-4">
                  <div className="text-[12px] uppercase font-bold mb-2" style={{ color: T.sub_text, letterSpacing: "0.14em" }}>{t.dir === "rtl" ? "الجداول الرئيسية للفواتير" : "Key invoice tables identified"}</div>
                  <div className="grid gap-2" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(180px, 1fr))" }}>
                    {(picked.id === "sap_b1" ? ["OINV (Invoices)", "INV1 (Invoice Lines)", "OADM (Company info)", "OCRD (Business Partners)"]
                      : picked.id === "tally" ? ["Voucher", "Ledger", "InventoryEntry", "Company.GSTRegNo"]
                      : picked.id === "zoho" ? ["invoices", "contacts", "items", "organization"]
                      : picked.id === "xero" ? ["Invoices", "Contacts", "Items", "Organisation"]
                      : ["Invoice", "Customer", "Item", "CompanyInfo"]).map((tbl, i) => (
                      <div key={i} className="px-3 py-2" style={{ background: T.bg, border: `1px solid ${T.border}`, borderRadius: T.rSm, fontSize: 12, fontFamily: T.fontMono, color: T.text }}>{tbl}</div>
                    ))}
                  </div>
                </Card>
              )}
            </div>
          )}

          {/* STEP 4: Auto-map */}
          {step === 4 && picked && mappings && (
            <div>
              <div className="text-[14px] mb-4" style={{ color: T.sub_text, lineHeight: 1.5 }}>
                {t.dir === "rtl"
                  ? "يقارن Aarama مخطط مصدرك بـ PINT-AE UBL 2.1 ويقترح تعيينات الحقول مع درجات الثقة."
                  : "Aarama matches your source schema against PINT-AE UBL 2.1 and proposes field mappings with confidence scores."}
              </div>
              <div id="tour-wizard-mappings-card" className="grid gap-3 mb-4" style={{ gridTemplateColumns: "1fr 1fr" }}>
                <Card T={T} className="p-4">
                  <div className="text-[11px] uppercase font-bold" style={{ color: T.sub_text, letterSpacing: "0.12em" }}>{t.dir === "rtl" ? "تم تعيينها تلقائياً" : "Auto-mapped"}</div>
                  <div className="text-[28px] font-bold tabular-nums mt-1" style={{ color: "#15803D", fontFamily: T.fontDisplay }}>{mappings.autoMapped}</div>
                  <div className="text-[12px]" style={{ color: T.sub_text }}>{t.dir === "rtl" ? "ثقة عالية (>90%)" : "high confidence (>90%)"}</div>
                </Card>
                <Card T={T} className="p-4">
                  <div className="text-[11px] uppercase font-bold" style={{ color: T.sub_text, letterSpacing: "0.12em" }}>{t.dir === "rtl" ? "تحتاج إلى مراجعة" : "Need your review"}</div>
                  <div className="text-[28px] font-bold tabular-nums mt-1" style={{ color: "#B45309", fontFamily: T.fontDisplay }}>{mappings.needReview}</div>
                  <div className="text-[12px]" style={{ color: T.sub_text }}>{t.dir === "rtl" ? "حقول مخصصة" : "custom fields, ambiguous matches"}</div>
                </Card>
              </div>
              {mappings.phase === "complete" && (
                <Card T={T} className="p-4">
                  <div className="text-[12px] uppercase font-bold mb-3" style={{ color: T.sub_text, letterSpacing: "0.14em" }}>{t.dir === "rtl" ? "أمثلة على التعيينات" : "Example mappings"}</div>
                  <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                    {(SCHEMA_MAPPINGS[picked.id]?.rows || []).slice(0, 3).map((m, i) => (
                      <div key={i} style={{ display: "flex", alignItems: "center", gap: 12, padding: "8px 12px", background: T.bg, borderRadius: T.rSm, border: `1px solid ${T.border}` }}>
                        <code className="text-[12px]" style={{ color: T.text, fontFamily: T.fontMono, flex: 1, minWidth: 0 }}>{m.src}</code>
                        <ArrowRight size={14} style={{ color: T.sub_text, flexShrink: 0 }} />
                        <code className="text-[12px]" style={{ color: T.accent, fontFamily: T.fontMono, flex: 1, minWidth: 0, textAlign: "right" }}>{m.target.split('/').pop()}</code>
                        <span className="text-[10px] font-semibold px-1.5 py-0.5" style={{ background: "#F0FDF4", color: "#15803D", borderRadius: 999, flexShrink: 0 }}>97%</span>
                      </div>
                    ))}
                  </div>
                </Card>
              )}
            </div>
          )}

          {/* STEP 5: Test sync */}
          {step === 5 && picked && syncResult && (
            <div>
              <div className="text-[14px] mb-4" style={{ color: T.sub_text, lineHeight: 1.5 }}>
                {t.dir === "rtl"
                  ? "يقوم Aarama بسحب 10 فواتير عينة لاختبار التعيينات قبل التفعيل المباشر."
                  : "Aarama is pulling 10 sample invoices to test mappings end-to-end before going live."}
              </div>
              <Card id="tour-wizard-test-sync-card" T={T} className="p-6">
                <div className="flex items-center gap-8 mb-4">
                  <div className="flex-1">
                    <div className="text-[11px] uppercase font-bold mb-1" style={{ color: T.sub_text, letterSpacing: "0.12em" }}>{t.dir === "rtl" ? "تم السحب" : "Pulled"}</div>
                    <div className="text-[24px] font-bold tabular-nums" style={{ color: T.text, fontFamily: T.fontDisplay }}>{syncResult.pulled} / 10</div>
                  </div>
                  <div>
                    <div className="text-[11px] uppercase font-bold mb-1" style={{ color: T.sub_text, letterSpacing: "0.12em" }}>{t.dir === "rtl" ? "نجح" : "Pass"}</div>
                    <div className="text-[24px] font-bold tabular-nums" style={{ color: "#15803D", fontFamily: T.fontDisplay }}>{syncResult.pass}</div>
                  </div>
                  <div>
                    <div className="text-[11px] uppercase font-bold mb-1" style={{ color: T.sub_text, letterSpacing: "0.12em" }}>{t.dir === "rtl" ? "بحاجة إلى إصلاح" : "Need fix"}</div>
                    <div className="text-[24px] font-bold tabular-nums" style={{ color: "#B45309", fontFamily: T.fontDisplay }}>{syncResult.fix}</div>
                  </div>
                </div>
                <div style={{ height: 6, background: T.border, borderRadius: 999, overflow: "hidden" }}>
                  <div style={{ height: "100%", width: `${syncResult.pulled * 10}%`, background: T.accent, transition: "width 0.3s" }} />
                </div>
                {syncResult.phase === "complete" && (
                  <div className="mt-4 p-3" style={{ background: "#F0FDF4", border: "1px solid #BBF7D0", borderRadius: T.rSm }}>
                    <div className="text-[13px]" style={{ color: "#15803D", fontWeight: 600 }}>
                      <Check size={14} className="inline mr-1.5" strokeWidth={2.5} /> {t.dir === "rtl" ? "اختبار المزامنة ناجح. التعيينات تعمل من البداية إلى النهاية." : "Test sync successful. Mappings work end-to-end. The 2 fixes needed are reported back to the source ERP — not resolved in Aarama."}
                    </div>
                  </div>
                )}
              </Card>
            </div>
          )}

          {/* STEP 6: Activate */}
          {step === 6 && picked && (
            <div>
              <Card id="tour-wizard-activate-card" T={T} className="p-6 text-center">
                <div className="flex items-center justify-center mb-4" style={{ width: 56, height: 56, margin: "0 auto", background: T.accentSoft, borderRadius: 999 }}>
                  <Check size={28} strokeWidth={2.5} style={{ color: T.accent }} />
                </div>
                <div className="text-[18px] font-semibold mb-2" style={{ color: T.text }}>
                  {t.dir === "rtl" ? `${picked.name} جاهز للتفعيل` : `${picked.name} ready to activate`}
                </div>
                <div className="text-[13px] mb-5" style={{ color: T.sub_text, lineHeight: 1.5, maxWidth: 540, margin: "0 auto" }}>
                  {t.dir === "rtl"
                    ? "بمجرد التفعيل، سيقوم Aarama بسحب الفواتير الجديدة كل 5 دقائق، والتحقق من صحتها مقابل 112 قاعدة PINT-AE، وإرسال تلك التي تجتاز الفحص إلى FTA عبر Peppol."
                    : "Once activated, Aarama will pull new invoices every 5 minutes, validate them against 112 PINT-AE rules, and submit those that pass to the FTA via Peppol. You stay in your ERP — Aarama works invisibly."}
                </div>
                <div className="grid gap-3 text-left" style={{ gridTemplateColumns: "1fr 1fr", maxWidth: 540, margin: "0 auto" }}>
                  <div className="p-3" style={{ background: T.bg, border: `1px solid ${T.border}`, borderRadius: T.rSm }}>
                    <div className="text-[11px] uppercase font-semibold" style={{ color: T.sub_text, letterSpacing: "0.1em" }}>{t.dir === "rtl" ? "تكرار المزامنة" : "Sync frequency"}</div>
                    <div className="text-[13px] font-semibold mt-1" style={{ color: T.text }}>{t.dir === "rtl" ? "كل 5 دقائق" : "Every 5 minutes"}</div>
                  </div>
                  <div className="p-3" style={{ background: T.bg, border: `1px solid ${T.border}`, borderRadius: T.rSm }}>
                    <div className="text-[11px] uppercase font-semibold" style={{ color: T.sub_text, letterSpacing: "0.1em" }}>{t.dir === "rtl" ? "نمط الوصول" : "Access mode"}</div>
                    <div className="text-[13px] font-semibold mt-1" style={{ color: T.text }}>{t.dir === "rtl" ? "قراءة فقط" : "Read-only"}</div>
                  </div>
                </div>
              </Card>
            </div>
          )}
        </div>

        {/* FOOTER */}
        <div style={{ padding: "12px 24px", borderTop: `1px solid ${T.border}`, display: "flex", justifyContent: "space-between", gap: 8, background: T.bg }}>
          <Btn T={T} kind="secondary" onClick={onClose}>{t.dir === "rtl" ? "إلغاء" : "Cancel"}</Btn>
          <div className="flex gap-2">
            {step > 1 && <Btn T={T} kind="secondary" icon={ChevronLeft} onClick={() => setStep(step - 1)}>{t.dir === "rtl" ? "السابق" : "Back"}</Btn>}
            <Btn T={T} icon={step === 6 ? Check : ChevronRight} onClick={advance} disabled={!canAdvance()}>
              {step === 6 ? (t.dir === "rtl" ? "تفعيل الموصل" : "Activate connector") : (t.dir === "rtl" ? "التالي" : "Continue")}
            </Btn>
          </div>
        </div>
      </div>
    </div>
  );
}

// ─── ERP SYNC (streaming + clickthrough) ──────────────────────────────────────
function ERPSync({ topbarProps, T, t, setActive, setSelectedInvoice, onSyncRunning }) {
  const [selectedERP, setSelectedERP] = useState("sap_b1");
  const [running, setRunning] = useState(false);
  const [emitted, setEmitted] = useState([]);
  const [wizardOpen, setWizardOpen] = useState(false);
  const erp = ERPS.find(e => e.id === selectedERP);

  const orchestrator = typeof window !== "undefined" ? window.__demoOrchestrator : null;
  const isTourActive = orchestrator?.running;
  const activeJourney = orchestrator?.railProps?.journey?.id;
  const stepIndex = orchestrator?.railProps?.stepIndex;

  useEffect(() => {
    if (isTourActive && activeJourney === "connect-erp") {
      if (stepIndex >= 2 && stepIndex <= 8) {
        setWizardOpen(true);
      } else {
        setWizardOpen(false);
      }
    }
  }, [isTourActive, activeJourney, stepIndex]);

  const start = () => {
    setEmitted([]); setRunning(true);
    onSyncRunning?.(true);
    ERP_STREAM.forEach((inv, i) => {
      setTimeout(() => {
        setEmitted(prev => [...prev, { ...inv, id: i, processed: false }]);
        setTimeout(() => setEmitted(prev => prev.map(p => p.id === i ? { ...p, processed: true } : p)), 900);
      }, 500 + i * 550);
    });
    const total = 500 + ERP_STREAM.length * 550 + 1000;
    setTimeout(() => { setRunning(false); onSyncRunning?.(false); }, total);
  };

  const passed = emitted.filter(e => e.processed && e.outcome === "pass");
  const warned = emitted.filter(e => e.processed && e.outcome === "warn");
  const failed = emitted.filter(e => e.processed && e.outcome === "fail");
  const inFlight = emitted.filter(e => !e.processed);

  const handleInvoiceClick = (item) => {
    const match = INVOICES.find(inv => inv.num.includes(item.num.split("-")[1]));
    if (match) { setSelectedInvoice(match.num); setActive("invoiceDetail"); }
    else { setActive("invoices"); }
  };

  return (
    <div className="flex-1 overflow-y-auto" style={{ background: T.bg, fontFamily: T.fontUI, direction: t.dir }}>
      {wizardOpen && <ERPSetupWizard T={T} t={t} onClose={() => setWizardOpen(false)} onComplete={(erpId) => setSelectedERP(erpId)} />}
      <Topbar T={T} t={t} {...(topbarProps||{})} title={t.nav.erpSync} subtitle={t.dir === "rtl" ? "سحب الفواتير والتحقق منها فور وصولها" : "Pull invoices from your ERP · validate as they arrive"}
        actions={
          <div className="flex gap-2">
            <Btn id="tour-add-connector-btn" T={T} kind="secondary" icon={Plus} onClick={() => setWizardOpen(true)}>{t.dir === "rtl" ? "إضافة موصل" : "Add connector"}</Btn>
            <Btn T={T} icon={running ? RefreshCw : Zap} onClick={start} disabled={running}>{running ? t.actions.syncing : emitted.length > 0 ? t.actions.runAgain : t.actions.triggerSync}</Btn>
          </div>
        } />
      <div style={{ padding: "16px 20px 20px", display: "flex", flexDirection: "column", gap: 16 }}>

        {/* WHY THIS MATTERS */}
        <WhyThisMatters
          T={T}
          title={t.dir === "rtl" ? "لماذا تهم مزامنة ERP" : "Why ERP sync matters"}
          lead={t.dir === "rtl"
            ? "هذه نقطة الوصل التي تبقي ERP الخاص بك كمصدر الحقيقة. الفواتير تتدفق من ERP، يتم التحقق منها، وترسل إلى FTA — دون أن تكتب موظفاً واحداً بياناتها مرة أخرى."
            : "This is the seam that keeps your ERP as the source of truth. Invoices flow from your ERP, get validated, and ship to the FTA — without anyone retyping a single field."}
          bullets={[
            { for: t.dir === "rtl" ? "للعمليات" : "For ops", reason: t.dir === "rtl" ? "كل 5 دقائق يتحقق Aarama من فواتير جديدة. لا توجد دفعات يومية، لا توجد رحلات إلى الخادم. التغييرات تظهر هنا تلقائياً." : "Every 5 minutes Aarama pulls new invoices. No daily batches, no manual exports. Changes in your ERP appear here automatically." },
            { for: t.dir === "rtl" ? "لتقنية المعلومات" : "For IT", reason: t.dir === "rtl" ? "وضع القراءة فقط. لا توجد كتابات إلى ERP الخاص بك. التكامل ينقطع نظيفاً إذا قمت بإيقاف Aarama." : "Read-only access. Aarama never writes to your ERP. The integration breaks cleanly if you ever turn Aarama off — no orphan records, no rollback needed." },
            { for: t.dir === "rtl" ? "للمشتري" : "For the buyer", reason: t.dir === "rtl" ? "5 موصلات ERP جاهزة (SAP B1، Tally، Zoho، Xero، QuickBooks). نظام آخر؟ موصل جديد عبر تكوين YAML — لا توجد فئات محولات." : "5 ERPs ready out of the box (SAP B1, Tally, Zoho, Xero, QuickBooks). Different ERP? New connector is a YAML config + connector class — no platform code change." },
          ]}
          cta={t.dir === "rtl"
            ? "اضغط 'إضافة موصل' لتجربة رحلة إعداد ERP من البداية — 6 خطوات، حقيقية، قابلة للتدقيق."
            : "Click 'Add connector' to walk through the full setup journey — 6 steps from picking the ERP to going live. See exactly how a customer connects."}
        />

        {/* ERP SELECTOR */}
        <div>
          <div className="text-[11px] uppercase font-bold mb-2" style={{ color: T.sub_text, letterSpacing: "0.18em" }}>{t.connectedSystems}</div>
          <div id="tour-erp-selector-grid" className="grid gap-3" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(140px,1fr))" }}>
            {ERPS.map(e => {
              const isActive = selectedERP === e.id;
              return (
                <button key={e.id} onClick={() => !running && setSelectedERP(e.id)}
                  className="p-4 text-left transition"
                  style={{ background: isActive ? T.surface : T.bg, border: "1px solid " + (isActive ? T.accent : T.border), borderRadius: T.rLg, boxShadow: isActive ? "0 0 0 3px " + T.accentSoft : "none", opacity: running ? 0.6 : 1 }}>
                  <div className="flex items-center gap-2 mb-2">
                    <div style={{ fontSize: 11, fontWeight: 700, color: T.sub_text, fontFamily: T.fontMono, background: T.bg, border: `1px solid ${T.border}`, borderRadius: T.rSm, padding: "2px 6px", flexShrink: 0 }}>{e.id.toUpperCase().slice(0,3)}</div>
                    <Pill kind={e.connected ? "pass" : "neutral"} size="xs">{e.connected ? t.live : t.available}</Pill>
                  </div>
                  <div className="text-[15px] font-semibold" style={{ color: T.text }}>{e.name}</div>
                  <div className="text-[15px] mt-0.5" style={{ color: T.sub_text, fontFamily: T.fontMono }}>{e.version}</div>
                </button>
              );
            })}
          </div>
        </div>

        {/* CONNECTION DETAILS */}
        <Card T={T} className="p-4">
          <div className="grid gap-5" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(240px,1fr))" }}>
            <div><div className="text-[11px] uppercase font-bold mb-1" style={{ color: T.sub_text, letterSpacing: "0.16em" }}>{t.connector}</div>
              <div className="flex items-center gap-2"><div style={{ fontSize: 11, fontWeight: 700, color: T.sub_text, fontFamily: T.fontMono, background: T.bg, border: `1px solid ${T.border}`, borderRadius: T.rSm, padding: "2px 5px", flexShrink: 0 }}>{erp.id.toUpperCase().slice(0,3)}</div><span className="text-[15px] font-semibold" style={{ color: T.text }}>{erp.name}</span></div></div>
            <div><div className="text-[11px] uppercase font-bold mb-1" style={{ color: T.sub_text, letterSpacing: "0.16em" }}>{t.protocol}</div><div className="text-[11px]" style={{ color: T.text }}>{erp.protocol}</div></div>
            <div><div className="text-[11px] uppercase font-bold mb-1" style={{ color: T.sub_text, letterSpacing: "0.16em" }}>{t.endpoint}</div><div className="text-[11px] truncate" style={{ color: T.text, fontFamily: T.fontMono }}>{erp.endpoint}</div></div>
          </div>
          <div style={{ marginTop: 12, paddingTop: 12, borderTop: `1px solid ${T.border}`, display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 12 }}>
            <div className="text-[12px]" style={{ color: T.sub_text }}>
              {SCHEMA_MAPPINGS[selectedERP]
                ? `${SCHEMA_MAPPINGS[selectedERP].rows.length} ${t.dir === "rtl" ? "تخطيطات حقول مهيّأة" : "field mappings configured"} · ${SCHEMA_MAPPINGS[selectedERP].targetSchema}`
                : (t.dir === "rtl" ? "موصل غير مهيأ بعد" : "Connector not configured yet")}
            </div>
            <Btn T={T} kind="secondary" size="sm" icon={Eye} onClick={() => setActive("schemaMapping")}>
              {t.dir === "rtl" ? "عرض تخطيط البيانات" : "View schema mapping"}
            </Btn>
          </div>
        </Card>

        {/* LIVE STATS */}
        <Card T={T} className="p-4" style={{ background: T.surface }}>
          <div className="flex items-center gap-6 flex-wrap">
            <div>
              <div className="text-[11px] uppercase font-bold mb-1" style={{ color: T.sub_text, letterSpacing: "0.16em" }}>Sync status</div>
              <div className="flex items-center gap-2">
                {running ? <><div style={{ width: 8, height: 8, background: "#22C55E", borderRadius: 999 }} /><span className="text-[15px] font-semibold" style={{ color: T.text }}>{t.actions.syncing}</span></> : emitted.length > 0 ? <><Check size={14} style={{ color: T.accent }} strokeWidth={2.5} /><span className="text-[15px] font-semibold" style={{ color: T.text }}>{t.syncComplete}</span></> : <span className="text-[15px]" style={{ color: T.sub_text }}>Idle</span>}
              </div>
            </div>
            <div className="h-10 w-px" style={{ background: T.border }} />
            {[{ l: t.processed, v: `${passed.length + warned.length + failed.length} / ${ERP_STREAM.length}` }, { l: t.inFlight, v: inFlight.length }].map((s, i) => (
              <div key={i}>
                <div className="text-[11px] uppercase font-bold mb-1" style={{ color: T.sub_text, letterSpacing: "0.16em" }}>{s.l}</div>
                <div className="font-semibold tabular-nums" style={{ fontSize: 24, color: T.text, fontFamily: T.fontDisplay }}>{s.v}</div>
              </div>
            ))}
            <div className="flex-1" />
            <div className="flex gap-4">
              {[{ l: t.bucket.pass, v: passed.length, c: T.accent }, { l: t.bucket.warn, v: warned.length, c: "#8A5A00" }, { l: t.bucket.fail, v: failed.length, c: "#A52B2B" }].map((s, i) => (
                <div key={i} className="text-right">
                  <div className="text-[11px] uppercase font-bold" style={{ color: T.sub_text, letterSpacing: "0.14em" }}>{s.l}</div>
                  <div className="font-semibold tabular-nums" style={{ fontSize: 24, color: s.c, fontFamily: T.fontDisplay }}>{s.v}</div>
                </div>
              ))}
            </div>
          </div>
        </Card>

        {/* BUCKET COLUMNS */}
        {emitted.length > 0 && (
          <div className="grid gap-4" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(220px,1fr))" }}>
            {[
              { title: t.bucket.pass, desc: t.bucket.passDesc, kind: "pass", items: passed, icon: CircleCheck, color: { bg: "#E8F2EF40", border: "#C6DDD7", fg: T.accent } },
              { title: t.bucket.warn, desc: t.bucket.warnDesc, kind: "warn", items: warned, icon: Sparkles, color: { bg: "#FBF3E240", border: "#EBD9A8", fg: "#8A5A00" } },
              { title: t.bucket.fail, desc: t.bucket.failDesc, kind: "fail", items: failed, icon: AlertCircle, color: { bg: "#FBEDED40", border: "#F1C9C9", fg: "#A52B2B" } },
            ].map((bucket) => {
              const BIcon = bucket.icon;
              return (
                <div key={bucket.kind} style={{ background: bucket.color.bg, border: "1px solid " + bucket.color.border, borderRadius: T.rLg, minHeight: 320 }}>
                  <div className="px-4 py-3 flex items-center gap-2" style={{ borderBottom: "1px solid " + bucket.color.border }}>
                    <BIcon size={14} style={{ color: bucket.color.fg }} strokeWidth={2.25} />
                    <div className="flex-1">
                      <div className="text-[18px] font-semibold" style={{ color: bucket.color.fg }}>{bucket.title}</div>
                      <div className="text-[15px]" style={{ color: T.sub_text }}>{bucket.desc}</div>
                    </div>
                    <span className="text-[18px] font-semibold tabular-nums" style={{ color: bucket.color.fg, fontFamily: T.fontMono }}>{bucket.items.length}</span>
                  </div>
                  <div className="p-3 space-y-2">
                    {bucket.items.map(item => (
                      <button key={item.id} onClick={() => handleInvoiceClick(item)}
                        className="w-full text-left p-3 transition hover:shadow-sm"
                        style={{ background: T.surface, border: "1px solid " + T.border, borderRadius: T.rMd, animation: "flyin 0.3s ease-out" }}>
                        <div className="flex items-baseline justify-between mb-1">
                          <span className="text-[18px] font-semibold tabular-nums" style={{ color: T.text, fontFamily: T.fontMono }}>{item.num}</span>
                          <span className="text-[15px] tabular-nums" style={{ color: T.text, fontFamily: T.fontMono }}>{fmt(item.amt, item.ccy)}</span>
                        </div>
                        <div className="text-[15px] mb-0.5" style={{ color: T.sub_text }}>{item.buyer}</div>
                        <div className="text-[15px]" style={{ color: T.sub_text, fontFamily: T.fontAr, direction: "rtl" }}>{item.buyerAr}</div>
                        {item.note && <div className="text-[15px] mt-1.5" style={{ color: bucket.color.fg, lineHeight: 1.4 }}>{item.note}</div>}
                        <div className="mt-2 flex items-center gap-1 text-[15px]" style={{ color: T.accent }}>
                          <span>{t.dir === "rtl" ? "عرض التفاصيل" : "View details"}</span>
                          <ChevronRight size={10} />
                        </div>
                      </button>
                    ))}
                    {bucket.items.length === 0 && <div className="text-center py-8 text-[15px]" style={{ color: T.sub_text }}>—</div>}
                  </div>
                </div>
              );
            })}
          </div>
        )}

        {emitted.length === 0 && !running && (
          <Card T={T} className="p-12 text-center">
            <Zap size={32} style={{ color: T.accent, margin: "0 auto 12px" }} strokeWidth={1.5} />
            <div className="text-[18px] font-semibold mb-2" style={{ color: T.text, fontFamily: T.fontDisplay }}>{t.idleErp}</div>
            <p className="text-[15px] max-w-md mx-auto" style={{ color: T.sub_text, lineHeight: 1.6 }}>{t.idleErpDesc}</p>
          </Card>
        )}
      </div>
      {/* flyin keyframe defined globally below the App component */}
    </div>
  );
}

// ─── UPLOAD PDF ────────────────────────────────────────────────────────────────
function UploadPDF({ topbarProps, T, t }) {
  const [stage, setStage] = useState("idle");
  const [revealed, setRevealed] = useState(0);
  const FIELDS = [
    { label: "Invoice number", labelAr: "رقم الفاتورة", value: "GIS-2026-0009", confidence: 99, mono: true },
    { label: "Issue date", labelAr: "تاريخ الإصدار", value: "27 March 2026", confidence: 98 },
    { label: "Currency", labelAr: "العملة", value: "AED", confidence: 100, mono: true },
    { label: "Buyer", labelAr: "المشتري", value: "Al Tayer Group LLC", confidence: 96 },
    { label: "Buyer TRN", labelAr: "الرقم الضريبي للمشتري", value: "100345678901234", confidence: 92, mono: true },
    { label: "Seller TRN", labelAr: "الرقم الضريبي للبائع", value: "100100100100003", confidence: 100, mono: true },
    { label: "Subtotal", labelAr: "المجموع الفرعي", value: "AED 285,714.29", confidence: 97, mono: true },
    { label: "VAT (5%)", labelAr: "ضريبة القيمة المضافة", value: "AED 14,285.71", confidence: 97, mono: true },
    { label: "Total", labelAr: "الإجمالي", value: "AED 300,000.00", confidence: 99, mono: true, bold: true },
  ];
  const start = () => {
    setStage("uploading"); setRevealed(0);
    setTimeout(() => {
      setStage("extracting");
      FIELDS.forEach((_, i) => setTimeout(() => setRevealed(i + 1), 300 + i * 280));
      setTimeout(() => setStage("done"), 300 + FIELDS.length * 280 + 200);
    }, 700);
  };
  const conf = v => v >= 95 ? "pass" : v >= 85 ? "warn" : "fail";
  return (
    <div className="flex-1 overflow-y-auto" style={{ background: T.bg, fontFamily: T.fontUI, direction: t.dir }}>
      <Topbar T={T} t={t} {...(topbarProps||{})} title={t.nav.uploadPdf} subtitle={t.dir === "rtl" ? "أفلت فاتورة PDF · OCR يستخرج كل حقل تلقائياً" : "Drop a PDF invoice · OCR extracts every field automatically"}
        actions={stage !== "idle" && <Btn T={T} kind="secondary" icon={RefreshCw} onClick={() => { setStage("idle"); setRevealed(0); }}>{t.dir === "rtl" ? "إعادة تعيين" : "Reset"}</Btn>} />
      <div className="p-6">
        {stage === "idle" ? (
          <Card T={T} className="p-8">
            <div onClick={start} className="cursor-pointer flex flex-col items-center justify-center text-center" style={{ background: T.bg, border: "2px dashed " + T.border, borderRadius: T.rLg, padding: 64 }}>
              <div className="w-16 h-16 flex items-center justify-center mb-4" style={{ background: T.accentSoft, borderRadius: T.rLg }}><FileUp size={28} style={{ color: T.accent }} strokeWidth={1.75} /></div>
              <div className="text-[18px] font-semibold mb-2" style={{ color: T.text, fontFamily: T.fontDisplay }}>{t.dropInvoice}</div>
              <p className="text-[15px] mb-6 max-w-md" style={{ color: T.sub_text, lineHeight: 1.6 }}>{t.dropDesc}</p>
              <Btn T={T} icon={Upload} onClick={start}>{t.clickSimulate}</Btn>
              <div className="mt-5 flex items-center gap-4 text-[11px] uppercase font-semibold" style={{ color: T.sub_text, letterSpacing: "0.16em" }}>
                {["PDF", "JPG", "PNG", "TIFF", "25 MB max"].map(x => <span key={x}>{x}</span>)}
              </div>
            </div>
          </Card>
        ) : (
          <div className="grid gap-5" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(260px,1fr))" }}>
            <Card T={T} className="p-5">
              <div className="text-[11px] uppercase font-bold mb-3" style={{ color: T.sub_text, letterSpacing: "0.16em" }}>{t.dir === "rtl" ? "الوثيقة" : "Document"}</div>
              <div className="aspect-[3/4] flex items-center justify-center" style={{ background: "#FFF", border: "1px solid " + T.border, borderRadius: T.rMd, padding: 16 }}>
                <svg viewBox="0 0 280 380" className="w-full h-full">
                  <rect x="20" y="20" width="120" height="14" fill={T.accent} opacity="0.3" />
                  <rect x="20" y="40" width="80" height="8" fill={T.sub_text} opacity="0.3" />
                  <rect x="180" y="20" width="80" height="10" fill={T.text} opacity="0.6" />
                  <rect x="180" y="36" width="80" height="8" fill={T.sub_text} opacity="0.3" />
                  <line x1="20" y1="70" x2="260" y2="70" stroke={T.border} />
                  <rect x="20" y="84" width="100" height="10" fill={T.text} opacity="0.7" />
                  <rect x="20" y="102" width="140" height="8" fill={T.sub_text} opacity="0.3" />
                  <rect x="160" y="84" width="80" height="10" fill={T.text} opacity="0.7" />
                  <rect x="160" y="102" width="100" height="8" fill={T.sub_text} opacity="0.3" />
                  <line x1="20" y1="130" x2="260" y2="130" stroke={T.border} />
                  {[150, 170, 190, 210, 230, 250].map(y => <rect key={y} x="20" y={y} width="240" height="14" fill={T.sub_text} opacity="0.12" />)}
                  <line x1="20" y1="280" x2="260" y2="280" stroke={T.border} />
                  <rect x="180" y="295" width="80" height="10" fill={T.sub_text} opacity="0.5" />
                  <rect x="180" y="310" width="80" height="10" fill={T.sub_text} opacity="0.5" />
                  <rect x="180" y="325" width="80" height="14" fill={T.accent} opacity="0.5" />
                  {stage === "uploading" && <line x1="0" y1="0" x2="280" y2="0" stroke={T.accent} strokeWidth="2" opacity="0.5"><animate attributeName="y1" from="0" to="380" dur="0.7s" repeatCount="indefinite" /><animate attributeName="y2" from="0" to="380" dur="0.7s" repeatCount="indefinite" /></line>}
                  {revealed >= 1 && <rect x="180" y="20" width="80" height="10" fill="none" stroke={T.accent} strokeWidth="1.5" opacity="0.7" />}
                  {revealed >= 5 && <rect x="160" y="84" width="80" height="10" fill="none" stroke="#8A5A00" strokeWidth="1.5" opacity="0.7" />}
                  {revealed >= 9 && <rect x="180" y="325" width="80" height="14" fill="none" stroke={T.accent} strokeWidth="1.5" opacity="0.7" />}
                </svg>
              </div>
            </Card>
            <Card T={T} className="p-5">
              <div className="flex items-baseline justify-between mb-3">
                <div>
                  <div className="text-[11px] uppercase font-bold mb-0.5" style={{ color: T.sub_text, letterSpacing: "0.16em" }}>{t.extractedFields}</div>
                  <div className="text-[18px] font-semibold" style={{ color: T.text, fontFamily: T.fontDisplay }}>
                    {stage === "uploading" ? t.readingDoc : stage === "extracting" ? t.extractingFields : t.readyToValidate}
                  </div>
                </div>
                {stage === "done" && <Pill kind="pass"><Check size={10} strokeWidth={2.5} />{t.ocrComplete}</Pill>}
              </div>
              <div className="space-y-1.5">
                {FIELDS.slice(0, revealed).map((f, i) => (
                  <div key={i} className="flex items-center gap-3 py-2 px-3" style={{ background: T.bg, border: "1px solid " + T.border, borderRadius: T.rSm, animation: "flyin 0.2s ease-out" }}>
                    <div className="flex-1 min-w-0">
                      <div className="text-[11px] uppercase font-medium mb-0.5 flex items-center gap-2" style={{ color: T.sub_text, letterSpacing: "0.12em" }}>
                        <span>{f.label}</span>
                        <span style={{ fontFamily: T.fontAr, direction: "rtl", fontSize: 15, fontWeight: 400, textTransform: "none", letterSpacing: 0 }}>{f.labelAr}</span>
                      </div>
                      <div className={"text-[15px] " + (f.bold ? "font-bold" : "")} style={{ color: T.text, fontFamily: f.mono ? T.fontMono : T.fontUI }}>{f.value}</div>
                    </div>
                    <Pill kind={conf(f.confidence)} size="xs">{f.confidence}%</Pill>
                  </div>
                ))}
                {Array.from({ length: Math.max(0, FIELDS.length - revealed) }).map((_, i) => (
                  <div key={"sk" + i} className="py-2 px-3" style={{ background: T.bg, border: "1px solid " + T.border, borderRadius: T.rSm, opacity: 0.4 }}>
                    <div className="h-2 mb-1" style={{ background: T.border, borderRadius: 4, width: "30%" }} />
                    <div className="h-3" style={{ background: T.border, borderRadius: 4, width: "60%" }} />
                  </div>
                ))}
              </div>
              {stage === "done" && (
                <div className="mt-4 pt-4 border-t flex items-center justify-between" style={{ borderColor: T.border }}>
                  <div>
                    <div className="text-[18px] font-semibold" style={{ color: T.text }}>9 {t.dir === "rtl" ? "حقول مستخرجة · 1 أقل من 95% ثقة" : "fields extracted · 1 below 95% confidence"}</div>
                    <div className="text-[15px]" style={{ color: T.sub_text }}>{t.dir === "rtl" ? "حقل الرقم الضريبي يحتاج مراجعة بشرية" : "TRN field flagged amber for review"}</div>
                  </div>
                  <div className="flex gap-2">
                    <Btn T={T} kind="secondary" icon={Edit3}>{t.dir === "rtl" ? "تعديل" : "Edit"}</Btn>
                    <Btn T={T} icon={ShieldCheck}>{t.runValidation}</Btn>
                  </div>
                </div>
              )}
            </Card>
          </div>
        )}
      </div>
      {/* flyin keyframe defined globally — see App component */}
    </div>
  );
}

// ─── CREATE INVOICE ────────────────────────────────────────────────────────────
function CreateInvoice({ topbarProps, T, t, setActive }) {
  const [buyer, setBuyer] = useState("");
  const [trn, setTrn] = useState("");
  const [vatCat, setVatCat] = useState("S");
  const [lines, setLines] = useState([{ desc: t.dir === "rtl" ? "خدمات هندسية — مارس" : "Engineering services — March", qty: 1, price: 50000, vat: 5 }]);
  const trnOK = trn.length === 15 && trn.startsWith("100");
  const trnWarn = trn.length > 0 && !trnOK;
  const subtotal = lines.reduce((s, l) => s + l.qty * l.price, 0);
  const vatAmt = lines.reduce((s, l) => s + l.qty * l.price * (l.vat / 100), 0);
  const total = subtotal + vatAmt;
  const addLine = () => setLines([...lines, { desc: "", qty: 1, price: 0, vat: 5 }]);
  const removeLine = i => setLines(lines.filter((_, idx) => idx !== i));
  const updateLine = (i, k, v) => { const n = [...lines]; n[i] = { ...n[i], [k]: v }; setLines(n); };
  const VAT_CATS = [
    { code: "S", label: t.dir === "rtl" ? "معيار (5%)" : "Standard (5%)" },
    { code: "Z", label: t.dir === "rtl" ? "صفري (0%)" : "Zero rated (0%)" },
    { code: "E", label: t.dir === "rtl" ? "معفي" : "Exempt" },
    { code: "AE", label: t.dir === "rtl" ? "الاحتساب العكسي" : "Reverse charge" },
    { code: "O", label: t.dir === "rtl" ? "خارج النطاق" : "Out of scope" },
    { code: "G", label: t.dir === "rtl" ? "منطقة حرة" : "Free zone (DZ)" },
  ];
  return (
    <div className="flex-1 overflow-y-auto" style={{ background: T.bg, fontFamily: T.fontUI, direction: t.dir }}>
      <Topbar T={T} t={t} {...(topbarProps||{})} title={t.actions.newInvoice} subtitle={t.dir === "rtl" ? "أنشئ وتحقق قبل الإرسال · تعمل جميع قواعد PINT-AE البالغ عددها 112 أثناء الكتابة" : "Compose and validate before submission · all 112 PINT-AE rules run live as you type"}
        actions={<div className="flex gap-2"><Btn T={T} kind="secondary" icon={ArrowLeft} onClick={() => setActive("invoices")}>{t.actions.cancel}</Btn><Btn T={T} icon={ShieldCheck}>{t.actions.validate}</Btn></div>} />
      <div className="p-6">
        <div className="grid gap-5" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(240px,1fr))" }}>
          <div className="col-span-2 space-y-5">
            <Card T={T} className="p-5">
              <div className="text-[11px] uppercase font-bold mb-4" style={{ color: T.sub_text, letterSpacing: "0.16em" }}>{t.header}</div>
              <div className="grid gap-4" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(200px,1fr))" }}>
                <div><label className="text-[11px] font-medium uppercase tracking-wider block mb-1" style={{ color: T.sub_text }}>{t.docType}</label>
                  <select className="w-full px-3 py-2 text-[15px] outline-none" style={{ background: T.surface, border: "1px solid " + T.border, color: T.text, borderRadius: T.rMd, fontFamily: T.fontUI }}>
                    <option value="380">380 — Tax Invoice</option><option value="381">381 — Credit Note</option><option value="383">383 — Debit Note</option>
                  </select></div>
                <div><label className="text-[11px] font-medium uppercase tracking-wider block mb-1" style={{ color: T.sub_text }}>{t.issueDate}</label>
                  <input type="date" defaultValue="2026-03-27" className="w-full px-3 py-2 text-[15px] outline-none" style={{ background: T.surface, border: "1px solid " + T.border, color: T.text, borderRadius: T.rMd, fontFamily: T.fontUI }} /></div>
              </div>
            </Card>
            <Card T={T} className="p-5">
              <div className="text-[11px] uppercase font-bold mb-4" style={{ color: T.sub_text, letterSpacing: "0.16em" }}>{t.buyerSection}</div>
              <div className="space-y-3">
                <div>
                  <div className="flex items-baseline justify-between mb-1"><label className="text-[11px] font-medium uppercase tracking-wider" style={{ color: T.sub_text }}>{t.buyerName}</label>{!buyer && <span className="text-[11px]" style={{ color: "#8A5A00" }}>{t.dir === "rtl" ? "مطلوب" : "Required"}</span>}</div>
                  <input value={buyer} onChange={e => setBuyer(e.target.value)} placeholder="Emirates Steel Arkan" className="w-full px-3 py-2 text-[15px] outline-none" style={{ background: T.surface, border: "1px solid " + (buyer && buyer.length < 2 ? "#A52B2B" : T.border), color: T.text, borderRadius: T.rMd, fontFamily: T.fontUI }} />
                </div>
                <div>
                  <div className="flex items-baseline justify-between mb-1">
                    <label className="text-[11px] font-medium uppercase tracking-wider" style={{ color: T.sub_text }}>{t.buyerTrn}</label>
                    <span className="text-[15px]" style={{ color: trnWarn ? "#A52B2B" : trnOK ? T.accent : T.sub_text }}>{trnWarn ? "Must be 15 digits, prefix 100" : trnOK ? "✓ Valid — IBR-CO-15" : ""}</span>
                  </div>
                  <input value={trn} onChange={e => setTrn(e.target.value.replace(/\D/g, "").slice(0, 15))} placeholder="100234567890003" className="w-full px-3 py-2 text-[15px] outline-none tabular-nums" style={{ background: T.surface, border: "1px solid " + (trnWarn ? "#A52B2B" : trnOK ? T.accent : T.border), color: T.text, borderRadius: T.rMd, fontFamily: T.fontMono }} />
                </div>
              </div>
            </Card>
            <Card T={T} className="p-5">
              <div className="flex items-center justify-between mb-3">
                <div className="text-[11px] uppercase font-bold" style={{ color: T.sub_text, letterSpacing: "0.16em" }}>{t.lineItems}</div>
                <Btn T={T} kind="secondary" icon={Plus} size="sm" onClick={addLine}>{t.addLine}</Btn>
              </div>
              <table className="w-full text-left">
                <thead><tr style={{ borderBottom: "1px solid " + T.border }}>{[t.description, t.qty, t.unitPrice, t.vatPct, t.lineTotal, ""].map((h, i) => <th key={i} className="py-2 text-[11px] uppercase font-bold" style={{ color: T.sub_text, letterSpacing: "0.14em", textAlign: i >= 1 && i <= 4 ? "right" : "left", width: i === 0 ? "auto" : i === 5 ? 28 : 90, paddingRight: 8 }}>{h}</th>)}</tr></thead>
                <tbody>
                  {lines.map((l, i) => (
                    <tr key={i} style={{ borderBottom: "1px solid " + T.border }}>
                      <td className="py-2 pr-2"><input value={l.desc} onChange={e => updateLine(i, "desc", e.target.value)} className="w-full px-2 py-1.5 text-[15px] outline-none" style={{ background: T.bg, border: "1px solid " + T.border, color: T.text, borderRadius: T.rSm, fontFamily: T.fontUI }} /></td>
                      {["qty", "price", "vat"].map(k => <td key={k} className="py-2 pr-2"><input type="number" value={l[k]} onChange={e => updateLine(i, k, parseFloat(e.target.value) || 0)} className="w-full px-2 py-1.5 text-[15px] outline-none text-right tabular-nums" style={{ background: T.bg, border: "1px solid " + T.border, color: T.text, borderRadius: T.rSm, fontFamily: T.fontMono }} /></td>)}
                      <td className="py-2 pr-2 text-right text-[18px] font-semibold tabular-nums" style={{ color: T.text, fontFamily: T.fontMono }}>{(l.qty * l.price * (1 + l.vat / 100)).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</td>
                      <td className="py-2">{lines.length > 1 && <button onClick={() => removeLine(i)} style={{ color: T.sub_text }}><Trash2 size={13} /></button>}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </Card>
            <Card T={T} className="p-5">
              <div className="text-[11px] uppercase font-bold mb-3" style={{ color: T.sub_text, letterSpacing: "0.16em" }}>{t.vatCategory}</div>
              <div className="grid gap-2" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(160px,1fr))" }}>
                {VAT_CATS.map(c => (
                  <button key={c.code} onClick={() => setVatCat(c.code)} className="px-3 py-2.5 text-left transition" style={{ background: vatCat === c.code ? T.accentSoft : T.surface, border: "1px solid " + (vatCat === c.code ? T.accent : T.border), borderRadius: T.rMd }}>
                    <div className="flex items-center gap-2">
                      <span className="text-[15px] font-bold px-1.5 py-0.5" style={{ background: vatCat === c.code ? T.accent : T.bg, color: vatCat === c.code ? T.accentText : T.sub_text, borderRadius: T.rSm, fontFamily: T.fontMono }}>{c.code}</span>
                      <span className="text-[15px]" style={{ color: T.text }}>{c.label}</span>
                    </div>
                  </button>
                ))}
              </div>
            </Card>
          </div>
          {/* SIDE: totals + live validation */}
          <div className="space-y-4">
            <Card T={T} className="p-5" style={{ position: "sticky", top: 16 }}>
              <div className="text-[11px] uppercase font-bold mb-3" style={{ color: T.sub_text, letterSpacing: "0.16em" }}>{t.liveTotals}</div>
              <div className="space-y-2.5">
                <KV T={T} label={t.subtotal} mono value={fmt(subtotal)} />
                <KV T={T} label={t.vatAmt || t.dir === "rtl" ? "ضريبة القيمة المضافة" : "VAT (5%)"} mono value={fmt(vatAmt)} />
                <div className="pt-2.5 mt-2.5 border-t" style={{ borderColor: T.border }}>
                  <div className="flex items-baseline justify-between">
                    <span className="text-[18px] font-semibold" style={{ color: T.text }}>{t.total}</span>
                    <span className="font-semibold tabular-nums" style={{ fontSize: 24, color: T.accent, fontFamily: T.fontDisplay }}>{fmt(total)}</span>
                  </div>
                </div>
              </div>
            </Card>
            <Card T={T} className="p-5">
              <div className="flex items-center gap-2 mb-3">
                <Brain size={13} style={{ color: T.accent }} strokeWidth={2.25} />
                <div className="text-[18px] font-semibold" style={{ color: T.text }}>{t.liveValidation}</div>
              </div>
              <div className="space-y-2">
                {[
                  { ok: buyer.length > 2, text: t.dir === "rtl" ? "اسم المشتري موجود" : "Buyer name present", rule: "IBR-002" },
                  { ok: trnOK, text: trnOK ? (t.dir === "rtl" ? "تنسيق الرقم الضريبي صحيح" : "Buyer TRN format valid") : (trn ? (t.dir === "rtl" ? "الرقم الضريبي يجب أن يكون 15 رقماً" : "TRN must be 15 digits, prefix 100") : (t.dir === "rtl" ? "الرقم الضريبي مطلوب" : "Buyer TRN required")), rule: "IBR-CO-15" },
                  { ok: true, text: t.dir === "rtl" ? "حساب الضريبة متوازن" : "VAT calculation balanced", rule: "IBR-AE-VAT-02" },
                  { ok: vatCat !== "", text: t.dir === "rtl" ? "فئة الضريبة محددة" : "VAT category selected", rule: "IBR-AE-VAT-05" },
                  { ok: lines.every(l => l.desc.length > 0), text: t.dir === "rtl" ? "جميع البنود موصوفة" : "All line items described", rule: "IBR-CO-04" },
                ].map((v, i) => (
                  <div key={i} className="flex items-start gap-2">
                    <div className="mt-0.5 flex-shrink-0">
                      {v.ok ? <div className="w-3.5 h-3.5 flex items-center justify-center" style={{ background: T.accentSoft, borderRadius: 999 }}><Check size={9} style={{ color: T.accent }} strokeWidth={3} /></div> : <div className="w-3.5 h-3.5 flex items-center justify-center" style={{ background: "#FBEDED", borderRadius: 999 }}><X size={9} style={{ color: "#A52B2B" }} strokeWidth={3} /></div>}
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="text-[15px]" style={{ color: v.ok ? T.text : "#A52B2B", lineHeight: 1.45 }}>{v.text}</div>
                      <code className="text-[15px]" style={{ color: T.sub_text, fontFamily: T.fontMono }}>{v.rule}</code>
                    </div>
                  </div>
                ))}
              </div>
              <div className="mt-4 pt-4 border-t text-[15px]" style={{ borderColor: T.border, color: T.sub_text }}>{t.dir === "rtl" ? "تعمل جميع القواعد البالغة 112 عند الإرسال." : "All 112 PINT-AE rules run on submit."}</div>
            </Card>
          </div>
        </div>
      </div>
    </div>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
// SCHEMA MAPPING — the "thin config layer" page
//
// This is the page that answers Bilal's question: "is schema mapping deep
// backend coding or a configurable thin layer?" Every row is a config entry.
// Adding a new mapping = adding a row to a YAML file in the connector repo,
// not writing a transformer class. The transform library is a stable, audited
// set of pure functions — no per-customer code paths.
//
// Cross-ERP unification (Jaskiran's "unique" call-out): the right-hand panel
// shows how SAP B1, Tally, and a homegrown system all converge on the same
// PINT-AE invoice schema with a single global invoice number namespace.
// ═══════════════════════════════════════════════════════════════════════════
function SchemaMappingPage({ topbarProps, T, t, setActive }) {
  const [selectedERP, setSelectedERP] = useState("sap_b1");
  const [groupFilter, setGroupFilter] = useState("all");
  const [showTransformLib, setShowTransformLib] = useState(false);
  const config = SCHEMA_MAPPINGS[selectedERP] || SCHEMA_MAPPINGS.sap_b1;
  const groups = ["all", ...new Set(config.rows.map(r => r.group))];
  const visibleRows = groupFilter === "all" ? config.rows : config.rows.filter(r => r.group === groupFilter);
  const erp = ERPS.find(e => e.id === selectedERP);
  const { push: pushToast } = useToast();
  const { loading: addingRule, run: runAdd } = useLoadingAction(700);

  return (
    <div className="flex-1 overflow-y-auto" style={{ background: T.bg, fontFamily: T.fontUI, direction: t.dir }}>
      <Topbar T={T} t={t} {...(topbarProps||{})}
        title={t.dir === "rtl" ? "تخطيط البيانات" : "Schema mapping"}
        subtitle={t.dir === "rtl"
          ? `${config.rows.length} حقل · إعداد لا كود · ${config.targetSchema}`
          : `${config.rows.length} fields · configuration, not code · ${config.targetSchema}`}
        actions={
          <div className="flex gap-2">
            <Btn T={T} kind="secondary" icon={Eye} onClick={() => setShowTransformLib(v => !v)}>
              {t.dir === "rtl" ? "مكتبة التحويلات" : "Transform library"}
            </Btn>
            <Btn T={T} icon={Plus} disabled={addingRule}
              onClick={() => runAdd(async () => {
                pushToast({ kind: "info", title: t.dir === "rtl" ? "تخطيط جديد" : "New mapping", body: t.dir === "rtl" ? "افتح ملف SAP_B1.mapping.yaml وأضف صفاً جديداً تحت Header/Seller/Buyer/Lines." : "Open SAP_B1.mapping.yaml and add a row under Header/Seller/Buyer/Lines. Re-deploy via CI — no code change required." });
              })}>
              {addingRule ? (t.dir === "rtl" ? "جاري…" : "Loading…") : (t.dir === "rtl" ? "إضافة تخطيط" : "Add mapping")}
            </Btn>
          </div>
        }
      />

      <div style={{ padding: "16px 20px 24px", display: "flex", flexDirection: "column", gap: 16 }}>

        {/* ── WHY THIS MATTERS ───────────────────────────────────────────── */}
        <WhyThisMatters
          T={T}
          title={t.dir === "rtl" ? "لماذا يهم تخطيط البيانات" : "Why schema mapping matters"}
          lead={t.dir === "rtl"
            ? "كل ERP يخزن بيانات الفواتير بتنسيقه الخاص. PINT-AE UBL 2.1 الذي تطلبه FTA هو معيار مختلف. هذه الصفحة هي الجسر — وهي إعداد، لا كود."
            : "Every ERP stores invoice data its own way. PINT-AE UBL 2.1 (what the FTA requires) is a different standard. This page is the bridge — and it's configuration, not code."}
          bullets={[
            { for: t.dir === "rtl" ? "للعميل" : "For customers", reason: t.dir === "rtl" ? "لا حاجة لإعادة كتابة بيانات ERP. تبقى تعمل كما هي. Aarama يقرأها فقط ويترجمها إلى تنسيق FTA." : "No need to change anything in your ERP. Aarama reads it as-is and translates to FTA format. You keep working in SAP/Tally/Zoho — Aarama is invisible." },
            { for: t.dir === "rtl" ? "للمنفذ" : "For implementers", reason: t.dir === "rtl" ? "إضافة حقل جديد = إضافة صف واحد إلى ملف YAML. لا توجد فئات محولات جديدة، ولا نشر منصة. التغييرات قابلة للمراجعة في PR واحد." : "Adding a new field = adding a row to a YAML config file. No new transformer classes, no platform redeploy. Every change is reviewable in a single PR." },
            { for: t.dir === "rtl" ? "للمدقق" : "For auditors", reason: t.dir === "rtl" ? "كل حقل يحمل معرّف القاعدة. إذا فشل التحقق من فاتورة، يمكنك معرفة بالضبط القاعدة التي رفضتها وسبب ذلك." : "Every field carries the rule IDs that validate it. If an invoice fails, you can trace exactly which rule rejected it and why — defensible in an FTA audit 7 years later." },
          ]}
          cta={t.dir === "rtl"
            ? "هذا هو المحرك الفعلي الذي يعمل في الإنتاج — ليس صفحة عرض توضيحي."
            : "This is the actual mapping engine running in production — not a marketing diagram. Click any row to see the transformation in detail."}
        />

        {/* ── CONNECTOR PICKER ───────────────────────────────────────────── */}
        <div>
          <div className="text-[11px] uppercase font-bold mb-2" style={{ color: T.sub_text, letterSpacing: "0.18em" }}>
            {t.dir === "rtl" ? "اختر الموصل" : "Select connector"}
          </div>
          <div className="grid gap-3" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(180px, 1fr))" }}>
            {ERPS.map(e => {
              const isActive = selectedERP === e.id;
              const hasMapping = !!SCHEMA_MAPPINGS[e.id];
              return (
                <button key={e.id} onClick={() => hasMapping && setSelectedERP(e.id)}
                  disabled={!hasMapping}
                  className="p-3 text-left transition"
                  style={{
                    background: isActive ? T.surface : T.bg,
                    border: "1px solid " + (isActive ? T.accent : T.border),
                    borderRadius: T.rLg,
                    boxShadow: isActive ? "0 0 0 3px " + T.accentSoft : "none",
                    opacity: hasMapping ? 1 : 0.4,
                    cursor: hasMapping ? "pointer" : "not-allowed",
                  }}>
                  <div className="flex items-center gap-2 mb-1">
                    <div style={{ fontSize: 10, fontWeight: 700, color: T.sub_text, fontFamily: T.fontMono, background: T.bg, border: `1px solid ${T.border}`, borderRadius: T.rSm, padding: "1px 5px", flexShrink: 0 }}>{e.id.toUpperCase().slice(0,3)}</div>
                    <span className="text-[12px] font-semibold" style={{ color: T.text }}>{e.name}</span>
                  </div>
                  <div className="text-[11px]" style={{ color: T.sub_text }}>
                    {hasMapping ? `${SCHEMA_MAPPINGS[e.id].rows.length} ${t.dir === "rtl" ? "تخطيط" : "mappings"}` : (t.dir === "rtl" ? "لم يتم الإعداد بعد" : "not configured yet")}
                  </div>
                </button>
              );
            })}
          </div>
        </div>

        {/* ── CONNECTOR META ─────────────────────────────────────────────── */}
        <Card T={T} className="p-4">
          <div className="grid gap-4" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(200px, 1fr))" }}>
            <div>
              <div className="text-[11px] uppercase font-bold mb-1" style={{ color: T.sub_text, letterSpacing: "0.16em" }}>
                {t.dir === "rtl" ? "إصدار الموصل" : "Connector version"}
              </div>
              <div className="text-[14px] font-semibold" style={{ color: T.text, fontFamily: T.fontMono }}>
                <Provenance T={T} source={`Connector repo: aarama-connector-${selectedERP}`} field={`config/${selectedERP}.mapping.yaml`} syncedAt={config.lastUpdated} note="Connectors are versioned independently of the platform. Update the YAML config in the connector repo, raise a PR, CI deploys the new version. No platform release required.">
                  v{config.connectorVersion}
                </Provenance>
              </div>
            </div>
            <div>
              <div className="text-[11px] uppercase font-bold mb-1" style={{ color: T.sub_text, letterSpacing: "0.16em" }}>
                {t.dir === "rtl" ? "بروتوكول المصدر" : "Source protocol"}
              </div>
              <div className="text-[13px]" style={{ color: T.text, fontFamily: T.fontMono }}>{config.sourceProtocol}</div>
            </div>
            <div>
              <div className="text-[11px] uppercase font-bold mb-1" style={{ color: T.sub_text, letterSpacing: "0.16em" }}>
                {t.dir === "rtl" ? "المخطط الهدف" : "Target schema"}
              </div>
              <div className="text-[13px]" style={{ color: T.text, fontFamily: T.fontMono }}>
                <Tooltip T={T} term="PINT-AE v1.0.1" def="Peppol International Invoice — UAE specialisation. Published by the UAE Ministry of Finance. Defines field names, validation rules, and code lists required for FTA submission.">
                  {config.targetSchema}
                </Tooltip>
              </div>
            </div>
            <div>
              <div className="text-[11px] uppercase font-bold mb-1" style={{ color: T.sub_text, letterSpacing: "0.16em" }}>
                {t.dir === "rtl" ? "آخر تحديث" : "Last updated"}
              </div>
              <div className="text-[13px]" style={{ color: T.text }}>{config.lastUpdated}</div>
            </div>
          </div>
        </Card>

        {/* ── GROUP FILTER ───────────────────────────────────────────────── */}
        <div className="flex items-center gap-2 flex-wrap">
          <span className="text-[11px] uppercase font-bold" style={{ color: T.sub_text, letterSpacing: "0.16em" }}>
            {t.dir === "rtl" ? "تصفية حسب القسم:" : "Filter by section:"}
          </span>
          {groups.map(g => (
            <button key={g} onClick={() => setGroupFilter(g)}
              className="px-3 py-1 text-[12px] font-semibold transition"
              style={{
                background: groupFilter === g ? T.accent : T.surface,
                color: groupFilter === g ? "#fff" : T.text,
                border: "1px solid " + (groupFilter === g ? T.accent : T.border),
                borderRadius: 999,
                cursor: "pointer",
              }}>
              {g === "all" ? (t.dir === "rtl" ? "الكل" : "All") : g}
              {g !== "all" && <span style={{ marginLeft: 6, opacity: 0.7 }}>{config.rows.filter(r => r.group === g).length}</span>}
            </button>
          ))}
        </div>

        {/* ── MAPPING TABLE ──────────────────────────────────────────────── */}
        <Card id="tour-schema-mapping-rows" T={T} className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full" style={{ borderCollapse: "collapse" }}>
              <thead>
                <tr style={{ background: T.bg, borderBottom: `1px solid ${T.border}` }}>
                  {[
                    t.dir === "rtl" ? "القسم" : "Section",
                    t.dir === "rtl" ? "حقل المصدر" : "Source field",
                    t.dir === "rtl" ? "التحويل" : "Transformation",
                    t.dir === "rtl" ? "حقل الهدف (UBL 2.1)" : "Target field (UBL 2.1)",
                    t.dir === "rtl" ? "القاعدة" : "Validated by",
                  ].map((h, i) => (
                    <th key={i} className="text-left px-4 py-2.5 text-[11px] uppercase font-bold whitespace-nowrap"
                        style={{ color: T.sub_text, letterSpacing: "0.1em" }}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {visibleRows.map((row, i) => (
                  <tr key={i} id={row.src.includes("LicTradNum") ? "tour-schema-mapping-row-trn" : undefined} style={{ borderBottom: i < visibleRows.length - 1 ? `1px solid ${T.border}` : "none" }}>
                    <td className="px-4 py-3 align-top">
                      <span className="text-[11px] font-semibold px-2 py-0.5"
                            style={{ background: T.accentSoft, color: T.accent, borderRadius: T.rSm }}>
                        {row.group}
                      </span>
                    </td>
                    <td className="px-4 py-3 align-top">
                      <div className="text-[13px] font-semibold" style={{ color: T.text, fontFamily: T.fontMono }}>{row.src}</div>
                      <div className="text-[11px]" style={{ color: T.sub_text, fontFamily: T.fontMono }}>{row.srcType}</div>
                    </td>
                    <td className="px-4 py-3 align-top">
                      <code className="text-[12px]" style={{
                        color: T.text, fontFamily: T.fontMono,
                        background: T.bg, padding: "3px 6px",
                        borderRadius: T.rSm, border: `1px solid ${T.border}`,
                        display: "inline-block",
                      }}>{row.transform}</code>
                      <div className="text-[11px] mt-1.5" style={{ color: T.sub_text, fontStyle: "italic", lineHeight: 1.4 }}>
                        ex: {row.example}
                      </div>
                    </td>
                    <td className="px-4 py-3 align-top">
                      <div className="text-[12px] font-semibold" style={{ color: T.accent, fontFamily: T.fontMono, wordBreak: "break-all" }}>{row.target}</div>
                      <div className="text-[11px]" style={{ color: T.sub_text }}>{row.targetType}</div>
                    </td>
                    <td className="px-4 py-3 align-top whitespace-nowrap">
                      {row.ruleIds.map((r, j) => (
                        <code key={j} className="text-[11px] font-semibold mr-1.5" style={{
                          color: T.accent, fontFamily: T.fontMono,
                          background: T.accentSoft, padding: "1px 5px",
                          borderRadius: T.rSm,
                        }}>{r}</code>
                      ))}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>

        {/* ── TRANSFORM LIBRARY (expandable) ─────────────────────────────── */}
        {showTransformLib && (
          <Card id="tour-schema-transform-library-panel" T={T} className="p-5">
            <div className="flex items-baseline justify-between mb-3">
              <div>
                <div className="text-[15px] font-semibold" style={{ color: T.text }}>
                  {t.dir === "rtl" ? "مكتبة التحويلات" : "Transformation function library"}
                </div>
                <div className="text-[12px]" style={{ color: T.sub_text, marginTop: 2 }}>
                  {t.dir === "rtl"
                    ? "دوال نقية مدققة. ثابتة عبر جميع الموصلات. لا يحتاج العميل تطوير أي تحويلات."
                    : "Pure, audited functions. Stable across all connectors. No per-customer transformer development needed."}
                </div>
              </div>
              <span className="text-[11px] font-semibold" style={{ color: T.sub_text, fontFamily: T.fontMono }}>
                {TRANSFORM_LIBRARY.length} {t.dir === "rtl" ? "دالة" : "functions"}
              </span>
            </div>
            <div className="grid gap-3" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(320px, 1fr))" }}>
              {TRANSFORM_LIBRARY.map((fn, i) => (
                <div key={i} className="p-3" style={{
                  background: T.bg, border: `1px solid ${T.border}`, borderRadius: T.rMd,
                }}>
                  <div className="flex items-center gap-2 mb-1.5">
                    <code className="text-[13px] font-semibold" style={{ color: T.accent, fontFamily: T.fontMono }}>{fn.fn}</code>
                    {fn.pure && (
                      <span className="text-[10px] font-semibold uppercase tracking-wider px-1.5 py-0.5" style={{
                        color: "#15803D", background: "#F0FDF4", borderRadius: 999,
                      }}>pure</span>
                    )}
                    {!fn.pure && (
                      <span className="text-[10px] font-semibold uppercase tracking-wider px-1.5 py-0.5" style={{
                        color: "#B45309", background: "#FEF3C7", borderRadius: 999,
                      }}>lookup</span>
                    )}
                  </div>
                  <div className="text-[12px]" style={{ color: T.sub_text, lineHeight: 1.5 }}>{fn.desc}</div>
                  {fn.lookupTable && (
                    <div className="text-[11px] mt-1.5" style={{ color: T.sub_text, fontFamily: T.fontMono, fontStyle: "italic" }}>
                      → {fn.lookupTable}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </Card>
        )}

        {/* ── CROSS-ERP UNIFICATION (Jaskiran's "unique" call-out) ────────── */}
        <Card T={T} className="p-5" style={{ background: T.surface }}>
          <div className="flex items-start gap-4">
            <div className="flex-shrink-0 flex items-center justify-center" style={{
              width: 40, height: 40, background: T.accent, color: "#fff", borderRadius: T.rMd,
            }}>
              <GitMerge size={18} strokeWidth={2} />
            </div>
            <div className="flex-1 min-w-0">
              <div className="text-[15px] font-semibold mb-1" style={{ color: T.text }}>
                {t.dir === "rtl" ? "توحيد عبر ERPs متعددة" : "Cross-ERP unification"}
              </div>
              <div className="text-[13px]" style={{ color: T.sub_text, lineHeight: 1.5, marginBottom: 12 }}>
                {t.dir === "rtl"
                  ? "إذا كان لديك Oracle لـ AP و SAP لـ AR ونظام داخلي لشركة فرعية، فإن أعراما تستوعب الثلاثة جميعها، وتعيّنها جميعها إلى UBL 2.1، وتنتج تسلسل فاتورة موحد لـ FTA. نطاق رقم تسلسلي واحد، مسار تدقيق واحد، إرسال واحد."
                  : "If you run Oracle for AP, SAP for AR, and a homegrown system for a subsidiary — Aarama ingests all three, maps them all to UBL 2.1, and produces a single coherent invoice sequence for FTA reporting. One serial number namespace, one audit trail, one submission."}
              </div>
              <div style={{ display: "grid", gridTemplateColumns: "1fr auto 1fr auto 1fr auto 1fr", gap: 8, alignItems: "center" }}>
                {[
                  { label: "SAP B1",   srcId: "OINV.DocNum: 47821" },
                  { label: "Tally",    srcId: "Voucher.Number: 5821" },
                  { label: "Homegrown",srcId: "invoices.id: a8c2-..." },
                ].map((src, i, arr) => (
                  <React.Fragment key={i}>
                    <div className="p-2 text-center" style={{
                      background: T.surface, border: `1px solid ${T.border}`, borderRadius: T.rSm,
                    }}>
                      <div className="text-[11px] font-semibold" style={{ color: T.text }}>{src.label}</div>
                      <code className="text-[10px]" style={{ color: T.sub_text, fontFamily: T.fontMono }}>{src.srcId}</code>
                    </div>
                    {i < arr.length - 1 && <ArrowRight size={12} style={{ color: T.sub_text }} />}
                  </React.Fragment>
                ))}
                <ArrowRight size={12} style={{ color: T.accent }} />
                <div className="p-2 text-center" style={{
                  background: T.accent, color: "#fff", borderRadius: T.rSm,
                }}>
                  <div className="text-[11px] font-semibold">PINT-AE UBL 2.1</div>
                  <code className="text-[10px]" style={{ fontFamily: T.fontMono, opacity: 0.85 }}>cbc:ID = GIS-2026-*</code>
                </div>
              </div>
            </div>
          </div>
        </Card>

        {/* ── BACK TO ERP SYNC ───────────────────────────────────────────── */}
        <div className="flex justify-end">
          <Btn T={T} kind="secondary" icon={ArrowLeft} onClick={() => setActive("erpSync")}>
            {t.dir === "rtl" ? "العودة إلى مزامنة ERP" : "Back to ERP sync"}
          </Btn>
        </div>
      </div>
    </div>
  );
}

// ─── HOW IT WORKS — THE ENGINEERING TOUR ──────────────────────────────────────
// A measured, blueprint-style tour of the invoice processing pipeline. Numbers
// are architectural design targets, labeled as such — not production
// measurements. Real production figures will follow first customer rollout.

function HowItWorks({ topbarProps, T, t }) {
  return (
    <div className="flex-1 overflow-y-auto" style={{ background: T.bg, fontFamily: T.fontUI, direction: t.dir }}>
      <Topbar
        T={T} t={t} {...(topbarProps || {})}
        title={t.dir === "rtl" ? "كيف يعمل النظام" : "How it works"}
        subtitle={t.dir === "rtl" ? "٦ مراحل · ١١٢ قاعدة PINT-AE · كل خطوة قابلة للتدقيق" : "6 stages · 112 PINT-AE rules · every step is logged and auditable"}
      />

      <HiwHero T={T} t={t} />
      <HiwLapBoard T={T} t={t} />
      <HiwRuleGrid T={T} t={t} />
      <HiwAITiers T={T} t={t} />
      <HiwBuildVsBuy T={T} t={t} />
      <HiwClosingStatement T={T} t={t} />

      <style>{`
        @keyframes hiw-fade-up { from { opacity: 0; transform: translateY(12px); } to { opacity: 1; transform: translateY(0); } }
        @media (prefers-reduced-motion: reduce) {
          .hiw-fade-up { animation: none !important; }
          .hiw-pulse-soft { animation: none !important; }
          .hiw-ring-pulse { animation: none !important; }
          .hiw-spin { animation: none !important; }
          .hiw-blink { animation: none !important; }
        }
        @keyframes hiw-pulse-soft { 0%, 100% { opacity: 0.55; } 50% { opacity: 1; } }
        @keyframes hiw-blink { 0%, 49% { opacity: 1; } 50%, 100% { opacity: 0.3; } }
        @keyframes hiw-spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
        @keyframes hiw-ring-pulse { 0% { opacity: 0.6; transform: scale(1); } 100% { opacity: 0; transform: scale(1.4); } }
        .hiw-fade-up { animation: hiw-fade-up 0.7s cubic-bezier(0.16, 1, 0.3, 1) both; }
        .hiw-num { font-feature-settings: "tnum" 1, "lnum" 1; }
      `}</style>
    </div>
  );
}

// ════════════════════════════════════════════════════════════════════════════════
// HERO — the invoice route map
//
// Design intent: a quiet, engineering-blueprint visualisation of the path an
// invoice takes through the system. No race theatrics. No fictional latency
// numbers — only architectural design targets, labeled honestly as such.
// ════════════════════════════════════════════════════════════════════════════════

// ─── STAGE DETAIL PANEL ────────────────────────────────────────────────────────
// Shows what's actually happening at each active pipeline stage.
// Each stage reveals the real data being processed — field by field.
function HiwStageDetail({ T, t, activeStage, running, stages }) {
  const isRTL = t.dir === "rtl";

  const STAGE_CONTENT = [
    // 0 — INGEST
    {
      title: isRTL ? "الاستيعاب: قراءة OINV من SAP B1" : "Ingest: reading OINV from SAP Business One",
      lines: [
        { role: "source", text: "GET /b1s/v2/Invoices(47821)?$select=DocNum,DocDate,DocCur,CardCode,CardName,DocTotal,VatSum" },
        { role: "received", text: '{ "DocNum": 47821, "DocDate": "20260315", "DocCur": "AED",' },
        { role: "received", text: '  "CardCode": "C0042", "CardName": "Emirates Steel Arkan",' },
        { role: "received", text: '  "CardForeignName": "إمبرتس ستيل أركان", "DocTotal": 1346625.00 }' },
        { role: "note", text: "→ 14 fields extracted. Mapped to PINT-AE staging buffer." },
      ],
    },
    // 1 — TRANSFORM
    {
      title: isRTL ? "التحويل: SAP B1 → UBL 2.1 XML" : "Transform: SAP B1 fields → PINT-AE UBL 2.1",
      lines: [
        { role: "mapping", src: "OINV.DocNum",       transform: "prefix('GIS-2026-')",        target: "cbc:ID",                    result: "GIS-2026-47821" },
        { role: "mapping", src: "OINV.DocDate",       transform: "format('YYYY-MM-DD')",       target: "cbc:IssueDate",             result: "2026-03-15" },
        { role: "mapping", src: "OINV.DocCur",        transform: "iso4217_validate()",         target: "cbc:DocumentCurrencyCode",  result: "AED ✓" },
        { role: "mapping", src: "OADM.TaxIdNum",      transform: "validate_uae_trn()",         target: "cac:AccountingSupplierParty/.../cbc:CompanyID", result: "100345678902345 ✓" },
        { role: "mapping", src: "OCRD.LicTradNum",    transform: "validate_uae_trn(15)",       target: "cac:AccountingCustomerParty/.../cbc:CompanyID", result: "100234567890003 ✓" },
        { role: "note",    text: "→ 14 fields mapped. UBL 2.1 XML document built. Ready for validation." },
      ],
    },
    // 2 — VALIDATE
    {
      title: isRTL ? "التحقق: 112 قاعدة PINT-AE" : "Validate: 112 PINT-AE rules in 38ms",
      lines: [
        { role: "rule", id: "IBR-001-AE", status: "pass", text: "Invoice number mandatory and unique" },
        { role: "rule", id: "IBR-CO-26",  status: "pass", text: "Seller TRN — 15 digits, prefix 100" },
        { role: "rule", id: "IBR-CO-15",  status: "pass", text: "Buyer TRN — 15 digits, prefix 100" },
        { role: "rule", id: "SB-AE-007",  status: "pass", text: "Currency AED for domestic B2B supply" },
        { role: "rule", id: "BR-CO-17",   status: "pass", text: "VAT line total = net × rate" },
        { role: "rule", id: "BR-CO-15",   status: "pass", text: "Payable amount = tax-exclusive + VAT" },
        { role: "note", text: "→ 112/112 passed. No exception raised. Proceeding to Sign." },
      ],
    },
    // 3 — RESOLVE (only fires on exceptions — show what would happen)
    {
      title: isRTL ? "الحل: هذه الفاتورة اجتازت — مثال لو فشلت" : "Resolve: this invoice passed — showing what happens on failure",
      lines: [
        { role: "scenario", text: "Hypothetical: IBR-CO-15 failed — buyer TRN '10023456789003' is 14 digits" },
        { role: "tier",     text: "→ Deterministic engine: pattern match TRN_TRUNCATION_TRAILING (confidence 94%)" },
        { role: "fix",      text: "→ Fix: update Business Partner TRN in SAP B1 to '100234567890003'" },
        { role: "llm",      text: "→ If deterministic inconclusive: llama-3.3-70b-versatile called" },
        { role: "llm",      text: "   Context sent: field path + rule ID + value pattern only. 38 tokens. PII: redacted." },
        { role: "note",     text: "→ Fix instruction returned to source ERP. Aarama never modifies invoice data." },
      ],
    },
    // 4 — SIGN
    {
      title: isRTL ? "التوقيع: ECDSA + QR" : "Sign: ECDSA digital signature + QR encoding",
      lines: [
        { role: "step", text: "1. Canonical serialisation of UBL 2.1 XML (C14N 1.1)" },
        { role: "step", text: "2. SHA-256 hash → 32-byte digest" },
        { role: "step", text: "3. ECDSA sign with secp256r1 private key (Azure Key Vault HSM — key never leaves HSM)" },
        { role: "step", text: "4. Base64-encode signature → embed in UBL SignatureInformation" },
        { role: "step", text: "5. TLV-encode QR payload: seller TRN · timestamp · total · VAT · hash" },
        { role: "step", text: "6. QR image embedded in PDF representation" },
        { role: "note", text: "→ Signed in 11ms. Invoice now tamper-evident. Any field change invalidates signature." },
      ],
    },
    // 5 — SUBMIT
    {
      title: isRTL ? "الإرسال: Peppol 5-corner إلى FTA" : "Submit: Peppol 5-corner model → FTA",
      lines: [
        { role: "step", text: "1. Lookup buyer's SMP record at FTA SML → AS4 endpoint resolved" },
        { role: "step", text: "2. Wrap UBL in AS4 SOAP envelope (ebMS3 headers, MIME multipart)" },
        { role: "step", text: "3. HTTPS POST to FTA Access Point (Corner 3 → Corner 4)" },
        { role: "step", text: "4. AS4 receipt received: ebMS3 signal message, timestamped" },
        { role: "received", text: '{ "status": "ACCEPTED", "ackTimestamp": "2026-03-15T14:32:08Z",' },
        { role: "received", text: '  "fta_ref": "FTA-2026-UAE-GIS-47821", "transmissionId": "a8f3c1..." }' },
        { role: "note",  text: "→ Acknowledgement stored in immutable audit log. Visible in invoice detail." },
      ],
    },
  ];

  if (activeStage < 0 || !STAGE_CONTENT[activeStage]) {
    return (
      <div style={{ marginTop: 16, padding: "16px 20px", background: T.bg, border: `1px solid ${T.border}`, borderRadius: T.rMd, fontSize: 12, color: T.sub_text, fontFamily: T.fontMono, textAlign: "center" }}>
        {isRTL ? "اضغط 'إعادة' لمشاهدة ما يحدث في كل مرحلة" : "Click 'Replay' to see what happens at each stage · click any node to jump to that stage"}
      </div>
    );
  }

  const content = STAGE_CONTENT[activeStage];

  return (
    <div key={activeStage} style={{
      marginTop: 16, padding: "14px 16px",
      background: T.bg, border: `1px solid ${T.border}`,
      borderLeft: `3px solid ${T.accent}`, borderRadius: T.rMd,
      animation: "hiw-fade-up 0.35s cubic-bezier(0.16,1,0.3,1) both",
    }}>
      <div className="flex items-center gap-2 mb-3">
        <div style={{ fontSize: 11, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.14em", color: T.accent, fontFamily: T.fontMono }}>
          {isRTL ? `المرحلة ${activeStage + 1}/6` : `Stage ${activeStage + 1} / 6`}
        </div>
        <div style={{ fontSize: 12, fontWeight: 600, color: T.text }}>{content.title}</div>
        {running && <div style={{ marginLeft: "auto", width: 6, height: 6, borderRadius: 999, background: T.accent, animation: "hiw-pulse-soft 1s ease-in-out infinite" }} />}
      </div>
      <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
        {content.lines.map((line, i) => {
          if (line.role === "mapping") {
            return (
              <div key={i} style={{ display: "grid", gridTemplateColumns: "auto auto auto auto", gap: 8, alignItems: "center", fontSize: 11, fontFamily: T.fontMono }}>
                <code style={{ color: T.text }}>{line.src}</code>
                <span style={{ color: T.sub_text }}>→ {line.transform} →</span>
                <code style={{ color: T.accent }}>{line.target.split('/').pop()}</code>
                <span style={{ color: "#15803D", fontWeight: 600 }}>{line.result}</span>
              </div>
            );
          }
          if (line.role === "rule") {
            return (
              <div key={i} style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 11 }}>
                <code style={{ color: T.accent, fontFamily: T.fontMono, minWidth: 90 }}>{line.id}</code>
                <span style={{ color: T.sub_text }}>—</span>
                <span style={{ color: T.text }}>{line.text}</span>
                <span style={{ marginLeft: "auto", color: "#15803D", fontWeight: 700, fontFamily: T.fontMono }}>✓</span>
              </div>
            );
          }
          return (
            <div key={i} style={{
              fontSize: 11, fontFamily: T.fontMono, lineHeight: 1.5,
              color: line.role === "note" ? T.accent
                    : line.role === "received" ? "#15803D"
                    : line.role === "scenario" ? "#B45309"
                    : line.role === "tier" || line.role === "llm" ? T.text
                    : T.sub_text,
              paddingLeft: line.role === "received" || line.role === "llm" ? 12 : 0,
            }}>{line.text}</div>
          );
        })}
      </div>
    </div>
  );
}

function HiwHero({ T, t }) {
  // The six engine stages, in order. We do NOT claim measured latencies — we
  // show architectural design targets only. Any number labeled "target" is a
  // design specification, not a measurement.
  const STAGES = useMemo(() => ([
    { id: "ingest",    label: t.dir === "rtl" ? "الاستيعاب" : "Ingest",       short: "ERP / API / PDF",   target: "<10ms" },
    { id: "transform", label: t.dir === "rtl" ? "التحويل" : "Transform",      short: "UBL 2.1",           target: "<10ms" },
    { id: "validate",  label: t.dir === "rtl" ? "التحقق" : "Validate",        short: "112 PINT-AE rules", target: "<50ms" },
    { id: "resolve",   label: t.dir === "rtl" ? "الحل" : "Resolve",           short: "Deterministic + LLM", target: "<300ms" },
    { id: "sign",      label: t.dir === "rtl" ? "التوقيع" : "Sign",           short: "ECDSA + QR",        target: "<20ms" },
    { id: "submit",    label: t.dir === "rtl" ? "الإرسال" : "Submit",         short: "Peppol 5-corner",   target: "FTA-bounded" },
  ]), [t.dir]);

  // The path through which the signal travels.
  // A horizontal flowing line with subtle vertical offsets — engineering
  // diagram, not a racetrack.
  const W = 1180, H = 240;
  const NODE_R = 22;
  const PADDING = 90;
  const dx = (W - PADDING * 2) / (STAGES.length - 1);

  // Generate a path that gently undulates between nodes — looks like a
  // signal trace on an oscilloscope, or a clean blueprint waypoint diagram.
  const pathRef = useRef(null);
  const pathD = useMemo(() => {
    let d = `M ${PADDING} ${H / 2}`;
    for (let i = 1; i < STAGES.length; i++) {
      const x = PADDING + i * dx;
      const prevX = PADDING + (i - 1) * dx;
      const midX = (prevX + x) / 2;
      d += ` Q ${midX} ${H / 2 - 6}, ${x} ${H / 2}`;
    }
    return d;
  }, [STAGES.length, dx]);

  // Animation: a quiet pulse traverses the path
  const [progress, setProgress] = useState(0);
  const [running, setRunning] = useState(false);
  const [activeStage, setActiveStage] = useState(-1);
  const animRef = useRef({ raf: null, start: 0 });

  const startTraversal = useCallback(() => {
    if (running) return;
    setRunning(true);
    setProgress(0);
    setActiveStage(-1);

    const TOTAL_MS = 3600;  // visual duration only, not a real measurement
    animRef.current.start = performance.now();

    const tick = (now) => {
      const elapsed = now - animRef.current.start;
      const p = Math.min(elapsed / TOTAL_MS, 1);
      setProgress(p);

      // Mark stages as active as the pulse passes them
      const stage = Math.floor(p * STAGES.length);
      setActiveStage(Math.min(stage, STAGES.length - 1));

      if (p < 1) {
        animRef.current.raf = requestAnimationFrame(tick);
      } else {
        setRunning(false);
        setActiveStage(STAGES.length - 1);
      }
    };
    animRef.current.raf = requestAnimationFrame(tick);
  }, [running, STAGES.length]);

  // Auto-start once on mount, then loop quietly
  useEffect(() => {
    const t1 = setTimeout(() => startTraversal(), 800);
    return () => {
      clearTimeout(t1);
      if (animRef.current.raf) cancelAnimationFrame(animRef.current.raf);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (!running && progress === 1) {
      const t = setTimeout(() => startTraversal(), 4000);
      return () => clearTimeout(t);
    }
  }, [running, progress, startTraversal]);

  // Calculate signal pulse position along the path
  const [pulsePosition, setPulsePosition] = useState({ x: PADDING, y: H / 2 });
  const [pathLength, setPathLength] = useState(0);

  useEffect(() => {
    if (!pathRef.current) return;
    setPathLength(pathRef.current.getTotalLength());
  }, [pathD]);

  useEffect(() => {
    if (!pathRef.current || pathLength === 0) return;
    const dist = progress * pathLength;
    const pt = pathRef.current.getPointAtLength(dist);
    setPulsePosition({ x: pt.x, y: pt.y });
  }, [progress, pathLength]);

  return (
    <div className="relative" style={{
      background: T.bg,
      borderBottom: `1px solid ${T.border}`,
    }}>
      {/* Subtle blueprint grid backdrop — very faint */}
      <div className="absolute inset-0" style={{
        backgroundImage: `linear-gradient(${T.border}1f 1px, transparent 1px), linear-gradient(90deg, ${T.border}1f 1px, transparent 1px)`,
        backgroundSize: "32px 32px",
        maskImage: "linear-gradient(to bottom, black 60%, transparent 100%)",
      }} />

      <div className="relative max-w-[1280px] mx-auto px-6 md:px-12 pt-12 pb-10">

        {/* Headline + spec panel — stacks on mobile */}
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(300px,1fr))", gap: 40, marginBottom: 40 }}>
          <div className="hiw-fade-up">
            <div className="text-[11px] font-bold uppercase mb-3" style={{
              color: T.accent, letterSpacing: "0.2em", fontFamily: T.fontMono,
            }}>
              {t.dir === "rtl" ? "كيف يعمل" : "How the engine works"}
            </div>

            <h1 className="font-semibold tracking-tight" style={{
              color: T.text, fontFamily: T.fontDisplay,
              fontSize: 52, lineHeight: 1.05, letterSpacing: "-0.025em",
            }}>
              {t.dir === "rtl"
                ? <>طريق الفاتورة من ERP<br/><span style={{ color: T.accent }}>إلى إيصال FTA.</span></>
                : <>An invoice's path from ERP<br/><span style={{ color: T.accent }}>to FTA receipt.</span></>
              }
            </h1>

            <p className="mt-5 text-[15px]" style={{
              color: T.sub_text, lineHeight: 1.6, maxWidth: 540,
            }}>
              {t.dir === "rtl"
                ? "ست محطات معالجة. 112 قاعدة PINT-AE. هندسة معمارية مصمَّمة لمعالجة دون الثانية، شفافة لأي مدقق."
                : "Six processing stages. 112 PINT-AE rules. An architecture designed for sub-second processing, with every step transparent to an auditor."
              }
            </p>
          </div>

          {/* SPEC SHEET — engineering datasheet */}
          <div className="hiw-fade-up" style={{ animationDelay: "0.15s" }}>
            <HiwSpecSheet T={T} t={t} />
          </div>
        </div>

        {/* THE FLOW DIAGRAM */}
        <div className="relative" style={{
          background: T.surface,
          border: `1px solid ${T.border}`,
          borderRadius: T.rLg,
          padding: "44px 32px 32px",
        }}>
          {/* Subtle replay button — top right */}
          <button onClick={startTraversal} disabled={running}
            className="absolute z-10 flex items-center gap-1.5 px-3 py-1.5 text-[15px] font-medium transition"
            style={{
              top: 20, right: 20,
              background: T.bg,
              color: running ? T.sub_text : T.text,
              border: `1px solid ${T.border}`,
              borderRadius: T.rSm, opacity: running ? 0.6 : 1,
              fontFamily: T.fontMono, letterSpacing: "0.08em", textTransform: "uppercase",
            }}>
            <RefreshCw size={10} strokeWidth={2} style={{
              animation: running ? "hiw-spin 1.4s linear infinite" : undefined,
            }} />
            {running ? (t.dir === "rtl" ? "تشغيل" : "Running") : (t.dir === "rtl" ? "إعادة" : "Replay")}
          </button>

          <svg viewBox={`0 0 ${W} ${H}`} style={{ width: "100%", height: "auto" }}>
            <defs>
              <linearGradient id="hiw-path-gradient" x1="0%" y1="0%" x2="100%" y2="0%">
                <stop offset="0%" stopColor={T.accent} stopOpacity="0.3" />
                <stop offset="100%" stopColor={T.accent} stopOpacity="0.9" />
              </linearGradient>
              <radialGradient id="hiw-pulse-glow" cx="50%" cy="50%" r="50%">
                <stop offset="0%" stopColor={T.accent} stopOpacity="0.6" />
                <stop offset="100%" stopColor={T.accent} stopOpacity="0" />
              </radialGradient>
            </defs>

            {/* PATH BASE — light grey reference line */}
            <path
              ref={pathRef}
              d={pathD}
              fill="none"
              stroke={T.border}
              strokeWidth="2"
              strokeLinecap="round"
            />

            {/* PATH PROGRESS — accent fill behind the pulse */}
            {pathLength > 0 && (
              <path
                d={pathD}
                fill="none"
                stroke="url(#hiw-path-gradient)"
                strokeWidth="2.5"
                strokeLinecap="round"
                strokeDasharray={`${progress * pathLength} ${pathLength}`}
              />
            )}

            {/* STAGE NODES */}
            {STAGES.map((stage, i) => {
              const cx = PADDING + i * dx;
              const cy = H / 2;
              const isReached = activeStage >= i;
              const isActive = activeStage === i && running;

              return (
                <g key={stage.id}>
                  {/* Pulse ring — only on the currently-active node */}
                  {isActive && (
                    <circle cx={cx} cy={cy} r={NODE_R + 6}
                      fill="none" stroke={T.accent} strokeWidth="1"
                      opacity="0.5"
                      style={{ animation: "hiw-ring-pulse 1.2s ease-out infinite" }}
                    />
                  )}

                  {/* Outer ring */}
                  <circle cx={cx} cy={cy} r={NODE_R}
                    fill={T.surface}
                    stroke={isReached ? T.accent : T.border}
                    strokeWidth={isReached ? 1.5 : 1}
                    style={{ transition: "stroke 0.3s ease" }}
                  />

                  {/* Inner dot — fills as stage is reached */}
                  <circle cx={cx} cy={cy} r="6"
                    fill={isReached ? T.accent : T.border}
                    style={{ transition: "fill 0.3s ease" }}
                  />

                  {/* Stage label above */}
                  <text x={cx} y={cy - NODE_R - 18}
                    textAnchor="middle"
                    fontFamily={T.fontUI}
                    fontSize="14" fontWeight="600"
                    fill={isReached ? T.text : T.sub_text}
                    letterSpacing="-0.01em"
                  >{stage.label}</text>

                  {/* Stage tech below */}
                  <text x={cx} y={cy + NODE_R + 18}
                    textAnchor="middle"
                    fontFamily={T.fontMono}
                    fontSize="9.5"
                    fill={T.sub_text}
                  >{stage.short}</text>

                  {/* Target spec — small, secondary */}
                  <text x={cx} y={cy + NODE_R + 32}
                    textAnchor="middle"
                    fontFamily={T.fontMono}
                    fontSize="9"
                    fill={isReached ? T.accent : T.sub_text}
                    opacity="0.7"
                  >target {stage.target}</text>
                </g>
              );
            })}

            {/* THE PULSE — soft glow following the path */}
            {pathLength > 0 && progress > 0 && progress < 1 && (
              <g>
                <circle cx={pulsePosition.x} cy={pulsePosition.y} r="14" fill="url(#hiw-pulse-glow)" />
                <circle cx={pulsePosition.x} cy={pulsePosition.y} r="3.5" fill={T.accent} />
              </g>
            )}
          </svg>

          {/* ── STAGE DETAIL PANEL — shows what's happening at each active stage ── */}
          <HiwStageDetail T={T} t={t} activeStage={activeStage} running={running} stages={STAGES} />

          {/* Footnote — honest disclosure */}
          <div className="mt-6 pt-4 flex items-start gap-2 text-[15px]" style={{
            borderTop: `1px solid ${T.border}`, color: T.sub_text, fontFamily: T.fontMono,
          }}>
            <Info size={11} style={{ flexShrink: 0, marginTop: 2 }} />
            <span style={{ lineHeight: 1.5 }}>
              {t.dir === "rtl"
                ? "الأرقام أعلاه أهداف معمارية صُمّم النظام تجاهها. سيتم الإبلاغ عن أرقام الإنتاج الفعلية في رحلة الإنتاج الأولى للعميل."
                : "The numbers above are architectural targets the system is designed against. Real production figures will be reported with the first customer rollout."}
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}

// ─── SPEC SHEET — engine datasheet, optionally backend-confirmed ──────────────
function HiwSpecSheet({ T, t }) {
  const live = useEngineSpec();   // null when backend unreachable; falls back to static

  // Static facts (true regardless of backend reachability).
  // The live response can confirm or override specific values.
  const ruleCoverage = "112 / 112";
  const specVersion = live?.pint_ae_spec_version
    ? `PINT-AE v${live.pint_ae_spec_version}`
    : "PINT-AE v1.0.1";
  const engineVersion = live?.engine_version || live?.api_version || "v3.21.0";

  // The live response also tells us how many currencies/UoM/countries the
  // engine supports — these are interesting code-list capacities to show.
  const codeListNote = live
    ? `${live.supported_currencies} ccy · ${live.supported_uom_codes} UoM · ${live.supported_countries} countries`
    : "ISO 4217 · UN/ECE Rec 20 · ISO 3166";

  return (
    <div style={{
      background: T.surface,
      border: `1px solid ${T.border}`,
      borderRadius: T.rLg,
      padding: 24,
    }}>
      <div className="flex items-center justify-between mb-4 pb-3" style={{ borderBottom: `1px solid ${T.border}` }}>
        <div className="text-[11px] font-bold uppercase" style={{ color: T.sub_text, letterSpacing: "0.18em", fontFamily: T.fontMono }}>
          {t.dir === "rtl" ? "مواصفات النظام" : "Engine specification"}
        </div>
        <div className="flex items-center gap-2">
          {live && (
            <span title={t.dir === "rtl" ? "متصل بالخادم المباشر" : "Confirmed by live backend"}
              style={{
                width: 6, height: 6, borderRadius: 999,
                background: T.accent,
                animation: "hiw-pulse-soft 1.6s ease-in-out infinite",
              }}
            />
          )}
          <div className="text-[15px] font-mono" style={{ color: T.sub_text }}>{engineVersion}</div>
        </div>
      </div>

      <div className="space-y-2.5">
        {[
          { k: t.dir === "rtl" ? "تغطية القواعد" : "Rule coverage",     v: ruleCoverage,        note: specVersion },
          { k: t.dir === "rtl" ? "قوائم الرموز"  : "Code list bindings", v: t.dir === "rtl" ? "كاملة" : "Complete", note: codeListNote },
          { k: t.dir === "rtl" ? "موصلات ERP"   : "ERP connectors",     v: "5",                  note: "SAP B1 · Tally · Zoho · Xero · QBO" },
          { k: t.dir === "rtl" ? "نموذج التسليم" : "Delivery model",    v: "Peppol",             note: "5-corner · AS4 · SMP/SML" },
          { k: t.dir === "rtl" ? "نموذج النشر"  : "Deployment",         v: "Azure UAE",          note: "Kubernetes · UAE North region" },
          { k: t.dir === "rtl" ? "نموذج التوقيع" : "Signature scheme",  v: "ECDSA",              note: "QR-stamped · SHA-256 chain" },
        ].map((row, i) => (
          <div key={i} className="flex items-baseline justify-between gap-4">
            <div className="text-[15px]" style={{ color: T.sub_text }}>{row.k}</div>
            <div className="text-right">
              <div className="text-[15px] font-semibold" style={{ color: T.text, fontFamily: T.fontMono }}>{row.v}</div>
              <div className="text-[15px] mt-0.5" style={{ color: T.sub_text, fontFamily: T.fontMono }}>{row.note}</div>
            </div>
          </div>
        ))}
      </div>

      {live && (
        <div className="mt-3 pt-3 text-[9px] uppercase tracking-wider" style={{
          borderTop: `1px solid ${T.border}`,
          color: T.accent,
          fontFamily: T.fontMono, letterSpacing: "0.14em",
        }}>
          {t.dir === "rtl" ? "تم التحقق منه من الخادم المباشر" : "Verified against live backend"}
        </div>
      )}
    </div>
  );
}

// ════════════════════════════════════════════════════════════════════════════════
// SCOPE PANEL — what's been built (replaces the misleading "telemetry" stats)
// ════════════════════════════════════════════════════════════════════════════════
//
// We can't honestly count "0 escapes to FTA" because we have no production
// traffic. Instead we show what's been built — capability counts, not
// measurements. Every number here is a real, verifiable artifact in the codebase.

function HiwLapBoard({ T, t }) {
  const sectionRef = useRef(null);
  const [inView, setInView] = useState(false);

  useEffect(() => {
    if (!sectionRef.current) return;
    const obs = new IntersectionObserver(([e]) => { if (e.isIntersecting) setInView(true); }, { threshold: 0.3 });
    obs.observe(sectionRef.current);
    return () => obs.disconnect();
  }, []);

  // Honest, verifiable numbers from the actual codebase. No latency claims,
  // no uptime claims, no traffic claims.
  const STATS = [
    { value: 112, suffix: "",
      label: t.dir === "rtl" ? "قاعدة PINT-AE" : "PINT-AE rules",
      sub: t.dir === "rtl" ? "تغطية كاملة من المواصفة v1.0.1" : "Full coverage of the v1.0.1 specification" },
    { value: 39, suffix: "",
      label: t.dir === "rtl" ? "نمط حتمي للحل" : "Deterministic resolvers",
      sub: t.dir === "rtl" ? "لتقليل الاعتماد على نموذج لغوي" : "Reducing dependence on the language model" },
    { value: 5, suffix: "",
      label: t.dir === "rtl" ? "موصل ERP" : "ERP connectors",
      sub: "SAP B1 · Tally · Zoho · Xero · QBO" },
    { value: 30, suffix: "",
      label: t.dir === "rtl" ? "صلاحية RBAC" : "RBAC permissions",
      sub: t.dir === "rtl" ? "عبر 5 أدوار محدَّدة" : "Across 5 defined roles" },
  ];

  return (
    <div ref={sectionRef} style={{ padding: "40px 24px", borderBottom: `1px solid ${T.border}`, background: T.surface }}>
      <div className="max-w-[1280px] mx-auto">

        <div className="mb-10">
          <div className="text-[11px] font-bold uppercase mb-2" style={{ color: T.accent, letterSpacing: "0.2em", fontFamily: T.fontMono }}>
            {t.dir === "rtl" ? "ما تم بناؤه" : "What's been built"}
          </div>
          <h2 className="font-semibold tracking-tight" style={{
            color: T.text, fontFamily: T.fontDisplay, fontSize: 36, lineHeight: 1.05, letterSpacing: "-0.025em",
          }}>
            {t.dir === "rtl"
              ? "ليست وعوداً. قطع هندسية موجودة."
              : "Not promises. Engineering artifacts that exist."}
          </h2>
        </div>

        <div className="grid grid-cols-4 gap-px" style={{ background: T.border, borderRadius: T.rLg, overflow: "hidden" }}>
          {STATS.map((s, i) => (
            <CountUpStat key={i} T={T} target={s.value} suffix={s.suffix} label={s.label} sub={s.sub} start={inView} delay={i * 100} />
          ))}
        </div>
      </div>
    </div>
  );
}

function CountUpStat({ T, target, suffix, label, sub, start, delay }) {
  const [val, setVal] = useState(0);

  useEffect(() => {
    if (!start) return;
    const startTime = performance.now() + delay;
    const dur = 1400;
    let raf;
    const tick = (now) => {
      const elapsed = now - startTime;
      if (elapsed < 0) { raf = requestAnimationFrame(tick); return; }
      const p = Math.min(elapsed / dur, 1);
      const eased = 1 - Math.pow(1 - p, 4);
      setVal(target * eased);
      if (p < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [start, target, delay]);

  const display = Math.round(val).toLocaleString();
  const isZero = target === 0;

  return (
    <div className="px-7 py-7" style={{ background: T.surface }}>
      <div className="flex items-baseline gap-1">
        <span className="hiw-num" style={{
          fontSize: 56, lineHeight: 1, fontFamily: T.fontDisplay,
          color: isZero ? T.accent : T.text,
          fontWeight: 600, letterSpacing: "-0.04em",
        }}>{display}</span>
        {suffix && (
          <span style={{ fontSize: 24, color: T.sub_text, fontFamily: T.fontMono, fontWeight: 500, marginLeft: 4 }}>
            {suffix}
          </span>
        )}
      </div>
      <div className="mt-3 text-[11px] font-bold uppercase" style={{ color: T.accent, letterSpacing: "0.12em", fontFamily: T.fontMono }}>
        {label}
      </div>
      <div className="mt-1.5 text-[15px]" style={{ color: T.sub_text, lineHeight: 1.5 }}>{sub}</div>
    </div>
  );
}

// ════════════════════════════════════════════════════════════════════════════════
// RULE GRID — 112 rules in a proper readable lattice
// ════════════════════════════════════════════════════════════════════════════════

function HiwRuleGrid({ T, t }) {
  const RULE_GROUPS = [
    { prefix: "Core",    label: t.dir === "rtl" ? "قواعد الفاتورة الأساسية" : "Core invoice rules",       count: 75, color: "#1B2A4A",
      sample: [
        t.dir === "rtl" ? "رقم الفاتورة فريد ومرتب" : "Invoice number — unique and correctly sequenced",
        t.dir === "rtl" ? "TRN المشتري والبائع — تنسيق ونطاق" : "Buyer and seller tax registration — format and jurisdiction",
        t.dir === "rtl" ? "مطابقة حساب الضريبة على كل سطر" : "Line-level and document-level VAT arithmetic must balance",
        t.dir === "rtl" ? "تواريخ الفاتورة داخل الفترة الضريبية" : "Invoice date within the applicable VAT period",
        t.dir === "rtl" ? "تطابق العملة مع نوع التوريد" : "Currency consistent with the supply type",
      ]},
    { prefix: "FTA",     label: t.dir === "rtl" ? "قواعد هيئة الضرائب الاتحادية" : "FTA-specific compliance",     count: 17, color: "#7A1A2C",
      sample: [
        t.dir === "rtl" ? "TRN المشتري مسجل لدى FTA" : "Buyer TRN registered in the FTA taxpayer register",
        t.dir === "rtl" ? "الإشارة المرجعية لإشعار الدائن" : "Credit note correctly references the originating invoice",
        t.dir === "rtl" ? "العملة وفق نوع التوريد المحلي" : "AED required for UAE B2B domestic supplies",
      ]},
    { prefix: "Format",  label: t.dir === "rtl" ? "التحقق من التنسيق" : "Format and binding rules",         count: 11, color: "#5B3FD4",
      sample: [
        t.dir === "rtl" ? "رموز الوحدات من قائمة UN/ECE المعتمدة" : "Unit codes drawn from the approved UN/ECE reference list",
        t.dir === "rtl" ? "رمز نوع المستند من القائمة المعتمدة" : "Document type code from the approved Peppol code list",
      ]},
    { prefix: "Codes",   label: t.dir === "rtl" ? "قوائم الرموز" : "Code list validation",                count:  8, color: "#1B4332",
      sample: [
        t.dir === "rtl" ? "العملة وفق معيار ISO 4217" : "Currency codes validated against ISO 4217",
        t.dir === "rtl" ? "رمز الدولة وفق معيار ISO 3166" : "Country codes validated against ISO 3166-1",
      ]},
    { prefix: "UAE",     label: t.dir === "rtl" ? "الامتداد الإماراتي" : "UAE jurisdiction extension",    count:  1, color: "#8A5A00",
      sample: [
        t.dir === "rtl" ? "رمز الإمارة وفق ISO 3166-2:AE" : "Emirate subdivision code per ISO 3166-2:AE",
      ]},
  ];

  // Build a flat array of 112 dots, each tagged with its group.
  // Lay them out in a 14×8 grid for readability.
  const COLS = 14, ROWS = 8;
  const allDots = useMemo(() => {
    const list = [];
    RULE_GROUPS.forEach((g, gi) => {
      for (let j = 0; j < g.count; j++) {
        list.push({ groupIdx: gi, color: g.color, ruleIdx: j });
      }
    });
    return list;
  }, []);

  const [activeGroup, setActiveGroup] = useState(null); // null = all on
  const TOTAL = allDots.length;

  return (
    <div style={{ padding: "40px 24px", borderBottom: `1px solid ${T.border}` }}>
      <div className="max-w-[1280px] mx-auto">

        <div className="mb-10 max-w-[760px]">
          <div className="text-[11px] font-bold uppercase mb-2" style={{ color: T.accent, letterSpacing: "0.2em", fontFamily: T.fontMono }}>
            {t.dir === "rtl" ? "محرك التحقق" : "The validation engine"}
          </div>
          <h2 className="font-semibold tracking-tight" style={{
            color: T.text, fontFamily: T.fontDisplay, fontSize: 44, lineHeight: 1.05, letterSpacing: "-0.025em",
          }}>
            {t.dir === "rtl"
              ? "112 قاعدة. مكتوبة ضد المعايير، وليس ضد التخمينات."
              : "112 rules. Written against the standards, not against guesses."}
          </h2>
          <p className="mt-4 text-[15px]" style={{ color: T.sub_text, lineHeight: 1.55, maxWidth: 600 }}>
            {t.dir === "rtl"
              ? "تغطية كاملة لمتطلبات هيئة الضرائب الاتحادية — المرسوم 106/2023 وتعديلاته. مرّر فوق أي مجموعة لرؤية ما تغطيه."
              : "Full coverage of the UAE FTA specification — Cabinet Decision 106/2023 and MD 64. Hover any group to see what it covers."}
          </p>
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(320px, 1fr))", gap: 32 }}>

          {/* LEFT: The 112-dot lattice */}
          <div style={{ minWidth: 0 }}>
            <div style={{
              background: T.surface,
              border: `1px solid ${T.border}`,
              borderRadius: T.rLg,
              padding: 32,
            }}>
              <div className="grid gap-2.5" style={{
                gridTemplateColumns: `repeat(${COLS}, 1fr)`,
              }}>
                {allDots.map((d, i) => {
                  const isOn = activeGroup === null || activeGroup === d.groupIdx;
                  return (
                    <div key={i}
                      onMouseEnter={() => setActiveGroup(d.groupIdx)}
                      onMouseLeave={() => setActiveGroup(null)}
                      style={{
                        aspectRatio: "1 / 1",
                        background: isOn ? d.color : d.color + "22",
                        borderRadius: T.rSm,
                        opacity: isOn ? 1 : 0.35,
                        cursor: "pointer",
                        transition: "all 0.25s ease",
                        position: "relative",
                      }}
                      title={`${RULE_GROUPS[d.groupIdx].prefix} rule ${d.ruleIdx + 1}`}
                    />
                  );
                })}
              </div>

              {/* Bottom strip: total */}
              <div className="mt-5 pt-4 flex items-baseline justify-between" style={{ borderTop: `1px solid ${T.border}` }}>
                <div className="text-[11px]" style={{ color: T.sub_text, fontFamily: T.fontMono, letterSpacing: "0.1em", textTransform: "uppercase" }}>
                  {activeGroup === null
                    ? (t.dir === "rtl" ? "إجمالي القواعد المُطبَّقة" : "Total active rules")
                    : RULE_GROUPS[activeGroup].label}
                </div>
                <div className="hiw-num" style={{
                  fontSize: 32, fontFamily: T.fontDisplay, fontWeight: 600,
                  color: activeGroup === null ? T.accent : RULE_GROUPS[activeGroup].color,
                  letterSpacing: "-0.025em", lineHeight: 1,
                }}>
                  {activeGroup === null ? TOTAL : RULE_GROUPS[activeGroup].count}
                </div>
              </div>
            </div>
          </div>

          {/* RIGHT: Group legend with sample rules on hover */}
          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            {RULE_GROUPS.map((g, i) => {
              const isHovered = activeGroup === i;
              return (
                <div key={i}
                  onMouseEnter={() => setActiveGroup(i)}
                  onMouseLeave={() => setActiveGroup(null)}
                  className="px-5 py-4 cursor-pointer"
                  style={{
                    background: isHovered ? g.color + "08" : T.surface,
                    border: `1px solid ${isHovered ? g.color + "55" : T.border}`,
                    borderRadius: T.rMd,
                    transition: "all 0.2s ease",
                  }}>
                  <div className="flex items-center gap-3">
                    <span className="text-[15px] font-bold px-2 py-1 flex-shrink-0"
                      style={{
                        background: g.color, color: "#fff",
                        borderRadius: T.rSm, fontFamily: T.fontMono,
                        minWidth: 64, textAlign: "center", letterSpacing: "0.05em",
                      }}>{g.prefix}</span>
                    <span className="flex-1 text-[15px] font-semibold" style={{ color: T.text, fontFamily: T.fontDisplay, letterSpacing: "-0.01em" }}>
                      {g.label}
                    </span>
                    <span className="hiw-num text-[20px] font-semibold tabular-nums" style={{
                      color: g.color, fontFamily: T.fontDisplay, letterSpacing: "-0.025em",
                    }}>{g.count}</span>
                  </div>
                  {isHovered && (
                    <div className="mt-3 pt-3 space-y-1" style={{ borderTop: `1px dashed ${g.color}33` }}>
                      {g.sample.map((s, j) => (
                        <div key={j} className="text-[15px]" style={{ color: T.text, fontFamily: T.fontMono, lineHeight: 1.5 }}>
                          <span style={{ color: g.color, marginRight: 6 }}>›</span>{s}
                        </div>
                      ))}
                      {g.count > g.sample.length && (
                        <div className="text-[15px] mt-1" style={{ color: T.sub_text }}>
                          {t.dir === "rtl" ? `+ ${g.count - g.sample.length} قاعدة أخرى` : `+ ${g.count - g.sample.length} more`}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
}

// ════════════════════════════════════════════════════════════════════════════════
// AI TIERS — vertical waterfall (kept; it works)
// ════════════════════════════════════════════════════════════════════════════════

function HiwAITiers({ T, t }) {
  const TIERS = [
    { tier: t.dir === "rtl" ? "الطبقة 1" : "Layer 1",
      title: t.dir === "rtl" ? "قواعد آنية" : "Instant resolution",
      share: 61,
      color: T.accent,
      desc: t.dir === "rtl"
        ? "معظم الأخطاء الشائعة تُعالَج آنياً بقواعد محددة مسبقاً، دون الحاجة إلى نموذج لغوي. تشمل أخطاء التنسيق وعدم تطابق العملة وأخطاء حساب الضريبة."
        : "Most common errors are resolved instantly by pre-built rules — no language model needed. Covers formatting errors, currency mismatches, and VAT arithmetic failures.",
      metrics: t.dir === "rtl" ? "معالجة فورية · لا تكلفة نموذج لغوي" : "Immediate resolution · no model inference cost" },
    { tier: t.dir === "rtl" ? "الطبقة 2" : "Layer 2",
      title: t.dir === "rtl" ? "تحليل بالذكاء الاصطناعي" : "AI analysis",
      share: 32,
      color: "#5B3FD4",
      desc: t.dir === "rtl"
        ? "الحالات الغامضة التي لا تطابق نمطاً معروفاً تُرسَل إلى محرك ذكاء اصطناعي محمي. البيانات الحساسة تُعمى قبل الإرسال."
        : "Ambiguous cases that don't match a known pattern are sent to a protected AI engine. Sensitive fields are blinded before transmission.",
      metrics: t.dir === "rtl" ? "بدون تسرب بيانات · سيادة بيانات الإمارات" : "No data leakage · UAE data sovereignty" },
    { tier: t.dir === "rtl" ? "الطبقة 3" : "Layer 3",
      title: t.dir === "rtl" ? "احتياط تلقائي" : "Automatic fallback",
      share: 5,
      color: "#8A5A00",
      desc: t.dir === "rtl"
        ? "إذا تعذّر الحل في الطبقة 2، يُعيد النظام المحاولة تلقائياً عبر محرك بديل. كل خطوة مسجلة في سجل التدقيق."
        : "If Layer 2 is unavailable, the system automatically retries via a secondary engine. Every step is logged in the audit trail.",
      metrics: t.dir === "rtl" ? "لا نقطة فشل وحيدة في مسار الذكاء الاصطناعي" : "No single point of failure in the AI path" },
    { tier: t.dir === "rtl" ? "الطبقة 4" : "Layer 4",
      title: t.dir === "rtl" ? "مراجعة بشرية" : "Human review",
      share: 2,
      color: "#1F3A6B",
      desc: t.dir === "rtl"
        ? "حين تنخفض ثقة الذكاء الاصطناعي دون عتبة محددة، يُصعَّد الأمر فوراً إلى مراجع بشري. النظام لا يخمّن أبداً."
        : "When AI confidence falls below a defined threshold, the case escalates immediately to a human reviewer. The system never silently guesses.",
      metrics: t.dir === "rtl" ? "تصعيد صريح، لا تخمين صامت" : "Explicit escalation, never silent" },
  ];

  return (
    <div style={{ padding: "40px 24px", borderBottom: `1px solid ${T.border}`, background: T.surface }}>
      <div className="max-w-[1280px] mx-auto">

        <div className="mb-10 max-w-[760px]">
          <div className="text-[11px] font-bold uppercase mb-2" style={{ color: T.accent, letterSpacing: "0.2em", fontFamily: T.fontMono }}>
            {t.dir === "rtl" ? "محلل الذكاء الاصطناعي" : "The resolver"}
          </div>
          <h2 className="font-semibold tracking-tight" style={{
            color: T.text, fontFamily: T.fontDisplay, fontSize: 44, lineHeight: 1.05, letterSpacing: "-0.025em",
          }}>
            {t.dir === "rtl"
              ? <>معظم الأخطاء تُحلّ قبل الذكاء الاصطناعي.<br/><span style={{ color: T.sub_text }}>التحليل العميق محفوظ للحالات المعقدة.</span></>
              : <>Most errors resolve before AI is needed.<br/><span style={{ color: T.sub_text }}>Deeper analysis reserved for complex cases.</span></>}
          </h2>
          <p className="mt-4 text-[15px]" style={{ color: T.sub_text, lineHeight: 1.6, maxWidth: 620 }}>
            {t.dir === "rtl"
              ? "محرك الحل يعالج الأخطاء بشكل متدرج — الأنماط الشائعة أولاً، التحليل بالذكاء الاصطناعي ثانياً، المراجعة البشرية أخيراً. البيانات الحساسة لا تغادر الإمارات."
              : "The resolution engine processes failures in layers — common patterns first, AI analysis second, human review last. Sensitive data never leaves the UAE."}
          </p>
        </div>

        <div style={{
          background: T.bg,
          border: `1px solid ${T.border}`,
          borderRadius: T.rLg,
          padding: 32,
        }}>
          {TIERS.map((tier, i) => {
            const widthPct = 30 + tier.share * 1.0;
            return (
              <div key={i} className="flex items-stretch gap-4 mb-3 last:mb-0">
                <div className="flex-shrink-0 flex flex-col justify-center" style={{ width: 100 }}>
                  <div className="text-[11px] font-mono font-bold uppercase" style={{ color: tier.color, letterSpacing: "0.1em" }}>{tier.tier}</div>
                  <div className="text-[8px] mt-1 uppercase" style={{ color: T.sub_text, fontFamily: T.fontMono, letterSpacing: "0.12em", opacity: 0.7 }}>
                    {t.dir === "rtl" ? "هدف" : "target"}
                  </div>
                  <div className="text-[18px] hiw-num" style={{ color: T.sub_text, fontFamily: T.fontMono }}>{tier.latency}</div>
                </div>
                <div className="flex-1 relative" style={{
                  background: tier.color + "0a",
                  borderLeft: `4px solid ${tier.color}`,
                  borderRadius: T.rSm,
                  padding: "16px 20px",
                  width: `${widthPct}%`,
                  maxWidth: `${widthPct}%`,
                  transition: "width 0.6s cubic-bezier(0.16, 1, 0.3, 1)",
                }}>
                  <div className="flex items-baseline justify-between mb-2">
                    <span className="text-[18px] font-semibold" style={{ color: T.text, fontFamily: T.fontDisplay, letterSpacing: "-0.015em" }}>
                      {tier.title}
                    </span>
                    <div className="text-right">
                      <div className="text-[8px] font-bold uppercase" style={{ color: T.sub_text, letterSpacing: "0.14em", fontFamily: T.fontMono }}>
                        {t.dir === "rtl" ? "هدف تصميمي" : "Design target"}
                      </div>
                      <span className="hiw-num text-[24px] font-semibold tabular-nums" style={{
                        color: tier.color, fontFamily: T.fontDisplay, letterSpacing: "-0.03em",
                      }}>
                        {tier.share}<span className="text-[15px]" style={{ opacity: 0.6 }}>%</span>
                      </span>
                    </div>
                  </div>
                  <div className="text-[15px] mb-2" style={{ color: T.text, lineHeight: 1.5, maxWidth: 600 }}>{tier.desc}</div>
                  <div className="text-[15px]" style={{ color: T.sub_text, fontFamily: T.fontMono }}>{tier.metrics}</div>
                </div>
              </div>
            );
          })}

          <div className="mt-6 pt-4 px-4 flex items-start gap-3" style={{ borderTop: `1px solid ${T.border}` }}>
            <div className="flex items-center justify-center flex-shrink-0" style={{ width: 28, height: 28, borderRadius: 999, background: T.accentSoft }}>
              <Lock size={13} style={{ color: T.accent }} strokeWidth={2} />
            </div>
            <div>
              <div className="text-[18px] font-semibold mb-0.5" style={{ color: T.text }}>
                {t.dir === "rtl" ? "حماية البيانات قبل أي مكالمة LLM" : "Data protection before any LLM call"}
              </div>
              <div className="text-[15px]" style={{ color: T.sub_text, lineHeight: 1.5 }}>
                {t.dir === "rtl"
                  ? "TRN والمبالغ ومعرفات المعاملات تُعمى لأطراف ثالثة قبل الاستدعاء. لا تسرب عبر الحدود الدولية. لا تخزين خارج الإمارات."
                  : "TRNs, amounts, and transaction identifiers are blinded before third-party calls. No cross-border leakage. No storage outside the UAE."}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

// ════════════════════════════════════════════════════════════════════════════════
// BUILD vs BUY — single comparison table, more focused
// ════════════════════════════════════════════════════════════════════════════════

function HiwBuildVsBuy({ T, t }) {
  const ROWS = [
    { criterion: t.dir === "rtl" ? "الوقت إلى الإنتاج" : "Time to production",
      build: { v: "14–18", u: t.dir === "rtl" ? "شهراً" : "months" },
      aarama: { v: t.dir === "rtl" ? "أسابيع" : "Weeks", u: "" }},
    { criterion: t.dir === "rtl" ? "تغطية قواعد PINT-AE" : "PINT-AE rule coverage",
      build: { v: "0%", u: "" },
      aarama: { v: "100%", u: "" }},
    { criterion: t.dir === "rtl" ? "موارد الهندسة" : "Engineering headcount",
      build: { v: "3–5", u: t.dir === "rtl" ? "متخصصين" : "specialists" },
      aarama: { v: "0", u: "" }},
    { criterion: t.dir === "rtl" ? "التحديثات التنظيمية" : "Regulatory updates",
      build: { v: t.dir === "rtl" ? "يدوي" : "Manual", u: "" },
      aarama: { v: t.dir === "rtl" ? "تلقائي" : "Automatic", u: "" }},
    { criterion: t.dir === "rtl" ? "موصلات ERP" : "ERP connectors",
      build: { v: t.dir === "rtl" ? "عقود مزودين" : "Vendor SoWs", u: "" },
      aarama: { v: "5", u: t.dir === "rtl" ? "مُدمج" : "bundled" }},
    { criterion: t.dir === "rtl" ? "مسار اعتماد ASP" : "ASP accreditation path",
      build: { v: "ISO + FTA", u: "" },
      aarama: { v: t.dir === "rtl" ? "نموذج شريك" : "Partner model", u: "" }},
    { criterion: t.dir === "rtl" ? "علامة بيضاء" : "True white-label",
      build: { v: t.dir === "rtl" ? "غير متاح" : "N/A", u: "" },
      aarama: { v: t.dir === "rtl" ? "متضمن" : "Included", u: "" }},
  ];

  return (
    <div style={{ padding: "40px 24px", borderBottom: `1px solid ${T.border}` }}>
      <div className="max-w-[1280px] mx-auto">

        <div className="mb-10 max-w-[800px]">
          <div className="text-[11px] font-bold uppercase mb-2" style={{ color: T.accent, letterSpacing: "0.2em", fontFamily: T.fontMono }}>
            {t.dir === "rtl" ? "بناء أم شراء" : "Build vs. buy"}
          </div>
          <h2 className="font-semibold tracking-tight" style={{
            color: T.text, fontFamily: T.fontDisplay, fontSize: 44, lineHeight: 1.05, letterSpacing: "-0.025em",
          }}>
            {t.dir === "rtl"
              ? "ثمانية عشر شهراً، أو تكامل واحد."
              : "Eighteen months — or one integration."}
          </h2>
        </div>

        {/* The table */}
        <div style={{ background: T.surface, border: `1px solid ${T.border}`, borderRadius: T.rLg, overflow: "hidden" }}>
          {/* Header */}
          <div className="grid" style={{
            gridTemplateColumns: "2fr 1.2fr 1.2fr",
            background: T.bg,
            borderBottom: `1px solid ${T.border}`,
            padding: "16px 24px",
          }}>
            <div className="text-[11px] font-bold uppercase" style={{ color: T.sub_text, letterSpacing: "0.12em", fontFamily: T.fontMono }}>
              {t.dir === "rtl" ? "المعيار" : "Criterion"}
            </div>
            <div className="text-[11px] font-bold uppercase" style={{ color: T.sub_text, letterSpacing: "0.12em", fontFamily: T.fontMono }}>
              {t.dir === "rtl" ? "بناء داخلي" : "Build in-house"}
            </div>
            <div className="text-[11px] font-bold uppercase" style={{ color: T.accent, letterSpacing: "0.12em", fontFamily: T.fontMono }}>
              Aarama
            </div>
          </div>

          {/* Rows */}
          {ROWS.map((row, i) => (
            <div key={i} className="grid items-center hiw-fade-up" style={{
              gridTemplateColumns: "2fr 1.2fr 1.2fr",
              padding: "20px 24px",
              borderBottom: i < ROWS.length - 1 ? `1px solid ${T.border}` : "none",
              animationDelay: `${i * 40}ms`,
            }}>
              <div className="text-[15px] font-medium" style={{ color: T.text }}>{row.criterion}</div>
              <div className="flex items-baseline gap-2">
                <span className="hiw-num text-[24px] font-semibold tabular-nums" style={{
                  color: T.text, fontFamily: T.fontDisplay, letterSpacing: "-0.025em",
                }}>{row.build.v}</span>
                {row.build.u && <span className="text-[15px]" style={{ color: T.sub_text }}>{row.build.u}</span>}
              </div>
              <div className="flex items-baseline gap-2">
                <span className="hiw-num text-[24px] font-semibold tabular-nums" style={{
                  color: T.accent, fontFamily: T.fontDisplay, letterSpacing: "-0.025em",
                }}>{row.aarama.v}</span>
                {row.aarama.u && <span className="text-[15px]" style={{ color: T.sub_text }}>{row.aarama.u}</span>}
              </div>
            </div>
          ))}

          {/* Footer takeaway */}
          <div className="px-6 py-5" style={{ background: T.accentSoft, borderTop: `2px solid ${T.accent}` }}>
            <div className="text-[15px] font-semibold" style={{ color: T.text, fontFamily: T.fontDisplay, letterSpacing: "-0.01em" }}>
              {t.dir === "rtl"
                ? "وعندما تُغيّر الهيئة الاتحادية للضرائب القواعد، نُحدّث المحرك — وليس أنت."
                : "And when the FTA updates the rules, we update the engine — not you."}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

// ════════════════════════════════════════════════════════════════════════════════
// CLOSING STATEMENT
// ════════════════════════════════════════════════════════════════════════════════

function HiwClosingStatement({ T, t }) {
  const health = useBackendHealth();

  // Three states for the status pill:
  //   - health === null         → backend unreachable / loading      (grey)
  //   - status === "healthy"    → READY FOR ROLLOUT                  (accent)
  //   - status === "degraded"   → BACKEND DEGRADED                   (amber)
  const pill = (() => {
    if (health == null) return {
      dot: T.sub_text,
      text: t.dir === "rtl" ? "غير متصل" : "BACKEND OFFLINE",
      version: "v3.21.0 · Azure UAE North",
      animate: false,
    };
    if (health.status === "healthy") return {
      dot: T.accent,
      text: t.dir === "rtl" ? "النظام جاهز" : "READY FOR ROLLOUT",
      version: `${health.version || "v3.21.0"} · Azure UAE North · ${health.environment || "production"}`,
      animate: true,
    };
    return {
      dot: "#C8893C",
      text: t.dir === "rtl" ? "الخلفية متدهورة" : "BACKEND DEGRADED",
      version: `${health.version || "v3.21.0"} · Azure UAE North`,
      animate: true,
    };
  })();

  return (
    <div className="px-12 py-32" style={{
      background: `radial-gradient(ellipse at center, ${T.accent}12, transparent 70%), ${T.bg}`,
    }}>
      <div className="max-w-[900px] mx-auto text-center">
        <div className="text-[11px] font-bold uppercase mb-4" style={{
          color: T.accent, letterSpacing: "0.2em", fontFamily: T.fontMono,
        }}>{t.dir === "rtl" ? "ما هو موجود الآن" : "What exists today"}</div>

        <h2 className="font-semibold tracking-tight" style={{
          color: T.text, fontFamily: T.fontDisplay,
          fontSize: 52, lineHeight: 1.05, letterSpacing: "-0.04em",
        }}>
          {t.dir === "rtl"
            ? <>هندسة جاهزة للإنتاج.<br/><span style={{ color: T.accent }}>تنتظر أول لفة حقيقية.</span></>
            : <>A production-grade architecture.<br/><span style={{ color: T.accent }}>Waiting for its first real lap.</span></>}
        </h2>

        <p className="mt-8 text-[15px] mx-auto" style={{
          color: T.sub_text, lineHeight: 1.6, maxWidth: 640,
        }}>
          {t.dir === "rtl"
            ? "112 قاعدة PINT-AE مُطبَّقة. خمسة موصلات ERP. سجل تدقيق غير قابل للتغيير. توقيع ECDSA. اندماج Peppol 5-corner. RBAC بـ 30 صلاحية، 5 أدوار. منشور على Azure UAE North. الحجر الأساسي مكتمل — الأرقام التشغيلية الحقيقية تنتظر العميل الأول."
            : "112 PINT-AE rules implemented. Five ERP connectors. Immutable audit logging. ECDSA signing. 5-corner Peppol integration. 30-permission RBAC across 5 roles. Deployed to Azure UAE North. The foundation is complete — operational numbers from real traffic will follow with the first customer."}
        </p>

        <div className="mt-12 inline-flex items-center gap-6 px-8 py-5" style={{
          background: T.surface,
          border: `1px solid ${T.border}`,
          borderRadius: T.rLg,
        }}>
          <div className="flex items-center gap-2">
            <div style={{
              width: 8, height: 8, background: pill.dot, borderRadius: 999,
              animation: pill.animate ? "hiw-pulse-soft 1.5s ease-in-out infinite" : undefined,
            }} />
            <span className="text-[18px] font-mono font-semibold" style={{ color: T.text, letterSpacing: "0.05em" }}>
              {pill.text}
            </span>
          </div>
          <div className="w-px h-6" style={{ background: T.border }} />
          <span className="text-[15px] font-mono" style={{ color: T.sub_text }}>{pill.version}</span>
        </div>

        {/* Live service breakdown — only shown when health response includes it */}
        {health?.services && (
          <div className="mt-6 inline-flex items-center gap-x-5 gap-y-2 flex-wrap justify-center px-6 py-3" style={{
            background: T.surface,
            border: `1px solid ${T.border}`,
            borderRadius: T.rMd,
            maxWidth: 720,
          }}>
            {Object.entries(health.services).map(([k, v]) => {
              const ok = v === true || (typeof v === "string" && v.length > 0 && v !== "none");
              return (
                <div key={k} className="flex items-center gap-1.5">
                  <span style={{
                    width: 5, height: 5, borderRadius: 999,
                    background: ok ? T.accent : T.border,
                  }} />
                  <span className="text-[11px] uppercase" style={{
                    color: ok ? T.text : T.sub_text,
                    fontFamily: T.fontMono, letterSpacing: "0.08em",
                  }}>{k}</span>
                </div>
              );
            })}
          </div>
        )}

        <div className="mt-16 text-[19px] uppercase" style={{
          color: T.sub_text, letterSpacing: "0.22em", fontFamily: T.fontMono,
        }}>
          — {t.dir === "rtl" ? "فريق Aarama" : "The Aarama team"} —
        </div>
      </div>
    </div>
  );
}

// ─── SETTINGS (Jaskiran-grade: 5 tabs) ────────────────────────────────────────
function SettingsPage({ topbarProps, T, t, density, setDensity, isMobile }) {
  const [tab, setTab] = useState("workspace");
  const [showKey, setShowKey] = useState(false);
  const { push: pushToast } = useToast();
  const DENSITY_OPTIONS = [
    { id: "compact",     label: "Compact",     labelAr: "مضغوط",      zoom: "90%",  desc: "More content, smaller text" },
    { id: "normal",      label: "Normal",      labelAr: "عادي",       zoom: "100%", desc: "Default — balanced" },
    { id: "comfortable", label: "Comfortable", labelAr: "مريح",       zoom: "115%", desc: "Easier to read, more space" },
    { id: "large",       label: "Large",       labelAr: "كبير",       zoom: "130%", desc: "Best for presentations and demos" },
  ];
  const TABS = [
    { id: "workspace", label: t.settings.workspace, icon: Building2 },
    { id: "branding", label: t.settings.branding, icon: Palette },
    { id: "connectors", label: t.settings.connectors, icon: Link2 },
    { id: "security", label: t.settings.security, icon: Shield },
    { id: "compliance", label: t.settings.compliance, icon: ShieldCheck },
  ];
  const ROLES = [
    { role: "CFO", user: "Ritu Sharma", access: "Full read · exports · no admin", active: true },
    { role: "Finance Manager", user: "Khalid Al-Rashid", access: "Invoices · exceptions · validation", active: true },
    { role: "AP Clerk", user: "Priya Nair", access: "Upload · create · cannot submit", active: true },
    { role: "Auditor (read-only)", user: "External KPMG", access: "Read all · audit log · no edit", active: false },
    { role: "Admin", user: "Akshay Garg", access: "Full system access · user management", active: true },
  ];
  const isMobSettings = !!isMobile;
  return (
    <div className="flex-1 overflow-y-auto" style={{ background: T.bg, fontFamily: T.fontUI, direction: t.dir }}>
      <Topbar T={T} t={t} {...(topbarProps||{})} title={t.nav.settings} subtitle={T.workspace} />

      {/* Mobile: horizontal scrolling tab row */}
      {isMobSettings && (
        <div style={{ display: "flex", overflowX: "auto", gap: 6, padding: "10px 16px", borderBottom: "1px solid " + T.border, flexShrink: 0, background: T.surface }}>
          {TABS.map(tb => {
            const Icon = tb.icon;
            return (
              <button key={tb.id} onClick={() => setTab(tb.id)}
                style={{
                  display: "flex", alignItems: "center", gap: 6, padding: "7px 12px",
                  flexShrink: 0, cursor: "pointer",
                  background: tab === tb.id ? T.accentSoft : "transparent",
                  color: tab === tb.id ? T.accent : T.sub_text,
                  border: `1px solid ${tab === tb.id ? T.accent : T.border}`,
                  borderRadius: T.rMd, fontWeight: tab === tb.id ? 600 : 400,
                  fontSize: 13, whiteSpace: "nowrap",
                }}>
                <Icon size={13} strokeWidth={tab === tb.id ? 2.25 : 1.75} />
                {tb.label}
              </button>
            );
          })}
        </div>
      )}

      {/* Content area — flex row on desktop, just content on mobile */}
      <div style={{ display: "flex", flex: 1 }}>
        {/* Desktop tab rail */}
        {!isMobSettings && (
          <div style={{ width: 192, flexShrink: 0, padding: 16, borderRight: "1px solid " + T.border, display: "flex", flexDirection: "column", gap: 2 }}>
            {TABS.map(tb => {
              const Icon = tb.icon;
              return (
                <button key={tb.id} onClick={() => setTab(tb.id)}
                  style={{
                    display: "flex", alignItems: "center", gap: 10,
                    padding: "8px 12px", width: "100%", cursor: "pointer",
                    background: tab === tb.id ? T.accentSoft : "transparent",
                    color: tab === tb.id ? T.accent : T.sub_text,
                    borderRadius: T.rMd, fontWeight: tab === tb.id ? 600 : 400,
                    border: "none", textAlign: "left",
                  }}>
                  <Icon size={15} strokeWidth={tab === tb.id ? 2.25 : 1.75} />
                  <span style={{ fontSize: 14 }}>{tb.label}</span>
                </button>
              );
            })}
          </div>
        )}

        <div className="settings-content" style={{ flex: 1, padding: isMobSettings ? 16 : 24, overflowY: "auto", display: "flex", flexDirection: "column", gap: 20 }}>

          {tab === "workspace" && (
            <>
              {/* ── DISPLAY SIZE ─────────────────────────────────────────── */}
              <div>
                <div className="text-[17px] font-semibold mb-1" style={{ color: T.text, fontFamily: T.fontDisplay }}>
                  {t.dir === "rtl" ? "حجم العرض" : "Display size"}
                </div>
                <div className="text-[13px] mb-4" style={{ color: T.sub_text }}>
                  {t.dir === "rtl"
                    ? "اضبط حجم الواجهة ليناسب شاشتك — يؤثر على جميع النصوص والعناصر"
                    : "Adjust the interface scale to match your screen. Applies to all text, spacing and elements. Persisted across sessions."}
                </div>
                <div className="grid gap-3" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(180px,1fr))" }}>
                  {DENSITY_OPTIONS.map(opt => {
                    const isActive = (density || "normal") === opt.id;
                    return (
                      <button key={opt.id} onClick={() => setDensity && setDensity(opt.id)}
                        style={{
                          padding: "16px 12px",
                          borderRadius: T.rMd,
                          border: `2px solid ${isActive ? T.accent : T.border}`,
                          background: isActive ? T.accentSoft : T.surface,
                          cursor: "pointer", textAlign: "center",
                          transition: "all 0.15s ease",
                        }}>
                        {/* Scale visual */}
                        <div style={{ fontSize: 22, fontWeight: 700, color: isActive ? T.accent : T.sub_text, fontFamily: T.fontUI, marginBottom: 6, letterSpacing: "-0.03em" }}>
                          {opt.zoom}
                        </div>
                        <div style={{ fontSize: 13, fontWeight: isActive ? 700 : 500, color: isActive ? T.accent : T.text, fontFamily: T.fontUI, marginBottom: 3 }}>
                          {t.dir === "rtl" ? opt.labelAr : opt.label}
                        </div>
                        <div style={{ fontSize: 11, color: T.sub_text, fontFamily: T.fontUI }}>
                          {opt.desc}
                        </div>
                      </button>
                    );
                  })}
                </div>
                <div className="mt-3 text-[11px]" style={{ color: T.sub_text }}>
                  {t.dir === "rtl"
                    ? "💡 \"كبير\" مثالي للعروض التقديمية — يمكن للمستخدمين ضبط هذا الإعداد بشكل مستقل"
                    : "💡 \"Large\" is ideal for presentations and demos. Each user can set their own preference."}
                </div>
              </div>

              <div>
                <div className="text-[18px] font-semibold mb-1" style={{ color: T.text, fontFamily: T.fontDisplay }}>{t.settings.workspace}</div>
                <div className="text-[15px]" style={{ color: T.sub_text }}>{t.dir === "rtl" ? "بيانات المنظمة والهوية القانونية" : "Organisation identity and legal details"}</div>
              </div>
              <div className="grid gap-5" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(260px,1fr))" }}>
                <Card T={T} className="p-5 space-y-4">
                  <div>
                    <label className="text-[11px] font-medium uppercase tracking-wider block mb-1" style={{ color: T.sub_text }}>{t.dir === "rtl" ? "اسم الشركة" : "Legal entity name"}</label>
                    <input className="w-full px-3 py-2 text-[15px] outline-none" defaultValue={T.workspace} style={{ background: T.bg, border: "1px solid " + T.border, color: T.text, borderRadius: T.rMd, fontFamily: T.fontUI }} />
                  </div>
                  <div>
                    <label className="text-[11px] font-medium uppercase tracking-wider block mb-1" style={{ color: T.sub_text }}>{t.dir === "rtl" ? "الرقم الضريبي" : "TRN"}</label>
                    <input className="w-full px-3 py-2 text-[15px] tabular-nums outline-none" defaultValue="100345678902345" style={{ background: T.bg, border: "1px solid " + T.border, color: T.text, borderRadius: T.rMd, fontFamily: T.fontMono }} />
                  </div>
                  <div>
                    <label className="text-[11px] font-medium uppercase tracking-wider block mb-1" style={{ color: T.sub_text }}>{t.dir === "rtl" ? "الإمارة" : "Emirate"}</label>
                    <select className="w-full px-3 py-2 text-[15px] outline-none" style={{ background: T.bg, border: "1px solid " + T.border, color: T.text, borderRadius: T.rMd, fontFamily: T.fontUI }}>
                      {["Dubai (AE-DU)", "Abu Dhabi (AE-AZ)", "Sharjah (AE-SH)", "Ajman (AE-AJ)", "Fujairah (AE-FU)", "Ras al-Khaimah (AE-RK)", "Umm al-Quwain (AE-UQ)"].map(e => <option key={e}>{e}</option>)}
                    </select>
                  </div>
                </Card>
                <Card T={T} className="p-5 space-y-4">
                  <div>
                    <label className="text-[11px] font-medium uppercase tracking-wider block mb-1" style={{ color: T.sub_text }}>{t.dir === "rtl" ? "معرّف Peppol" : "Peppol participant ID"}</label>
                    <div className="flex items-center gap-2">
                      <input readOnly className="flex-1 px-3 py-2 text-[15px] tabular-nums outline-none" defaultValue="0235:100345678902345" style={{ background: T.bg, border: "1px solid " + T.border, color: T.text, borderRadius: T.rMd, fontFamily: T.fontMono }} />
                      <Pill kind="pass" size="xs"><Check size={9} strokeWidth={3} />Registered</Pill>
                    </div>
                  </div>
                  <div>
                    <label className="text-[11px] font-medium uppercase tracking-wider block mb-1" style={{ color: T.sub_text }}>{t.dir === "rtl" ? "شريك الخدمة المعتمد" : "ASP partner"}</label>
                    <div className="flex items-center gap-2">
                      <input readOnly className="flex-1 px-3 py-2 text-[15px] outline-none" defaultValue="SunTec Xelerate" style={{ background: T.bg, border: "1px solid " + T.border, color: T.text, borderRadius: T.rMd, fontFamily: T.fontUI }} />
                      <Pill kind="warn" size="xs"><Clock size={9} strokeWidth={2.5} />Interim</Pill>
                    </div>
                  </div>
                  <div>
                    <label className="text-[11px] font-medium uppercase tracking-wider block mb-1" style={{ color: T.sub_text }}>VAT return period</label>
                    <select className="w-full px-3 py-2 text-[15px] outline-none" style={{ background: T.bg, border: "1px solid " + T.border, color: T.text, borderRadius: T.rMd, fontFamily: T.fontUI }}>
                      <option>Quarterly</option><option>Monthly</option>
                    </select>
                  </div>
                </Card>
              </div>
              {/* USERS + RBAC */}
              <Card T={T} className="overflow-hidden">
                <div className="px-5 py-3.5 flex items-baseline justify-between" style={{ borderBottom: "1px solid " + T.border }}>
                  <div className="text-[15px] font-semibold" style={{ color: T.text, fontFamily: T.fontDisplay }}>{t.dir === "rtl" ? "المستخدمون والأدوار" : "Users & RBAC"}</div>
                  <Btn T={T} icon={Plus} size="sm" onClick={() => pushToast?.({ kind: "success", title: t.dir === "rtl" ? "تم إرسال الدعوة" : "Invitation sent", body: t.dir === "rtl" ? "البريد الإلكتروني: user@gulfind.ae · الدور: AP Processor" : "Email sent to user@gulfind.ae · Role: AP Processor · Expires in 7 days" })}>{t.dir === "rtl" ? "دعوة مستخدم" : "Invite user"}</Btn>
                </div>
                <table className="w-full">
                  <thead><tr style={{ background: T.bg, borderBottom: "1px solid " + T.border }}>{[t.dir === "rtl" ? "الدور" : "Role", t.dir === "rtl" ? "المستخدم" : "User", t.dir === "rtl" ? "الوصول" : "Permissions", t.dir === "rtl" ? "الحالة" : "Status"].map(h => <th key={h} className="px-5 py-2 text-left text-[11px] uppercase font-bold" style={{ color: T.sub_text, letterSpacing: "0.14em" }}>{h}</th>)}</tr></thead>
                  <tbody>
                    {ROLES.map((r, i) => (
                      <tr key={i} style={{ borderBottom: i < ROLES.length - 1 ? "1px solid " + T.border : "none" }}>
                        <td className="px-5 py-3 text-[18px] font-semibold" style={{ color: T.text, fontFamily: T.fontMono }}>{r.role}</td>
                        <td className="px-5 py-3 text-[15px]" style={{ color: T.text }}>{r.user}</td>
                        <td className="px-5 py-3 text-[15px]" style={{ color: T.sub_text }}>{r.access}</td>
                        <td className="px-5 py-3"><Pill kind={r.active ? "pass" : "neutral"} size="xs">{r.active ? "Active" : "Invited"}</Pill></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </Card>
            </>
          )}

          {tab === "branding" && (
            <>
              <div>
                <div className="text-[18px] font-semibold mb-1" style={{ color: T.text, fontFamily: T.fontDisplay }}>{t.settings.branding}</div>
                <div className="text-[15px]" style={{ color: T.sub_text }}>{t.dir === "rtl" ? "العلامة التجارية البيضاء — خصّص الواجهة بالكامل" : "White-label configuration — fully rebrand the interface"}</div>
              </div>
              <Card T={T} className="p-5 space-y-4">
                <div className="grid gap-4" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(200px,1fr))" }}>
                  <div><label className="text-[11px] font-medium uppercase tracking-wider block mb-1" style={{ color: T.sub_text }}>{t.dir === "rtl" ? "اسم العلامة التجارية" : "Brand name"}</label>
                    <input className="w-full px-3 py-2 text-[15px] outline-none" defaultValue="Aarama" style={{ background: T.bg, border: "1px solid " + T.border, color: T.text, borderRadius: T.rMd, fontFamily: T.fontUI }} /></div>
                  <div><label className="text-[11px] font-medium uppercase tracking-wider block mb-1" style={{ color: T.sub_text }}>{t.dir === "rtl" ? "لون التمييز" : "Accent colour"}</label>
                    <div className="flex items-center gap-2">
                      <input type="color" defaultValue={T.accent} className="w-9 h-9 cursor-pointer" style={{ borderRadius: T.rSm, border: "1px solid " + T.border }} />
                      <input className="flex-1 px-3 py-2 text-[15px] outline-none" defaultValue={T.accent} style={{ background: T.bg, border: "1px solid " + T.border, color: T.text, borderRadius: T.rMd, fontFamily: T.fontMono }} />
                    </div></div>
                </div>
                <div className="pt-3 border-t text-[15px]" style={{ borderColor: T.border, color: T.sub_text }}>{t.dir === "rtl" ? "لتجربة القوالب، استخدم محوّل السمات في أسفل اليمين." : "Use the theme switcher (bottom-right) to cycle presets. Token changes update all 28 UI variables."}</div>
              </Card>
            </>
          )}

          {tab === "connectors" && (
            <>
              <div>
                <div className="text-[18px] font-semibold mb-1" style={{ color: T.text, fontFamily: T.fontDisplay }}>{t.settings.connectors}</div>
                <div className="text-[15px]" style={{ color: T.sub_text }}>{t.dir === "rtl" ? "تكاملات ERP — SAP B1 · Tally · Zoho · Xero · QuickBooks" : "ERP integrations — SAP B1 · Tally · Zoho · Xero · QuickBooks"}</div>
              </div>
              <div className="space-y-3">
                {ERPS.map((e, i) => (
                  <Card T={T} key={i} className="p-4">
                    <div className="flex items-center gap-4">
                      <div style={{ fontSize: 11, fontWeight: 700, color: T.sub_text, fontFamily: T.fontMono, background: T.bg, border: `1px solid ${T.border}`, borderRadius: T.rSm, padding: "3px 7px", flexShrink: 0 }}>{e.id.toUpperCase().slice(0,3)}</div>
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 mb-0.5">
                          <div className="text-[15px] font-semibold" style={{ color: T.text }}>{e.name}</div>
                          <Pill kind={e.connected ? "pass" : "neutral"} size="xs">{e.connected ? "Connected" : "Available"}</Pill>
                        </div>
                        <div className="text-[15px] tabular-nums" style={{ color: T.sub_text, fontFamily: T.fontMono }}>{e.protocol} · {e.version}</div>
                        {e.connected && <div className="text-[15px] mt-0.5 truncate" style={{ color: T.sub_text, fontFamily: T.fontMono }}>{e.endpoint}</div>}
                      </div>
                      <div className="flex gap-2">
                        {e.connected ? <><Btn T={T} kind="secondary" size="sm" icon={RefreshCw}>Test</Btn><Btn T={T} kind="secondary" size="sm" icon={Edit3}>Edit</Btn></> : <Btn T={T} icon={Link2} size="sm">Connect</Btn>}
                      </div>
                    </div>
                  </Card>
                ))}
              </div>
            </>
          )}

          {tab === "security" && (
            <>
              <div>
                <div className="text-[18px] font-semibold mb-1" style={{ color: T.text, fontFamily: T.fontDisplay }}>{t.settings.security}</div>
                <div className="text-[15px]" style={{ color: T.sub_text }}>{t.dir === "rtl" ? "الأمان والمصادقة وسجل التدقيق" : "Authentication, API keys, and audit configuration"}</div>
              </div>
              <div className="grid gap-5" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(260px,1fr))" }}>
                <Card T={T} className="p-5 space-y-4">
                  <div className="text-[11px] font-semibold uppercase" style={{ color: T.sub_text, letterSpacing: "0.14em" }}>{t.dir === "rtl" ? "مزود الهوية" : "Identity provider"}</div>
                  <div className="flex items-center gap-3 p-3" style={{ background: T.bg, border: "1px solid " + T.border, borderRadius: T.rMd }}>
                    <div className="w-8 h-8 flex items-center justify-center font-bold text-[15px]" style={{ background: "#EB5424", color: "#FFF", borderRadius: T.rSm }}>A0</div>
                    <div>
                      <div className="text-[15px] font-semibold" style={{ color: T.text }}>Auth0 (RS256)</div>
                      <div className="text-[15px]" style={{ color: T.sub_text }}>Tenant: aarama-ae.auth0.com</div>
                    </div>
                    <Pill kind="pass" size="xs">Active</Pill>
                  </div>
                  <div>
                    <label className="text-[11px] font-medium uppercase tracking-wider block mb-1" style={{ color: T.sub_text }}>MFA policy</label>
                    <div className="flex items-center justify-between">
                      <span className="text-[15px]" style={{ color: T.text }}>{t.dir === "rtl" ? "طلب MFA لجميع المستخدمين" : "Require MFA for all users"}</span>
                      <Toggle T={T} on={true} onToggle={() => {}} />
                    </div>
                  </div>
                  <div>
                    <label className="text-[11px] font-medium uppercase tracking-wider block mb-1" style={{ color: T.sub_text }}>Session timeout</label>
                    <select className="w-full px-3 py-2 text-[15px] outline-none" style={{ background: T.bg, border: "1px solid " + T.border, color: T.text, borderRadius: T.rMd, fontFamily: T.fontUI }}>
                      <option>8 hours (business day)</option><option>4 hours</option><option>24 hours</option>
                    </select>
                  </div>
                </Card>
                <Card T={T} className="p-5 space-y-4">
                  <div className="text-[11px] font-semibold uppercase" style={{ color: T.sub_text, letterSpacing: "0.14em" }}>API keys</div>
                  <div className="p-3" style={{ background: T.bg, border: "1px solid " + T.border, borderRadius: T.rMd }}>
                    <div className="flex items-center justify-between mb-1">
                      <span className="text-[18px] font-semibold" style={{ color: T.text }}>Production key</span>
                      <Pill kind="pass" size="xs">Live</Pill>
                    </div>
                    <div className="flex items-center gap-2">
                      <code className="flex-1 text-[15px] tabular-nums" style={{ color: T.sub_text, fontFamily: T.fontMono }}>{showKey ? "sk-ae-prod-2026-xxxxxxxxxxxxxxxxxxxx" : "sk-ae-prod-2026-••••••••••••••••••••"}</code>
                      <button onClick={() => setShowKey(!showKey)}>{showKey ? <EyeOff size={13} style={{ color: T.sub_text }} /> : <Eye size={13} style={{ color: T.sub_text }} />}</button>
                      <button><Copy size={13} style={{ color: T.sub_text }} /></button>
                    </div>
                  </div>
                  <div>
                    <label className="text-[11px] font-medium uppercase tracking-wider block mb-1" style={{ color: T.sub_text }}>{t.dir === "rtl" ? "عتبة الإشعار بالأمان" : "Security alert threshold"}</label>
                    <div className="flex items-center justify-between">
                      <span className="text-[15px]" style={{ color: T.text }}>{t.dir === "rtl" ? "تنبيه على عمليات تسجيل دخول جديدة" : "Alert on new IP logins"}</span>
                      <Toggle T={T} on={true} onToggle={() => {}} />
                    </div>
                  </div>
                  <div className="pt-3 border-t" style={{ borderColor: T.border }}>
                    <div className="text-[15px]" style={{ color: T.sub_text }}>{t.dir === "rtl" ? "سجل المراجعة غير القابل للتغيير: 534 سطر · مقيّد بسلسلة هاش SHA-256" : "Immutable audit log: 534 lines · SHA-256 hash-chained · 3-party blind"}</div>
                  </div>
                </Card>
              </div>
            </>
          )}

          {tab === "compliance" && (
            <>
              <div>
                <div className="text-[18px] font-semibold mb-1" style={{ color: T.text, fontFamily: T.fontDisplay }}>{t.settings.compliance}</div>
                <div className="text-[15px]" style={{ color: T.sub_text }}>{t.dir === "rtl" ? "إطار الامتثال — إعدادات FTA والمعايير" : "FTA compliance framework · penalty timeline · standards"}</div>
              </div>
              <div className="grid gap-5" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(260px,1fr))" }}>
                <Card T={T} className="p-5 space-y-3">
                  <div className="text-[11px] font-semibold uppercase" style={{ color: T.sub_text, letterSpacing: "0.14em" }}>{t.dir === "rtl" ? "الجدول الزمني لتطبيق FTA" : "FTA mandate timeline"}</div>
                  {[
                    { label: t.dir === "rtl" ? "إطار العقوبات القانونية نشط" : "Legal penalty framework active", date: "14 Apr 2026", kind: "fail", done: true },
                    { label: t.dir === "rtl" ? "الموعد النهائي لتعيين ASP (الشركات الكبيرة)" : "ASP appointment deadline (large business)", date: "31 Jul 2026", kind: "warn", done: false },
                    { label: t.dir === "rtl" ? "البدء الإلزامي بالفوترة الإلكترونية" : "Mandatory e-invoicing go-live", date: "1 Jan 2027", kind: "warn", done: false },
                  ].map((item, i) => (
                    <div key={i} className="flex items-center gap-3 p-3" style={{ background: T.bg, border: "1px solid " + T.border, borderRadius: T.rMd }}>
                      {item.done ? <CheckCircle2 size={16} style={{ color: T.accent }} strokeWidth={2} /> : <Clock size={16} style={{ color: item.kind === "fail" ? "#A52B2B" : "#8A5A00" }} strokeWidth={2} />}
                      <div className="flex-1">
                        <div className="text-[18px] font-semibold" style={{ color: T.text }}>{item.label}</div>
                        <div className="text-[15px] tabular-nums" style={{ color: T.sub_text }}>{item.date}</div>
                      </div>
                      <Pill kind={item.done ? "pass" : item.kind} size="xs">{item.done ? (t.dir === "rtl" ? "نشط" : "Active") : (t.dir === "rtl" ? "قادم" : "Upcoming")}</Pill>
                    </div>
                  ))}
                </Card>
                <Card T={T} className="p-5 space-y-3">
                  <div className="text-[11px] font-semibold uppercase" style={{ color: T.sub_text, letterSpacing: "0.14em" }}>{t.dir === "rtl" ? "تغطية المعايير" : "Standards coverage"}</div>
                  {[
                    { std: "PINT-AE v1.0.1", rules: "112 rules — 100% coverage", kind: "pass" },
                    { std: "UBL 2.1 XML", rules: "Schema validation · all mandatory elements", kind: "pass" },
                    { std: "ECDSA signature", rules: "SHA-256 + EC P-256 · per-invoice", kind: "pass" },
                    { std: "Peppol SMP/SML", rules: "5-corner model · SunTec Xelerate (interim)", kind: "warn" },
                    { std: "ISO/IEC 27001", rules: "In progress — prerequisite for ASP accreditation", kind: "warn" },
                    { std: "ISO 22301", rules: "In progress — prerequisite for ASP accreditation", kind: "warn" },
                  ].map((s, i) => (
                    <div key={i} className="flex items-center gap-3 p-3" style={{ background: T.bg, border: "1px solid " + T.border, borderRadius: T.rMd }}>
                      <Pill kind={s.kind} size="xs">{s.kind === "pass" ? "✓" : "In progress"}</Pill>
                      <div className="flex-1 min-w-0">
                        <div className="text-[18px] font-semibold" style={{ color: T.text, fontFamily: T.fontMono }}>{s.std}</div>
                        <div className="text-[15px]" style={{ color: T.sub_text }}>{s.rules}</div>
                      </div>
                    </div>
                  ))}
                </Card>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

// ─── VENDORS ───────────────────────────────────────────────────────────────────
function VendorsPage({ topbarProps, T, t, setActive }) {
  const [filter, setFilter] = useState("all");
  const [mode] = useAppMode();
  const { data: liveVendors } = useVendors();

  // In live mode use real backend vendors. In demo mode aggregate from VAT_AT_RISK + INVOICES.
  const vendorRows = useMemo(() => {
    if (mode === "live" && liveVendors && liveVendors.length > 0) return liveVendors;

    const fromVat = VAT_AT_RISK.map(v => ({
      name: v.vendor, nameAr: v.vendorAr, trn: v.vendor === "Etisalat Business" ? "—" : "1004" + Math.floor(Math.random() * 100000000000).toString().padStart(11, "0"),
      invoices: Math.floor(Math.random() * 20) + 3, blocked: v.amount, openIssues: 1, status: "at_risk",
    }));
    const fromInv = [
      { name: "Emirates Steel Arkan", nameAr: "إميرتس ستيل أركان", trn: "100234567890003", invoices: 18, blocked: 0, openIssues: 0, status: "ok" },
      { name: "Majid Al Futtaim Holding", nameAr: "مجيد الفطيم القابضة", trn: "100456789012345", invoices: 9, blocked: 0, openIssues: 0, status: "ok" },
      { name: "Dubai Holding Commercial", nameAr: "دبي القابضة التجارية", trn: "100987654321007", invoices: 14, blocked: 0, openIssues: 0, status: "ok" },
      { name: "ADNOC Distribution", nameAr: "توزيع أدنوك", trn: "10087654321009", invoices: 6, blocked: 47200, openIssues: 1, status: "blocked" },
      { name: "Al Ghurair Resources", nameAr: "الغرير للموارد", trn: "100567890123456", invoices: 11, blocked: 0, openIssues: 0, status: "ok" },
    ];
    return [...fromInv, ...fromVat];
  }, [mode, liveVendors]);

  const filtered = filter === "all" ? vendorRows
    : filter === "issues" ? vendorRows.filter(r => r.openIssues > 0)
    : vendorRows.filter(r => r.status === "ok");

  const totalBlocked = vendorRows.reduce((s, r) => s + r.blocked, 0);
  const withIssues = vendorRows.filter(r => r.openIssues > 0).length;

  return (
    <>
      <Topbar T={T} t={t} {...(topbarProps || {})}
        title={t.nav.vendors}
        subtitle={t.dir === "rtl"
          ? `${vendorRows.length} مورد · ${withIssues} مع مشاكل مفتوحة`
          : `${vendorRows.length} counterparties · ${withIssues} with open issues`} />

      <div className="flex-1 overflow-y-auto p-6" style={{ direction: t.dir }}>
        {/* Summary row */}
        <div className="grid grid-cols-3 gap-4 mb-6">
          <Card T={T} className="p-4">
            <div className="text-[11px] uppercase font-semibold mb-1" style={{ color: T.sub_text, letterSpacing: "0.05em" }}>{t.dir === "rtl" ? "إجمالي الموردين" : "Total counterparties"}</div>
            <div className="text-[24px] font-semibold" style={{ color: T.text, fontFamily: T.fontDisplay }}>{vendorRows.length}</div>
          </Card>
          <Card T={T} className="p-4">
            <div className="text-[11px] uppercase font-semibold mb-1" style={{ color: T.sub_text, letterSpacing: "0.05em" }}>{t.dir === "rtl" ? "مع مشاكل مفتوحة" : "With open issues"}</div>
            <div className="text-[24px] font-semibold" style={{ color: "#A52B2B", fontFamily: T.fontDisplay }}>{withIssues}</div>
          </Card>
          <Card T={T} className="p-4">
            <div className="text-[11px] uppercase font-semibold mb-1" style={{ color: T.sub_text, letterSpacing: "0.05em" }}>{t.dir === "rtl" ? "ضريبة محظورة" : "Blocked input VAT"}</div>
            <div className="text-[24px] font-semibold tabular-nums" style={{ color: T.accent, fontFamily: T.fontDisplay }}>AED {totalBlocked.toLocaleString()}</div>
          </Card>
        </div>

        {/* Filter chips */}
        <div className="flex gap-2 mb-4">
          {[
            { id: "all", label: t.dir === "rtl" ? "الكل" : "All" },
            { id: "issues", label: t.dir === "rtl" ? "مع مشاكل" : "With issues" },
            { id: "ok", label: t.dir === "rtl" ? "نظيف" : "Clean" },
          ].map(f => (
            <button key={f.id} onClick={() => setFilter(f.id)}
              className="px-3 py-1.5 text-[15px] font-medium transition"
              style={{
                background: filter === f.id ? T.accentSoft : T.surface,
                color: filter === f.id ? T.accent : T.sub_text,
                border: `1px solid ${filter === f.id ? T.accent : T.border}`,
                borderRadius: T.rSm,
              }}>
              {f.label}
            </button>
          ))}
        </div>

        {/* Vendors table — horizontal scroll on mobile */}
        <Card T={T} className="overflow-hidden">
          <div style={{ overflowX: "auto" }}>
          <div style={{ minWidth: 560 }}>
          <div className="grid px-4 py-2.5 text-[11px] font-bold uppercase"
            style={{
              gridTemplateColumns: "2fr 1.4fr 0.8fr 1.2fr 0.6fr 0.6fr",
              borderBottom: `1px solid ${T.border}`, background: T.bg,
              color: T.sub_text, letterSpacing: "0.05em",
            }}>
            <div>{t.dir === "rtl" ? "المورد" : "Counterparty"}</div>
            <div>TRN</div>
            <div className="text-right">{t.dir === "rtl" ? "فواتير" : "Invoices"}</div>
            <div className="text-right">{t.dir === "rtl" ? "ضريبة محظورة" : "Blocked VAT"}</div>
            <div>{t.dir === "rtl" ? "مشاكل" : "Issues"}</div>
            <div></div>
          </div>
          {filtered.map((v, i) => (
            <div key={i} className="grid px-4 py-3 items-center transition"
              style={{
                gridTemplateColumns: "2fr 1.4fr 0.8fr 1.2fr 0.6fr 0.6fr",
                borderBottom: `1px solid ${T.border}`, fontSize: 13, color: T.text,
                cursor: "pointer",
              }}
              onMouseEnter={e => (e.currentTarget.style.background = T.bg)}
              onMouseLeave={e => (e.currentTarget.style.background = "transparent")}>
              <div>
                <div className="font-medium">{v.name}</div>
                <div className="text-[15px]" style={{ color: T.sub_text, fontFamily: "'Noto Naskh Arabic', serif" }}>{v.nameAr}</div>
              </div>
              <div className="text-[15px]" style={{ fontFamily: T.fontMono, color: v.trn === "—" ? "#A52B2B" : T.text }}>{v.trn}</div>
              <div className="text-right tabular-nums" style={{ fontFamily: T.fontMono }}>{v.invoices}</div>
              <div className="text-right tabular-nums" style={{ fontFamily: T.fontMono, color: v.blocked > 0 ? "#A52B2B" : T.sub_text }}>
                {v.blocked > 0 ? `AED ${v.blocked.toLocaleString()}` : "—"}
              </div>
              <div>
                {v.status === "ok" && <Pill kind="success" size="xs">{t.dir === "rtl" ? "نظيف" : "clean"}</Pill>}
                {v.status === "blocked" && <Pill kind="fail" size="xs">{v.openIssues} {t.dir === "rtl" ? "مشكلة" : "open"}</Pill>}
                {v.status === "at_risk" && <Pill kind="warn" size="xs">{t.dir === "rtl" ? "مخاطرة" : "at risk"}</Pill>}
              </div>
              <div className="text-right">
                <ChevronRight size={14} style={{ color: T.sub_text }} />
              </div>
            </div>
          ))}
          </div>
          </div>{/* end overflow-x-auto */}
        </Card>
      </div>
    </>
  );
}

// ─── REPORTS ───────────────────────────────────────────────────────────────────
function ReportsPage({ topbarProps, T, t }) {
  const reports = [
    { id: "vat-return", title: t.dir === "rtl" ? "إقرار ضريبة القيمة المضافة" : "VAT Return", subtitle: t.dir === "rtl" ? "النموذج 201 — جاهز للإرسال" : "Form 201 — ready for FTA submission",
      icon: Landmark, period: "Q1 2026", status: "ready", lastGenerated: "2 hours ago", lastGeneratedAr: "قبل ساعتين" },
    { id: "invoice-register", title: t.dir === "rtl" ? "سجل الفواتير" : "Invoice Register", subtitle: t.dir === "rtl" ? "كل الفواتير الصادرة هذا الشهر" : "All issued invoices this month",
      icon: FileText, period: "Mar 2026", status: "ready", lastGenerated: "today", lastGeneratedAr: "اليوم" },
    { id: "exception-summary", title: t.dir === "rtl" ? "ملخص الاستثناءات" : "Exception Summary", subtitle: t.dir === "rtl" ? "لتدقيق نظام التحقق" : "For validation system audit",
      icon: AlertCircle, period: "Mar 2026", status: "ready", lastGenerated: "yesterday", lastGeneratedAr: "أمس" },
    { id: "vendor-recovery", title: t.dir === "rtl" ? "تقرير استرداد ضريبة المدخلات" : "Input VAT Recovery", subtitle: t.dir === "rtl" ? "حسب المورد · مع توصيات" : "By counterparty · with recommendations",
      icon: Wallet, period: "Q1 2026", status: "ready", lastGenerated: "3 days ago", lastGeneratedAr: "قبل 3 أيام" },
    { id: "audit-trail", title: t.dir === "rtl" ? "أثر التدقيق الكامل" : "Complete Audit Trail", subtitle: t.dir === "rtl" ? "كل تعديل · كل توقيع · غير قابل للتغيير" : "Every change · every signature · immutable",
      icon: Shield, period: "Q1 2026", status: "ready", lastGenerated: "1 week ago", lastGeneratedAr: "قبل أسبوع" },
    { id: "compliance-scorecard", title: t.dir === "rtl" ? "بطاقة الامتثال" : "Compliance Scorecard", subtitle: t.dir === "rtl" ? "تقييم الجاهزية للهيئة الاتحادية للضرائب" : "FTA readiness assessment",
      icon: ShieldCheck, period: "Q1 2026", status: "scheduled", lastGenerated: "—", lastGeneratedAr: "—" },
  ];

  return (
    <>
      <Topbar T={T} t={t} {...(topbarProps || {})}
        title={t.nav.reports}
        subtitle={t.dir === "rtl"
          ? "كل التقارير الجاهزة للهيئة الاتحادية للضرائب · تصدير بصيغة PDF أو Excel"
          : "FTA-ready reports · export to PDF or Excel"} />

      <div className="flex-1 overflow-y-auto p-6" style={{ direction: t.dir }}>
        <div className="grid gap-4" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(280px,1fr))" }}>
          {reports.map(r => {
            const Icon = r.icon;
            return (
              <Card key={r.id} T={T} className="p-5 transition" onClick={() => {}}
                style={{ display: "flex", flexDirection: "column" }}>
                <div className="flex items-start gap-3 mb-3" style={{ flex: 1 }}>
                  <div className="flex items-center justify-center flex-shrink-0"
                    style={{ width: 36, height: 36, background: T.accentSoft, borderRadius: T.rMd }}>
                    <Icon size={16} style={{ color: T.accent }} strokeWidth={1.75} />
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-start justify-between gap-2 mb-1">
                      <div className="text-[14px] font-semibold" style={{ color: T.text }}>{r.title}</div>
                      {r.status === "ready" && <Pill kind="pass" size="xs">{t.dir === "rtl" ? "جاهز" : "ready"}</Pill>}
                      {r.status === "scheduled" && <Pill kind="warn" size="xs">{t.dir === "rtl" ? "مجدول" : "scheduled"}</Pill>}
                    </div>
                    <div className="text-[12px]" style={{ color: T.sub_text, overflow: "hidden", display: "-webkit-box", WebkitLineClamp: 2, WebkitBoxOrient: "vertical" }}>{r.subtitle}</div>
                  </div>
                </div>
                <div className="flex items-center justify-between pt-3" style={{ borderTop: `1px solid ${T.border}` }}>
                  <div style={{ minWidth: 0 }}>
                    <span className="text-[11px]" style={{ color: T.sub_text, fontFamily: T.fontMono }}>{r.period}</span>
                    <span className="text-[11px] mx-1" style={{ color: T.border }}>·</span>
                    <span className="text-[11px]" style={{ color: T.sub_text }}>
                      {t.dir === "rtl" ? `آخر: ${r.lastGeneratedAr}` : `Last: ${r.lastGenerated}`}
                    </span>
                  </div>
                  <div className="flex gap-1 flex-shrink-0">
                    <Btn T={T} kind="secondary" size="sm" icon={Download}>PDF</Btn>
                    <Btn T={T} kind="secondary" size="sm" icon={Download}>Excel</Btn>
                  </div>
                </div>
              </Card>
            );
          })}
        </div>
      </div>
    </>
  );
}

// ─── AUDIT LOG ─────────────────────────────────────────────────────────────────
function AuditLogPage({ topbarProps, T, t }) {
  const [filter, setFilter] = useState("all");
  const [mode] = useAppMode();
  const { data: liveAudit, loading } = useAuditLog();

  const demoEvents = [
    { id: 1, ts: "16:42:18", date: "Today", dateAr: "اليوم", actor: "ag@aarama.ae", action: "invoice.submit", target: "GIS-2026-0007", category: "submission",
      details: { method: "FTA Production API", responseCode: "200", hashSig: "0xa9f3...e4c8", duration: "143ms" } },
    { id: 2, ts: "16:38:02", date: "Today", dateAr: "اليوم", actor: "ai-resolver@system", action: "exception.auto_resolve", target: "GIS-2026-0004", category: "ai",
      details: { rule: "IBR-CO-15", pattern: "TRN_TRUNCATION_TRAILING", confidence: "94%", tier: "deterministic" } },
    { id: 3, ts: "15:21:55", date: "Today", dateAr: "اليوم", actor: "ag@aarama.ae", action: "invoice.create", target: "GIS-2026-0007", category: "create",
      details: { source: "manual", lines: 3, total: "AED 1,140,000", buyer: "Al Ghurair Resources LLC" } },
    { id: 4, ts: "14:03:11", date: "Today", dateAr: "اليوم", actor: "erp-sync@system", action: "erp.pull", target: "SAP B1", category: "sync",
      details: { invoices: 12, validated: 9, exceptions: 3, duration: "2.4s" } },
    { id: 5, ts: "11:47:33", date: "Today", dateAr: "اليوم", actor: "ag@aarama.ae", action: "user.login", target: "—", category: "auth",
      details: { ip: "185.93.218.41", userAgent: "Chrome 124 / macOS", mfa: "passed" } },
    { id: 6, ts: "23:00:00", date: "Yesterday", dateAr: "أمس", actor: "celery-beat@system", action: "report.generate", target: "VAT_Return_Q1_2026", category: "report",
      details: { rows: 247, format: "FTA-XML", size: "1.2 MB" } },
    { id: 7, ts: "18:14:09", date: "Yesterday", dateAr: "أمس", actor: "rk@gulfind.ae", action: "invoice.update", target: "GIS-2026-0005", category: "update",
      details: { field: "buyer_trn", before: "—", after: "100345678902345", reason: "Corrected from email" } },
    { id: 8, ts: "16:55:42", date: "Yesterday", dateAr: "أمس", actor: "ag@aarama.ae", action: "settings.change", target: "ASP.endpoint", category: "config",
      details: { before: "sandbox.fta.gov.ae", after: "production.fta.gov.ae", approval: "MFA + admin role" } },
  ];
  const events = (mode === "live" && liveAudit && liveAudit.length > 0) ? liveAudit : demoEvents;

  const cats = [
    { id: "all", label: t.dir === "rtl" ? "الكل" : "All", count: events.length },
    { id: "submission", label: t.dir === "rtl" ? "إرسال" : "Submissions", count: events.filter(e => e.category === "submission").length },
    { id: "ai", label: t.dir === "rtl" ? "ذكاء اصطناعي" : "AI Resolver", count: events.filter(e => e.category === "ai").length },
    { id: "auth", label: t.dir === "rtl" ? "تسجيل دخول" : "Auth", count: events.filter(e => e.category === "auth").length },
    { id: "config", label: t.dir === "rtl" ? "إعدادات" : "Config", count: events.filter(e => e.category === "config").length },
  ];

  const filtered = filter === "all" ? events : events.filter(e => e.category === filter);

  const catColor = {
    submission: T.accent, ai: "#5B3FD4", create: "#1F6B3D", sync: "#8A5400",
    auth: "#0F4A82", report: "#2D5A3D", update: "#8A5400", config: "#A52B2B",
  };

  return (
    <>
      <Topbar T={T} t={t} {...(topbarProps || {})}
        title={t.nav.auditLog}
        subtitle={t.dir === "rtl"
          ? "كل تعديل · غير قابل للتغيير · موقّع تشفيرياً · 7 سنوات احتفاظ"
          : "Every change · immutable · cryptographically signed · 7-year retention"} />

      <div className="flex-1 overflow-y-auto p-6" style={{ direction: t.dir }}>
        {/* Header banner */}
        <div id="tour-audit-log-chain-verified" className="mb-5 p-4 flex items-center gap-3" style={{ background: T.accentSoft, borderRadius: T.rLg }}>
          <Shield size={20} style={{ color: T.accent }} strokeWidth={1.75} />
          <div className="flex-1">
            <div className="text-[18px] font-semibold" style={{ color: T.accent }}>
              {t.dir === "rtl" ? "سجل التدقيق غير قابل للتعديل" : "Tamper-evident audit log"}
            </div>
            <div className="text-[15px] mt-0.5" style={{ color: T.text }}>
              {t.dir === "rtl"
                ? "كل حدث له بصمة تشفيرية مرتبطة بالحدث السابق · يلبي متطلبات الهيئة الاتحادية للضرائب لمدة 7 سنوات"
                : "Each event has a cryptographic hash chained to the previous · meets FTA 7-year retention requirement"}
            </div>
          </div>
          <Btn id="tour-audit-log-export-btn" T={T} kind="secondary" size="sm" icon={Download}>{t.dir === "rtl" ? "تصدير" : "Export"}</Btn>
        </div>

        {/* Filter chips */}
        <div className="flex gap-2 mb-4 flex-wrap">
          {cats.map(c => (
            <button key={c.id} onClick={() => setFilter(c.id)}
              className="px-3 py-1.5 text-[15px] font-medium transition flex items-center gap-1.5"
              style={{
                background: filter === c.id ? T.accentSoft : T.surface,
                color: filter === c.id ? T.accent : T.sub_text,
                border: `1px solid ${filter === c.id ? T.accent : T.border}`,
                borderRadius: T.rSm,
              }}>
              {c.label}
              <span className="text-[15px] tabular-nums" style={{ opacity: 0.6 }}>{c.count}</span>
            </button>
          ))}
        </div>

        {/* Event timeline */}
        <Card id="tour-audit-log-timeline" T={T} className="overflow-hidden">
          <div style={{ overflowX: "auto" }}>
          {filtered.map((e, i) => (
            <div key={e.id} style={{
              display: "grid",
              gridTemplateColumns: "90px 130px minmax(160px,1fr) minmax(180px,2fr) 28px",
              minWidth: 560,
              padding: "12px 16px",
              borderBottom: i < filtered.length - 1 ? `1px solid ${T.border}` : "none",
              gap: 12, alignItems: "start",
            }}>
              <div>
                <div className="text-[15px]" style={{ fontFamily: T.fontMono, color: T.text }}>{e.ts}</div>
                <div className="text-[15px]" style={{ color: T.sub_text }}>{t.dir === "rtl" ? e.dateAr : e.date}</div>
              </div>
              <div>
                <span className="text-[18px] font-semibold px-1.5 py-0.5 inline-block"
                  style={{ background: catColor[e.category] + "22", color: catColor[e.category], borderRadius: T.rSm }}>
                  {e.category}
                </span>
              </div>
              <div className="text-[15px]" style={{ color: T.sub_text, fontFamily: T.fontMono }}>{e.actor}</div>
              <div>
                <div className="text-[15px]" style={{ color: T.text }}>
                  <span style={{ fontFamily: T.fontMono, color: T.accent }}>{e.action}</span>
                  {e.target !== "—" && <span style={{ color: T.sub_text }}>  →  </span>}
                  {e.target !== "—" && <span style={{ fontFamily: T.fontMono }}>{e.target}</span>}
                </div>
                <div className="text-[15px] mt-1 flex flex-wrap gap-x-3 gap-y-0.5" style={{ color: T.sub_text }}>
                  {Object.entries(e.details).map(([k, v]) => (
                    <span key={k}>
                      <span style={{ opacity: 0.7 }}>{k}:</span> <span style={{ fontFamily: T.fontMono }}>{v}</span>
                    </span>
                  ))}
                </div>
              </div>
              <div className="flex items-center justify-end" style={{ paddingTop: 2 }}>
                <CheckCircle2 size={14} style={{ color: "#1F6B3D" }} />
              </div>
            </div>
          ))}
          </div>
        </Card>
      </div>
    </>
  );
}

// ─── COMPLIANCE ────────────────────────────────────────────────────────────────
function CompliancePage({ topbarProps, T, t }) {
  const ruleStats = { total: 112, passing: 109, failing: 3 };

  const milestones = [
    { date: "14 Apr 2026", dateAr: "14 أبريل 2026", title: t.dir === "rtl" ? "إطار العقوبات نشط" : "Penalty framework active",
      sub: t.dir === "rtl" ? "كل المخالفات قابلة للعقوبة قانونياً" : "All violations legally penalisable", status: "passed" },
    { date: "31 Jul 2026", dateAr: "31 يوليو 2026", title: t.dir === "rtl" ? "تعيين ASP — الشركات الكبيرة" : "ASP appointment deadline — large business",
      sub: t.dir === "rtl" ? "الإيرادات السنوية > 50 مليون درهم" : "Annual revenue > AED 50M", status: "upcoming", days: 85 },
    { date: "1 Jan 2027", dateAr: "1 يناير 2027", title: t.dir === "rtl" ? "بدء التشغيل الإجباري" : "Mandatory go-live",
      sub: t.dir === "rtl" ? "كل المعاملات B2B عبر Peppol" : "All B2B transactions via Peppol", status: "upcoming", days: 239 },
  ];

  const ruleCategories = [
    { id: "structure", label: t.dir === "rtl" ? "هيكل PINT-AE" : "PINT-AE Structure", total: 28, passing: 28 },
    { id: "seller", label: t.dir === "rtl" ? "هوية البائع" : "Seller Identification", total: 14, passing: 14 },
    { id: "buyer", label: t.dir === "rtl" ? "هوية المشتري" : "Buyer Identification", total: 16, passing: 14 },
    { id: "vat", label: t.dir === "rtl" ? "حساب ضريبة القيمة المضافة" : "VAT Calculation", total: 22, passing: 22 },
    { id: "currency", label: t.dir === "rtl" ? "الترميز والعملات" : "Codes & Currency", total: 12, passing: 11 },
    { id: "syntax", label: t.dir === "rtl" ? "ربط البنية" : "Syntax Binding", total: 20, passing: 20 },
  ];

  const standards = [
    { id: "iso27001", label: "ISO/IEC 27001:2022", sub: t.dir === "rtl" ? "أمن المعلومات" : "Information Security", status: "in_progress", progress: 78 },
    { id: "iso22301", label: "ISO 22301:2019", sub: t.dir === "rtl" ? "استمرارية الأعمال" : "Business Continuity", status: "in_progress", progress: 62 },
    { id: "soc2", label: "SOC 2 Type II", sub: t.dir === "rtl" ? "ضوابط الأمان والتوفر" : "Security & Availability Controls", status: "planned", progress: 0 },
    { id: "asp", label: t.dir === "rtl" ? "اعتماد ASP" : "ASP Accreditation", sub: t.dir === "rtl" ? "الهيئة الاتحادية للضرائب الإمارات" : "UAE Federal Tax Authority", status: "planned", progress: 0 },
  ];

  return (
    <>
      <Topbar T={T} t={t} {...(topbarProps || {})}
        title={t.nav.compliance}
        subtitle={t.dir === "rtl"
          ? "حالة الامتثال للهيئة الاتحادية للضرائب · 109 من 112 قاعدة PINT-AE تمر"
          : "FTA compliance posture · 109 of 112 PINT-AE rules passing"} />

      <div className="flex-1 overflow-y-auto p-6 space-y-5" style={{ direction: t.dir }}>

        {/* Top: rule pass rate hero */}
        <Card T={T} className="p-5">
          <div className="flex items-center justify-between mb-4">
            <div>
              <div className="text-[11px] uppercase font-semibold mb-1" style={{ color: T.sub_text, letterSpacing: "0.05em" }}>
                {t.dir === "rtl" ? "معدل اجتياز قواعد PINT-AE" : "PINT-AE rule pass rate"}
              </div>
              <div className="text-[36px] font-semibold tabular-nums leading-none" style={{ color: T.accent, fontFamily: T.fontDisplay }}>
                {((ruleStats.passing / ruleStats.total) * 100).toFixed(1)}%
              </div>
              <div className="text-[15px] mt-1" style={{ color: T.sub_text }}>
                {ruleStats.passing}/{ruleStats.total} {t.dir === "rtl" ? "تمر · 3 تحتاج إلى تصحيح" : "passing · 3 need attention"}
              </div>
            </div>
            <div className="flex flex-col items-end gap-2">
              <Pill kind="success" size="md">{t.dir === "rtl" ? "جاهز للهيئة الاتحادية للضرائب" : "FTA ready"}</Pill>
              <div className="text-[15px]" style={{ color: T.sub_text }}>{t.dir === "rtl" ? "آخر تحقق: قبل 12 دقيقة" : "Last check: 12 min ago"}</div>
            </div>
          </div>

          {/* Categories */}
          <div className="grid gap-3 pt-4" style={{ borderTop: `1px solid ${T.border}`, gridTemplateColumns: "repeat(auto-fill, minmax(160px, 1fr))" }}>
            {ruleCategories.map(c => {
              const pct = (c.passing / c.total) * 100;
              const ok = pct === 100;
              return (
                <div key={c.id}>
                  <div className="flex items-baseline justify-between mb-1.5">
                    <div className="text-[15px]" style={{ color: T.text }}>{c.label}</div>
                    <div className="text-[15px] tabular-nums" style={{ color: ok ? T.accent : "#8A5400", fontFamily: T.fontMono }}>
                      {c.passing}/{c.total}
                    </div>
                  </div>
                  <div className="h-1.5 w-full overflow-hidden" style={{ background: T.bg, borderRadius: 999 }}>
                    <div className="h-full transition" style={{ width: pct + "%", background: ok ? T.accent : "#D9A52B", borderRadius: 999 }} />
                  </div>
                </div>
              );
            })}
          </div>
        </Card>

        {/* Regulatory timeline */}
        <Card T={T} className="p-5">
          <div className="text-[15px] font-semibold mb-4" style={{ color: T.text, fontFamily: T.fontDisplay }}>
            {t.dir === "rtl" ? "الجدول الزمني التنظيمي" : "Regulatory timeline"}
          </div>
          <div className="space-y-3">
            {milestones.map((m, i) => (
              <div key={i} className="flex gap-3 items-start">
                <div className="flex flex-col items-center" style={{ width: 80 }}>
                  <div className="text-[15px] font-semibold tabular-nums" style={{ color: T.text, fontFamily: T.fontMono }}>
                    {t.dir === "rtl" ? m.dateAr : m.date}
                  </div>
                  {m.status === "passed" && <div className="text-[9px] mt-1 px-1.5 py-px" style={{ background: "#E6F4EC", color: "#1F6B3D", borderRadius: T.rSm, fontWeight: 600 }}>{t.dir === "rtl" ? "مكتمل" : "PASSED"}</div>}
                  {m.status === "upcoming" && <div className="text-[9px] mt-1 px-1.5 py-px" style={{ background: T.accentSoft, color: T.accent, borderRadius: T.rSm, fontWeight: 600 }}>{m.days} {t.dir === "rtl" ? "يوم" : "days"}</div>}
                </div>
                <div className="flex flex-col items-center pt-1">
                  <div className="w-2 h-2" style={{ background: m.status === "passed" ? "#1F6B3D" : T.accent, borderRadius: 999 }} />
                  {i < milestones.length - 1 && <div className="w-px flex-1 mt-1" style={{ background: T.border, minHeight: 30 }} />}
                </div>
                <div className="flex-1">
                  <div className="text-[15px] font-medium" style={{ color: T.text }}>{m.title}</div>
                  <div className="text-[15px] mt-0.5" style={{ color: T.sub_text }}>{m.sub}</div>
                </div>
              </div>
            ))}
          </div>
        </Card>

        {/* VAT Group / Intra-group */}
        <Card T={T} className="p-5">
          <div className="flex items-start justify-between mb-4">
            <div>
              <div className="text-[15px] font-semibold mb-1" style={{ color: T.text, fontFamily: T.fontDisplay }}>
                {t.dir === "rtl" ? "مجموعة ضريبة القيمة المضافة والكيانات المرتبطة" : "VAT group & related entities"}
              </div>
              <div className="text-[15px]" style={{ color: T.sub_text }}>
                {t.dir === "rtl"
                  ? "المعاملات داخل المجموعة معفاة مؤقتاً حتى 1 يوليو 2027 بموجب القرار الوزاري 243/2025"
                  : "Intra-group transactions exempt until 1 July 2027 under Ministerial Decision 243/2025 grace period"}
              </div>
            </div>
            <Pill kind="info" size="xs">{t.dir === "rtl" ? "فترة سماح سارية" : "Grace period active"}</Pill>
          </div>
          <div className="space-y-2 mb-4">
            {VAT_GROUP.members.map((m, i) => (
              <div key={i} className="flex items-center gap-3 p-3" style={{ background: T.bg, borderRadius: T.rSm, border: `1px solid ${T.border}` }}>
                <Building size={14} style={{ color: m.inScope ? T.accent : T.sub_text, flexShrink: 0 }} />
                <div className="flex-1 min-w-0">
                  <div className="text-[15px] font-medium" style={{ color: T.text }}>{m.entity}</div>
                  <div className="text-[15px]" style={{ color: T.sub_text }}>{m.emirate} · {m.revenue} · {m.role}</div>
                </div>
                <div className="text-right flex-shrink-0">
                  <Pill kind={m.inScope ? "success" : "neutral"} size="xs">
                    {m.inScope ? `Phase ${m.phase}` : (t.dir === "rtl" ? "معفى حالياً" : "Exempt now")}
                  </Pill>
                </div>
              </div>
            ))}
          </div>
          <div className="p-3 text-[15px]" style={{ background: T.accentSoft, borderRadius: T.rSm, color: T.accent }}>
            <strong>{t.dir === "rtl" ? "ملاحظة مهمة:" : "Important:"}</strong>{" "}
            {t.dir === "rtl"
              ? `${VAT_GROUP.intraGroupInvoices} فاتورة داخلية بقيمة ${VAT_GROUP.intraGroupVolume} مستبعدة حالياً من نطاق e-invoicing الإلزامي. تنتهي فترة السماح في ${VAT_GROUP.gracePeriodEnd}.`
              : `${VAT_GROUP.intraGroupInvoices} intra-group invoices (${VAT_GROUP.intraGroupVolume}) currently excluded from mandatory scope. Grace period ends ${VAT_GROUP.gracePeriodEnd} — prepare these entities now.`}
          </div>
        </Card>

        {/* Standards & accreditations */}
        <Card T={T} className="p-5">
          <div className="text-[15px] font-semibold mb-1" style={{ color: T.text, fontFamily: T.fontDisplay }}>
            {t.dir === "rtl" ? "المعايير والاعتمادات" : "Standards & accreditations"}
          </div>
          <div className="text-[15px] mb-4" style={{ color: T.sub_text }}>
            {t.dir === "rtl" ? "متطلبات أساسية لاعتماد ASP" : "Hard prerequisites for ASP accreditation"}
          </div>
          <div className="grid gap-3" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(180px,1fr))" }}>
            {standards.map(s => (
              <div key={s.id} className="p-3" style={{ border: `1px solid ${T.border}`, borderRadius: T.rMd }}>
                <div className="flex items-start justify-between mb-2">
                  <div>
                    <div className="text-[18px] font-semibold" style={{ color: T.text }}>{s.label}</div>
                    <div className="text-[15px]" style={{ color: T.sub_text }}>{s.sub}</div>
                  </div>
                  {s.status === "in_progress" && <Pill kind="warn" size="xs">{t.dir === "rtl" ? "جارٍ" : "in progress"}</Pill>}
                  {s.status === "planned" && <Pill kind="neutral" size="xs">{t.dir === "rtl" ? "مخطط" : "planned"}</Pill>}
                </div>
                <div className="h-1.5 w-full overflow-hidden" style={{ background: T.bg, borderRadius: 999 }}>
                  <div className="h-full transition" style={{ width: s.progress + "%", background: s.progress > 50 ? T.accent : "#D9A52B", borderRadius: 999 }} />
                </div>
                <div className="text-[15px] mt-1 tabular-nums" style={{ color: T.sub_text, fontFamily: T.fontMono }}>{s.progress}%</div>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </>
  );
}

// ─── BULK CSV ──────────────────────────────────────────────────────────────────
function BulkCSVPage({ topbarProps, T, t }) {
  const [stage, setStage] = useState("idle"); // idle, parsing, validating, done
  const [progress, setProgress] = useState(0);
  const [result, setResult] = useState(null);

  const onUpload = useCallback(() => {
    setStage("parsing"); setProgress(0); setResult(null);
    let p = 0;
    const ticker = setInterval(() => {
      p += 4;
      setProgress(Math.min(p, 100));
      if (p >= 30 && p < 35) setStage("validating");
      if (p >= 100) {
        clearInterval(ticker);
        setStage("done");
        setResult({
          total: 247, accepted: 239, rejected: 8,
          breakdown: [
            { rule: "IBR-CO-15", count: 4, label: t.dir === "rtl" ? "TRN غير صحيح" : "Invalid TRN format" },
            { rule: "IBR-CL-04", count: 2, label: t.dir === "rtl" ? "كود عملة غير معتمد" : "Unsupported currency code" },
            { rule: "IBR-AE-VAT-02", count: 2, label: t.dir === "rtl" ? "إجمالي ضريبة القيمة المضافة لا يطابق" : "VAT total mismatch" },
          ]
        });
      }
    }, 60);
  }, [t]);

  return (
    <>
      <Topbar T={T} t={t} {...(topbarProps || {})}
        title={t.nav.bulkCsv}
        subtitle={t.dir === "rtl"
          ? "ارفع آلاف الفواتير دفعة واحدة · 112 قاعدة تعمل بالتوازي"
          : "Upload thousands of invoices at once · all 112 rules run in parallel"} />

      <div className="flex-1 overflow-y-auto p-6" style={{ direction: t.dir }}>
        <div className="max-w-3xl mx-auto">

          {stage === "idle" && (
            <>
              <Card T={T} className="p-12 text-center mb-5">
                <div className="flex items-center justify-center mx-auto mb-4"
                  style={{ width: 56, height: 56, background: T.accentSoft, borderRadius: T.rLg }}>
                  <Layers size={26} style={{ color: T.accent }} strokeWidth={1.75} />
                </div>
                <div className="text-[18px] font-semibold mb-2" style={{ color: T.text, fontFamily: T.fontDisplay }}>
                  {t.dir === "rtl" ? "اسحب وأفلت ملف CSV" : "Drop a CSV file"}
                </div>
                <div className="text-[15px] mb-5" style={{ color: T.sub_text }}>
                  {t.dir === "rtl" ? "حتى 50,000 صف · حتى 50 ميجابايت" : "Up to 50,000 rows · up to 50MB"}
                </div>
                <Btn T={T} kind="primary" icon={Upload} onClick={onUpload}>
                  {t.dir === "rtl" ? "تحميل ملف تجريبي" : "Upload sample (247 rows)"}
                </Btn>
                <div className="text-[15px] mt-4" style={{ color: T.sub_text }}>
                  {t.dir === "rtl" ? "أو" : "or"}{" "}
                  <span style={{ color: T.accent, cursor: "pointer", textDecoration: "underline" }}>
                    {t.dir === "rtl" ? "تنزيل قالب" : "download template"}
                  </span>
                </div>
              </Card>

              {/* Schema reference */}
              <Card T={T} className="p-5">
                <div className="text-[15px] font-semibold mb-3" style={{ color: T.text }}>
                  {t.dir === "rtl" ? "الأعمدة المطلوبة" : "Required columns"}
                </div>
                <div className="grid grid-cols-3 gap-2 text-[15px]" style={{ fontFamily: T.fontMono }}>
                  {["invoice_number", "issue_date", "buyer_name", "buyer_trn", "currency_code", "subtotal_amount", "vat_amount", "total_amount", "vat_category"].map(col => (
                    <div key={col} className="px-2 py-1.5" style={{ background: T.bg, borderRadius: T.rSm, color: T.text }}>
                      {col}
                    </div>
                  ))}
                </div>
              </Card>
            </>
          )}

          {(stage === "parsing" || stage === "validating") && (
            <Card T={T} className="p-8">
              <div className="flex items-center gap-3 mb-4">
                <RefreshCw size={20} style={{ color: T.accent, animation: "spin 1s linear infinite" }} />
                <div className="flex-1">
                  <div className="text-[15px] font-semibold" style={{ color: T.text }}>
                    {stage === "parsing"
                      ? (t.dir === "rtl" ? "جارٍ تحليل الملف…" : "Parsing CSV…")
                      : (t.dir === "rtl" ? "جارٍ التحقق من 247 فاتورة…" : "Validating 247 invoices…")}
                  </div>
                  <div className="text-[15px] mt-0.5" style={{ color: T.sub_text }}>
                    {stage === "parsing"
                      ? (t.dir === "rtl" ? "تحديد الأعمدة والترميز" : "Identifying columns and encoding")
                      : (t.dir === "rtl" ? "تشغيل 112 قاعدة على كل صف بالتوازي" : "Running 112 rules per row in parallel")}
                  </div>
                </div>
                <div className="text-[20px] font-semibold tabular-nums" style={{ color: T.accent, fontFamily: T.fontDisplay }}>
                  {progress}%
                </div>
              </div>
              <div className="h-2 w-full overflow-hidden" style={{ background: T.bg, borderRadius: 999 }}>
                <div className="h-full transition-all" style={{ width: progress + "%", background: T.accent, borderRadius: 999 }} />
              </div>
              <style>{`@keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }`}</style>
            </Card>
          )}

          {stage === "done" && result && (
            <>
              <Card T={T} className="p-6 mb-4">
                <div className="flex items-center gap-3 mb-4">
                  <div className="flex items-center justify-center"
                    style={{ width: 40, height: 40, background: "#E6F4EC", borderRadius: T.rMd }}>
                    <CircleCheck size={22} style={{ color: "#1F6B3D" }} />
                  </div>
                  <div className="flex-1">
                    <div className="text-[15px] font-semibold" style={{ color: T.text, fontFamily: T.fontDisplay }}>
                      {t.dir === "rtl" ? "اكتمل التحقق" : "Validation complete"}
                    </div>
                    <div className="text-[15px]" style={{ color: T.sub_text }}>
                      {t.dir === "rtl" ? "اكتمل في 14.7 ثانية" : "Completed in 14.7s"}
                    </div>
                  </div>
                </div>
                <div className="grid gap-3" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(200px,1fr))" }}>
                  <div className="text-center p-3" style={{ background: T.bg, borderRadius: T.rMd }}>
                    <div className="text-[24px] font-semibold tabular-nums" style={{ color: T.text, fontFamily: T.fontDisplay }}>{result.total}</div>
                    <div className="text-[11px] uppercase font-semibold mt-0.5" style={{ color: T.sub_text, letterSpacing: "0.05em" }}>{t.dir === "rtl" ? "إجمالي" : "Total"}</div>
                  </div>
                  <div className="text-center p-3" style={{ background: "#E6F4EC", borderRadius: T.rMd }}>
                    <div className="text-[24px] font-semibold tabular-nums" style={{ color: "#1F6B3D", fontFamily: T.fontDisplay }}>{result.accepted}</div>
                    <div className="text-[11px] uppercase font-semibold mt-0.5" style={{ color: "#1F6B3D", letterSpacing: "0.05em" }}>{t.dir === "rtl" ? "مقبول" : "Accepted"}</div>
                  </div>
                  <div className="text-center p-3" style={{ background: "#FBEDED", borderRadius: T.rMd }}>
                    <div className="text-[24px] font-semibold tabular-nums" style={{ color: "#A52B2B", fontFamily: T.fontDisplay }}>{result.rejected}</div>
                    <div className="text-[11px] uppercase font-semibold mt-0.5" style={{ color: "#A52B2B", letterSpacing: "0.05em" }}>{t.dir === "rtl" ? "مرفوض" : "Rejected"}</div>
                  </div>
                </div>
              </Card>

              <Card T={T} className="p-5">
                <div className="text-[15px] font-semibold mb-3" style={{ color: T.text }}>
                  {t.dir === "rtl" ? "تفصيل الأخطاء" : "Rejection breakdown"}
                </div>
                <div className="space-y-2">
                  {result.breakdown.map((b, i) => (
                    <div key={i} className="flex items-center gap-3 p-2.5" style={{ background: T.bg, borderRadius: T.rSm }}>
                      <Pill kind="fail" size="xs">{b.rule}</Pill>
                      <div className="flex-1 text-[15px]" style={{ color: T.text }}>{b.label}</div>
                      <div className="text-[15px] tabular-nums" style={{ color: T.sub_text, fontFamily: T.fontMono }}>{b.count} {t.dir === "rtl" ? "صف" : "rows"}</div>
                    </div>
                  ))}
                </div>
                <div className="flex gap-2 mt-4 pt-4" style={{ borderTop: `1px solid ${T.border}` }}>
                  <Btn T={T} kind="primary" size="sm" icon={Download}>
                    {t.dir === "rtl" ? "تنزيل المرفوض كـ CSV" : "Download rejects as CSV"}
                  </Btn>
                  <Btn T={T} kind="secondary" size="sm" onClick={() => { setStage("idle"); setProgress(0); setResult(null); }}>
                    {t.dir === "rtl" ? "تحميل ملف آخر" : "Upload another"}
                  </Btn>
                </div>
              </Card>
            </>
          )}

        </div>
      </div>
    </>
  );
}


// ─── PLACEHOLDER (kept as a defensive fallback only — every nav item now has a real page)
function PlaceholderPage({ T, t, pageId }) {
  const iconMap = { vendors: Building2, reports: ScrollText, auditLog: Activity, compliance: ShieldCheck, bulkCsv: Layers };
  const Icon = iconMap[pageId] || FileText;
  const label = t.nav[pageId] || pageId;
  return (
    <div className="flex-1 flex items-center justify-center" style={{ background: T.bg, direction: t.dir }}>
      <div className="text-center">
        <div className="w-16 h-16 flex items-center justify-center mx-auto mb-4" style={{ background: T.accentSoft, borderRadius: T.rLg }}>
          <Icon size={30} style={{ color: T.accent }} strokeWidth={1.5} />
        </div>
        <div className="text-[18px] font-semibold mb-2" style={{ color: T.text, fontFamily: T.fontDisplay }}>{label}</div>
        <div className="text-[15px]" style={{ color: T.sub_text }}>{t.dir === "rtl" ? "قريباً" : "Coming in the next build"}</div>
      </div>
    </div>
  );
}

// Inject Google Fonts ONCE at module load (not per-render) — eliminates FOUT
if (typeof document !== "undefined") {
  const id = "aarama-fonts";
  if (!document.getElementById(id)) {
    const link = document.createElement("link");
    link.id = id;
    link.rel = "stylesheet";
    link.href = "https://fonts.googleapis.com/css2?family=Source+Serif+4:ital,wght@0,300;0,400;0,600;1,400&family=Inter+Tight:wght@400;500;600&family=IBM+Plex+Serif:wght@400;600&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono&family=Playfair+Display:wght@400;600&family=Manrope:wght@400;500;600&family=Crimson+Pro:wght@400;600&family=Public+Sans:wght@400;500;600&family=JetBrains+Mono&family=Noto+Naskh+Arabic:wght@400;500;600&display=swap";
    document.head.appendChild(link);

    // Global keyframes (replaces per-component duplicates)
    const styleEl = document.createElement("style");
    styleEl.id = "aarama-global-keyframes";
    styleEl.textContent = `
      @keyframes flyin { from { opacity: 0; transform: translateY(-5px); } to { opacity: 1; transform: translateY(0); } }
      @keyframes pulse-soft { 0%, 100% { opacity: 1; } 50% { opacity: 0.55; } }
    `;
    document.head.appendChild(styleEl);
  }
}


// ─── MASTER DATA HEALTH ─────────────────────────────────────────────────────
function MasterDataPage({ topbarProps, T, t }) {
  const [filter, setFilter] = useState("all");
  const [selected, setSelected] = useState(null);

  const filtered = filter === "all" ? VENDOR_MASTER
    : filter === "fail" ? VENDOR_MASTER.filter(v => v.status === "fail")
    : filter === "warn" ? VENDOR_MASTER.filter(v => v.status === "warn")
    : VENDOR_MASTER.filter(v => v.status === "ok");

  const failCount = VENDOR_MASTER.filter(v => v.status === "fail").length;
  const warnCount = VENDOR_MASTER.filter(v => v.status === "warn").length;
  const okCount   = VENDOR_MASTER.filter(v => v.status === "ok").length;

  const statusColor = (s) => s === "ok" ? T.accent : s === "warn" ? "#8A5A00" : "#A52B2B";
  const statusBg    = (s) => s === "ok" ? "#E8F4EC" : s === "warn" ? "#FEF9EE" : "#FDEDED";
  const statusLabel = (s, dir) => s === "ok" ? (dir === "rtl" ? "سليم" : "Clean")
                                : s === "warn" ? (dir === "rtl" ? "تحذير" : "Warning")
                                : (dir === "rtl" ? "فشل" : "Fail");

  return (
    <>
      <Topbar T={T} t={t} {...(topbarProps || {})}
        title={t.nav.masterData}
        subtitle={t.dir === "rtl"
          ? `${failCount} فشل · ${warnCount} تحذير · ${okCount} سليم من ${VENDOR_MASTER.length} مورد`
          : `${failCount} failing · ${warnCount} warnings · ${okCount} clean across ${VENDOR_MASTER.length} vendors`}
        actions={
          <Btn T={T} kind="secondary" icon={RotateCcw} size="sm">
            {t.dir === "rtl" ? "تحديث من ERP" : "Refresh from ERP"}
          </Btn>
        } />

      <div className="flex-1 overflow-y-auto p-6 space-y-5" style={{ direction: t.dir }}>

        {/* Hero banner — this is the "pre-flight" story */}
        {(failCount + warnCount) > 0 && (
          <div style={{ background: "linear-gradient(135deg,#A52B2B,#7A1F1F)", borderRadius: 12, padding: "20px 24px", color: "#fff" }}>
            <div style={{ fontSize: 15, fontWeight: 700, letterSpacing: "0.14em", color: "#FCA5A5", marginBottom: 6 }}>
              {t.dir === "rtl" ? "تنبيه قبل الإرسال" : "PRE-FLIGHT ALERT"}
            </div>
            <div style={{ fontSize: 24, fontWeight: 700, fontFamily: "Georgia,serif", marginBottom: 6 }}>
              {failCount + warnCount} {t.dir === "rtl"
                ? "موردين يحتاجون إلى إصلاح قبل إرسال الفواتير عبر Peppol"
                : "vendors need master data fixes before invoices can clear Peppol"}
            </div>
            <div style={{ fontSize: 24, color: "#FCA5A5", maxWidth: 560 }}>
              {t.dir === "rtl"
                ? "هذه المشكلات ستتسبب في رفض 100% من الفواتير المرسلة لهؤلاء الموردين. صحّح في نظام ERP ثم أعد المزامنة."
                : "These issues will cause 100% rejection on invoices to these vendors. Correct in your ERP and re-sync — Aarama will pick up the clean data automatically."}
            </div>
          </div>
        )}

        {/* Summary row */}
        <div className="grid gap-4" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(180px,1fr))" }}>
          {[
            { label: t.dir === "rtl" ? "إجمالي الموردين" : "Total vendors", v: VENDOR_MASTER.length, color: T.text },
            { label: t.dir === "rtl" ? "TRN صحيح" : "TRN valid", v: VENDOR_MASTER.filter(v => v.trnValid).length, color: T.accent },
            { label: t.dir === "rtl" ? "Peppol ID محلول" : "Peppol ID resolved", v: VENDOR_MASTER.filter(v => v.peppolId).length, color: T.accent },
            { label: t.dir === "rtl" ? "يحتاج إصلاحاً" : "Needs attention", v: failCount + warnCount, color: failCount > 0 ? "#A52B2B" : "#8A5A00" },
          ].map((s, i) => (
            <Card T={T} key={i} className="p-4">
              <div className="text-[11px] uppercase font-bold mb-2" style={{ color: T.sub_text, letterSpacing: "0.14em" }}>{s.label}</div>
              <div className="text-[28px] font-semibold tabular-nums" style={{ color: s.color, fontFamily: T.fontDisplay }}>{s.v}</div>
            </Card>
          ))}
        </div>

        {/* Filter */}
        <div className="flex gap-2">
          {[["all","All","الكل"],["fail","Failing","فشل"],["warn","Warnings","تحذير"],["ok","Clean","سليم"]].map(([id,en,ar]) => (
            <button key={id} onClick={() => setFilter(id)}
              className="px-3 py-1.5 text-[15px] font-medium"
              style={{ background: filter === id ? T.accentSoft : T.surface, color: filter === id ? T.accent : T.sub_text, border: `1px solid ${filter === id ? T.accent : T.border}`, borderRadius: T.rSm }}>
              {t.dir === "rtl" ? ar : en}
            </button>
          ))}
        </div>

        {/* Vendor health table */}
        <Card T={T} className="overflow-hidden">
          <div className="grid px-4 py-2.5 text-[11px] font-bold uppercase"
            style={{ gridTemplateColumns: "2fr 1.8fr 0.8fr 0.8fr 0.8fr 0.7fr", borderBottom: `1px solid ${T.border}`, background: T.bg, color: T.sub_text, letterSpacing: "0.05em" }}>
            <div>{t.dir === "rtl" ? "المورد" : "Vendor"}</div>
            <div>TRN</div>
            <div className="text-center">{t.dir === "rtl" ? "Peppol ID" : "Peppol ID"}</div>
            <div className="text-center">{t.dir === "rtl" ? "العنوان" : "Address"}</div>
            <div className="text-center">{t.dir === "rtl" ? "الاسم القانوني" : "Legal name"}</div>
            <div className="text-center">{t.dir === "rtl" ? "الحالة" : "Status"}</div>
          </div>
          {filtered.map((v, i) => (
            <div key={i}
              onClick={() => setSelected(selected === i ? null : i)}
              className="cursor-pointer"
              style={{ borderBottom: `1px solid ${T.border}` }}>
              <div className="grid px-4 py-3 items-center" style={{ gridTemplateColumns: "2fr 1.8fr 0.8fr 0.8fr 0.8fr 0.7fr" }}>
                <div className="text-[15px] font-medium" style={{ color: T.text }}>{v.name}</div>
                <div className="text-[15px] font-mono" style={{ color: v.trnValid ? T.text : "#A52B2B", fontFamily: T.fontMono }}>
                  {v.trn}
                  {!v.trnValid && <span className="ml-1 text-[9px] px-1 py-px" style={{ background: "#FDEDED", color: "#A52B2B", borderRadius: 3 }}>INVALID</span>}
                </div>
                <div className="text-center">
                  {v.peppolId
                    ? <span style={{ color: T.accent, fontSize: 15 }}>✓</span>
                    : <span style={{ color: "#A52B2B", fontSize: 15 }}>✗</span>}
                </div>
                <div className="text-center">
                  {v.address
                    ? <span style={{ color: T.accent, fontSize: 15 }}>✓</span>
                    : <span style={{ color: "#8A5A00", fontSize: 15 }}>⚠</span>}
                </div>
                <div className="text-center">
                  {v.legalName
                    ? <span style={{ color: T.accent, fontSize: 15 }}>✓</span>
                    : <span style={{ color: "#8A5A00", fontSize: 15 }}>⚠</span>}
                </div>
                <div className="flex justify-center">
                  <span className="text-[15px] px-2 py-0.5 font-semibold" style={{ background: statusBg(v.status), color: statusColor(v.status), borderRadius: T.rSm }}>
                    {statusLabel(v.status, t.dir)}
                  </span>
                </div>
              </div>
              {/* Expanded fix instructions */}
              {selected === i && v.issues.length > 0 && (
                <div className="px-4 pb-4 pt-0">
                  <div className="p-4 space-y-2" style={{ background: v.status === "fail" ? "#FDEDED" : "#FFFBEB", borderRadius: T.rMd, border: `1px solid ${v.status === "fail" ? "#FECACA" : "#FDE68A"}` }}>
                    <div className="text-[11px] font-bold uppercase mb-2" style={{ color: v.status === "fail" ? "#A52B2B" : "#8A5A00", letterSpacing: "0.1em" }}>
                      {t.dir === "rtl" ? "تعليمات التصحيح — أصلح في نظام ERP ثم أعد المزامنة" : "Fix instructions — correct in ERP, then re-sync"}
                    </div>
                    {v.issues.map((issue, j) => (
                      <div key={j} className="flex gap-2 text-[15px]" style={{ color: v.status === "fail" ? "#7A1F1F" : "#7A4F00" }}>
                        <span style={{ flexShrink: 0 }}>→</span>
                        <span>{issue}</span>
                      </div>
                    ))}
                    {v.peppolId && (
                      <div className="text-[15px] mt-2 pt-2" style={{ borderTop: "1px solid rgba(0,0,0,0.08)", color: T.sub_text }}>
                        {t.dir === "rtl" ? "Peppol ID:" : "Peppol ID:"} <code style={{ fontFamily: T.fontMono }}>{v.peppolId}</code>
                      </div>
                    )}
                  </div>
                </div>
              )}
            </div>
          ))}
        </Card>

        {/* ERP source note */}
        <div className="p-4 text-[15px]" style={{ background: T.accentSoft, borderRadius: T.rMd, color: T.accent }}>
          {t.dir === "rtl"
            ? "يُحدَّث هذا الفحص تلقائياً في كل مرة تتم فيها مزامنة نظام ERP. جميع التصحيحات يجب أن تتم في نظام ERP المصدر — SAP B1 / Tally / Zoho — وليس هنا."
            : "This check updates automatically on every ERP sync. All corrections must be made in the source ERP — SAP B1, Tally, or Zoho — not here. Aarama never modifies your source data."}
        </div>
      </div>
    </>
  );
}

// ─── CREDIT NOTES PAGE ────────────────────────────────────────────────────────
function CreditNotesPage({ topbarProps, T, t }) {
  const [showNew, setShowNew] = useState(false);

  const statusPill = (s) => {
    if (s === "accepted") return <Pill kind="success" size="xs">{t.dir === "rtl" ? "مقبول" : "Accepted"}</Pill>;
    if (s === "pending")  return <Pill kind="warn" size="xs">{t.dir === "rtl" ? "معلق" : "Pending"}</Pill>;
    return <Pill kind="neutral" size="xs">{t.dir === "rtl" ? "مسودة" : "Draft"}</Pill>;
  };

  return (
    <>
      <Topbar T={T} t={t} {...(topbarProps || {})}
        title={t.nav.creditNotes}
        subtitle={t.dir === "rtl"
          ? "إشعارات الائتمان والخصم — يجب إصدارها وإرسالها عبر نفس مسار Peppol"
          : "Credit & debit notes — must be issued and transmitted via the same Peppol path as original invoices"}
        actions={
          <Btn T={T} icon={Plus} onClick={() => setShowNew(true)}>
            {t.dir === "rtl" ? "إشعار ائتمان جديد" : "New credit note"}
          </Btn>
        } />

      <div className="flex-1 overflow-y-auto p-6 space-y-5" style={{ direction: t.dir }}>

        {/* Explainer banner */}
        <Card T={T} className="p-4">
          <div className="flex items-start gap-4">
            <div className="p-2 flex-shrink-0" style={{ background: T.accentSoft, borderRadius: T.rMd }}>
              <Info size={18} style={{ color: T.accent }} />
            </div>
            <div>
              <div className="text-[15px] font-semibold mb-1" style={{ color: T.text }}>
                {t.dir === "rtl" ? "متى تُصدر إشعار ائتمان؟" : "When must you issue a credit note?"}
              </div>
              <div className="text-[15px] space-y-1" style={{ color: T.sub_text }}>
                <div>→ {t.dir === "rtl" ? "خطأ في الكمية أو السعر — بعد قبول FTA للفاتورة الأصلية" : "Quantity or price error — after the original invoice was accepted by FTA"}</div>
                <div>→ {t.dir === "rtl" ? "إلغاء الطلب أو إعادة البضاعة" : "Order cancellation or goods return"}</div>
                <div>→ {t.dir === "rtl" ? "تعديل العقد يؤثر على القيمة" : "Contract amendment affecting value"}</div>
              </div>
              <div className="text-[15px] mt-2 px-3 py-1.5 inline-block font-semibold" style={{ background: "#FEF9EE", color: "#8A5A00", borderRadius: T.rSm, border: "1px solid #FDE68A" }}>
                {t.dir === "rtl"
                  ? "الإطار الزمني: 14 يوماً من تاريخ الحدث — نفس قاعدة الفاتورة الأصلية"
                  : "Timeline: 14 days from event date — same rule as the original invoice. Late credit notes attract the same penalties."}
              </div>
            </div>
          </div>
        </Card>

        {/* Credit notes list */}
        <div className="space-y-3">
          {CREDIT_NOTES.map((cn, i) => (
            <Card T={T} key={i} className="p-4">
              <div className="flex items-start justify-between gap-4">
                <div className="flex-1">
                  <div className="flex items-center gap-3 mb-2">
                    <code className="text-[15px] font-semibold" style={{ color: T.text, fontFamily: T.fontMono }}>{cn.id}</code>
                    <span className="text-[15px]" style={{ color: T.sub_text }}>→</span>
                    <code className="text-[15px]" style={{ color: T.accent, fontFamily: T.fontMono }}>{cn.origInv}</code>
                    {statusPill(cn.status)}
                    {cn.status === "pending" && (
                      <span className="text-[15px] font-semibold px-2 py-0.5 flex items-center gap-1" style={{ background: "#FEF9EE", color: "#8A5A00", borderRadius: T.rSm, border: "1px solid #FDE68A" }}>
                        <CalendarClock size={10} /> {t.dir === "rtl" ? "قبل انتهاء المهلة" : "Deadline approaching"}
                      </span>
                    )}
                  </div>
                  <div className="text-[15px] font-medium mb-1" style={{ color: T.text }}>{cn.buyer}</div>
                  <div className="text-[15px] mb-2" style={{ color: T.sub_text }}>{cn.reason}</div>
                  <div className="text-[15px]" style={{ color: T.sub_text }}>{cn.notes}</div>
                  {cn.ftaRef && (
                    <div className="mt-2 text-[15px]" style={{ color: T.accent }}>
                      {t.dir === "rtl" ? "مرجع FTA:" : "FTA ref:"} <code style={{ fontFamily: T.fontMono }}>{cn.ftaRef}</code>
                    </div>
                  )}
                </div>
                <div className="text-right flex-shrink-0">
                  <div className="text-[18px] font-semibold tabular-nums" style={{ color: "#A52B2B", fontFamily: T.fontDisplay }}>
                    −AED {cn.amount.toLocaleString()}
                  </div>
                  <div className="text-[15px]" style={{ color: T.sub_text }}>VAT: −{cn.vat.toLocaleString()}</div>
                  <div className="text-[15px] mt-1" style={{ color: T.sub_text }}>{cn.date} · {cn.erp}</div>
                  {cn.status === "draft" && (
                    <button className="mt-2 px-3 py-1.5 text-[15px] font-semibold flex items-center gap-1.5" style={{ background: T.accent, color: "#fff", borderRadius: T.rBtn }}>
                      <ArrowUpRight size={12} />{t.dir === "rtl" ? "إرسال عبر Peppol" : "Submit via Peppol"}
                    </button>
                  )}
                </div>
              </div>
            </Card>
          ))}
        </div>
      </div>
    </>
  );
}

// ─── VAT RETURN RECONCILIATION ────────────────────────────────────────────────
function VATReconPage({ topbarProps, T, t }) {
  const r = VAT_RETURN_RECON;
  const hasGap = r.gap > 0;

  return (
    <>
      <Topbar T={T} t={t} {...(topbarProps || {})}
        title={t.nav.vatRecon}
        subtitle={t.dir === "rtl"
          ? `${r.period} — مطابقة مخرجات e-invoicing مع الإقرار الضريبي`
          : `${r.period} — e-invoicing output vs. VAT return reconciliation`}
        actions={<Btn T={T} kind="secondary" icon={Download}>{t.dir === "rtl" ? "تصدير للمدقق" : "Export for auditor"}</Btn>} />

      <div className="flex-1 overflow-y-auto p-6 space-y-5" style={{ direction: t.dir }}>

        {/* Gap alert */}
        {hasGap && (
          <div className="p-4 flex items-start gap-4" style={{ background: "#FEF9EE", borderRadius: 10, border: "1px solid #FDE68A" }}>
            <AlertTriangle size={20} style={{ color: "#8A5A00", flexShrink: 0, marginTop: 2 }} />
            <div>
              <div className="text-[15px] font-semibold mb-1" style={{ color: "#7A4F00" }}>
                {t.dir === "rtl" ? "فجوة ضريبية تحتاج مراجعة" : "VAT gap needs investigation"}
              </div>
              <div className="text-[15px]" style={{ color: "#8A5A00" }}>
                {t.dir === "rtl"
                  ? `الإقرار الضريبي يُظهر AED ${r.vatReturnBox1.toLocaleString()} بينما نظام e-invoicing يُسجّل AED ${r.eiSystemOutput.toLocaleString()}. الفجوة: AED ${r.gap.toLocaleString()}. قد تكون ناتجة عن فواتير صدرت خارج نظام ERP أو فواتير ورقية لم تُرقَّم رقمياً بعد.`
                  : `VAT return declares AED ${r.vatReturnBox1.toLocaleString()} but e-invoicing system records AED ${r.eiSystemOutput.toLocaleString()}. Gap: AED ${r.gap.toLocaleString()}. Likely invoices issued outside the main ERP — PDF, email, or regional office.`}
              </div>
            </div>
          </div>
        )}

        {/* Hero metrics */}
        <div className="grid gap-4" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(180px,1fr))" }}>
          {[
            { label: t.dir === "rtl" ? "فواتير مرسلة" : "Invoices submitted", v: r.submitted.count, sub: `AED ${(r.submitted.value/1000).toFixed(0)}K`, color: T.accent },
            { label: t.dir === "rtl" ? "ضريبة المخرجات e-invoicing" : "Output VAT (e-invoicing)", v: `AED ${(r.eiSystemOutput/1000).toFixed(1)}K`, sub: null, color: T.text },
            { label: t.dir === "rtl" ? "ضريبة المخرجات الإقرار" : "Output VAT (return Box 1)", v: `AED ${(r.vatReturnBox1/1000).toFixed(1)}K`, sub: null, color: T.text },
            { label: t.dir === "rtl" ? "الفجوة" : "Gap", v: `AED ${r.gap.toLocaleString()}`, sub: hasGap ? (t.dir === "rtl" ? "يحتاج مراجعة" : "Needs review") : null, color: hasGap ? "#8A5A00" : T.accent },
          ].map((s, i) => (
            <Card T={T} key={i} className="p-4">
              <div className="text-[11px] uppercase font-bold mb-2" style={{ color: T.sub_text, letterSpacing: "0.14em" }}>{s.label}</div>
              <div className="text-[22px] font-semibold tabular-nums" style={{ color: s.color, fontFamily: T.fontDisplay }}>{s.v}</div>
              {s.sub && <div className="text-[15px] mt-1" style={{ color: T.sub_text }}>{s.sub}</div>}
            </Card>
          ))}
        </div>

        {/* Breakdown table */}
        <Card T={T}>
          <div className="px-5 py-3.5" style={{ borderBottom: `1px solid ${T.border}` }}>
            <div className="text-[15px] font-semibold" style={{ color: T.text, fontFamily: T.fontDisplay }}>
              {t.dir === "rtl" ? "تفاصيل المطابقة" : "Reconciliation breakdown"}
            </div>
          </div>
          <table className="w-full">
            <thead>
              <tr style={{ background: T.bg, borderBottom: `1px solid ${T.border}` }}>
                {[t.dir === "rtl" ? "العنصر" : "Line item", t.dir === "rtl" ? "العدد" : "Count", t.dir === "rtl" ? "ضريبة القيمة المضافة (AED)" : "VAT amount (AED)", t.dir === "rtl" ? "مطابق" : "Matched"].map((h, i) => (
                  <th key={i} className="text-left px-5 py-2.5 text-[11px] uppercase font-bold" style={{ color: T.sub_text, letterSpacing: "0.12em" }}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {r.breakdown.map((row, i) => (
                <tr key={i} style={{ borderBottom: i < r.breakdown.length - 1 ? `1px solid ${T.border}` : "none" }}>
                  <td className="px-5 py-3 text-[15px]" style={{ color: T.text }}>{t.dir === "rtl" ? row.labelAr : row.label}</td>
                  <td className="px-5 py-3 text-[15px] tabular-nums" style={{ color: T.sub_text, fontFamily: T.fontMono }}>{row.count ?? "—"}</td>
                  <td className="px-5 py-3 text-[15px] font-semibold tabular-nums" style={{ color: row.vat < 0 ? "#A52B2B" : T.text, fontFamily: T.fontMono }}>
                    {row.vat < 0 ? "−" : ""}{Math.abs(row.vat).toLocaleString()}
                  </td>
                  <td className="px-5 py-3">
                    {row.matched === true  && <Pill kind="success" size="xs">{t.dir === "rtl" ? "متطابق" : "matched"}</Pill>}
                    {row.matched === false && <Pill kind="warn" size="xs">{t.dir === "rtl" ? "غير مؤكد" : "unreconciled"}</Pill>}
                    {row.matched === null  && <Pill kind="neutral" size="xs">{t.dir === "rtl" ? "مرجع" : "reference"}</Pill>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>

        {/* Input VAT */}
        <Card T={T} className="p-5">
          <div className="text-[15px] font-semibold mb-3" style={{ color: T.text, fontFamily: T.fontDisplay }}>
            {t.dir === "rtl" ? "ضريبة المدخلات — وضع الاسترداد" : "Input VAT — recovery position"}
          </div>
          <div className="grid gap-4" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(220px,1fr))" }}>
            <div>
              <div className="text-[11px] uppercase font-bold mb-1" style={{ color: T.sub_text, letterSpacing: "0.12em" }}>{t.dir === "rtl" ? "المطالبة" : "Claimed"}</div>
              <div className="text-[22px] font-semibold tabular-nums" style={{ color: T.text, fontFamily: T.fontDisplay }}>AED {(r.inputVatClaimed/1000).toFixed(0)}K</div>
            </div>
            <div>
              <div className="text-[11px] uppercase font-bold mb-1" style={{ color: "#A52B2B", letterSpacing: "0.12em" }}>{t.dir === "rtl" ? "في خطر" : "At risk"}</div>
              <div className="text-[22px] font-semibold tabular-nums" style={{ color: "#A52B2B", fontFamily: T.fontDisplay }}>AED {(r.inputVatRecoverable/1000).toFixed(1)}K</div>
            </div>
            <div>
              <div className="text-[11px] uppercase font-bold mb-1" style={{ color: T.accent, letterSpacing: "0.12em" }}>{t.dir === "rtl" ? "صافي الموقف" : "Net position"}</div>
              <div className="text-[22px] font-semibold tabular-nums" style={{ color: T.accent, fontFamily: T.fontDisplay }}>AED {(r.inputVatNetRisk/1000).toFixed(0)}K</div>
            </div>
          </div>
        </Card>
      </div>
    </>
  );
}

// ─── SYSTEM STATUS PAGE ────────────────────────────────────────────────────────
function SystemStatusPage({ topbarProps, T, t }) {
  const s = SYSTEM_STATUS;
  const [showFtaForm, setShowFtaForm] = useState(false);

  const StatusDot = ({ status }) => (
    <span style={{ display: "inline-block", width: 8, height: 8, borderRadius: 999,
      background: status === "operational" ? T.accent : status === "warning" ? "#D9A52B" : "#A52B2B",
      marginRight: 6 }} />
  );

  return (
    <>
      <Topbar T={T} t={t} {...(topbarProps || {})}
        title={t.nav.systemStatus}
        subtitle={t.dir === "rtl"
          ? "صحة ASP · Peppol · الهيئة الاتحادية للضرائب · ERP — مع تسجيل حوادث الإخطار"
          : "ASP · Peppol · FTA · ERP health — with FTA incident notification log"} />

      <div className="flex-1 overflow-y-auto p-6 space-y-5" style={{ direction: t.dir }}>

        {/* AED 1,000/day warning */}
        <div className="p-4 flex items-start gap-4" style={{ background: "#FEF2F2", borderRadius: 10, border: "1px solid #FECACA" }}>
          <AlertOctagon size={20} style={{ color: "#A52B2B", flexShrink: 0, marginTop: 2 }} />
          <div>
            <div className="text-[15px] font-semibold mb-1" style={{ color: "#7A1F1F" }}>
              {t.dir === "rtl" ? "التزام قانوني: إخطار FTA خلال 48 ساعة" : "Legal obligation: Notify FTA within 48 hours of any outage"}
            </div>
            <div className="text-[15px]" style={{ color: "#A52B2B" }}>
              {t.dir === "rtl"
                ? "المادة 12 من القرار الوزاري 243/2025: الإخفاق في الإبلاغ عن انقطاع النظام يُعرّض الشركة لغرامة AED 1,000 يومياً حتى إرسال الإخطار وتصحيح الأمر."
                : "Article 12, MD 243/2025: Failure to report a system disruption to the FTA within 2 business days incurs AED 1,000 per day until notification and remediation are confirmed. Aarama tracks outages and pre-fills the notification form."}
            </div>
          </div>
        </div>

        {/* Live status grid */}
        <div className="grid gap-4" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(200px,1fr))" }}>
          {[
            { label: `ASP — ${s.asp.name}`, status: s.asp.status, detail: `${s.asp.latency} latency · ${s.asp.uptime} uptime`, sub: `Last checked: ${s.asp.lastCheck}` },
            { label: t.dir === "rtl" ? "شبكة Peppol" : "Peppol network", status: s.peppol.status, detail: t.dir === "rtl" ? `آخر تسليم: ${s.peppol.lastDelivery}` : `Last delivery: ${s.peppol.lastDelivery}`, sub: null },
            { label: t.dir === "rtl" ? "هيئة الضرائب الفيدرالية" : "FTA e-billing system", status: s.fta.status, detail: t.dir === "rtl" ? `آخر تقرير: ${s.fta.lastReport}` : `Last report: ${s.fta.lastReport}`, sub: null },
            { label: "SAP Business One", status: s.erp_sap.status, detail: t.dir === "rtl" ? `آخر مزامنة: ${s.erp_sap.lastSync}` : `Last sync: ${s.erp_sap.lastSync}`, sub: `${s.erp_sap.invoicesPending} invoices pending` },
            { label: "Tally Prime", status: s.erp_tally.status, detail: s.erp_tally.msg, sub: `${s.erp_tally.invoicesPending} invoices pending · last sync ${s.erp_tally.lastSync}` },
          ].map((item, i) => (
            <Card T={T} key={i} className="p-4">
              <div className="flex items-center justify-between mb-2">
                <div className="text-[18px] font-semibold" style={{ color: T.text }}>{item.label}</div>
                <span className="text-[15px] font-semibold px-2 py-0.5" style={{
                  background: item.status === "operational" ? "#E8F4EC" : item.status === "warning" ? "#FEF9EE" : "#FDEDED",
                  color: item.status === "operational" ? T.accent : item.status === "warning" ? "#8A5A00" : "#A52B2B",
                  borderRadius: T.rSm }}>
                  <StatusDot status={item.status} />
                  {item.status === "operational" ? (t.dir === "rtl" ? "يعمل" : "Operational") : item.status === "warning" ? (t.dir === "rtl" ? "تحذير" : "Warning") : (t.dir === "rtl" ? "خطأ" : "Error")}
                </span>
              </div>
              <div className="text-[15px]" style={{ color: T.sub_text }}>{item.detail}</div>
              {item.sub && <div className="text-[15px] mt-1" style={{ color: T.sub_text }}>{item.sub}</div>}
            </Card>
          ))}
        </div>

        {/* Incident log */}
        <Card T={T}>
          <div className="px-5 py-3.5 flex items-center justify-between" style={{ borderBottom: `1px solid ${T.border}` }}>
            <div className="text-[15px] font-semibold" style={{ color: T.text, fontFamily: T.fontDisplay }}>
              {t.dir === "rtl" ? "سجل الحوادث والإخطارات" : "Incident & FTA notification log"}
            </div>
            <Btn T={T} icon={AlertOctagon} size="sm" onClick={() => setShowFtaForm(true)}>
              {t.dir === "rtl" ? "إبلاغ عن حادثة" : "Report incident to FTA"}
            </Btn>
          </div>
          <div className="divide-y" style={{ borderColor: T.border }}>
            {s.incidents.map((inc, i) => (
              <div key={i} className="px-5 py-4">
                <div className="flex items-start justify-between gap-4">
                  <div className="flex-1">
                    <div className="flex items-center gap-2 mb-1">
                      <code className="text-[18px] font-semibold" style={{ color: T.text, fontFamily: T.fontMono }}>{inc.id}</code>
                      <Pill kind={inc.ftaNotified ? "success" : "neutral"} size="xs">
                        {inc.ftaNotified ? (t.dir === "rtl" ? "تم إخطار FTA" : "FTA notified") : (t.dir === "rtl" ? "لم يتطلب إخطار" : "No notification required")}
                      </Pill>
                    </div>
                    <div className="text-[15px] mb-1" style={{ color: T.text }}>{inc.description}</div>
                    <div className="text-[15px]" style={{ color: T.sub_text }}>
                      {inc.date} → {inc.resolved} · {t.dir === "rtl" ? "المدة" : "Duration"}: {inc.duration}
                    </div>
                    {inc.ftaNotified && (
                      <div className="text-[15px] mt-1" style={{ color: T.accent }}>
                        {t.dir === "rtl" ? "أُخطرت FTA في:" : "FTA notified at:"} {inc.notifiedAt}
                        {inc.withinWindow && <span className="ml-2 text-[18px] font-semibold" style={{ color: T.accent }}>✓ {t.dir === "rtl" ? "ضمن نافذة 48 ساعة" : "within 48h window"}</span>}
                      </div>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </Card>

        {/* FTA notification form modal */}
        {showFtaForm && (
          <div className="fixed inset-0 z-50 flex items-center justify-center" style={{ background: "rgba(0,0,0,0.4)" }}>
            <div className="w-full max-w-lg p-6" style={{ background: T.surface, borderRadius: T.rLg, border: `1px solid ${T.border}` }}>
              <div className="flex items-center justify-between mb-5">
                <div className="text-[15px] font-semibold" style={{ color: T.text, fontFamily: T.fontDisplay }}>
                  {t.dir === "rtl" ? "إخطار FTA بالانقطاع — نموذج مُعبَّأ مسبقاً" : "FTA Incident Notification — Pre-filled form"}
                </div>
                <button onClick={() => setShowFtaForm(false)}><X size={18} style={{ color: T.sub_text }} /></button>
              </div>
              {[
                { label: t.dir === "rtl" ? "اسم المنشأة" : "Business name", val: "Gulf Industrial Supplies LLC" },
                { label: "TRN", val: "100345678901234" },
                { label: t.dir === "rtl" ? "نوع الانقطاع" : "Disruption type", val: t.dir === "rtl" ? "توقف مؤقت في إرسال الفواتير" : "Temporary invoice transmission failure" },
                { label: t.dir === "rtl" ? "وقت البدء" : "Start time", val: "8 May 2026 02:14 GST" },
                { label: t.dir === "rtl" ? "وقت الحل" : "Resolution time", val: "8 May 2026 02:41 GST" },
                { label: t.dir === "rtl" ? "الفواتير المتأثرة" : "Affected invoices", val: "3 invoices — resubmitted and accepted" },
              ].map((f, i) => (
                <div key={i} className="mb-3">
                  <div className="text-[11px] uppercase font-bold mb-1" style={{ color: T.sub_text, letterSpacing: "0.1em" }}>{f.label}</div>
                  <div className="px-3 py-2 text-[15px]" style={{ background: T.bg, border: `1px solid ${T.border}`, borderRadius: T.rSm, color: T.text }}>{f.val}</div>
                </div>
              ))}
              <div className="flex gap-3 mt-5">
                <Btn T={T} icon={ArrowUpRight} onClick={() => setShowFtaForm(false)}>
                  {t.dir === "rtl" ? "إرسال إلى FTA" : "Submit to FTA"}
                </Btn>
                <Btn T={T} kind="secondary" onClick={() => setShowFtaForm(false)}>{t.dir === "rtl" ? "إلغاء" : "Cancel"}</Btn>
              </div>
            </div>
          </div>
        )}
      </div>
    </>
  );
}

// ─── AUTO-DEMO PILOT ───────────────────────────────────────────────────────────
// A self-running walkthrough. Advances through pages automatically with a
// progress bar, annotation card, and pause/skip controls.
// Press Space or click the play button to start/pause.
// Arrow keys or the chevrons skip forward/back.
// Press Escape to exit autopilot.

const DEMO_SCRIPT = [
  { page: "dashboard",    duration: 12000, title: "Dashboard",             annotation: "The operator's home screen. 38 sent today via Peppol. 206 in queue. 3 exceptions need fixing before FTA submission. 96.4% pass rate over 30 days. Everything the AP team needs in one view." },
  { page: "cfo",          duration: 11000, title: "CFO Intelligence",      annotation: "Beyond compliance — the financial signal. AED 47.2K input VAT recoverable across 4 vendors. Cash inflow forecast tied to Peppol delivery confidence. Unique to Aarama. No competitor has this." },
  { page: "invoices",     duration: 9000,  title: "Invoices",              annotation: "247 invoices this month. Each validated against 112 PINT-AE rules on arrival from SAP B1. Filter by status — 3 exceptions visible immediately. Validation bar shows pass/fail rule count per invoice." },
  { page: "exceptions",   duration: 13000, title: "Exception Diagnostics", annotation: "3 invoices blocked. Root cause auto-diagnosed in under 1 second. Click 'AI diagnosis' on GIS-2026-0004 — 14-digit TRN, needs 15. Fix instruction names the exact SAP B1 field. Aarama never touches source data." },
  { page: "masterData",   duration: 10000, title: "Master Data Health",    annotation: "Pre-flight check before any invoice reaches Peppol. 2 vendors flagged — these cause 100% rejection. The alert tells you exactly which ERP field to fix. Prevention, not firefighting." },
  { page: "vatRecon",     duration: 10000, title: "VAT Reconciliation",    annotation: "Q1 2026 reconciliation. E-invoicing output vs VAT return Box 1 — AED 2,760 gap flagged automatically. The view that closes month-end faster and makes auditors ask fewer questions." },
  { page: "compliance",   duration: 9000,  title: "Compliance",            annotation: "FTA mandate timeline with live countdown. Three entities in Gulf Industrial Supplies VAT group. Intra-group grace period until 1 July 2027. 47 invoices (AED 28M) currently outside mandatory scope." },
  { page: "systemStatus", duration: 9000,  title: "System Status",         annotation: "AED 1,000/day penalty for failing to notify FTA within 48 hours of an outage. Aarama tracks every disruption and pre-fills the FTA notification form. Compliance doesn't stop at invoices." },
  { page: "erpSync",      duration: 10000, title: "ERP Sync",              annotation: "SAP B1 live. Pull invoices with one click — each one validated against 112 PINT-AE rules as it lands. Exceptions flagged before they ever reach the FTA. Also connected: Tally, Zoho, Xero, QuickBooks." },
  { page: "howitworks",   duration: 11000, title: "How It Works",          annotation: "The engine behind the numbers. 112 PINT-AE rules. 60% of failures resolved deterministically in under 50ms. LLM is the fallback — not the foundation. Every decision logged, every step auditable." },
];

function AutoDemoPilot({ T, active, setActive, onExit }) {
  const [step, setStep] = useState(0);
  const [playing, setPlaying] = useState(true);
  const [elapsed, setElapsed] = useState(0);
  const [annotationVisible, setAnnotationVisible] = useState(true);
  const timerRef = useRef(null);
  const elapsedRef = useRef(null);
  const TICK = 80;
  const stepRef = useRef(0);
  const accRef = useRef(0);   // accumulated ms, not React state
  const playingRef = useRef(true);

  const current = DEMO_SCRIPT[step];
  const progress = Math.min((elapsed / current.duration) * 100, 100);

  // Navigate when step state changes
  useEffect(() => {
    const s = step;
    setActive(DEMO_SCRIPT[s].page);
    setElapsed(0);
    accRef.current = 0;
    setAnnotationVisible(true);
  }, [step]);

  // Pause/resume via playing state
  useEffect(() => { playingRef.current = playing; }, [playing]);

  // Master interval — runs once, drives everything via refs
  useEffect(() => {
    const id = setInterval(() => {
      if (!playingRef.current) return;
      accRef.current += TICK;
      setElapsed(accRef.current); // React state update for UI only

      const s = stepRef.current;
      const dur = DEMO_SCRIPT[s].duration;
      if (accRef.current >= dur) {
        accRef.current = 0;
        setElapsed(0);
        if (s >= DEMO_SCRIPT.length - 1) {
          playingRef.current = false;
          setPlaying(false);
          onExit();
        } else {
          const next = s + 1;
          stepRef.current = next;
          setStep(next);
        }
      }
    }, TICK);
    return () => clearInterval(id);
  }, []); // mount once only

  // Keyboard controls
  useEffect(() => {
    const handler = (e) => {
      if (e.key === "Escape") { onExit(); return; }
      if (e.key === " ") { e.preventDefault(); setPlaying(p => !p); }
      if (e.key === "ArrowRight") goNext();
      if (e.key === "ArrowLeft") goPrev();
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [step]);

  const goNext = () => {
    if (step < DEMO_SCRIPT.length - 1) { setStep(s => s + 1); setElapsed(0); }
  };
  const goPrev = () => {
    if (step > 0) { setStep(s => s - 1); setElapsed(0); }
  };
  const jumpTo = (i) => { setStep(i); setElapsed(0); setPlaying(true); };

  const remaining = Math.ceil((current.duration - elapsed) / 1000);

  return (
    <>
      {/* ── Top progress strip ── */}
      <div style={{
        position: "fixed", top: 0, left: 0, right: 0, zIndex: 9000,
        height: 3, background: T.border,
      }}>
        <div style={{
          height: "100%", background: T.accent,
          width: progress + "%",
          transition: `width ${TICK}ms linear`,
        }} />
      </div>

      {/* ── Step dots (top-centre) ── */}
      <div style={{
        position: "fixed", top: 10, left: "50%", transform: "translateX(-50%)",
        zIndex: 9001, display: "flex", gap: 5, alignItems: "center",
      }}>
        {DEMO_SCRIPT.map((s, i) => (
          <button key={i} onClick={() => jumpTo(i)} style={{
            width: i === step ? 20 : 6,
            height: 6,
            borderRadius: 999,
            background: i === step ? T.accent : i < step ? T.accent + "88" : T.border,
            transition: "width 0.2s ease, background 0.2s ease",
            border: "none", cursor: "pointer", padding: 0,
          }} title={s.title} />
        ))}
      </div>

      {/* ── Annotation card (bottom-left) ── */}
      <div style={{
        position: "fixed", bottom: 72, left: 100, right: 20,
        zIndex: 9001, maxWidth: 560,
        opacity: annotationVisible ? 1 : 0,
        transform: annotationVisible ? "translateY(0)" : "translateY(8px)",
        transition: "opacity 0.3s ease, transform 0.3s ease",
        pointerEvents: annotationVisible ? "auto" : "none",
      }}>
        <div style={{
          background: T.isDark ? "rgba(10,20,18,0.95)" : "rgba(255,255,255,0.97)",
          border: "1px solid " + T.border,
          borderLeft: "3px solid " + T.accent,
          borderRadius: T.rLg,
          padding: "14px 16px",
          boxShadow: T.isDark
            ? "0 8px 32px rgba(0,0,0,0.6)"
            : "0 8px 32px rgba(0,0,0,0.12)",
        }}>
          <div style={{
            fontSize: 15, fontWeight: 700, letterSpacing: "0.14em",
            textTransform: "uppercase", color: T.accent,
            marginBottom: 5, fontFamily: T.fontUI,
          }}>
            {step + 1} / {DEMO_SCRIPT.length} — {current.title}
          </div>
          <div style={{
            fontSize: 15, lineHeight: 1.55, color: T.text,
            fontFamily: T.fontUI,
          }}>
            {current.annotation}
          </div>
          <button
            onClick={() => setAnnotationVisible(v => !v)}
            style={{
              position: "absolute", top: 10, right: 10,
              background: "transparent", border: "none",
              color: T.sub_text, cursor: "pointer", fontSize: 24,
            }}
          >hide</button>
        </div>
      </div>

      {/* ── Control bar (bottom-centre) ── */}
      <div style={{
        position: "fixed", bottom: 16, left: "50%",
        transform: "translateX(-50%)",
        zIndex: 9001,
        display: "flex", alignItems: "center", gap: 8,
        background: T.isDark ? "rgba(10,20,18,0.95)" : "rgba(255,255,255,0.97)",
        border: "1px solid " + T.border,
        borderRadius: 999,
        padding: "8px 16px",
        boxShadow: T.isDark ? "0 4px 20px rgba(0,0,0,0.5)" : "0 4px 20px rgba(0,0,0,0.1)",
        backdropFilter: "blur(8px)",
      }}>
        {/* Prev */}
        <button onClick={goPrev} disabled={step === 0}
          style={{ background: "none", border: "none", cursor: step > 0 ? "pointer" : "not-allowed",
            color: step > 0 ? T.text : T.border, padding: "0 4px", display: "flex", alignItems: "center" }}>
          <ChevronLeft size={16} />
        </button>

        {/* Play/Pause */}
        <button onClick={() => setPlaying(p => !p)}
          style={{
            width: 32, height: 32, borderRadius: 999,
            background: T.accent, border: "none", cursor: "pointer",
            display: "flex", alignItems: "center", justifyContent: "center",
          }}>
          {playing
            ? <span style={{ width: 8, height: 10, display: "flex", gap: 2 }}>
                <span style={{ width: 3, height: 10, background: T.accentText || "#fff", borderRadius: 1 }} />
                <span style={{ width: 3, height: 10, background: T.accentText || "#fff", borderRadius: 1 }} />
              </span>
            : <span style={{ width: 0, height: 0, borderStyle: "solid",
                borderWidth: "5px 0 5px 9px",
                borderColor: `transparent transparent transparent ${T.accentText || "#fff"}`,
                marginLeft: 2 }} />
          }
        </button>

        {/* Timer */}
        <span style={{ fontSize: 15, color: T.sub_text, fontFamily: T.fontMono, minWidth: 24, textAlign: "center" }}>
          {playing ? `${remaining}s` : "⏸"}
        </span>

        {/* Next */}
        <button onClick={goNext} disabled={step === DEMO_SCRIPT.length - 1}
          style={{ background: "none", border: "none",
            cursor: step < DEMO_SCRIPT.length - 1 ? "pointer" : "not-allowed",
            color: step < DEMO_SCRIPT.length - 1 ? T.text : T.border,
            padding: "0 4px", display: "flex", alignItems: "center" }}>
          <ChevronRight size={16} />
        </button>

        {/* Divider */}
        <span style={{ width: 1, height: 18, background: T.border }} />

        {/* Exit */}
        <button onClick={onExit}
          style={{ background: "none", border: "none", cursor: "pointer",
            color: T.sub_text, fontSize: 15, fontFamily: T.fontUI, padding: "0 2px" }}>
          Exit
        </button>
      </div>

      {/* ── Annotation toggle (when hidden) ── */}
      {!annotationVisible && (
        <button onClick={() => setAnnotationVisible(true)} style={{
          position: "fixed", bottom: 72, left: 100, zIndex: 9001,
          background: T.accent, color: T.accentText || "#fff",
          border: "none", borderRadius: T.rBtn,
          padding: "6px 12px", fontSize: 15, fontWeight: 600,
          cursor: "pointer", fontFamily: T.fontUI,
        }}>
          Show notes
        </button>
      )}
    </>
  );
}

// ─── ROOT APP ──────────────────────────────────────────────────────────────────
export default function App() {
  const { hideDemoUI } = useDemoUI();
  const [themeKey, setThemeKeyRaw] = useState("A");
  const setThemeKey = useCallback((k) => {
    setThemeKeyRaw(k);
    try { window.__aaramaThemeKey = k; } catch {}
  }, []);
  const [lang, setLang] = useState("en");
  const [loggedIn, setLoggedIn] = useState(false);
  const [active, setActive] = useState("dashboard");
  const [selectedInvoice, setSelectedInvoice] = useState("GIS-2026-0004");
  const [showCmdK, setShowCmdK] = useState(false);
  const [showNotif, setShowNotif] = useState(false);
  const [syncRunning, setSyncRunning] = useState(false);
  const [autoPilot, setAutoPilot] = useState(false);
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const [viewportSim, setViewportSim] = useState("desktop"); // desktop | tablet | mobile
  const demoOrchestrator = useDemoOrchestrator(setActive, setThemeKey);

  useEffect(() => {
    try { window.__demoOrchestrator = demoOrchestrator; } catch {}
  }, [demoOrchestrator]);

  // Viewport simulation — wraps the entire shell in a scaled container
  // so you can preview mobile layout without resizing the browser window
  const VIEWPORT_CONFIG = {
    desktop: { zoom: 1.0,  width: "100%",  label: "Desktop" },
    tablet:  { zoom: 0.6,  width: "768px",  label: "Tablet · 768px" },
    mobile:  { zoom: 0.37, width: "390px",  label: "Mobile · 390px" },
  };
  const [windowWidth, setWindowWidth] = useState(1440);
  // ?desktop=1 — override responsive UI on small screens (review desktop layout on mobile)
  // Sets viewport meta to width=1440 so browser scales the page proportionally and forces
  // isMobile/isTablet = false so React components render the desktop layout.
  const [forceDesktop, setForceDesktopRaw] = useState(() => {
    try { return localStorage.getItem("aarama_force_desktop") === "1"; } catch { return false; }
  });

  // applyViewportMeta: called whenever forceDesktop changes to set/reset the viewport meta
  const applyViewportMeta = useCallback((fd) => {
    try {
      let meta = document.querySelector('meta[name="viewport"]');
      if (!meta) { meta = document.createElement("meta"); meta.name = "viewport"; document.head.appendChild(meta); }
      meta.setAttribute("content", fd
        ? "width=1440, initial-scale=0.3, maximum-scale=5.0"
        : "width=device-width, initial-scale=1.0"
      );
    } catch {}
  }, []);

  const toggleForceDesktop = useCallback(() => {
    setForceDesktopRaw(prev => {
      const next = !prev;
      try { localStorage.setItem("aarama_force_desktop", next ? "1" : "0"); } catch {}
      applyViewportMeta(next);
      return next;
    });
  }, [applyViewportMeta]);

  useEffect(() => {
    // URL param override on load
    try {
      const params = new URLSearchParams(window.location.search);
      if (params.get("desktop") === "1") {
        setForceDesktopRaw(true);
        applyViewportMeta(true);
      } else {
        // Apply whatever localStorage said
        applyViewportMeta(forceDesktop);
      }
    } catch {}
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // useLayoutEffect fires synchronously before paint — avoids flash of wrong layout
  useEffect(() => {
    setWindowWidth(window.innerWidth);
    const handler = () => setWindowWidth(window.innerWidth);
    window.addEventListener("resize", handler);
    return () => window.removeEventListener("resize", handler);
  }, []);

  const isMobile = forceDesktop ? false : windowWidth < 768;
  const isTablet = forceDesktop ? false : windowWidth < 1024;

  // Close mobile nav on page change
  useEffect(() => { setMobileNavOpen(false); }, [active]);
  // Display density — user-configurable, persisted, applied as CSS zoom
  // "compact" = 0.9, "normal" = 1.0, "comfortable" = 1.15, "large" = 1.3
  const [density, setDensity] = useState(() => {
    try { return localStorage.getItem("aarama_density") || "normal"; } catch { return "normal"; }
  });
  const DENSITY_ZOOM = { compact: 0.9, normal: 1.0, comfortable: 1.15, large: 1.3 };
  useEffect(() => {
    try { localStorage.setItem("aarama_density", density); } catch {}
    document.documentElement.style.zoom = String(DENSITY_ZOOM[density] || 1.0);
    return () => { document.documentElement.style.zoom = ""; };
  }, [density]);

  const T = THEMES[themeKey];
  const t = I18N[lang];

  // Apply 125% zoom to the entire page — fonts, spacing, icons all scale uniformly.
  // This is the most reliable way to make everything bigger for a demo without
  // touching individual font sizes. Fixed-position overlays scale correctly too.
  useEffect(() => {
    // Zoom controlled by user display density preference (see Settings)
    // document.documentElement.style.zoom = ...
  }, []);

  useEffect(() => {
    const handler = (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key === "k") {
        e.preventDefault();
        setShowCmdK(true); // open (don't toggle — Linear/Raycast convention)
      }
      if (e.key === "Escape") { setShowCmdK(false); setShowNotif(false); }
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, []);

  // Register state + callbacks into the DemoShell bridge so DemoShell can drive
  // theme switching, viewport preview, and journey control without owning that state.
  const { bridge } = useDemoUI();
  useEffect(() => {
    if (!bridge) return;
    bridge.current = {
      themeKey,
      setThemeKey,
      viewportSim,
      setViewportSim,
      forceDesktop,
      toggleForceDesktop,
      demoOrchestrator,
      setActive,
      JOURNEYS: typeof JOURNEYS !== "undefined" ? JOURNEYS : [],
    };
  });

  // Single source of truth for the topbar callbacks → no more 10× repetition.
  // MUST be declared above any early return — React hooks order must be stable across renders.
  const commonTopbarProps = useMemo(() => ({
    onSearchOpen: () => setShowCmdK(true),
    onBellOpen: () => setShowNotif(v => !v),
    lang,
    setLang,
    unread: 4,
    isMobile,
    isTablet,
  }), [lang, isMobile, isTablet]);

  if (!loggedIn) {
    return (
      <ToastProvider T={T}>
        <Login T={T} t={t} onEnter={(goToDemo) => { setLoggedIn(true); if (goToDemo) setActive("demoCenter"); }} />
      </ToastProvider>
    );
  }

  const renderPage = (simMobile, simTablet) => {
    const m = simMobile !== undefined ? simMobile : isMobile;
    const tb = simTablet !== undefined ? simTablet : isTablet;
    const props = { T, t, setActive, setSelectedInvoice, topbarProps: commonTopbarProps, density, setDensity, isMobile: m, isTablet: tb };
    switch (active) {
      case "dashboard":     return <Dashboard {...props} />;
      case "howitworks":
      case "howItWorks":    return <HowItWorks T={T} t={t} topbarProps={commonTopbarProps} />;
      case "cfo":
      case "cfoIntelligence": return <CFOIntelligence T={T} t={t} topbarProps={commonTopbarProps} isMobile={m} isTablet={tb} />;
      case "invoices":      return <InvoicesList {...props} />;
      case "exceptions":    return <ExceptionsPage {...props} />;
      case "invoiceDetail": return <InvoiceDetail T={T} t={t} invoiceNum={selectedInvoice} setActive={setActive} topbarProps={commonTopbarProps} />;
      case "newInvoice":    return <CreateInvoice T={T} t={t} setActive={setActive} topbarProps={commonTopbarProps} />;
      case "uploadPdf":     return <UploadPDF T={T} t={t} topbarProps={commonTopbarProps} />;
      case "erpSync":       return <ERPSync T={T} t={t} setActive={setActive} setSelectedInvoice={setSelectedInvoice} onSyncRunning={setSyncRunning} topbarProps={commonTopbarProps} />;
      case "schemaMapping": return <SchemaMappingPage T={T} t={t} setActive={setActive} topbarProps={commonTopbarProps} />;
      case "settings":      return <SettingsPage T={T} t={t} topbarProps={commonTopbarProps} density={density} setDensity={setDensity} isMobile={m} />;
      case "demoCenter":    return <DemoCenterPage T={T} t={t} topbarProps={commonTopbarProps} onStartJourney={(j) => {
        const PAGE_ALIAS = { cfoIntelligence: "cfo", howItWorks: "howitworks" };
        const jSteps = j.steps || j.path || [];
        const firstPage = PAGE_ALIAS[jSteps[0]?.page] || jSteps[0]?.page || "dashboard";
        demoOrchestrator.startJourney(j);
        setActive(firstPage);
      }} />;
      case "vendors":       return <VendorsPage T={T} t={t} setActive={setActive} topbarProps={commonTopbarProps} />;
      case "reports":       return <ReportsPage T={T} t={t} topbarProps={commonTopbarProps} />;
      case "auditLog":      return <AuditLogPage T={T} t={t} topbarProps={commonTopbarProps} />;
      case "compliance":    return <CompliancePage T={T} t={t} topbarProps={commonTopbarProps} />;
      case "bulkCsv":       return <BulkCSVPage T={T} t={t} topbarProps={commonTopbarProps} />;
      case "masterData":    return <MasterDataPage T={T} t={t} topbarProps={commonTopbarProps} />;
      case "creditNotes":   return <CreditNotesPage T={T} t={t} topbarProps={commonTopbarProps} />;
      case "vatRecon":      return <VATReconPage T={T} t={t} topbarProps={commonTopbarProps} />;
      case "systemStatus":  return <SystemStatusPage T={T} t={t} topbarProps={commonTopbarProps} />;
      default:              return <PlaceholderPage T={T} t={t} pageId={active} />;
    }
  };

  const vcfg = VIEWPORT_CONFIG[viewportSim] || VIEWPORT_CONFIG.desktop;
  const isSimulated = viewportSim !== "desktop";
  // When simulating, override isMobile/isTablet based on simulated viewport
  const simIsMobile = isSimulated ? (viewportSim === "mobile") : isMobile;
  const simIsTablet = isSimulated ? (viewportSim === "tablet" || viewportSim === "mobile") : isTablet;

  const appShellContent = (
    <div style={{ display: "flex", height: isSimulated ? `${Math.round(900 / vcfg.zoom)}px` : "100vh", overflow: "hidden", fontFamily: T.fontUI, direction: t.dir, background: T.bg }}>
      {showCmdK && <CommandPalette T={T} t={t} onClose={() => setShowCmdK(false)} setActive={setActive} />}
      {showNotif && <NotifPanel T={T} t={t} onClose={() => setShowNotif(false)} />}

      {/* Mobile nav overlay */}
      {mobileNavOpen && (
        <div onClick={() => setMobileNavOpen(false)} style={{ position: "fixed", inset: 0, zIndex: 200, background: "rgba(0,0,0,0.45)", backdropFilter: "blur(2px)" }} />
      )}

      {/* Sidebar */}
      <div style={{ position: simIsMobile ? "fixed" : "relative", left: simIsMobile ? (mobileNavOpen ? 0 : -210) : "auto", top: 0, bottom: 0, zIndex: 300, transition: "left 0.28s cubic-bezier(0.4,0,0.2,1)", display: "flex", flexShrink: 0 }}>
        <Sidebar T={T} t={t} active={active} setActive={setActive} syncRunning={syncRunning} isTablet={simIsTablet} forceDesktop={forceDesktop} onToggleDesktop={toggleForceDesktop} />
      </div>

      {/* Main content */}
      <div style={{ flex: 1, display: "flex", flexDirection: "column", overflow: "hidden", minWidth: 0 }}>
        {simIsMobile && (
          <div style={{ height: 52, background: T.surface, borderBottom: "1px solid " + T.border, display: "flex", alignItems: "center", padding: "0 16px", gap: 12, flexShrink: 0 }}>
            <button onClick={() => setMobileNavOpen(v => !v)} style={{ background: "none", border: "none", cursor: "pointer", padding: 6, margin: -6, flexShrink: 0 }}>
              <Menu size={20} strokeWidth={2} style={{ color: T.text }} />
            </button>
            <div style={{ width: 28, height: 28, flexShrink: 0, background: T.accent, color: T.accentText || "#fff", borderRadius: T.rSm, display: "flex", alignItems: "center", justifyContent: "center", fontWeight: 700, fontSize: 13 }}>
              {T.logoMark}
            </div>
            <span style={{ fontSize: 15, fontWeight: 700, color: T.text, letterSpacing: "-0.02em", flex: 1, minWidth: 0, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
              {t.nav[active] || "Aarama"}
            </span>
            <button onClick={() => setShowNotif(v => !v)} style={{ background: "none", border: "none", cursor: "pointer", padding: 6, margin: -6, position: "relative", flexShrink: 0 }}>
              <Bell size={18} strokeWidth={1.75} style={{ color: T.sub_text }} />
              <span style={{ position: "absolute", top: 4, right: 4, width: 7, height: 7, background: T.accent, borderRadius: 999, border: "2px solid " + T.surface }} />
            </button>
          </div>
        )}

        {renderPage(simIsMobile, simIsTablet)}

        {/* ── DEMO DIRECTOR — replaces old Auto-demo button ── */}
        {demoOrchestrator.running && (
          <TourHighlighter selector={demoOrchestrator.activeStep?.highlightSelector} />
        )}
      </div>
    </div>
  );

  return (
    <ToastProvider T={T}>
    <div style={{ background: isSimulated ? "#111" : "transparent", minHeight: "100vh", display: "flex", flexDirection: "column", alignItems: isSimulated ? "center" : "stretch", padding: isSimulated ? "40px 0 80px" : 0 }}>
      {isSimulated && (
        <div style={{ color: "#555", fontSize: 11, fontFamily: "system-ui", marginBottom: 10, letterSpacing: "0.08em", textTransform: "uppercase" }}>
          {vcfg.label} · {Math.round(vcfg.zoom * 100)}% zoom
        </div>
      )}
      <div style={{
        width: isSimulated ? vcfg.width : "100%",
        transform: isSimulated ? `scale(${vcfg.zoom})` : "none",
        transformOrigin: "top center",
        borderRadius: isSimulated ? (viewportSim === "mobile" ? 36 : 8) : 0,
        boxShadow: isSimulated ? "0 20px 60px rgba(0,0,0,0.6)" : "none",
        border: isSimulated ? "6px solid #2a2a2a" : "none",
        overflow: "hidden",
        flexShrink: 0,
      }}>
        {appShellContent}
      </div>
      {autoPilot && <AutoDemoPilot T={T} active={active} setActive={setActive} onExit={() => setAutoPilot(false)} />}
      {!hideDemoUI && <ThemeSwitcher T={T} t={t} themeKey={themeKey} setThemeKey={setThemeKey} hidden={(isMobile && !isSimulated) || demoOrchestrator.running} viewport={viewportSim} setViewport={setViewportSim} />}
      {forceDesktop && (
        <div style={{
          position: "fixed", top: 8, left: 8, zIndex: 9999,
          padding: "4px 8px", background: "rgba(0,0,0,0.7)", color: "#fff",
          borderRadius: 4, fontSize: 11, fontFamily: "system-ui", letterSpacing: "0.04em",
          pointerEvents: "none",
        }}>
          DESKTOP VIEW (?desktop=1) · pinch to zoom
        </div>
      )}
    </div>
    </ToastProvider>
  );
}

// ─── DEMO SHELL ────────────────────────────────────────────────────────────────
// Drop-in replacement for App that renders the product clean (no internal demo
// affordances) and provides a floating control panel for the presenter.
//
// Usage in Next.js / Vite entry:
//   import { DemoShell } from "./aarama-demo-v16";
//   export default function DemoPage() { return <DemoShell />; }
//
// The control panel:
//   • Journey picker + step navigator (replaces Demo journeys sidebar tab)
//   • Theme A / B switcher (replaces White-label preview widget)
//   • Viewport toggle (replaces Mobile view sidebar item)
//   • Mode badge (replaces DEMO badge in topbar)
// All four are rendered as a fixed overlay OUTSIDE the product frame so the
// product itself looks exactly like a shipped product the presenter is demoing.

function DemoShellPanel({ bridge, T_fallback }) {
  const [, rerender] = useState(0);
  const tick = () => rerender(n => n + 1);
  const b = bridge.current;
  const drag = useDraggable(0, 0);
  if (!b) return null;

  const { themeKey, setThemeKey, viewportSim, setViewportSim, forceDesktop, toggleForceDesktop, demoOrchestrator, setActive, JOURNEYS } = b;
  const T = (themeKey === "B" ? THEMES["B"] : THEMES["A"]) || T_fallback;
  const journeyGroups = (() => {
    const groups = {};
    (JOURNEYS || []).forEach(j => {
      if (!groups[j.stageLabel]) groups[j.stageLabel] = [];
      groups[j.stageLabel].push(j);
    });
    return groups;
  })();

  const panelBg = "#0F172A";
  const panelBorder = "#1E293B";
  const panelText = "#E2E8F0";
  const panelSub = "#94A3B8";
  const panelAccent = "#3B82F6";

  return (
    <div style={{
      position: "fixed", bottom: 20, right: 20, zIndex: 99999,
      width: 320, background: panelBg, border: `1px solid ${panelBorder}`,
      borderRadius: 10, boxShadow: "0 8px 32px rgba(0,0,0,0.6)",
      fontFamily: "system-ui, -apple-system, sans-serif", overflow: "hidden",
      maxHeight: "85vh",
      display: "flex",
      flexDirection: "column",
      transform: `translate(${drag.position.x}px, ${drag.position.y}px)`,
    }}>
      {/* Header */}
      <div {...drag.dragProps} style={{ padding: "10px 14px 8px", borderBottom: `1px solid ${panelBorder}`, display: "flex", alignItems: "center", justifyContent: "space-between", cursor: "grab" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 7 }}>
          <div style={{ width: 7, height: 7, borderRadius: 999, background: panelAccent }} />
          <span style={{ fontSize: 11, fontWeight: 700, color: panelText, letterSpacing: "0.1em", textTransform: "uppercase" }}>Demo Controls</span>
        </div>
        <div style={{ display: "flex", gap: 6 }}>
          {/* Theme toggle */}
          {["A","B"].map(k => (
            <button key={k} onClick={() => { setThemeKey(k); tick(); }}
              style={{ padding: "3px 9px", fontSize: 11, fontWeight: 600, borderRadius: 5, border: `1px solid ${themeKey === k ? panelAccent : panelBorder}`, background: themeKey === k ? panelAccent + "22" : "transparent", color: themeKey === k ? panelAccent : panelSub, cursor: "pointer" }}>
              {k === "A" ? "Aarama" : "ENBD"}
            </button>
          ))}
        </div>
      </div>

      {/* Journey picker */}
      <div style={{ padding: "8px 14px", borderBottom: `1px solid ${panelBorder}`, maxHeight: 200, overflowY: "auto" }}>
        {demoOrchestrator.running ? (
          <div>
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8, marginBottom: 6 }}>
              <div style={{ fontSize: 11, fontWeight: 700, textTransform: "uppercase", color: panelAccent, letterSpacing: "0.08em", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis", flex: 1 }}>
                {demoOrchestrator.railProps.journey?.label}
              </div>
              <span style={{ fontSize: 10, color: panelSub, fontFamily: "monospace", flexShrink: 0 }}>
                Step {demoOrchestrator.railProps.stepIndex} of {demoOrchestrator.railProps.totalSteps}
              </span>
            </div>
            {/* Step Caption */}
            <div style={{
              fontSize: 12,
              color: "#F1F5F9",
              lineHeight: 1.6,
              background: "#1E293B",
              padding: "10px 12px",
              borderRadius: 6,
              borderLeft: `3px solid ${panelAccent}`,
              marginBottom: 10,
              maxHeight: 180,
              overflowY: "auto",
            }}>
              {demoOrchestrator.railProps.journey?.path[demoOrchestrator.railProps.stepIndex - 1]?.caption}
            </div>
            {/* Navigation buttons */}
            <div style={{ display: "flex", gap: 6, alignItems: "center", marginBottom: 6 }}>
              <button onClick={() => { demoOrchestrator.railProps.onPrev(); tick(); }}
                disabled={demoOrchestrator.railProps.stepIndex <= 1}
                style={{ flex: 1, padding: "6px", fontSize: 12, fontWeight: 600, borderRadius: 5, border: `1px solid ${panelBorder}`, background: "transparent", color: demoOrchestrator.railProps.stepIndex <= 1 ? panelSub : panelText, cursor: demoOrchestrator.railProps.stepIndex <= 1 ? "not-allowed" : "pointer", opacity: demoOrchestrator.railProps.stepIndex <= 1 ? 0.4 : 1 }}>← Back</button>
              <button onClick={() => { demoOrchestrator.railProps.onNext(); tick(); }}
                style={{ flex: 2, padding: "6px", fontSize: 12, fontWeight: 600, borderRadius: 5, border: `1px solid ${panelAccent}`, background: panelAccent, color: "#fff", cursor: "pointer", display: "flex", alignItems: "center", justifyContent: "center", gap: 4 }}>
                {demoOrchestrator.railProps.stepIndex >= demoOrchestrator.railProps.totalSteps ? "Done ✓" : "Next →"}
              </button>
            </div>
            <button onClick={() => { demoOrchestrator.stopJourney(); tick(); }}
              style={{ width: "100%", padding: "5px", fontSize: 11, fontWeight: 500, color: panelSub, background: "transparent", border: `1px solid ${panelBorder}`, borderRadius: 5, cursor: "pointer", transition: "color 0.2s" }}
              onMouseEnter={e => e.target.style.color = "#EF4444"}
              onMouseLeave={e => e.target.style.color = panelSub}>Stop journey</button>
          </div>
        ) : (
          Object.entries(journeyGroups).map(([group, journeys]) => (
            <div key={group} style={{ marginBottom: 8 }}>
              <div style={{ fontSize: 10, fontWeight: 700, color: panelSub, textTransform: "uppercase", letterSpacing: "0.1em", marginBottom: 4 }}>{group}</div>
              {journeys.map(j => (
                <button key={j.id} onClick={() => {
                  const PAGE_ALIAS = { cfoIntelligence: "cfo", howItWorks: "howitworks" };
                  const jSteps = j.steps || j.path || [];
                  const firstPage = PAGE_ALIAS[jSteps[0]?.page] || jSteps[0]?.page || "dashboard";
                  demoOrchestrator.startJourney(j);
                  setActive(firstPage);
                  tick();
                }}
                  style={{ display: "block", width: "100%", textAlign: "left", padding: "5px 8px", marginBottom: 2, fontSize: 12, color: panelText, background: "transparent", border: `1px solid ${panelBorder}`, borderRadius: 5, cursor: "pointer" }}>
                  {j.label}
                  <span style={{ fontSize: 10, color: panelSub, marginLeft: 6 }}>{j.duration}</span>
                </button>
              ))}
            </div>
          ))
        )}
      </div>

      {/* Viewport + Mode row */}
      <div style={{ padding: "8px 14px", display: "flex", gap: 6, alignItems: "center" }}>
        {["desktop","tablet","mobile"].map(v => (
          <button key={v} onClick={() => { setViewportSim(v); tick(); }}
            style={{ flex: 1, padding: "4px 2px", fontSize: 11, fontWeight: 600, borderRadius: 5, border: `1px solid ${viewportSim === v ? panelAccent : panelBorder}`, background: viewportSim === v ? panelAccent + "22" : "transparent", color: viewportSim === v ? panelAccent : panelSub, cursor: "pointer", textTransform: "capitalize" }}>
            {v}
          </button>
        ))}
        <button onClick={() => { toggleForceDesktop(); tick(); }}
          style={{ padding: "4px 8px", fontSize: 11, fontWeight: 600, borderRadius: 5, border: `1px solid ${forceDesktop ? "#F59E0B" : panelBorder}`, background: forceDesktop ? "#F59E0B22" : "transparent", color: forceDesktop ? "#F59E0B" : panelSub, cursor: "pointer", whiteSpace: "nowrap" }}>
          Force DT
        </button>
      </div>
    </div>
  );
}

export function DemoShell() {
  const bridge = useRef(null);
  const [, rerender] = useState(0);
  // Provide hideDemoUI=true so all four internal affordances are suppressed.
  // Pass bridge so App can register its state callbacks.
  return (
    <DemoUIContext.Provider value={{ hideDemoUI: true, bridge }}>
      <App />
      <DemoShellPanelMounted bridge={bridge} rerender={() => rerender(n => n + 1)} />
    </DemoUIContext.Provider>
  );
}

// Deferred mount so bridge.current is populated by App's first render
function DemoShellPanelMounted({ bridge, rerender }) {
  const [ready, setReady] = useState(false);
  useEffect(() => {
    // Wait one frame for App to register into bridge
    const id = requestAnimationFrame(() => { setReady(true); });
    return () => cancelAnimationFrame(id);
  }, []);

  // Re-render panel when bridge updates (journey step changes etc)
  useEffect(() => {
    const interval = setInterval(() => {
      if (bridge.current?.demoOrchestrator?.running) rerender();
    }, 300);
    return () => clearInterval(interval);
  }, [bridge, rerender]);

  if (!ready) return null;
  return <DemoShellPanel bridge={bridge} />;
}
