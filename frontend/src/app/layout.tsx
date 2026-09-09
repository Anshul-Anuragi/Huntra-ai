import type { Metadata } from "next";
import "./globals.css";
import { Navbar } from "@/components/Navbar";
import { ToastProvider } from "@/components/Toast";

export const metadata: Metadata = {
  title: "Opportunity Radar — Autonomous Discovery & Matching Engine",
  description:
    "Production-ready opportunity intelligence: automated ingestion, 4-tier deduplication, 100-point deterministic matching, and Google Gemini AI semantic evaluation.",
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
          <div className="flex min-h-screen flex-col bg-[#090d16] text-slate-100">
            <Navbar />
            <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8">
              {children}
            </main>
            <footer className="border-t border-white/5 bg-[#060910] py-6 text-center text-xs text-slate-500">
              <div className="max-w-7xl mx-auto px-4 flex flex-col sm:flex-row items-center justify-between gap-2">
                <div>
                  <span className="font-semibold text-slate-400">Opportunity Radar</span> —
                  Architecture v2.0 • FastAPI + Next.js + PostgreSQL + n8n + Gemini AI
                </div>
                <div className="flex items-center gap-4 text-[11px]">
                  <a
                    href="http://localhost:8000/docs"
                    target="_blank"
                    rel="noreferrer"
                    className="hover:text-emerald-400 transition-colors"
                  >
                    API Documentation (Swagger)
                  </a>
                  <span>•</span>
                  <span>Autonomous Pipeline Active</span>
                </div>
              </div>
            </footer>
          </div>
        </ToastProvider>
      </body>
    </html>
  );
}

