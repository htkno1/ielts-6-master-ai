"use client";

import { useI18n } from "@/lib/i18n";

export default function AudioNotice({
  status,
  transcriptAvailable,
}: {
  status?: string | null;
  transcriptAvailable?: boolean;
}) {
  const { t } = useI18n();
  if (status === "available") return null;
  return (
    <div className="notice" role="note">
      <p className="font-semibold">{t("audioStatus")}: {status ?? t("notAvailable")}</p>
      <p className="mt-1">{t("noAudioDisclaimer")}</p>
      {transcriptAvailable && <p className="mt-1">{t("transcriptStudyMode")}</p>}
    </div>
  );
}
