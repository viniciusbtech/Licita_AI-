"use client";
import { useEffect, useRef, useState, type FormEvent } from "react";
import Link from "next/link";
import { ExternalLink, PanelRightClose, Send, Sparkles } from "lucide-react";
import { useLanguage } from "@/lib/i18n";
import { ApiError } from "@/lib/api";
import { askAssistant, formatCell, type ChatResponse } from "@/lib/chat";
import type { MessageKey } from "@/lib/translations";
import { Button } from "./ui";

type Exchange = { question: string; answer?: ChatResponse; error?: MessageKey };
const suggestions = [
  "askActive",
  "askValue",
  "askUnits",
  "askLongestInactive",
  "askLargestAwarded",
] as const;

export function LiveAssistant({ onClose, full = false }: { onClose?: () => void; full?: boolean }) {
  const { t } = useLanguage();
  const [draft, setDraft] = useState("");
  const [history, setHistory] = useState<Exchange[]>([]);
  const [pending, setPending] = useState(false);
  const request = useRef<AbortController | null>(null);
  const end = useRef<HTMLDivElement>(null);

  useEffect(() => () => request.current?.abort(), []);
  useEffect(() => {
    if (history.length) end.current?.scrollIntoView({ block: "nearest" });
  }, [history]);

  async function ask(question: string) {
    if (pending) return;
    const controller = new AbortController();
    request.current = controller;
    setPending(true);
    setDraft("");
    setHistory((previous) => [...previous, { question }]);
    let outcome: Omit<Exchange, "question">;
    try {
      outcome = { answer: await askAssistant(question, controller.signal) };
    } catch (error) {
      if (controller.signal.aborted) return;
      outcome = { error: error instanceof ApiError ? error.messageKey : "requestFailed" };
    }
    setHistory((previous) => [...previous.slice(0, -1), { question, ...outcome }]);
    setPending(false);
  }
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const question = draft.trim();
    if (question.length >= 3) void ask(question);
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
          <p>{t("assistantLive")}</p>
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
          <p>{t("assistantLiveIntro")}</p>
        </div>
        <div className="quick-queries">
          <p>{t("quickQueries")}</p>
          {suggestions.map((key) => (
            <button key={key} type="button" disabled={pending} onClick={() => void ask(t(key))}>
              {t(key)}
            </button>
          ))}
        </div>
        <div className="conversation-history" role="log" aria-live="polite">
          {history.map((exchange, index) => (
            <div key={index} className="exchange">
              <p className="user-message">{exchange.question}</p>
              {exchange.answer ? (
                <Answer answer={exchange.answer} />
              ) : exchange.error ? (
                <p className="field-error" role="alert">
                  {t(exchange.error)}
                </p>
              ) : (
                <p className="assistant-message">{t("assistantThinking")}</p>
              )}
            </div>
          ))}
          <div ref={end} />
        </div>
      </div>
      <form className="assistant-composer" onSubmit={submit}>
        <div>
          <input
            value={draft}
            maxLength={500}
            onChange={(event) => setDraft(event.target.value)}
            placeholder={t("askQuestion")}
            aria-label={t("askQuestion")}
          />
          <Button aria-label={t("send")} disabled={pending || draft.trim().length < 3}>
            <Send size={17} />
          </Button>
        </div>
        <small>{t("assistantPrivacy")}</small>
      </form>
    </aside>
  );
}

function Answer({ answer }: { answer: ChatResponse }) {
  const { t, locale } = useLanguage();
  const { tabela, auditoria, auditoria_documental: docAudit } = answer;
  const references = answer.referencias ?? [];
  // Um único número já está no texto; a tabela só ajuda quando há mais que isso.
  const showTable = tabela && (tabela.linhas.length > 1 || tabela.colunas.length > 1);
  return (
    <div className="assistant-message">
      <p>{answer.resposta}</p>
      {showTable && (
        <div className="table-scroll" tabIndex={0} role="region" aria-label={t("resultTable")}>
          <table className="assistant-table">
            <thead>
              <tr>
                {tabela.colunas.map((column) => (
                  <th key={column}>{column.replaceAll("_", " ")}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {tabela.linhas.map((row, index) => (
                <tr key={index}>
                  {row.map((value, cell) => (
                    <td key={cell}>{formatCell(tabela.colunas[cell], value, locale)}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {answer.status === "sem_evidencia" && (
        <p className="assistant-noevidence">{t("noEvidenceHint")}</p>
      )}
      {references.length > 0 && (
        <details className="assistant-source assistant-refs" open>
          <summary>
            {t("sources")} ({references.length})
          </summary>
          <ul>
            {references.map((ref) => (
              <li key={`${ref.documento}-${ref.pagina}`}>
                <strong>
                  {ref.url ? (
                    <a href={ref.url} target="_blank" rel="noopener noreferrer">
                      {ref.documento}
                    </a>
                  ) : (
                    ref.documento
                  )}
                </strong>{" "}
                · {t("pageLabel")} {ref.pagina}
                <blockquote>{ref.trecho}</blockquote>
              </li>
            ))}
          </ul>
          {docAudit && (
            <small>
              {docAudit.modelo ?? "—"} ·{" "}
              {new Intl.DateTimeFormat(locale, {
                dateStyle: "short",
                timeStyle: "short",
                timeZone: "America/Sao_Paulo",
              }).format(new Date(docAudit.consultado_em))}
            </small>
          )}
        </details>
      )}
      {auditoria && (
        <details className="assistant-source">
          <summary>{t("viewSource")}</summary>
          <pre>
            <code>{auditoria.sql}</code>
          </pre>
          <small>
            {auditoria.fonte} · {auditoria.modelo} ·{" "}
            {new Intl.DateTimeFormat(locale, {
              dateStyle: "short",
              timeStyle: "short",
              timeZone: "America/Sao_Paulo",
            }).format(new Date(auditoria.consultado_em))}
            {auditoria.truncado && ` · ${t("resultTruncated")} (${auditoria.limite_linhas})`}
          </small>
        </details>
      )}
    </div>
  );
}
