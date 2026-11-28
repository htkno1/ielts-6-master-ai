"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { getToken, logout } from "@/lib/api";
import { OFFLINE_MODE } from "@/lib/offline";
import { useI18n } from "@/lib/i18n";
import { cn } from "@/lib/utils";
import LanguageToggle from "./LanguageToggle";
import ThemeToggle from "./ThemeToggle";

type NavItem = { href: string; key: string };

const navGroups: Array<{ titleKey: string; items: NavItem[] }> = [
  {
    titleKey: "dashboard",
    items: [
      { href: "/dashboard", key: "dashboard" },
      { href: "/diagnostic", key: "diagnostic" },
      { href: "/learning", key: "learning" },
    ],
  },
  {
    titleKey: "listening",
    items: [
      { href: "/listening", key: "listening" },
      { href: "/reading", key: "reading" },
      { href: "/writing", key: "writing" },
      { href: "/speaking", key: "speaking" },
    ],
  },
  {
    titleKey: "vocabulary",
    items: [
      { href: "/vocabulary", key: "vocabulary" },
      { href: "/grammar", key: "grammar" },
      { href: "/exams", key: "exams" },
      { href: "/mistakes", key: "mistakes" },
      { href: "/progress", key: "progress" },
      { href: "/knowledge", key: "knowledge" },
    ],
  },
];

export default function AppShell({ children }: { children: ReactNode }) {
  const { t } = useI18n();
  const pathname = usePathname();
  const router = useRouter();
  const [menuOpen, setMenuOpen] = useState(false);
  const [authenticated, setAuthenticated] = useState(false);

  useEffect(() => {
    setAuthenticated(Boolean(getToken()));
    const sync = () => setAuthenticated(Boolean(getToken()));
    window.addEventListener("ielts-auth-change", sync);
    window.addEventListener("storage", sync);
    return () => {
      window.removeEventListener("ielts-auth-change", sync);
      window.removeEventListener("storage", sync);
    };
  }, []);

  useEffect(() => {
    setMenuOpen(false);
  }, [pathname]);

  const nav = (mobile = false) => (
    <nav aria-label={t("navigation", "Điều hướng chính")} className="space-y-5">
      {navGroups.map((group) => (
        <div key={group.titleKey}>
          <p className="mb-1 px-3 text-[11px] font-bold uppercase tracking-widest text-muted">{t(group.titleKey)}</p>
          <ul className="space-y-0.5">
            {group.items.map((item) => {
              const active = pathname === item.href;
              return (
                <li key={item.href}>
                  <Link
                    href={item.href}
                    aria-current={active ? "page" : undefined}
                    onClick={mobile ? () => setMenuOpen(false) : undefined}
                    className={cn(
                      "block rounded-lg px-3 py-2 text-sm font-medium transition-colors",
                      active
                        ? "bg-brand/10 font-bold text-brand dark:bg-brand-soft/10 dark:text-brand-soft"
                        : "text-muted hover:bg-surface hover:text-ink",
                    )}
                  >
                    {t(item.key)}
                  </Link>
                </li>
              );
            })}
          </ul>
        </div>
      ))}
    </nav>
  );

  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-40 border-b border-line bg-panel/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-3 px-4 py-3">
          <div className="flex items-center gap-3">
            <button
              type="button"
              className="btn-ghost lg:hidden"
              aria-label={t("menu", "Open menu")}
              aria-expanded={menuOpen}
              onClick={() => setMenuOpen((open) => !open)}
            >
              <span aria-hidden="true">☰</span>
            </button>
            <Link href="/" className="flex items-center gap-2" aria-label={t("appName")}>
              <span aria-hidden="true" className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand text-sm font-black text-white dark:text-slate-950">I</span>
              <span className="text-sm font-extrabold tracking-tight sm:text-base">{t("appName")}</span>
            </Link>
          </div>
          <div className="flex items-center gap-2">
            <LanguageToggle />
            <ThemeToggle />
            {authenticated ? (
              <button
                type="button"
                className="btn-ghost text-xs"
                onClick={async () => {
                  await logout();
                  router.push("/login");
                }}
              >
                {t("logout")}
              </button>
            ) : (
              <Link href="/login" className="btn-primary text-xs">{t("login")}</Link>
            )}
          </div>
        </div>
        {menuOpen && <div className="border-t border-line bg-panel px-4 py-4 lg:hidden">{nav(true)}</div>}
      </header>

      <div className="mx-auto flex max-w-7xl gap-8 px-4 py-6 lg:py-8">
        <aside className="hidden w-56 shrink-0 lg:block">
          <div className="sticky top-24">{nav()}</div>
        </aside>
        <main className="min-w-0 flex-1">
          {OFFLINE_MODE && <div className="notice mb-4" role="note">{t("offlineNotice")}</div>}
          {children}
        </main>
      </div>
      <footer className="border-t border-line px-4 py-6 text-center text-xs text-muted">
        <p>{t("estimateDisclaimer")}</p>
      </footer>
    </div>
  );
}
