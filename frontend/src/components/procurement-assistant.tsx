"use client";
import { useState, useRef, useEffect, type FormEvent } from "react";
import { Sparkles, Send, PanelRightClose, ExternalLink } from "lucide-react";
import Link from "next/link";
import { useLanguage } from "@/lib/i18n";
import type { MessageKey } from "@/lib/translations";
import { Button } from "./ui";

export type QuickQuery =
  "showAlerts" | "showActive" | "showAll" | "showClosed" | "showActiveAuctions";
const queries: QuickQuery[] = [
  "showAlerts",
  "showActive",
  "showAll",
  "showClosed",
  "showActiveAuctions",
];
type Exchange = {
  query: QuickQuery | null;
  text?: string;
  result: { count: number; message: MessageKey } | null;
};

export function ProcurementAssistant({
  available,
  onQuery,
  onClose,
  full = false,
}: {
  available: boolean;
  onQuery: (query: QuickQuery) => { count: number; message: MessageKey };
  onClose?: () => void;
  full?: boolean;
}) {
  const { t } = useLanguage();
  const [draft, setDraft] = useState("");
  const [history, setHistory] = useState<Exchange[]>([]);
  const end = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (history.length) end.current?.scrollIntoView({ block: "nearest", behavior: "instant" });
  }, [history.length]);

  function runQuery(query: QuickQuery) {
    const result = onQuery(query);
    setHistory((previous) => [...previous, { query, result }]);
  }
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const text = draft.trim();
    if (!text || !available) return;
    const query = queries.find((key) => t(key).toLowerCase() === text.toLowerCase());
    if (query) runQuery(query);
    else setHistory((previous) => [...previous, { query: null, text, result: null }]);
    setDraft("");
  }
  return (
    <aside
      className={`panel assistant-panel ${full ? "assistant-full" : ""}`}
      aria-label={t("assistant")}
    >
      <header className="assistant-header">
        <div className="assistant-icon">
          <Sparkles size={21} aria-hidden />
        </div>
        <div>
          <h2>{t("assistant")}</h2>
          <p>{available ? t("assistantDemo") : t("requestUnavailable")}</p>
        </div>
        {!full && (
          <div className="assistant-actions">
            <Link href="/assistente" className="icon-button" aria-label={t("fullAssistant")}>
              <ExternalLink size={16} />
            </Link>
            <button className="icon-button" onClick={onClose} aria-label={t("hideAssistant")}>
              <PanelRightClose size={17} />
            </button>
          </div>
        )}
      </header>
      <div className="assistant-conversation">
        <div className="assistant-welcome">
          <span className="assistant-welcome-icon">
            <Sparkles size={24} aria-hidden />
          </span>
          <h3>{t("assistantIntro")}</h3>
          <p>{available ? t("assistantIntroDescription") : t("assistantPending")}</p>
        </div>
        <div className="quick-queries">
          <p>{t("quickQueries")}</p>
          {queries.map((query) => (
            <button key={query} type="button" disabled={!available} onClick={() => runQuery(query)}>
              {t(query)}
            </button>
          ))}
        </div>
        <div className="conversation-history" role="log" aria-live="polite">
          {history.map((exchange, index) => (
            <div key={index} className="exchange">
              <p className="user-message">{exchange.query ? t(exchange.query) : exchange.text}</p>
              <p className="assistant-message">
                {exchange.result ? (
                  <>
                    <strong>{exchange.result.count}</strong> {t(exchange.result.message)}
                  </>
                ) : (
                  t("unknownQuestion")
                )}
              </p>
            </div>
          ))}
          <div ref={end} />
        </div>
      </div>
      <form className="assistant-composer" onSubmit={submit}>
        <div>
          <input
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            placeholder={t("askQuestion")}
            aria-label={t("askQuestion")}
            disabled={!available}
          />
          <Button aria-label={t("send")} disabled={!available || !draft.trim()}>
            <Send size={17} />
          </Button>
        </div>
        <small>{t(available ? "assistantDemo" : "requestUnavailable")}</small>
      </form>
    </aside>
  );
}
