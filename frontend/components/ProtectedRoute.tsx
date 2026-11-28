"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { getToken } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import Loading from "./Loading";

export default function ProtectedRoute({ children }: { children: ReactNode }) {
  const router = useRouter();
  const { t } = useI18n();
  const [allowed, setAllowed] = useState(false);
  const [checked, setChecked] = useState(false);

  useEffect(() => {
    const sync = () => {
      const token = getToken();
      setAllowed(Boolean(token));
      setChecked(true);
      if (!token) router.replace("/login");
    };
    sync();
    window.addEventListener("ielts-auth-change", sync);
    window.addEventListener("storage", sync);
    return () => {
      window.removeEventListener("ielts-auth-change", sync);
      window.removeEventListener("storage", sync);
    };
  }, [router]);

  if (!checked || !allowed) {
    return (
      <div className="mx-auto max-w-xl p-8">
        <p className="notice" role="status">{t("protectedNotice", "Vui lòng đăng nhập để truy cập trang này.")}</p>
        <div className="mt-4"><Loading variant="inline" /></div>
      </div>
    );
  }

  return <>{children}</>;
}
