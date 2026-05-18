/**
 * Aarama API Client v2 — full S1-S20 coverage
 */
const BASE = process.env.NEXT_PUBLIC_API_URL || "";
const PREFIX = "/api/v1";

function _authHeaders() {
  if (typeof window === "undefined") return {};
  const token = localStorage.getItem("aarama_token");
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function api(path, options = {}) {
  const url = `${BASE}${PREFIX}${path}`;
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json", ..._authHeaders(), ...options.headers },
    ...options,
  });
  if (!res.ok) {
    if (res.status === 401 && typeof window !== "undefined") {
      localStorage.removeItem("aarama_token");
      localStorage.removeItem("aarama_user");
      window.location.href = "/login";
      throw new Error("Session expired");
    }
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `API error ${res.status}`);
  }
  return res.json();
}

async function apiBlob(path, options = {}) {
  const url = `${BASE}${PREFIX}${path}`;
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json", ..._authHeaders(), ...options.headers },
    ...options,
  });
  if (!res.ok) throw new Error(`API error ${res.status}`);
  const ct = res.headers.get("content-type") || "";
  return { blob: await res.blob(), type: ct.includes("pdf") ? "pdf" : "csv" };
}

async function apiUpload(path, file, extra = {}) {
  const fd = new FormData();
  fd.append("file", file);
  Object.entries(extra).forEach(([k, v]) => fd.append(k, v));
  const url = `${BASE}${PREFIX}${path}`;
  const res = await fetch(url, { method: "POST", body: fd, headers: _authHeaders() });
  if (!res.ok) throw new Error(`Upload error ${res.status}`);
  return res.json();
}

export const dashboard = { summary: () => api("/dashboard") };

export const invoices = {
  list: (page = 1, size = 20) => api(`/invoices?page=${page}&page_size=${size}`),
  get: (id) => api(`/invoices/${id}`),
  create: (data) => api("/invoices", { method: "POST", body: JSON.stringify(data) }),
  revalidate: (id) => api(`/invoices/${id}/revalidate`, { method: "POST" }),
  submit: (id) => api(`/invoices/${id}/submit`, { method: "POST" }),
};

export const sandbox = {
  validate: (data) => api("/invoices/validate/sandbox", { method: "POST", body: JSON.stringify(data) }),
  engineInfo: () => api("/invoices/engine/info"),
};

export const vendors = {
  list: (page = 1, search = "") => api(`/vendors?page=${page}${search ? `&search=${search}` : ""}`),
  get: (id) => api(`/vendors/${id}`),
  create: (data) => api("/vendors", { method: "POST", body: JSON.stringify(data) }),
};

export const exceptions = {
  list: (page = 1, status = "", priority = "") => {
    const p = new URLSearchParams({ page: String(page) });
    if (status) p.set("status", status);
    if (priority) p.set("priority", priority);
    return api(`/exceptions?${p}`);
  },
  resolve: (id, action, notes = "") =>
    api(`/exceptions/${id}/resolve`, { method: "POST", body: JSON.stringify({ action, notes }) }),
  aiResolve: (id) => api(`/exceptions/${id}/ai-resolve`, { method: "POST" }),
};

export const analytics = { summary: () => api("/analytics") };
export const audit = {
  list: (page = 1, entityType = "", action = "") => {
    const p = new URLSearchParams({ page: String(page) });
    if (entityType) p.set("entity_type", entityType);
    if (action) p.set("action", action);
    return api(`/audit?${p}`);
  },
  exportCsv: (params = {}) => {
    const p = new URLSearchParams({ format: "csv" });
    if (params.entityType) p.set("entity_type", params.entityType);
    if (params.action) p.set("action", params.action);
    if (params.dateFrom) p.set("date_from", params.dateFrom);
    if (params.dateTo) p.set("date_to", params.dateTo);
    return apiBlob(`/audit/export?${p}`);
  },
  exportJson: (params = {}) => {
    const p = new URLSearchParams({ format: "json" });
    if (params.entityType) p.set("entity_type", params.entityType);
    if (params.dateFrom) p.set("date_from", params.dateFrom);
    if (params.dateTo) p.set("date_to", params.dateTo);
    return apiBlob(`/audit/export?${p}`);
  },
};

export const ocr = { extract: (file) => apiUpload("/ocr/extract", file) };
export const bulk = { uploadCsv: (file) => apiUpload("/bulk/upload-csv", file) };
export const reports = {
  generate: (type, format = "pdf") =>
    apiBlob(`/reports/${type}?format=${format}`, { method: "POST", body: JSON.stringify({}) }),
};
export const tasks = { get: (id) => api(`/tasks/${id}`), list: () => api("/tasks") };
export const platform = { status: () => api("/platform/status") };
export const erp = {
  providers: () => api("/invoices/erp/providers"),
  testConnection: (creds) => api("/invoices/erp/test", { method: "POST", body: JSON.stringify(creds) }),
};

export const auth = {
  login: (email, password) => api("/auth/login", { method: "POST", body: JSON.stringify({ email, password }) }),
  signup: (data) => api("/auth/signup", { method: "POST", body: JSON.stringify(data) }),
  refresh: (refreshToken) => api("/auth/refresh", { method: "POST", body: JSON.stringify({ refresh_token: refreshToken }) }),
  me: () => api("/auth/me"),
  changePassword: (current, newPass) => api("/auth/change-password", { method: "POST", body: JSON.stringify({ current_password: current, new_password: newPass }) }),
  usage: () => api("/auth/usage"),
  checkout: (plan) => api("/auth/checkout", { method: "POST", body: JSON.stringify({ plan }) }),
  portal: () => api("/auth/portal", { method: "POST" }),
};
export function downloadBlob(blob, filename) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a"); a.href = url; a.download = filename;
  document.body.appendChild(a); a.click(); document.body.removeChild(a);
  URL.revokeObjectURL(url);
}
