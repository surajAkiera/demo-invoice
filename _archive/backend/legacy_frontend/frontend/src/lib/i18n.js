/**
 * Aarama i18n — Internationalization System
 * ═══════════════════════════════════════════
 * Supports English (LTR) and Arabic (RTL).
 * Usage:
 *   import { I18nProvider, useT, useLang } from "@/lib/i18n";
 *   // In layout: <I18nProvider><App/></I18nProvider>
 *   // In component: const t = useT(); t("nav.dashboard")
 *   // Switch lang: const { lang, setLang, dir } = useLang();
 */
"use client";
import { createContext, useContext, useState, useCallback, useEffect } from "react";

// ═══════════════════════════════════════════════════════════
// TRANSLATIONS
// ═══════════════════════════════════════════════════════════

const en = {
  // Navigation
  "nav.dashboard": "Dashboard",
  "nav.invoices": "Invoices",
  "nav.submit": "Submit",
  "nav.ocr": "OCR Upload",
  "nav.bulk": "Bulk CSV",
  "nav.exceptions": "Exceptions",
  "nav.reports": "Reports",
  "nav.tasks": "Tasks",
  "nav.analytics": "Analytics",
  "nav.vendors": "Vendors",
  "nav.audit": "Audit Log",
  "nav.compliance": "Compliance",
  "nav.settings": "Settings",

  // Dashboard
  "dash.title": "Dashboard",
  "dash.subtitle": "UAE e-Invoicing overview",
  "dash.total_invoices": "Total Invoices",
  "dash.pass_rate": "Pass Rate",
  "dash.exceptions": "Open Exceptions",
  "dash.pending": "Pending Submission",
  "dash.recent": "Recent Invoices",
  "dash.quick_actions": "Quick Actions",

  // Invoices
  "inv.title": "Invoices",
  "inv.subtitle": "All submitted invoices",
  "inv.number": "Invoice Number",
  "inv.seller": "Seller",
  "inv.buyer": "Buyer",
  "inv.amount": "Amount",
  "inv.date": "Date",
  "inv.status": "Status",
  "inv.type": "Type",
  "inv.detail": "Invoice Detail",
  "inv.validation": "Validation Results",
  "inv.rules_passed": "Rules Passed",
  "inv.rules_failed": "Rules Failed",
  "inv.revalidate": "Re-Validate",
  "inv.submit_fta": "Submit to FTA",
  "inv.timeline": "Timeline",

  // Submit
  "sub.title": "Submit Invoice",
  "sub.subtitle": "Validate and submit a new invoice",
  "sub.json_input": "Invoice JSON",
  "sub.validate": "Validate",
  "sub.sandbox": "Sandbox Mode",
  "sub.result": "Validation Result",

  // OCR
  "ocr.title": "OCR Upload",
  "ocr.subtitle": "Extract invoice data from images and PDFs",
  "ocr.drop": "Drop image or PDF here",
  "ocr.or_browse": "or click to browse",
  "ocr.extract": "Extract & Validate",
  "ocr.preview": "Extracted Data Preview",

  // Bulk
  "bulk.title": "Bulk CSV Upload",
  "bulk.subtitle": "Upload multiple invoices via CSV",
  "bulk.drop": "Drop CSV file here",
  "bulk.upload": "Upload & Validate All",
  "bulk.progress": "Processing Progress",
  "bulk.download_template": "Download Template",

  // Exceptions
  "exc.title": "Exceptions",
  "exc.subtitle": "Validation failures requiring attention",
  "exc.resolve": "Resolve",
  "exc.ai_resolve": "AI Resolve",
  "exc.rule": "Rule",
  "exc.message": "Error Message",
  "exc.severity": "Severity",
  "exc.resolved": "Resolved",
  "exc.pending": "Pending",

  // Reports
  "rep.title": "Reports",
  "rep.subtitle": "Generate compliance and analytics reports",
  "rep.compliance": "Compliance Report",
  "rep.vat_summary": "VAT Summary",
  "rep.exception_log": "Exception Log",
  "rep.generate_pdf": "Generate PDF",
  "rep.generate_csv": "Generate CSV",

  // Tasks
  "task.title": "Async Tasks",
  "task.subtitle": "Background processing status",
  "task.id": "Task ID",
  "task.type": "Type",
  "task.status": "Status",
  "task.started": "Started",
  "task.duration": "Duration",

  // Analytics
  "ana.title": "Analytics",
  "ana.subtitle": "Validation trends and insights",
  "ana.pass_trend": "Pass Rate Trend",
  "ana.top_failures": "Top Failure Rules",
  "ana.volume": "Invoice Volume",
  "ana.by_type": "By Document Type",

  // Vendors
  "ven.title": "Vendor Directory",
  "ven.subtitle": "Manage trading partners",
  "ven.name": "Name",
  "ven.trn": "TRN",
  "ven.invoices": "Invoices",
  "ven.add": "Add Vendor",

  // Audit
  "aud.title": "Audit Log",
  "aud.subtitle": "System activity trail",
  "aud.action": "Action",
  "aud.user": "User",
  "aud.timestamp": "Timestamp",
  "aud.details": "Details",
  "aud.export": "Export Log",

  // Compliance
  "comp.title": "Compliance Checklist",
  "comp.subtitle": "PINT-AE readiness tracker",
  "comp.phase1": "Phase 1 — Large Enterprises",
  "comp.phase1_date": "January 2027",
  "comp.phase2": "Phase 2 — All VAT-Registered",
  "comp.phase2_date": "July 2027",
  "comp.phase3": "Phase 3 — Full Enforcement",
  "comp.phase3_date": "January 2028",
  "comp.ready": "Ready",
  "comp.not_ready": "Not Ready",
  "comp.in_progress": "In Progress",

  // Settings
  "set.title": "Settings",
  "set.subtitle": "Platform configuration",
  "set.general": "General",
  "set.api_keys": "API Keys",
  "set.webhooks": "Webhooks",
  "set.erp": "ERP Integration",
  "set.notifications": "Notifications",
  "set.language": "Language",
  "set.save": "Save Changes",
  "set.test_connection": "Test Connection",

  // Common
  "common.loading": "Loading…",
  "common.save": "Save",
  "common.cancel": "Cancel",
  "common.delete": "Delete",
  "common.edit": "Edit",
  "common.search": "Search",
  "common.filter": "Filter",
  "common.export": "Export",
  "common.refresh": "Refresh",
  "common.back": "Back",
  "common.next": "Next",
  "common.previous": "Previous",
  "common.no_data": "No data available",
  "common.error": "An error occurred",
  "common.success": "Success",
  "common.confirm": "Confirm",
  "common.close": "Close",
  "common.aed": "AED",
  "common.total": "Total",

  // Status
  "status.valid": "Valid",
  "status.invalid": "Invalid",
  "status.pending": "Pending",
  "status.submitted": "Submitted",
  "status.accepted": "Accepted",
  "status.rejected": "Rejected",
  "status.draft": "Draft",
  "status.processing": "Processing",
};

const ar = {
  // Navigation
  "nav.dashboard": "لوحة المعلومات",
  "nav.invoices": "الفواتير",
  "nav.submit": "إرسال",
  "nav.ocr": "رفع OCR",
  "nav.bulk": "رفع CSV جماعي",
  "nav.exceptions": "الاستثناءات",
  "nav.reports": "التقارير",
  "nav.tasks": "المهام",
  "nav.analytics": "التحليلات",
  "nav.vendors": "الموردون",
  "nav.audit": "سجل التدقيق",
  "nav.compliance": "الامتثال",
  "nav.settings": "الإعدادات",

  // Dashboard
  "dash.title": "لوحة المعلومات",
  "dash.subtitle": "نظرة عامة على الفوترة الإلكترونية في الإمارات",
  "dash.total_invoices": "إجمالي الفواتير",
  "dash.pass_rate": "نسبة النجاح",
  "dash.exceptions": "الاستثناءات المفتوحة",
  "dash.pending": "قيد الانتظار للتقديم",
  "dash.recent": "أحدث الفواتير",
  "dash.quick_actions": "إجراءات سريعة",

  // Invoices
  "inv.title": "الفواتير",
  "inv.subtitle": "جميع الفواتير المقدمة",
  "inv.number": "رقم الفاتورة",
  "inv.seller": "البائع",
  "inv.buyer": "المشتري",
  "inv.amount": "المبلغ",
  "inv.date": "التاريخ",
  "inv.status": "الحالة",
  "inv.type": "النوع",
  "inv.detail": "تفاصيل الفاتورة",
  "inv.validation": "نتائج التحقق",
  "inv.rules_passed": "القواعد الناجحة",
  "inv.rules_failed": "القواعد الفاشلة",
  "inv.revalidate": "إعادة التحقق",
  "inv.submit_fta": "تقديم إلى الهيئة الاتحادية للضرائب",
  "inv.timeline": "الجدول الزمني",

  // Submit
  "sub.title": "تقديم فاتورة",
  "sub.subtitle": "التحقق وتقديم فاتورة جديدة",
  "sub.json_input": "بيانات الفاتورة JSON",
  "sub.validate": "تحقق",
  "sub.sandbox": "وضع الاختبار",
  "sub.result": "نتيجة التحقق",

  // OCR
  "ocr.title": "رفع OCR",
  "ocr.subtitle": "استخراج بيانات الفاتورة من الصور وملفات PDF",
  "ocr.drop": "أسقط الصورة أو ملف PDF هنا",
  "ocr.or_browse": "أو انقر للتصفح",
  "ocr.extract": "استخراج والتحقق",
  "ocr.preview": "معاينة البيانات المستخرجة",

  // Bulk
  "bulk.title": "رفع CSV جماعي",
  "bulk.subtitle": "رفع فواتير متعددة عبر CSV",
  "bulk.drop": "أسقط ملف CSV هنا",
  "bulk.upload": "رفع والتحقق من الكل",
  "bulk.progress": "تقدم المعالجة",
  "bulk.download_template": "تحميل النموذج",

  // Exceptions
  "exc.title": "الاستثناءات",
  "exc.subtitle": "إخفاقات التحقق التي تتطلب اهتماماً",
  "exc.resolve": "حل",
  "exc.ai_resolve": "حل بالذكاء الاصطناعي",
  "exc.rule": "القاعدة",
  "exc.message": "رسالة الخطأ",
  "exc.severity": "الخطورة",
  "exc.resolved": "تم الحل",
  "exc.pending": "قيد الانتظار",

  // Reports
  "rep.title": "التقارير",
  "rep.subtitle": "إنشاء تقارير الامتثال والتحليلات",
  "rep.compliance": "تقرير الامتثال",
  "rep.vat_summary": "ملخص ضريبة القيمة المضافة",
  "rep.exception_log": "سجل الاستثناءات",
  "rep.generate_pdf": "إنشاء PDF",
  "rep.generate_csv": "إنشاء CSV",

  // Tasks
  "task.title": "المهام غير المتزامنة",
  "task.subtitle": "حالة المعالجة في الخلفية",
  "task.id": "معرّف المهمة",
  "task.type": "النوع",
  "task.status": "الحالة",
  "task.started": "البدء",
  "task.duration": "المدة",

  // Analytics
  "ana.title": "التحليلات",
  "ana.subtitle": "اتجاهات التحقق والرؤى",
  "ana.pass_trend": "اتجاه نسبة النجاح",
  "ana.top_failures": "أكثر القواعد فشلاً",
  "ana.volume": "حجم الفواتير",
  "ana.by_type": "حسب نوع المستند",

  // Vendors
  "ven.title": "دليل الموردين",
  "ven.subtitle": "إدارة الشركاء التجاريين",
  "ven.name": "الاسم",
  "ven.trn": "الرقم الضريبي",
  "ven.invoices": "الفواتير",
  "ven.add": "إضافة مورد",

  // Audit
  "aud.title": "سجل التدقيق",
  "aud.subtitle": "مسار نشاط النظام",
  "aud.action": "الإجراء",
  "aud.user": "المستخدم",
  "aud.timestamp": "الوقت",
  "aud.details": "التفاصيل",
  "aud.export": "تصدير السجل",

  // Compliance
  "comp.title": "قائمة التحقق من الامتثال",
  "comp.subtitle": "متتبع جاهزية PINT-AE",
  "comp.phase1": "المرحلة ١ — الشركات الكبيرة",
  "comp.phase1_date": "يناير ٢٠٢٧",
  "comp.phase2": "المرحلة ٢ — جميع المسجلين في ضريبة القيمة المضافة",
  "comp.phase2_date": "يوليو ٢٠٢٧",
  "comp.phase3": "المرحلة ٣ — التطبيق الكامل",
  "comp.phase3_date": "يناير ٢٠٢٨",
  "comp.ready": "جاهز",
  "comp.not_ready": "غير جاهز",
  "comp.in_progress": "قيد التنفيذ",

  // Settings
  "set.title": "الإعدادات",
  "set.subtitle": "تكوين المنصة",
  "set.general": "عام",
  "set.api_keys": "مفاتيح API",
  "set.webhooks": "الويب هوك",
  "set.erp": "تكامل ERP",
  "set.notifications": "الإشعارات",
  "set.language": "اللغة",
  "set.save": "حفظ التغييرات",
  "set.test_connection": "اختبار الاتصال",

  // Common
  "common.loading": "جاري التحميل…",
  "common.save": "حفظ",
  "common.cancel": "إلغاء",
  "common.delete": "حذف",
  "common.edit": "تعديل",
  "common.search": "بحث",
  "common.filter": "تصفية",
  "common.export": "تصدير",
  "common.refresh": "تحديث",
  "common.back": "رجوع",
  "common.next": "التالي",
  "common.previous": "السابق",
  "common.no_data": "لا توجد بيانات",
  "common.error": "حدث خطأ",
  "common.success": "نجاح",
  "common.confirm": "تأكيد",
  "common.close": "إغلاق",
  "common.aed": "د.إ",
  "common.total": "الإجمالي",

  // Status
  "status.valid": "صالح",
  "status.invalid": "غير صالح",
  "status.pending": "قيد الانتظار",
  "status.submitted": "تم التقديم",
  "status.accepted": "مقبول",
  "status.rejected": "مرفوض",
  "status.draft": "مسودة",
  "status.processing": "قيد المعالجة",
};

const TRANSLATIONS = { en, ar };
const LANGS = [
  { code: "en", name: "English", nativeName: "English", dir: "ltr" },
  { code: "ar", name: "Arabic", nativeName: "العربية", dir: "rtl" },
];

// ═══════════════════════════════════════════════════════════
// CONTEXT
// ═══════════════════════════════════════════════════════════

const I18nContext = createContext({
  lang: "en", dir: "ltr", setLang: () => {},
  t: (key) => key,
});

export function I18nProvider({ children, defaultLang = "en" }) {
  const [lang, setLangState] = useState(defaultLang);
  const dir = LANGS.find(l => l.code === lang)?.dir || "ltr";
  const strings = TRANSLATIONS[lang] || en;

  const t = useCallback((key, params = {}) => {
    let val = strings[key] || en[key] || key;
    // Simple param replacement: t("greeting", { name: "Ali" }) with "Hello {name}"
    Object.entries(params).forEach(([k, v]) => {
      val = val.replace(`{${k}}`, String(v));
    });
    return val;
  }, [lang, strings]);

  const setLang = useCallback((code) => {
    if (TRANSLATIONS[code]) {
      setLangState(code);
      if (typeof window !== "undefined") {
        localStorage.setItem("aarama_lang", code);
        document.documentElement.setAttribute("dir", LANGS.find(l => l.code === code)?.dir || "ltr");
        document.documentElement.setAttribute("lang", code);
      }
    }
  }, []);

  // Load saved preference
  useEffect(() => {
    if (typeof window !== "undefined") {
      const saved = localStorage.getItem("aarama_lang");
      if (saved && TRANSLATIONS[saved]) setLang(saved);
    }
  }, []);

  // Set dir on mount
  useEffect(() => {
    if (typeof window !== "undefined") {
      document.documentElement.setAttribute("dir", dir);
      document.documentElement.setAttribute("lang", lang);
    }
  }, [dir, lang]);

  return (
    <I18nContext.Provider value={{ lang, dir, setLang, t }}>
      {children}
    </I18nContext.Provider>
  );
}

/** Get the translation function */
export function useT() {
  return useContext(I18nContext).t;
}

/** Get full i18n context: lang, dir, setLang, t */
export function useLang() {
  return useContext(I18nContext);
}

/** Available languages metadata */
export { LANGS };

// ═══════════════════════════════════════════════════════════
// LANGUAGE SWITCHER COMPONENT
// ═══════════════════════════════════════════════════════════

export function LangSwitcher({ compact = false }) {
  const { lang, setLang } = useLang();
  const current = LANGS.find(l => l.code === lang);
  const other = LANGS.find(l => l.code !== lang);

  if (compact) {
    return (
      <button
        onClick={() => setLang(other.code)}
        style={{
          background: "transparent", border: "1px solid #1E2A45",
          color: "#7A8BA8", borderRadius: 6, padding: "4px 10px",
          cursor: "pointer", fontSize: 12, fontWeight: 600,
        }}
        title={`Switch to ${other.name}`}
      >
        {other.nativeName}
      </button>
    );
  }

  return (
    <div style={{ display: "flex", gap: 6 }}>
      {LANGS.map(l => (
        <button
          key={l.code}
          onClick={() => setLang(l.code)}
          style={{
            background: l.code === lang ? "#00D4AA18" : "transparent",
            border: `1px solid ${l.code === lang ? "#00D4AA" : "#1E2A45"}`,
            color: l.code === lang ? "#00D4AA" : "#7A8BA8",
            borderRadius: 6, padding: "6px 14px",
            cursor: "pointer", fontSize: 13, fontWeight: 600,
          }}
        >
          {l.nativeName}
        </button>
      ))}
    </div>
  );
}
