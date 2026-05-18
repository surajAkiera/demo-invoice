import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Aarama — UAE e-invoicing & CFO intelligence",
  description: "Compliance overlay for UAE Federal Tax Authority e-invoicing. Keep your ERP, add CFO intelligence.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <head>
        {/* Fonts referenced by the demo themes (DM Sans, Source Serif 4, etc.) */}
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link
          rel="stylesheet"
          href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Source+Serif+4:ital,wght@0,300;0,400;0,600;1,400&family=Inter+Tight:wght@400;500;600&family=IBM+Plex+Serif:wght@400;600&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono&family=Playfair+Display:wght@400;600&family=Manrope:wght@400;500;600&family=Crimson+Pro:wght@400;600&family=Public+Sans:wght@400;500;600&family=JetBrains+Mono:wght@400;500&family=Noto+Naskh+Arabic:wght@400;500;600&display=swap"
        />
      </head>
      <body style={{ margin: 0 }}>{children}</body>
    </html>
  );
}
