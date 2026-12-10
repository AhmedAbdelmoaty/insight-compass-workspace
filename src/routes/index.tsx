import { useEffect, useRef, useState, type DragEvent } from "react";
import { createFileRoute } from "@tanstack/react-router";
import { FileSpreadsheet, History, Plus, LayoutDashboard, MessageSquare } from "lucide-react";
import { ChatComposer } from "@/components/workspace/ChatComposer";
import { AnalysisResult } from "@/components/workspace/AnalysisResult";
import { useI18n } from "@/i18n/I18nProvider";
import {
  ACTIVE_DATASET_KEY,
  api,
  type AiStatus,
  type DatasetProfile,
  type ToolResult,
  type WorkflowResponse,
} from "@/lib/api/endpoints";

export const Route = createFileRoute("/")({
  head: () => ({
    meta: [
      { title: "The Analyst AI — Data analysis conversation" },
      {
        name: "description",
        content: "Ask questions about CSV and Excel data with traceable analysis.",
      },
    ],
  }),
  component: ConversationPage,
});

type Message = {
  id: string;
  role: "user" | "assistant";
  text: string;
  profile?: DatasetProfile;
  analysis?: WorkflowResponse;
  cleaning?: ToolResult;
  cleaningParameters?: { drop_duplicates: boolean; drop_missing_in: string[] };
};
type Thread = { id: string; title: string; dataset: DatasetProfile | null; messages: Message[] };
const STORAGE_KEY = "analyst-ai-conversations-v1";
const initialThread: Thread = { id: "initial", title: "New analysis", dataset: null, messages: [] };
const makeId = () => crypto.randomUUID();

function ConversationPage() {
  const { t, locale } = useI18n();
  const c = t.chat;
  const [threads, setThreads] = useState<Thread[]>([initialThread]);
  const [activeId, setActiveId] = useState(initialThread.id);
  const [hydrated, setHydrated] = useState(false);
  const [status, setStatus] = useState<AiStatus | null>(null);
  const [consentedDataset, setConsentedDataset] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [dragging, setDragging] = useState(false);
  const [showHistory, setShowHistory] = useState(false);
  const [workspaceView, setWorkspaceView] = useState<"chat" | "dashboard">("chat");
  const endRef = useRef<HTMLDivElement>(null);
  const active = threads.find((thread) => thread.id === activeId) ?? threads[0] ?? initialThread;

  const latestAnalysis = [...active.messages].reverse().find((message) => message.analysis);
  const dashboardAnalysis = latestAnalysis?.analysis;

  useEffect(() => {
    try {
      const stored = JSON.parse(window.sessionStorage.getItem(STORAGE_KEY) ?? "null");
      if (Array.isArray(stored?.threads) && stored.threads.length && stored.threads.length <= 10) {
        setThreads(stored.threads);
        setActiveId(
          stored.threads.some((thread: Thread) => thread.id === stored.activeId)
            ? stored.activeId
            : stored.threads[0].id,
        );
      }
    } catch {
      /* A corrupt session starts a new conversation. */
    }
    setHydrated(true);
    api
      .getAiStatus()
      .then(setStatus)
      .catch(() => setStatus(null));
  }, []);
  useEffect(() => {
    if (!hydrated) return;
    try {
      window.sessionStorage.setItem(
        STORAGE_KEY,
        JSON.stringify({ threads: threads.slice(0, 10), activeId }),
      );
    } catch {
      /* In-memory history still works. */
    }
  }, [threads, activeId, hydrated]);
  useEffect(() => {
    endRef.current?.scrollIntoView({ block: "end" });
  }, [active?.messages.length, busy]);

  const addMessage = (threadId: string, message: Omit<Message, "id">) => {
    setThreads((current) =>
      current.map((thread) =>
        thread.id === threadId
          ? { ...thread, messages: [...thread.messages, { id: makeId(), ...message }].slice(-20) }
          : thread,
      ),
    );
  };
  const newAnalysis = () => {
    const id = makeId();
    setThreads((current) =>
      [{ id, title: c.newAnalysis, dataset: null, messages: [] }, ...current].slice(0, 10),
    );
    setActiveId(id);
    setWorkspaceView("chat");
    setError("");
    setShowHistory(false);
  };
  const upload = async (file: File) => {
    if (busy) return;
    if (!/\.(csv|xlsx)$/i.test(file.name) || file.size > 10 * 1024 * 1024) {
      setError(t.upload.invalid);
      return;
    }
    setBusy(true);
    setError("");
    const threadId = active.id;
    try {
      const profile = await api.uploadDataset(file);
      window.sessionStorage.setItem(ACTIVE_DATASET_KEY, profile.id);
      setThreads((current) =>
        current.map((thread) =>
          thread.id === threadId ? { ...thread, dataset: profile, title: file.name, messages: [] } : thread,
        ),
      );
      setWorkspaceView("chat");
      addMessage(threadId, { role: "assistant", text: c.fileReady, profile });
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : c.uploadFailed);
    } finally {
      setBusy(false);
    }
  };
  const send = async (question: string) => {
    if (busy) return;
    const thread = active;
    const consent = thread.dataset?.id === consentedDataset && status?.calls_enabled === true;
    const threadId = thread.id;
    addMessage(threadId, { role: "user", text: question });
    if (!thread.dataset) {
      addMessage(threadId, { role: "assistant", text: c.attachFirst });
      return;
    }
    setBusy(true);
    setError("");
    try {
      const response = await api.runWorkflow(thread.dataset.id, {
        sheet: thread.dataset.sheet,
        question,
        mode: "analyst",
        language: locale,
        steps: [],
        previous_questions: thread.messages
          .filter((message) => message.role === "user")
          .slice(-3)
          .map((message) => message.text.slice(0, 200)),
        consent_external_ai: consent,
        share_column_names: consent,
      });
      addMessage(threadId, { role: "assistant", text: "", analysis: response });
      setThreads((current) =>
        current.map((item) =>
          item.id === threadId && item.title === c.newAnalysis
            ? { ...item, title: question.slice(0, 45) }
            : item,
        ),
      );
    } catch (cause) {
      addMessage(threadId, { role: "assistant", text: c.analysisFailed });
      setError(cause instanceof Error ? cause.message : c.analysisFailed);
    } finally {
      setBusy(false);
    }
  };
  const previewCleaning = async (
    threadId: string,
    dataset: DatasetProfile,
    dropMissing: boolean,
  ) => {
    setBusy(true);
    setError("");
    try {
      const numericMissing = dataset.columns.filter(
        (column) => column.type === "number" && column.missing_count > 0,
      );
      const parameters = {
        drop_duplicates: true,
        drop_missing_in:
          dropMissing && numericMissing.length === 1 ? [numericMissing[0]!.name] : [],
      };
      const preview = await api.runTool(dataset.id, dataset.sheet, "clean_dataset", parameters);
      addMessage(threadId, {
        role: "assistant",
        text: parameters.drop_missing_in.length ? c.cleanPreviewMissing : c.cleanPreview,
        cleaning: preview,
        cleaningParameters: parameters,
      });
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : c.analysisFailed);
    } finally {
      setBusy(false);
    }
  };
  const downloadCleaned = async (
    dataset: DatasetProfile,
    preview: ToolResult,
    parameters: { drop_duplicates: boolean; drop_missing_in: string[] },
  ) => {
    const rows = preview.result.rows_after;
    if (
      rows == null ||
      !window.confirm(
        (parameters.drop_missing_in.length ? c.cleanConfirmMissing : c.cleanConfirm).replace(
          "{count}",
          String(preview.result.removed_rows ?? 0),
        ),
      )
    )
      return;
    setBusy(true);
    setError("");
    try {
      const blob = await api.exportCleaned(dataset.id, {
        sheet: dataset.sheet,
        parameters,
        expected_rows_after: rows,
        confirm: true,
        reason: parameters.drop_missing_in.length
          ? "User confirmed exclusion of rows with a missing measure and exact duplicates"
          : "User confirmed exact duplicate removal",
      });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = "analyst-cleaned.xlsx";
      link.click();
      window.setTimeout(() => URL.revokeObjectURL(url), 60_000);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : c.analysisFailed);
    } finally {
      setBusy(false);
    }
  };
  const onDrop = (event: DragEvent<HTMLElement>) => {
    event.preventDefault();
    setDragging(false);
    const file = event.dataTransfer.files[0];
    if (file) void upload(file);
  };

  return (
    <div
      className="relative flex h-[calc(100dvh-4rem)] min-h-[430px] overflow-hidden"
      onDragOver={(event) => {
        if (event.dataTransfer.types.includes("Files")) {
          event.preventDefault();
          setDragging(true);
        }
      }}
      onDragLeave={(event) => {
        if (!event.currentTarget.contains(event.relatedTarget as Node)) setDragging(false);
      }}
      onDrop={onDrop}
    >
      <aside
        className={`${showHistory ? "flex" : "hidden"} absolute inset-0 z-20 flex-col border-e border-border bg-card p-3 md:static md:inset-auto md:flex md:w-60 md:shrink-0`}
      >
        <button
          type="button"
          onClick={newAnalysis}
          className="flex min-h-10 items-center gap-2 rounded-lg border border-border px-3 text-sm font-medium hover:bg-muted"
        >
          <Plus className="size-4" />
          {c.newAnalysis}
        </button>
        <h2 className="mt-6 px-2 text-xs font-medium text-muted-foreground">{c.history}</h2>
        <div className="mt-2 flex-1 space-y-1 overflow-y-auto">
          {threads.map((thread) => (
            <button
              key={thread.id}
              type="button"
              onClick={() => {
                setActiveId(thread.id);
                setShowHistory(false);
                setError("");
              }}
              className={`w-full truncate rounded-lg px-3 py-2 text-start text-sm ${thread.id === activeId ? "bg-primary/10 font-medium text-primary" : "hover:bg-muted"}`}
              title={thread.title}
            >
              {thread.title}
            </button>
          ))}
        </div>
        <p className="px-2 py-2 text-xs text-muted-foreground">{c.sessionNote}</p>
      </aside>
      <section className="flex min-w-0 flex-1 flex-col" aria-label={c.conversation}>
        <div className="flex h-12 shrink-0 items-center gap-2 border-b border-border px-4 text-sm">
          <button
            type="button"
            onClick={() => setShowHistory((value) => !value)}
            className="rounded-md p-2 hover:bg-muted md:hidden"
            aria-label={c.history}
          >
            <History className="size-4" />
          </button>
          <span className="truncate font-medium">{active.title}</span>
          {active.dataset && (
            <span className="ms-auto flex max-w-[45%] items-center gap-1 truncate text-xs text-muted-foreground">
              <FileSpreadsheet className="size-4 shrink-0" />
              <span className="truncate" dir="auto">
                {active.dataset.name}
              </span>
            </span>
          )}
          <button
            type="button"
            onClick={newAnalysis}
            className="ms-auto rounded-md p-2 hover:bg-muted md:hidden"
            aria-label={c.newAnalysis}
          >
            <Plus className="size-4" />
          </button>
        </div>
        {active.dataset && (
          <nav className="flex shrink-0 flex-wrap items-center gap-2 border-b border-border px-4 py-2" aria-label={locale === "ar" ? "مساحة التحليل" : "Analysis workspace"}>
            <button type="button" onClick={() => setWorkspaceView("chat")} aria-pressed={workspaceView === "chat"} className={`flex items-center gap-2 rounded-lg px-3 py-2 text-sm ${workspaceView === "chat" ? "bg-primary/10 text-primary font-medium" : "hover:bg-muted"}`}>
              <MessageSquare className="size-4" />{locale === "ar" ? "المساعد الذكي" : "AI Assistant"}
            </button>
            <button type="button" onClick={() => setWorkspaceView("dashboard")} aria-pressed={workspaceView === "dashboard"} className={`flex items-center gap-2 rounded-lg px-3 py-2 text-sm ${workspaceView === "dashboard" ? "bg-primary/10 text-primary font-medium" : "hover:bg-muted"}`}>
              <LayoutDashboard className="size-4" />{locale === "ar" ? "لوحة التحليل" : "Dashboard"}
            </button>
          </nav>
        )}
        {workspaceView === "dashboard" && active.dataset ? (
          <div className="flex-1 overflow-y-auto bg-muted/20 p-4 sm:p-6">
            <div className="mx-auto max-w-[1600px] space-y-5">
              <header className="flex flex-wrap items-center justify-between gap-3">
                <div><h1 className="text-2xl font-semibold">{locale === "ar" ? "لوحة التحليل" : "Analysis dashboard"}</h1><p className="text-sm text-muted-foreground" dir="auto">{active.dataset.name}</p></div>
                <button type="button" disabled={busy} onClick={() => void send(locale === "ar" ? "أنشئ لوحة تحليل شاملة للبيانات مع أهم المؤشرات والاستنتاجات" : "Create a comprehensive dashboard with relevant KPIs, charts and insights")} className="rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground disabled:opacity-50">{locale === "ar" ? "إنشاء تحليل" : "Generate analysis"}</button>
              </header>
              {busy && <p role="status" className="text-sm text-muted-foreground">{c.working}</p>}
              {dashboardAnalysis ? <AnalysisResult key={latestAnalysis?.id} analysis={dashboardAnalysis} dashboard /> : <p className="rounded-xl border border-border bg-card p-6 text-sm text-muted-foreground">{locale === "ar" ? "أنشئ تحليلًا لعرض النتائج هنا." : "Generate an analysis to view results here."}</p>}
            </div>
          </div>
        ) : (
        <div className="flex-1 overflow-y-auto px-3 py-5 sm:px-6">
          <div className="mx-auto max-w-3xl space-y-5">
            {active.messages.length === 0 && (
              <div className="space-y-5 py-8 sm:py-14">
                <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">{c.welcome}</h1>
                <p className="max-w-xl text-sm text-muted-foreground">{c.welcomeNote}</p>
                <div className="flex flex-wrap gap-2">
                  {c.prompts.map((prompt) => (
                    <button
                      type="button"
                      key={prompt}
                      onClick={() => void send(prompt)}
                      className="rounded-lg border border-border px-3 py-2 text-start text-sm hover:border-primary/40 hover:bg-muted"
                    >
                      {prompt}
                    </button>
                  ))}
                </div>
              </div>
            )}
            {active.messages.map((message) => (
              <div
                key={message.id}
                className={
                  message.role === "user"
                    ? "ms-auto w-fit max-w-[90%] rounded-2xl bg-primary px-4 py-3 text-sm text-primary-foreground"
                    : "max-w-3xl space-y-3 border-s-2 border-border ps-4"
                }
              >
                <p dir="auto" className="whitespace-pre-wrap text-sm">
                  {message.text}
                </p>
                {message.profile && (
                  <div className="space-y-2 text-sm">
                    <p>
                      {message.profile.row_count} {c.rows} · {message.profile.column_count}{" "}
                      {c.columns} · {message.profile.missing_cells} {c.missing} ·{" "}
                      {message.profile.duplicate_rows} {c.duplicates}
                    </p>
                    <p>
                      {c.headerRow}: {message.profile.structure?.header_row ?? 1}.{" "}
                      {message.profile.structure?.skipped_leading_rows
                        ? c.skippedRows.replace(
                            "{count}",
                            String(message.profile.structure.skipped_leading_rows),
                          )
                        : ""}
                    </p>
                    <p className="text-muted-foreground" dir="auto">
                      {message.profile.columns.map((column) => column.name).join(" · ")}
                    </p>
                    <button
                      type="button"
                      onClick={() => void send(c.prompts[0])}
                      className="rounded-lg border border-primary px-3 py-2 font-medium text-primary hover:bg-primary/5"
                    >
                      {c.prompts[0]}
                    </button>
                  </div>
                )}
                {message.analysis && (
                  <>
                    <AnalysisResult analysis={message.analysis} />
                    {active.dataset &&
                      ((message.analysis.evidence.find((item) => item.tool === "check_data_quality")
                        ?.result.duplicate_rows ?? 0) > 0 ||
                        active.dataset.columns.some(
                          (column) => column.type === "number" && column.missing_count > 0,
                        )) && (
                        <div className="flex flex-wrap gap-2">
                          <button
                            type="button"
                            disabled={busy}
                            onClick={() => void previewCleaning(active.id, active.dataset!, false)}
                            className="rounded-lg border border-primary px-3 py-2 text-sm font-medium text-primary disabled:opacity-40"
                          >
                            {c.previewCleaning}
                          </button>
                          {active.dataset.columns.filter(
                            (column) => column.type === "number" && column.missing_count > 0,
                          ).length === 1 && (
                            <button
                              type="button"
                              disabled={busy}
                              onClick={() => void previewCleaning(active.id, active.dataset!, true)}
                              className="rounded-lg border border-border px-3 py-2 text-sm disabled:opacity-40"
                            >
                              {c.previewMissingCleaning}
                            </button>
                          )}
                        </div>
                      )}
                  </>
                )}
                {message.cleaning && (
                  <div className="space-y-2 text-sm">
                    <p>
                      {c.cleanImpact
                        .replace("{before}", String(message.cleaning.result.rows_before ?? 0))
                        .replace("{after}", String(message.cleaning.result.rows_after ?? 0))}
                    </p>
                    {active.dataset && (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() =>
                          void downloadCleaned(
                            active.dataset!,
                            message.cleaning!,
                            message.cleaningParameters ?? {
                              drop_duplicates: true,
                              drop_missing_in: [],
                            },
                          )
                        }
                        className="rounded-lg border border-primary px-3 py-2 font-medium text-primary disabled:opacity-40"
                      >
                        {c.downloadCleaned}
                      </button>
                    )}
                  </div>
                )}
              </div>
            ))}
            {busy && (
              <p role="status" className="text-sm text-muted-foreground">
                {c.working}
              </p>
            )}
            <div ref={endRef} />
          </div>
        </div>
        )}
        <div className="shrink-0 border-t border-border bg-background px-3 py-3 sm:px-6">
          <div className="mx-auto max-w-3xl space-y-2">
            {status?.calls_enabled && active.dataset && (
              <label className="flex items-start gap-2 text-xs text-muted-foreground">
                <input
                  type="checkbox"
                  checked={active.dataset.id === consentedDataset}
                  onChange={(event) =>
                    setConsentedDataset(event.target.checked ? (active.dataset?.id ?? null) : null)
                  }
                />
                {c.consent}
              </label>
            )}
            <ChatComposer
              onSubmit={(message) => void send(message)}
              onFileSelected={(file) => void upload(file)}
              busy={busy}
            />
            {error && (
              <p role="alert" className="text-xs text-destructive">
                {error}
              </p>
            )}
          </div>
        </div>
      </section>
      {dragging && (
        <div className="pointer-events-none absolute inset-3 z-30 grid place-items-center rounded-xl border-2 border-dashed border-primary bg-background/90 text-sm font-medium text-primary">
          {c.dropFile}
        </div>
      )}
    </div>
  );
}
