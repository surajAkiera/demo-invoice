import "./globals.css";
import { ClientShell } from "@/components/shell";

export const metadata = {
  title: "Aarama E-Invoicing Platform",
  description: "UAE e-invoicing with AI-powered validation. PINT-AE Engine v2.1 — 140+ rules.",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>
        <ClientShell>{children}</ClientShell>
      </body>
    </html>
  );
}
