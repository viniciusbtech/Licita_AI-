"use client";
import { useLanguage } from "@/lib/i18n";
import type { MessageKey } from "@/lib/translations";
import { useEffect, useState } from "react";
import { api, demoMode } from "@/lib/api";
import { Button, PageHeading, StatePanel } from "./ui";
export function PublicPage({
  title,
  description,
  emptyTitle,
  emptyDescription,
}: {
  title: MessageKey;
  description: MessageKey;
  emptyTitle: MessageKey;
  emptyDescription: MessageKey;
}) {
  const { t } = useLanguage();
  const [state, setState] = useState<"loading" | "empty" | "error">("loading");
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    if (demoMode) {
      const timer = setTimeout(() => setState("empty"), 350);
      return () => clearTimeout(timer);
    }
    api("/health", { signal: controller.signal })
      .then(() => {
        if (!controller.signal.aborted) setState("empty");
      })
      .catch(() => {
        if (!controller.signal.aborted) setState("error");
      });
    return () => controller.abort();
  }, [attempt]);
  return (
    <>
      <PageHeading title={title} description={description} />
      <StatePanel
        state={state}
        title={state === "empty" ? emptyTitle : undefined}
        description={state === "empty" ? emptyDescription : undefined}
        action={
          state === "error" ? (
            <Button
              onClick={() => {
                setState("loading");
                setAttempt((value) => value + 1);
              }}
            >
              {t("retry")}
            </Button>
          ) : undefined
        }
      />
    </>
  );
}
