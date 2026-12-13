import type { Metadata } from "next";
import "./globals.css";
import { ToastProvider } from "@/components/Toast";
import { AuthProvider } from "@/context/AuthContext";

export const metadata: Metadata = {
  title: "Huntra AI — Autonomous Career & Opportunity Intelligence",
  description:
    "Autonomous AI-powered opportunity intelligence: multi-source ATS ingestion, 4-tier deduplication, 100-point deterministic matching, and Google Gemini AI semantic evaluation.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className="antialiased selection:bg-emerald-500/30 selection:text-emerald-200">
        <ToastProvider>
          <AuthProvider>
            {children}
          </AuthProvider>
        </ToastProvider>
      </body>
    </html>
  );
}


