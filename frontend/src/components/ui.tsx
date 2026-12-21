"use client";
import { useLanguage } from "@/lib/i18n";
import type { MessageKey } from "@/lib/translations";
import { AlertCircle, Inbox, LoaderCircle } from "lucide-react";
import type { ReactNode, ButtonHTMLAttributes } from "react";

export function Translated({ message }: { message: MessageKey }) {
  const { t } = useLanguage();
  return <>{t(message)}</>;
}

export function Button({ className = "", ...props }: ButtonHTMLAttributes<HTMLButtonElement>) {
  return <button className={`button ${className}`} {...props} />;
}
export function PageHeading({
  title,
  description,
  eyebrow = "publicAccess",
}: {
  title: MessageKey;
  description: MessageKey;
  eyebrow?: MessageKey;
}) {
  const { t } = useLanguage();
  return (
    <header className="page-heading">
      <p className="eyebrow">{t(eyebrow)}</p>
      <h1>{t(title)}</h1>
      <p className="description">{t(description)}</p>
    </header>
  );
}
export function StatePanel({
  state,
  title,
  description,
  action,
}: {
  state: "loading" | "empty" | "error";
  title?: MessageKey;
  description?: MessageKey;
  action?: ReactNode;
}) {
  const { t } = useLanguage();
  const defaults = {
    loading: ["loadingTitle", "loadingDescription"],
    empty: ["emptyTitle", "emptyDescription"],
    error: ["errorTitle", "errorDescription"],
  } as const;
  const Icon = state === "loading" ? LoaderCircle : state === "empty" ? Inbox : AlertCircle;
  return (
    <section
      className="panel state-panel"
      role={state === "error" ? "alert" : "status"}
      aria-busy={state === "loading"}
    >
      <div className={`state-icon ${state === "error" ? "error-icon" : ""}`}>
        <Icon size={26} aria-hidden className={state === "loading" ? "spin" : ""} />
      </div>
      <h2>{t(title ?? defaults[state][0])}</h2>
      <p>{t(description ?? defaults[state][1])}</p>
      {action}
    </section>
  );
}
