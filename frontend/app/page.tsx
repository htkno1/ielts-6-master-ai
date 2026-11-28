"use client";

import Link from "next/link";
import { useI18n } from "@/lib/i18n";
import BilingualText from "@/components/BilingualText";

const features = [
  {
    vi: "Đánh giá đầu vào theo từng kỹ năng, kèm độ tin cậy và disclaimer rõ ràng.",
    en: "Skill-by-skill diagnostic with confidence levels and explicit disclaimers.",
  },
  {
    vi: "Luyện nghe chỉ với transcript khi chưa có âm thanh được cấp phép — không giả tạo audio.",
    en: "Transcript-only listening practice when licensed audio is unavailable — never simulated.",
  },
  {
    vi: "Phân tích Writing/Speaking theo 4 tiêu chí, kèm lỗi và câu đã sửa.",
    en: "Writing and speaking feedback across four criteria with issues and corrected sentences.",
  },
  {
    vi: "Lộ trình, từ vựng, ngữ pháp và đề thi được lưu trên máy chủ của bạn.",
    en: "Roadmap, vocabulary, grammar and exams stored on your own backend.",
  },
];

function LandingContent() {
  const { t } = useI18n();
  return (
    <main className="min-h-screen">
      <header className="mx-auto flex max-w-6xl items-center justify-between px-5 py-5">
        <div className="flex items-center gap-2">
          <span aria-hidden="true" className="flex h-9 w-9 items-center justify-center rounded-lg bg-brand font-black text-white dark:text-slate-950">I</span>
          <span className="font-extrabold">{t("appName")}</span>
        </div>
        <nav aria-label={t("navigation", "Điều hướng")} className="flex items-center gap-2">
          <Link href="/login" className="btn-ghost">{t("login")}</Link>
          <Link href="/register" className="btn-primary">{t("register")}</Link>
        </nav>
      </header>

      <section className="mx-auto max-w-6xl px-5 pb-12 pt-10 sm:pt-16">
        <p className="badge border-brand/40 text-brand">IELTS 6.0 · Practice platform</p>
        <h1 className="mt-5 max-w-3xl text-3xl font-black leading-tight tracking-tight sm:text-5xl">
          <BilingualText
            vi="Luyện IELTS có hướng dẫn, minh bạch dữ liệu."
            en="Guided IELTS practice with transparent data."
          />
        </h1>
        <p className="muted mt-5 max-w-2xl text-base">
          <BilingualText
            vi="Hệ thống dùng dữ liệu và bài tập thật từ API của bạn. Điểm ước tính được ghi nhãn rõ ràng, không bao giờ trình bày như điểm IELTS chính thức."
            en="The app uses real exercises from your API. Estimated bands are always labelled and never presented as official IELTS results."
          />
        </p>
        <div className="mt-8 flex flex-wrap gap-3">
          <Link href="/register" className="btn-primary text-base">{t("createAccount")}</Link>
          <Link href="/dashboard" className="btn text-base">{t("dashboard")}</Link>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-5 py-10">
        <h2 className="section-title">
          <BilingualText vi="Những gì bạn có" en="What you get" />
        </h2>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {features.map((feature) => (
            <article key={feature.en} className="card">
              <p className="text-sm leading-relaxed">
                <BilingualText vi={feature.vi} en={feature.en} showSecondary />
              </p>
            </article>
          ))}
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-5 pb-16">
        <div className="notice">
          <p className="font-semibold">
            <BilingualText vi="Minh bạch về điểm số và âm thanh" en="Scores and audio transparency" />
          </p>
          <p className="mt-1">{t("estimateDisclaimer")}</p>
          <p className="mt-1">{t("noAudioDisclaimer")}</p>
        </div>
      </section>
    </main>
  );
}

export default function HomePage() {
  return <LandingContent />;
}
