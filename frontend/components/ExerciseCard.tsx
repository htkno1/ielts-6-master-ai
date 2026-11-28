"use client";

import Link from "next/link";
import type { ReactNode } from "react";
import type { ExerciseSummary } from "@/lib/types";
import { useI18n } from "@/lib/i18n";
import { displayValue } from "@/lib/utils";

export default function ExerciseCard({
  exercise,
  href,
  children,
}: {
  exercise: ExerciseSummary;
  href: string;
  children?: ReactNode;
}) {
  const { t } = useI18n();
  return (
    <article className="card flex h-full flex-col gap-3">
      <div className="flex items-start justify-between gap-3">
        <h3 className="font-bold">{exercise.title || exercise.id}</h3>
        <span className="badge shrink-0">{displayValue(exercise.level, "—")}</span>
      </div>
      <div className="flex flex-wrap gap-2 text-xs">
        {exercise.section !== undefined && <span className="chip">{t("listeningSection")} {displayValue(exercise.section)}</span>}
        {exercise.format && <span className="chip">{t("format")}: {displayValue(exercise.format)}</span>}
        {exercise.question_type && <span className="chip">{t("questionType")}: {displayValue(exercise.question_type)}</span>}
        <span className="chip">
          {t("audioStatus")}: {exercise.audio_status === "available" ? t("audioAvailable") : displayValue(exercise.audio_status, t("notAvailable"))}
        </span>
      </div>
      {children}
      <Link href={href} className="link mt-auto self-start">
        {t("detail")} →
      </Link>
    </article>
  );
}
