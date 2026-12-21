"use client";
import { useEffect, useRef, useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  FileText,
  LoaderCircle,
  RefreshCw,
  Trash2,
  UploadCloud,
} from "lucide-react";
import { useLanguage } from "@/lib/i18n";
import { useSession } from "@/lib/session";
import { demoMode } from "@/lib/api";
import {
  documentErrorKey,
  hasPending,
  listDocuments,
  maxPdfMb,
  reindexDocument,
  removeDocument,
  uploadDocument,
  validatePdf,
  type DocumentStatus,
  type RagDocument,
} from "@/lib/documents";
import type { MessageKey } from "@/lib/translations";
import { Button, PageHeading, StatePanel } from "./ui";

const statusLabel: Record<DocumentStatus, MessageKey> = {
  INDEXANDO: "docIndexing",
  INDEXADO: "docIndexed",
  SEM_TEXTO: "docNoText",
  FALHOU: "docFailed",
};
const POLL_MS = 4000;

export function DocumentsWorkspace() {
  const { t, locale } = useLanguage();
  const { session } = useSession();
  const token = session?.token ?? "";
  const fileInput = useRef<HTMLInputElement>(null);
  const [docs, setDocs] = useState<RagDocument[] | null>(null);
  const [loadError, setLoadError] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<MessageKey | null>(null);
  const [error, setError] = useState<MessageKey | null>(null);
  const [confirmId, setConfirmId] = useState<number | null>(null);

  const [tick, setTick] = useState(0);
  const refresh = () => setTick((value) => value + 1);

  useEffect(() => {
    if (demoMode) return;
    const controller = new AbortController();
    listDocuments(token, controller.signal)
      .then((data) => {
        if (controller.signal.aborted) return;
        setDocs(data);
        setLoadError(false);
      })
      .catch(() => {
        if (!controller.signal.aborted) setLoadError(true);
      });
    return () => controller.abort();
  }, [token, tick]);

  // Enquanto algum documento está sendo indexado, consulta o andamento.
  useEffect(() => {
    if (demoMode || !docs || !hasPending(docs)) return;
    const timer = setTimeout(() => setTick((value) => value + 1), POLL_MS);
    return () => clearTimeout(timer);
  }, [docs]);

  function choose(next: File | null) {
    setFile(null);
    setError(null);
    setNotice(null);
    if (!next) return;
    const invalid = validatePdf(next);
    if (invalid) {
      setError(invalid);
      if (fileInput.current) fileInput.current.value = "";
      return;
    }
    setFile(next);
  }
  async function act(action: () => Promise<MessageKey | null>) {
    if (busy) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      setNotice(await action());
    } catch (err) {
      setError(documentErrorKey(err));
    } finally {
      setBusy(false);
      refresh();
    }
  }
  const send = () =>
    act(async () => {
      const result = await uploadDocument(file!, token);
      setFile(null);
      if (fileInput.current) fileInput.current.value = "";
      return result.acao === "inalterado"
        ? "docUnchanged"
        : result.acao === "atualizado"
          ? "docNewVersion"
          : "docSent";
    });
  const reindex = (doc: RagDocument) =>
    act(async () => {
      await reindexDocument(doc.id, token);
      return "docReindexStarted";
    });
  const remove = (doc: RagDocument) =>
    act(async () => {
      setConfirmId(null);
      await removeDocument(doc.id, token);
      return "docRemoved";
    });

  const date = (value: string) =>
    new Intl.DateTimeFormat(locale, {
      dateStyle: "short",
      timeStyle: "short",
      timeZone: "America/Sao_Paulo",
    }).format(new Date(value));
  const size = (bytes: number | null) =>
    bytes === null
      ? "—"
      : `${new Intl.NumberFormat(locale, { maximumFractionDigits: 1 }).format(bytes / 1048576)} MB`;

  return (
    <div className="import-workspace">
      <PageHeading
        eyebrow="administration"
        title="documentsTitle"
        description="documentsDescription"
      />
      {demoMode ? (
        <StatePanel state="empty" title="docDemoTitle" description="docDemoDescription" />
      ) : (
        <>
          <section className="panel import-card">
            <div className="import-card-heading">
              <span className="metric-icon">
                <UploadCloud size={20} />
              </span>
              <h2>{t("docUpload")}</h2>
            </div>
            <div className="drop-zone">
              <FileText size={30} aria-hidden />
              <p>
                {t("docUploadHint")} ({maxPdfMb} MB)
              </p>
              <input
                ref={fileInput}
                type="file"
                accept=".pdf,application/pdf"
                aria-label={t("docChoose")}
                onChange={(event) => choose(event.target.files?.[0] ?? null)}
                disabled={busy}
              />
              {file && (
                <p className="selected-file">
                  <strong>{t("fileSelected")}</strong> {file.name}
                </p>
              )}
            </div>
            <p className="import-note">{t("docPrivacy")}</p>
            <Button disabled={!file || busy} onClick={send}>
              <UploadCloud size={17} />
              {t(busy ? "importRunning" : "docSend")}
            </Button>
          </section>
          {error && (
            <div className="form-error" role="alert">
              <AlertCircle size={18} />
              {t(error)}
            </div>
          )}
          {notice && (
            <p className="import-progress" role="status">
              <CheckCircle2 size={17} aria-hidden /> {t(notice)}
            </p>
          )}
          <section className="panel import-history">
            <header className="records-header">
              <h2>{t("docList")}</h2>
              <Button className="secondary" onClick={refresh} disabled={busy}>
                <RefreshCw size={16} />
                {t("refresh")}
              </Button>
            </header>
            {loadError ? (
              <StatePanel state="error" action={<Button onClick={refresh}>{t("retry")}</Button>} />
            ) : docs === null ? (
              <StatePanel state="loading" />
            ) : docs.length === 0 ? (
              <p className="import-empty">{t("docEmpty")}</p>
            ) : (
              <div className="table-scroll" tabIndex={0} role="region" aria-label={t("docList")}>
                <table className="procurement-table">
                  <thead>
                    <tr>
                      <th>{t("docName")}</th>
                      <th>{t("status")}</th>
                      <th>{t("docVersion")}</th>
                      <th>{t("docPages")}</th>
                      <th>{t("docChunks")}</th>
                      <th>{t("docSize")}</th>
                      <th>{t("docUpdatedAt")}</th>
                      <th>{t("docActions")}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {docs.map((doc) => (
                      <tr key={doc.id}>
                        <td title={doc.nome}>
                          {doc.nome}
                          {doc.mensagem && <small className="doc-message">{doc.mensagem}</small>}
                        </td>
                        <td>
                          <span
                            className={`status-chip ${
                              doc.status === "FALHOU" || doc.status === "SEM_TEXTO"
                                ? "status-alert"
                                : "status-active"
                            }`}
                          >
                            {doc.status === "INDEXANDO" && (
                              <LoaderCircle size={13} className="spin" aria-hidden />
                            )}{" "}
                            {t(statusLabel[doc.status])}
                          </span>
                        </td>
                        <td>{doc.versao}</td>
                        <td>{doc.paginas ?? "—"}</td>
                        <td>{doc.trechos}</td>
                        <td>{size(doc.tamanho_bytes)}</td>
                        <td>{date(doc.atualizado_em)}</td>
                        <td className="doc-actions">
                          {confirmId === doc.id ? (
                            <>
                              <Button
                                className="danger"
                                disabled={busy}
                                onClick={() => void remove(doc)}
                              >
                                {t("docConfirmRemove")}
                              </Button>
                              <Button className="secondary" onClick={() => setConfirmId(null)}>
                                {t("docCancel")}
                              </Button>
                            </>
                          ) : (
                            <>
                              <button
                                className="icon-button"
                                disabled={busy || doc.status === "INDEXANDO" || doc.trechos === 0}
                                onClick={() => void reindex(doc)}
                                aria-label={`${t("docReindex")}: ${doc.nome}`}
                                title={t("docReindex")}
                              >
                                <RefreshCw size={16} />
                              </button>
                              <button
                                className="icon-button"
                                disabled={busy}
                                onClick={() => setConfirmId(doc.id)}
                                aria-label={`${t("docRemove")}: ${doc.nome}`}
                                title={t("docRemove")}
                              >
                                <Trash2 size={16} />
                              </button>
                            </>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}
