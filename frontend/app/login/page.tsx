"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { ApiError, login } from "@/lib/api";
import { OFFLINE_MODE } from "@/lib/offline";
import { useI18n } from "@/lib/i18n";
import BilingualText from "@/components/BilingualText";

export default function LoginPage() {
  const { t } = useI18n();
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await login({ email, password });
      router.replace("/dashboard");
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "Login failed");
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
          <h1 className="mt-3 text-2xl font-black">{t("welcomeBack")}</h1>
        </div>
        <form onSubmit={handleSubmit} className="space-y-4" noValidate>
          <div>
            <label className="label" htmlFor="login-email">{t("email")}</label>
            <input id="login-email" type="email" required autoComplete="email" className="input" value={email} onChange={(e) => setEmail(e.target.value)} />
          </div>
          <div>
            <label className="label" htmlFor="login-password">{t("password")}</label>
            <input id="login-password" type="password" required autoComplete="current-password" className="input" value={password} onChange={(e) => setPassword(e.target.value)} />
          </div>
          {error && <p role="alert" className="notice">{error}</p>}
          <button type="submit" className="btn-primary w-full" disabled={busy}>
            {busy ? t("saving") : t("login")}
          </button>
        </form>
        <p className="muted">
          {t("noAccount")} <Link href="/register" className="link">{t("register")}</Link>
        </p>
        <p className="muted">
          <Link href="/" className="link"><BilingualText vi="Trang chủ" en="Home" /></Link>
        </p>
      </div>
    </main>
  );
}
