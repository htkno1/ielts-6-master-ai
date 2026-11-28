"use client";

import { Component, type ErrorInfo, type ReactNode } from "react";
import { useI18n } from "@/lib/i18n";

interface Props {
  children: ReactNode;
}

interface State {
  hasError: boolean;
  message: string;
}

function Fallback({ message }: { message: string }) {
  const { t } = useI18n();
  return (
    <main className="mx-auto flex min-h-screen max-w-lg flex-col items-center justify-center gap-4 p-6 text-center">
      <h1 className="text-2xl font-bold">{t("somethingWrong", "Có lỗi xảy ra")}</h1>
      <p className="muted">{message}</p>
      <button type="button" className="btn-primary" onClick={() => window.location.reload()}>
        {t("reloadPage", "Tải lại trang")}
      </button>
    </main>
  );
}

export default class ErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false, message: "" };

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, message: error.message };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error("UI error", error, info.componentStack);
  }

  render() {
    if (this.state.hasError) return <Fallback message={this.state.message} />;
    return this.props.children;
  }
}
