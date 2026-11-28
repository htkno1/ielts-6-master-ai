import type { Metadata } from "next";
import type { ReactNode } from "react";
import ErrorBoundary from "@/components/ErrorBoundary";
import { ThemeProvider } from "@/components/ThemeToggle";
import { I18nProvider } from "@/lib/i18n";
import "./globals.css";

export const metadata: Metadata = {
  title: "IELTS 6.0 Master AI",
  description: "Minh bạch, trực tiếp và có hướng dẫn: luyện IELTS với dữ liệu thực tế.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="vi" suppressHydrationWarning>
      <body className="min-h-screen">
        <ThemeProvider>
          <I18nProvider>
            <ErrorBoundary>{children}</ErrorBoundary>
          </I18nProvider>
        </ThemeProvider>
      </body>
    </html>
  );
}
