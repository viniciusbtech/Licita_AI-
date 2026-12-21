"use client";
import { useEffect, useRef, useState } from "react";
import {
  UploadCloud,
  RefreshCw,
  FileSpreadsheet,
  Download,
  ChevronLeft,
  ChevronRight,
  AlertCircle,
  CheckCircle2,
} from "lucide-react";
import { useLanguage } from "@/lib/i18n";
import { useSession } from "@/lib/session";
import { ApiError, demoMode } from "@/lib/api";
import {
  uploadImport,
  synchronize,
  listImports,
  getImportErrors,
  exportImportErrors,
  validateFile,
  type ImportBatch,
  type ImportIssue,
  type ImportResult,
  type Page,
  type Counts,
} from "@/lib/imports";
import type { MessageKey } from "@/lib/translations";
import { Button, PageHeading, StatePanel } from "./ui";

const countFields = [
  ["linhas_lidas", "rowsRead"],
  ["inseridos", "inserted"],
  ["atualizados", "updated"],
  ["ignorados", "ignored"],
  ["com_erro", "errors"],
] as const;
function errorKey(error: unknown): MessageKey {
  return error instanceof ApiError ? error.messageKey : "requestFailed";
}
function batchStatus(status: string): MessageKey {
  if (status === "CONCLUIDO") return "completed";
  if (status === "FALHOU") return "failed";
  return "processing";
}

export function ImportWorkspace({ knownIds }: { knownIds: string[] }) {
  const { t, locale } = useLanguage();
  const { session } = useSession();
  const token = session?.token ?? "";
  const fileInput = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [dragging, setDragging] = useState(false);
  const [busy, setBusy] = useState<"upload" | "sync" | null>(null);
  const [error, setError] = useState<MessageKey | null>(null);
  const [detail, setDetail] = useState<string | null>(null);
  const [result, setResult] = useState<ImportResult | null>(null);
  const [history, setHistory] = useState<Page<ImportBatch> | null>(null);
  const [historyError, setHistoryError] = useState(false);
  const [historyPage, setHistoryPage] = useState(1);
  const [reload, setReload] = useState(0);
  const [selected, setSelected] = useState<ImportBatch | null>(null);
  const [issues, setIssues] = useState<Page<ImportIssue> | null>(null);
  const [issuesError, setIssuesError] = useState(false);
  const [issuesPage, setIssuesPage] = useState(1);
  const [issueLoading, setIssueLoading] = useState(false);
  const [downloadError, setDownloadError] = useState(false);
  const [historyLoading, setHistoryLoading] = useState(true);

  useEffect(() => {
    const controller = new AbortController();
    listImports(token, historyPage, controller.signal)
      .then((data) => {
        if (!controller.signal.aborted) {
          setHistory(data);
          setHistoryError(false);
          setHistoryLoading(false);
        }
      })
      .catch(() => {
        if (!controller.signal.aborted) {
          setHistoryError(true);
          setHistoryLoading(false);
        }
      });
    return () => controller.abort();
  }, [token, historyPage, reload]);

  useEffect(() => {
    if (!selected) return;
    const controller = new AbortController();
    getImportErrors(token, selected.id, issuesPage, controller.signal)
      .then((data) => {
        if (!controller.signal.aborted) {
          setIssues(data);
          setIssuesError(false);
          setIssueLoading(false);
        }
      })
      .catch(() => {
        if (!controller.signal.aborted) {
          setIssuesError(true);
          setIssueLoading(false);
        }
      });
    return () => controller.abort();
  }, [token, selected, issuesPage, reload]);

  function refreshHistory() {
    setHistoryLoading(true);
    setHistoryPage(1);
    setReload((value) => value + 1);
  }
  function choose(next: File | null) {
    setFile(null);
    setError(null);
    setDetail(null);
    if (!next) return;
    const validation = validateFile(next);
    if (validation) {
      setError(validation);
      if (fileInput.current) fileInput.current.value = "";
      return;
    }
    setFile(next);
  }
  async function run(mode: "upload" | "sync") {
    if (busy || (mode === "upload" && !file)) return;
    setBusy(mode);
    setError(null);
    setDetail(null);
    setResult(null);
    setSelected(null);
    try {
      const response =
        mode === "upload"
          ? await uploadImport(file!, token, knownIds)
          : await synchronize(token, knownIds);
      setResult(response);
      if (mode === "upload") {
        setFile(null);
        if (fileInput.current) fileInput.current.value = "";
      }
    } catch (err) {
      setError(errorKey(err));
      if (err instanceof ApiError && err.payload && typeof err.payload === "object") {
        const payload = err.payload as { detail?: unknown; abas?: ImportResult["abas"] };
        if (typeof payload.detail === "string") setDetail(payload.detail);
        if (Array.isArray(payload.abas))
          setResult({
            linhas_lidas: 0,
            inseridos: 0,
            atualizados: 0,
            ignorados: 0,
            com_erro: 0,
            abas: payload.abas,
          });
      }
    } finally {
      setBusy(null);
      refreshHistory();
    }
  }
  function selectBatch(batch: ImportBatch) {
    setSelected({ ...batch });
    setIssues(null);
    setIssuesPage(1);
    setIssuesError(false);
    setIssueLoading(true);
    setDownloadError(false);
  }
  async function downloadErrors() {
    if (!selected) return;
    setDownloadError(false);
    try {
      await exportImportErrors(token, selected.id, locale);
    } catch {
      setDownloadError(true);
    }
  }
  const date = (value: string | null) =>
    value
      ? new Intl.DateTimeFormat(locale, {
          dateStyle: "short",
          timeStyle: "short",
          timeZone: "America/Sao_Paulo",
        }).format(new Date(value))
      : "—";
  const statusText = (batch: ImportBatch) =>
    batch.status === "CONCLUIDO" && batch.com_erro > 0
      ? "importPartial"
      : batchStatus(batch.status);
  const counts = (data: Counts) => (
    <div className="import-counts">
      {countFields.map(([field, label]) => (
        <div key={field}>
          <span>{t(label)}</span>
          <strong>{data[field]}</strong>
        </div>
      ))}
    </div>
  );

  return (
    <div className="import-workspace">
      <PageHeading eyebrow="administration" title="importTitle" description="importDescription" />
      {demoMode && <p className="import-demo">{t("importDemo")}</p>}
      <div className="import-actions-grid">
        <section className="panel import-card">
          <div className="import-card-heading">
            <span className="metric-icon">
              <UploadCloud size={20} />
            </span>
            <h2>{t("uploadFile")}</h2>
          </div>
          <div
            className={`drop-zone ${dragging ? "dragging" : ""}`}
            onDragOver={(event) => {
              event.preventDefault();
              if (!busy) setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={(event) => {
              event.preventDefault();
              setDragging(false);
              if (!busy) choose(event.dataTransfer.files[0] ?? null);
            }}
          >
            <FileSpreadsheet size={30} aria-hidden />
            <p>{t("uploadHint")}</p>
            <input
              ref={fileInput}
              type="file"
              accept=".csv,.xlsx"
              aria-label={t("chooseFile")}
              onChange={(event) => choose(event.target.files?.[0] ?? null)}
              disabled={!!busy}
            />
            {file && (
              <p className="selected-file">
                <strong>{t("fileSelected")}</strong> {file.name}
              </p>
            )}
          </div>
          <Button disabled={!file || !!busy} onClick={() => run("upload")}>
            <UploadCloud size={17} />
            {t(busy === "upload" ? "importRunning" : "importNow")}
          </Button>
        </section>
        <section className="panel import-card">
          <div className="import-card-heading">
            <span className="metric-icon">
              <RefreshCw size={20} />
            </span>
            <h2>{t("syncSheets")}</h2>
          </div>
          <p>{t(demoMode ? "syncDemo" : "syncHint")}</p>
          <Button disabled={!!busy} onClick={() => run("sync")}>
            <RefreshCw size={17} className={busy === "sync" ? "spin" : ""} />
            {t(busy === "sync" ? "importRunning" : "syncNow")}
          </Button>
        </section>
      </div>
      {busy && (
        <p className="import-progress" role="status">
          {t("importRunning")}
        </p>
      )}
      {error && (
        <div className="form-error" role="alert">
          <AlertCircle size={18} />
          {t(error)}
          {detail && <p>{detail}</p>}
        </div>
      )}
      {result && (
        <section className="panel import-result" aria-live="polite">
          <h2>
            <CheckCircle2 size={20} />
            {t("importResult")}
          </h2>
          {result.lote_id && (
            <p>
              {t("batch")} #{result.lote_id}
            </p>
          )}
          {counts(result)}
          {result.abas && (
            <div>
              <h3>{t("tabs")}</h3>
              <ul>
                {result.abas.map((tab) => (
                  <li key={tab.gid}>
                    {tab.gid} · {t(batchStatus(tab.status))}
                    {tab.erro && ` · ${tab.erro}`}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </section>
      )}
      <section className="panel import-history">
        <header className="records-header">
          <h2>{t("importHistory")}</h2>
          <Button className="secondary" onClick={refreshHistory} disabled={historyLoading}>
            <RefreshCw size={16} />
            {t("refresh")}
          </Button>
        </header>
        {historyLoading ? (
          <StatePanel state="loading" />
        ) : historyError ? (
          <StatePanel
            state="error"
            action={<Button onClick={refreshHistory}>{t("retry")}</Button>}
          />
        ) : !history?.itens.length ? (
          <p className="import-empty">{t("noImports")}</p>
        ) : (
          <>
            <div
              className="table-scroll"
              tabIndex={0}
              role="region"
              aria-label={t("importHistory")}
            >
              <table className="procurement-table">
                <thead>
                  <tr>
                    <th>{t("batch")}</th>
                    <th>{t("startedAt")}</th>
                    <th>{t("sourceFile")}</th>
                    <th>{t("status")}</th>
                    {countFields.map(([field, label]) => (
                      <th key={field}>{t(label)}</th>
                    ))}
                    <th>{t("importDetails")}</th>
                  </tr>
                </thead>
                <tbody>
                  {history.itens.map((batch) => (
                    <tr key={batch.id}>
                      <td>#{batch.id}</td>
                      <td>{date(batch.iniciado_em)}</td>
                      <td title={batch.arquivo}>
                        {batch.arquivo} · {batch.origem}
                      </td>
                      <td>
                        <span
                          className={`status-chip ${batch.status === "FALHOU" || batch.com_erro ? "status-alert" : "status-active"}`}
                        >
                          {t(statusText(batch))}
                        </span>
                      </td>
                      {countFields.map(([field]) => (
                        <td key={field}>{batch[field]}</td>
                      ))}
                      <td>
                        <button className="text-link" onClick={() => selectBatch(batch)}>
                          {t("viewErrors")}
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <footer className="table-footer">
              <span>
                {t("page")} {history.pagina} {t("of")}{" "}
                {Math.max(1, Math.ceil(history.total / history.tamanho))}
              </span>
              <div>
                <button
                  className="icon-button"
                  disabled={historyPage <= 1}
                  onClick={() => {
                    setHistoryLoading(true);
                    setHistoryPage(historyPage - 1);
                  }}
                  aria-label={t("previous")}
                >
                  <ChevronLeft size={17} />
                </button>
                <button
                  className="icon-button"
                  disabled={historyPage * history.tamanho >= history.total}
                  onClick={() => {
                    setHistoryLoading(true);
                    setHistoryPage(historyPage + 1);
                  }}
                  aria-label={t("next")}
                >
                  <ChevronRight size={17} />
                </button>
              </div>
            </footer>
          </>
        )}
      </section>
      {selected && (
        <section className="panel import-history">
          <header className="records-header">
            <div>
              <h2>
                {t("importDetails")} #{selected.id}
              </h2>
              <p>
                {selected.arquivo} · {date(selected.iniciado_em)} · {t(statusText(selected))}
              </p>
            </div>
            <Button className="secondary" onClick={downloadErrors}>
              <Download size={16} />
              {t("downloadErrors")}
            </Button>
          </header>
          {counts(selected)}
          {downloadError && (
            <p role="alert" className="field-error">
              {t("exportFailed")}
            </p>
          )}
          {issueLoading ? (
            <StatePanel state="loading" />
          ) : issuesError ? (
            <StatePanel
              state="error"
              action={
                <Button
                  onClick={() => {
                    setIssueLoading(true);
                    setReload((value) => value + 1);
                  }}
                >
                  {t("retry")}
                </Button>
              }
            />
          ) : !issues?.itens.length ? (
            <p className="import-empty">{t("noErrors")}</p>
          ) : (
            <>
              <div className="table-scroll" tabIndex={0} role="region" aria-label={t("errors")}>
                <table className="procurement-table">
                  <thead>
                    <tr>
                      <th>{t("row")}</th>
                      <th>{t("field")}</th>
                      <th>{t("message")}</th>
                      <th>{t("rawValue")}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {issues.itens.map((issue, index) => (
                      <tr key={index}>
                        <td>{issue.linha}</td>
                        <td>{issue.campo}</td>
                        <td>{issue.messageKey ? t(issue.messageKey) : issue.mensagem}</td>
                        <td>{issue.valor_bruto ?? "—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <footer className="table-footer">
                <span>
                  {t("page")} {issues.pagina} {t("of")}{" "}
                  {Math.max(1, Math.ceil(issues.total / issues.tamanho))}
                </span>
                <div>
                  <button
                    className="icon-button"
                    disabled={issuesPage <= 1}
                    onClick={() => {
                      setIssueLoading(true);
                      setIssuesPage(issuesPage - 1);
                    }}
                    aria-label={t("previous")}
                  >
                    <ChevronLeft size={17} />
                  </button>
                  <button
                    className="icon-button"
                    disabled={issuesPage * issues.tamanho >= issues.total}
                    onClick={() => {
                      setIssueLoading(true);
                      setIssuesPage(issuesPage + 1);
                    }}
                    aria-label={t("next")}
                  >
                    <ChevronRight size={17} />
                  </button>
                </div>
              </footer>
            </>
          )}
        </section>
      )}
    </div>
  );
}
