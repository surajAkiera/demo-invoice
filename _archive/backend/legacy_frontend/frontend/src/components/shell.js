"use client";
import { usePathname } from "next/navigation";
import { Sidebar } from "@/components/ui";
import { C } from "@/lib/constants";
import { I18nProvider, useLang, LangSwitcher } from "@/lib/i18n";
import { AuthProvider, useAuth } from "@/lib/auth";

const PUBLIC_ROUTES = ["/penalty-calculator", "/login", "/signup", "/forgot-password", "/auth/callback"];

function ShellInner({ children }) {
  const pathname = usePathname();
  const { dir } = useLang();
  const { user, isLoading } = useAuth();
  const isPublic = PUBLIC_ROUTES.some(r => pathname.startsWith(r));

  // Public routes render without sidebar/auth
  if (isPublic) return <>{children}</>;

  // Wait for auth check
  if (isLoading) {
    return (
      <div style={{ minHeight: "100vh", background: C.bg, display: "flex", alignItems: "center", justifyContent: "center" }}>
        <div style={{ color: C.muted, fontSize: 13 }}>Loading...</div>
      </div>
    );
  }

  // Not authenticated — AuthProvider handles redirect
  if (!user) return null;

  return (
    <div style={{ display: "flex", flexDirection: dir === "rtl" ? "row-reverse" : "row", minHeight: "100vh", background: C.bg, color: C.text }}>
      <Sidebar />
      <main style={{ flex: 1, overflowY: "auto" }}>
        {children}
      </main>
    </div>
  );
}

export function ClientShell({ children }) {
  return (
    <AuthProvider>
      <I18nProvider>
        <ShellInner>{children}</ShellInner>
      </I18nProvider>
    </AuthProvider>
  );
}
