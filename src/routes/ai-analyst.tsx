import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { Link } from "@tanstack/react-router";
import { useI18n } from "@/i18n/I18nProvider";
import {
  ACTIVE_DATASET_KEY,
  api,
  type AiStatus,
  type DatasetProfile,
  type WorkflowResponse,
} from "@/lib/api/endpoints";

export const Route = createFileRoute("/ai-analyst")({
  head: () => ({
    meta: [
      { title: "AI Analyst — The Analyst AI" },
      {
        name: "description",
        content: "AI Analyst in The Analyst AI, the AI data analysis workspace.",
      },
      { property: "og:title", content: "AI Analyst — The Analyst AI" },
      {
        property: "og:description",
        content: "AI Analyst in The Analyst AI, the AI data analysis workspace.",
      },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: Page,
});

function Page() {
  const { t, locale } = useI18n();
  const c = t.analystPage;
  const [dataset, setDataset] = useState<DatasetProfile | null>(null);
  const [question, setQuestion] = useState("");
  const [businessContext, setBusinessContext] = useState("");
  const [aiStatus, setAiStatus] = useState<AiStatus | null>(null);
  const [consent, setConsent] = useState(false);
  const [previousQuestions, setPreviousQuestions] = useState<string[]>([]);
  const [mode, setMode] = useState<"analyst" | "thinking">("analyst");
  const [objective, setObjective] = useState<"auto" | "overview" | "compare" | "trend">("auto");
  const [metric, setMetric] = useState("");
  const [group, setGroup] = useState("");
  const [date, setDate] = useState("");
  const [aggregation, setAggregation] = useState<"" | "count" | "sum" | "mean">("");
  const [answer, setAnswer] = useState<WorkflowResponse | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    api
      .getAiStatus()
      .then(setAiStatus)
      .catch(() => setAiStatus(null));
    const id = window.sessionStorage.getItem(ACTIVE_DATASET_KEY);
    if (!id) return;
    api
      .getDataset(id)
      .then((profile) => {
        setDataset(profile);
        setMetric("");
        setGroup("");
        setDate("");
      })
      .catch((cause) => setError(cause instanceof Error ? cause.message : c.failed));
  }, [c.failed]);
  const format = (value: number | null | undefined) =>
    value == null
      ? "—"
      : new Intl.NumberFormat(locale === "ar" ? "ar-EG" : "en-US", {
          maximumFractionDigits: 4,
        }).format(value);
  const run = async () => {
    if (!dataset || question.trim().length < 3) return;
    const steps: { tool: string; parameters: Record<string, unknown> }[] =
      objective === "auto"
        ? []
        : [
            { tool: "inspect_dataset", parameters: {} },
            { tool: "check_data_quality", parameters: {} },
          ];
    if (objective === "overview" && metric)
      steps.push({ tool: "describe_column", parameters: { column: metric } });
    if (objective === "compare" && metric && group && group !== metric && aggregation)
      steps.push({
        tool: "group_and_aggregate",
        parameters: { group_by: group, metric, operation: aggregation },
      });
    if (objective === "trend" && metric && date && aggregation)
      steps.push({
        tool: "analyze_trends",
        parameters: { date_column: date, metric, operation: aggregation, period: "month" },
      });
    setBusy(true);
    setError("");
    setAnswer(null);
    try {
      const response = await api.runWorkflow(dataset.id, {
        sheet: dataset.sheet,
        question: question.trim(),
        mode,
        language: locale,
        steps,
        metric: metric || null,
        group_by: group && group !== metric ? group : null,
        date_column: date || null,
        aggregation: aggregation || null,
        business_context: businessContext.trim() || null,
        previous_questions: previousQuestions,
        consent_external_ai: consent && aiStatus?.calls_enabled === true,
      });
      setAnswer(response);
      setPreviousQuestions((existing) => [...existing, question.trim().slice(0, 200)].slice(-3));
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : c.failed);
    } finally {
      setBusy(false);
    }
  };
  const fieldClass = "mt-1 w-full rounded-lg border border-input bg-background px-3 py-2 text-sm";
  return (
    <main className="mx-auto w-full max-w-5xl space-y-5 px-4 py-6 sm:px-6">
      <header>
        <h1 className="text-2xl font-semibold">{c.title}</h1>
        <p className="mt-1 text-sm text-muted-foreground">{c.intro}</p>
      </header>
      <p className="rounded-lg border border-border bg-muted/50 p-3 text-sm">
        {aiStatus?.calls_enabled
          ? c.providerReady.replace("{model}", aiStatus.model ?? "Gemini")
          : c.noProvider}
      </p>
      {!dataset && !error && (
        <p className="text-sm">
          {c.noDataset}{" "}
          <Link to="/datasets" className="font-medium underline">
            {c.openDataset}
          </Link>
        </p>
      )}
      {error && (
        <p role="alert" className="text-sm text-destructive">
          {error}
        </p>
      )}
      {dataset && (
        <>
          <p className="text-sm font-medium" dir="auto">
            {dataset.name}
          </p>
          <label className="block text-sm">
            {c.question}
            <textarea
              rows={3}
              maxLength={1000}
              className={fieldClass}
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              placeholder={c.questionHint}
            />
          </label>
          <label className="block text-sm">
            {c.businessContext}
            <input
              maxLength={500}
              className={fieldClass}
              value={businessContext}
              onChange={(event) => setBusinessContext(event.target.value)}
              placeholder={c.contextHint}
            />
          </label>
          {aiStatus?.calls_enabled && (
            <label className="flex items-start gap-2 rounded-lg border border-border p-3 text-sm">
              <input
                type="checkbox"
                checked={consent}
                onChange={(event) => setConsent(event.target.checked)}
                className="mt-1"
              />
              <span>{c.externalConsent}</span>
            </label>
          )}
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <label className="text-sm">
              {c.mode}
              <select
                className={fieldClass}
                value={mode}
                onChange={(event) => {
                  setMode(event.target.value as typeof mode);
                  setAnswer(null);
                }}
              >
                <option value="analyst">{c.analystMode}</option>
                <option value="thinking">{c.thinkingMode}</option>
              </select>
            </label>
            <label className="text-sm">
              {c.objective}
              <select
                className={fieldClass}
                value={objective}
                onChange={(event) => {
                  setObjective(event.target.value as typeof objective);
                  setAnswer(null);
                }}
              >
                <option value="auto">{c.auto}</option>
                <option value="overview">{c.overview}</option>
                <option value="compare" disabled={!metric || !group}>
                  {c.compare}
                </option>
                <option value="trend" disabled={!metric || !date}>
                  {c.trend}
                </option>
              </select>
            </label>
            <label className="text-sm">
              {c.metric}
              <select
                className={fieldClass}
                value={metric}
                onChange={(event) => {
                  setMetric(event.target.value);
                  setAnswer(null);
                }}
              >
                <option value="">{c.none}</option>
                {dataset.columns
                  .filter((x) => x.type === "number")
                  .map((x) => (
                    <option key={x.name}>{x.name}</option>
                  ))}
              </select>
            </label>
            <label className="text-sm">
              {c.aggregation}
              <select
                className={fieldClass}
                value={aggregation}
                onChange={(event) => {
                  setAggregation(event.target.value as typeof aggregation);
                  setAnswer(null);
                }}
              >
                <option value="">{c.none}</option>
                <option value="count">{c.rowCount}</option>
                <option value="sum">{c.sumValues}</option>
                <option value="mean">{c.meanValues}</option>
              </select>
            </label>
            {(objective === "compare" || objective === "auto") && (
              <label className="text-sm">
                {c.group}
                <select
                  className={fieldClass}
                  value={group}
                  onChange={(event) => {
                    setGroup(event.target.value);
                    setAnswer(null);
                  }}
                >
                  <option value="">{c.none}</option>
                  {dataset.columns
                    .filter((x) => x.name !== metric)
                    .map((x) => (
                      <option key={x.name}>{x.name}</option>
                    ))}
                </select>
              </label>
            )}
            {(objective === "trend" || objective === "auto") && (
              <label className="text-sm">
                {c.date}
                <select
                  className={fieldClass}
                  value={date}
                  onChange={(event) => {
                    setDate(event.target.value);
                    setAnswer(null);
                  }}
                >
                  <option value="">{c.none}</option>
                  {dataset.columns
                    .filter((x) => x.type === "date")
                    .map((x) => (
                      <option key={x.name}>{x.name}</option>
                    ))}
                </select>
              </label>
            )}
          </div>
          <button
            type="button"
            disabled={
              busy ||
              question.trim().length < 3 ||
              (objective === "compare" &&
                (!metric || !group || group === metric || !aggregation)) ||
              (objective === "trend" && (!metric || !date || !aggregation))
            }
            onClick={() => void run()}
            className="min-h-10 rounded-lg bg-primary px-4 text-sm font-medium text-primary-foreground disabled:opacity-40"
          >
            {busy ? c.running : c.run}
          </button>
        </>
      )}
      {answer && (
        <section aria-live="polite" className="space-y-4">
          {answer.ai_status === "failed" && (
            <p
              role="alert"
              className="rounded-lg border border-destructive/30 p-3 text-sm text-destructive"
            >
              {c.aiFailed}
            </p>
          )}
          {answer.ai_status === "responded" && (
            <p className="text-sm font-medium">{c.aiResponded}</p>
          )}
          {answer.clarification_codes.length > 0 && (
            <div className="rounded-lg border border-primary/30 p-4">
              <h2 className="font-semibold">{c.clarify}</h2>
              <ul className="mt-2 list-inside list-disc text-sm">
                {answer.clarification_codes.map((code, index) => (
                  <li key={`${code}-${index}`}>
                    {c.clarifications[code as keyof typeof c.clarifications] ??
                      answer.clarification_questions[index]}
                  </li>
                ))}
              </ul>
            </div>
          )}
          <h2 className="font-semibold">{c.evidence}</h2>
          <p className="text-xs text-muted-foreground">
            {c.steps}: {answer.plan.map((x) => x.tool).join(" → ")}
          </p>
          {answer.evidence.map((item) => (
            <article key={item.tool} className="rounded-lg border border-border p-4">
              <h3 className="font-medium">
                {c.tools[item.tool as keyof typeof c.tools] ?? item.tool}
              </h3>
              <p className="mt-1 text-xs text-muted-foreground">
                {c.rows}: {format(item.provenance.filtered_rows)} /{" "}
                {format(item.provenance.source_rows)}
              </p>
              {item.result.missing_by_column && (
                <p className="mt-2 text-sm">
                  {c.missing}:{" "}
                  {Object.entries(item.result.missing_by_column)
                    .filter(([, n]) => n > 0)
                    .map(([name, n]) => `${name}: ${format(n)}`)
                    .join(" · ") || c.none}
                </p>
              )}
              {item.result.non_missing != null && (
                <p className="mt-2 text-sm">
                  {c.count}: {format(item.result.non_missing)} · {c.total}:{" "}
                  {format(item.result.sum)} · {c.average}: {format(item.result.mean)}
                </p>
              )}
              {item.result.groups && (
                <ul className="mt-2 space-y-1 text-sm">
                  {item.result.groups.slice(0, 10).map((x) => (
                    <li key={x.group}>
                      <span dir="auto">{x.group}</span>: {format(x.value)}
                    </li>
                  ))}
                </ul>
              )}
              {item.result.periods && (
                <ul className="mt-2 space-y-1 text-sm">
                  {item.result.periods.map((x) => (
                    <li key={x.period}>
                      {x.period}: {format(x.value)} · {c.growth}:{" "}
                      {x.growth_percent == null ? "—" : `${format(x.growth_percent)}%`}
                    </li>
                  ))}
                </ul>
              )}
              {item.result.bins && (
                <ul className="mt-2 space-y-1 text-sm">
                  {item.result.bins.map((bin, index) => (
                    <li key={index}>
                      {format(bin.lower)}–{format(bin.upper)}: {format(bin.count)}
                    </li>
                  ))}
                </ul>
              )}
              {item.result.pearson_r != null && (
                <p className="mt-2 text-sm">
                  {t.advanced.correlation}: {format(item.result.pearson_r)}
                </p>
              )}
              {item.result.outlier_count != null && (
                <p className="mt-2 text-sm">
                  {t.advanced.outlierCount}: {format(item.result.outlier_count)}
                </p>
              )}
              {item.result.total_difference != null && (
                <p className="mt-2 text-sm">
                  {t.advanced.totalDifference}: {format(item.result.total_difference)}
                </p>
              )}
              {item.result.findings && (
                <ul className="mt-2 space-y-1 text-sm">
                  {item.result.findings.map((finding, index) => (
                    <li key={index}>
                      <span dir="auto">{finding.column ?? finding.kind}</span>:{" "}
                      {format(finding.count)}
                    </li>
                  ))}
                </ul>
              )}
            </article>
          ))}
          {mode === "thinking" && (
            <div className="rounded-lg border border-border p-4">
              <h3 className="font-medium">{c.thinkNext}</h3>
              <ul className="mt-2 list-inside list-disc text-sm">
                <li>{c.decisionQuestion}</li>
                <li>{c.definitionQuestion}</li>
              </ul>
            </div>
          )}
          {answer.interpretation && answer.interpretation.length > 0 && (
            <div className="space-y-2">
              <h3 className="font-medium">{c.aiInterpretation}</h3>
              {answer.interpretation.map((item, index) => (
                <article key={index} className="rounded-lg border border-border p-3 text-sm">
                  <p className="font-medium">{c.interpretationKinds[item.kind]}</p>
                  <p dir="auto" className="mt-1">
                    {item.text}
                  </p>
                  <p className="mt-1 text-xs text-muted-foreground">
                    {c.evidenceIds}: {item.evidence_ids.join(", ")}
                  </p>
                </article>
              ))}
            </div>
          )}
          {answer.knowledge.length > 0 && (
            <div>
              <h3 className="font-medium">{c.guidance}</h3>
              <p className="text-xs text-muted-foreground">{c.guidanceLanguage}</p>
              <ul className="mt-2 space-y-2">
                {answer.knowledge.map((item) => (
                  <li key={item.id} className="rounded-lg border border-border p-3 text-sm">
                    <p dir="auto">{item.guidance}</p>
                    {item.source.startsWith("https://") && (
                      <a
                        href={item.source}
                        target="_blank"
                        rel="noreferrer"
                        className="mt-1 inline-block text-xs underline"
                      >
                        {c.source}
                      </a>
                    )}
                  </li>
                ))}
              </ul>
            </div>
          )}
          {answer.interpretation === null && (
            <p className="text-xs text-muted-foreground">{c.noInterpretation}</p>
          )}
          {answer.limitations.map((limitation) => (
            <p key={limitation} className="text-xs text-muted-foreground" dir="auto">
              {limitation}
            </p>
          ))}
        </section>
      )}
    </main>
  );
}
