"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { ApiError, register } from "@/lib/api";
import { OFFLINE_MODE } from "@/lib/offline";
import { useI18n } from "@/lib/i18n";

export default function RegisterPage() {
  const { t } = useI18n();
  const router = useRouter();
  const [form, setForm] = useState({ email: "", password: "", full_name: "", native_language: "vi" });
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  function update(key: keyof typeof form, value: string) {
    setForm((previous) => ({ ...previous, [key]: value }));
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await register({
        email: form.email,
        password: form.password,
        full_name: form.full_name || undefined,
        native_language: form.native_language || undefined,
      });
      router.replace("/dashboard");
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "Registration failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="mx-auto flex min-h-screen max-w-md flex-col justify-center px-5 py-10">
      <div className="card space-y-5">
        {OFFLINE_MODE && <p className="notice" role="note">{t("offlineAuthNotice")}</p>}
        <div>
          <p className="badge border-brand/40 text-brand">{t("appName")}</p>
          <h1 className="mt-3 text-2xl font-black">{t("createAccount")}</h1>
        </div>
        <form onSubmit={handleSubmit} className="space-y-4" noValidate>
          <div>
            <label className="label" htmlFor="reg-name">{t("fullName")}</label>
            <input id="reg-name" className="input" autoComplete="name" value={form.full_name} onChange={(e) => update("full_name", e.target.value)} />
          </div>
          <div>
            <label className="label" htmlFor="reg-email">{t("email")}</label>
            <input id="reg-email" className="input" type="email" required autoComplete="email" value={form.email} onChange={(e) => update("email", e.target.value)} />
          </div>
          <div>
            <label className="label" htmlFor="reg-password">{t("password")}</label>
            <input id="reg-password" className="input" type="password" required minLength={6} autoComplete="new-password" value={form.password} onChange={(e) => update("password", e.target.value)} />
          </div>
          <div>
            <label className="label" htmlFor="reg-native">{t("nativeLanguage")}</label>
            <select id="reg-native" className="input" value={form.native_language} onChange={(e) => update("native_language", e.target.value)}>
              <option value="vi">Tiếng Việt</option>
              <option value="en">English</option>
              <option value="other">Other</option>
            </select>
          </div>
          {error && <p role="alert" className="notice">{error}</p>}
          <button type="submit" className="btn-primary w-full" disabled={busy}>{busy ? t("saving") : t("register")}</button>
        </form>
        <p className="muted">
          {t("haveAccount")} <Link href="/login" className="link">{t("login")}</Link>
        </p>
      </div>
    </main>
  );
}
