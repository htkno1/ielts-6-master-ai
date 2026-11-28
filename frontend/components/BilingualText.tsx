"use client";

import { useI18n } from "@/lib/i18n";
import { cn } from "@/lib/utils";

export default function BilingualText({
  vi,
  en,
  showSecondary = false,
  className,
}: {
  vi: string;
  en: string;
  showSecondary?: boolean;
  className?: string;
}) {
  const { lang } = useI18n();
  const primary = lang === "vi" ? vi : en;
  const secondary = lang === "vi" ? en : vi;
  return (
    <span className={className}>
      {primary}
      {showSecondary && secondary !== primary && (
        <span className="mt-1 block text-xs text-muted" lang={lang === "vi" ? "en" : "vi"}>
          {secondary}
        </span>
      )}
    </span>
  );
}
