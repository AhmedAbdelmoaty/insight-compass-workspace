import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { Link } from "@tanstack/react-router";
import { useI18n } from "@/i18n/I18nProvider";
import {
  ACTIVE_DATASET_KEY,
  api,
  type DatasetProfile,
  type InsightResponse,
} from "@/lib/api/endpoints";

export const Route = createFileRoute("/insights")({
  head: () => ({
    meta: [
      { title: "Insights — The Analyst AI" },
      {
        name: "description",
        content: "Insights in The Analyst AI, the AI data analysis workspace.",
      },
      { property: "og:title", content: "Insights — The Analyst AI" },
      {
        property: "og:description",
        content: "Insights in The Analyst AI, the AI data analysis workspace.",
      },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: Page,
});

function Page() {
  const { t, locale } = useI18n();
  const copy = t.insightsPage;
  const [dataset, setDataset] = useState<DatasetProfile | null>(null);
  const [metric, setMetric] = useState("");
  const [group, setGroup] = useState("");
  const [date, setDate] = useState("");
  const [results, setResults] = useState<InsightResponse | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  useEffect(() => {
    const id = window.sessionStorage.getItem(ACTIVE_DATASET_KEY);
    if (!id) return;
    api
      .getDataset(id)
      .then((profile) => {
        setDataset(profile);
        setMetric(profile.columns.find((column) => column.type === "number")?.name ?? "");
        setGroup(profile.columns.find((column) => column.type === "text")?.name ?? "");
        setDate(profile.columns.find((column) => column.type === "date")?.name ?? "");
      })
      .catch((cause) => setError(cause instanceof Error ? cause.message : copy.failed));
  }, [copy.failed]);
  const format = (value: string | number | null | undefined) =>
    typeof value === "number"
      ? new Intl.NumberFormat(locale === "ar" ? "ar-EG" : "en-US", {
          maximumFractionDigits: 4,
        }).format(value)
      : (value ?? "—");
  const run = async () => {
    if (!dataset) return;
    setLoading(true);
    setError("");
    try {
      setResults(
        await api.discoverInsights(dataset.id, {
          sheet: dataset.sheet,
          metric: metric || undefined,
          group_by: group && group !== metric ? group : undefined,
          date_column: date || undefined,
        }),
      );
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : copy.failed);
    } finally {
      setLoading(false);
    }
  };
  const selectClass = "mt-1 w-full rounded-lg border border-input bg-background px-3 py-2 text-sm";
  return (
    <main className="mx-auto w-full max-w-5xl space-y-5 px-4 py-6 sm:px-6">
      <header>
        <h1 className="text-2xl font-semibold">{copy.title}</h1>
        <p className="mt-1 text-sm text-muted-foreground">{copy.intro}</p>
      </header>
      {!dataset && !error && (
        <p className="text-sm">
          {copy.noDataset}{" "}
          <Link to="/datasets" className="font-medium underline">
            {copy.openDataset}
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
          <div className="grid gap-3 sm:grid-cols-3">
            <label className="text-sm">
              {copy.metric}
              <select
                className={selectClass}
                value={metric}
                onChange={(event) => setMetric(event.target.value)}
              >
                <option value="">{copy.none}</option>
                {dataset.columns
                  .filter((c) => c.type === "number")
                  .map((c) => (
                    <option key={c.name}>{c.name}</option>
                  ))}
              </select>
            </label>
            <label className="text-sm">
              {copy.group}
              <select
                className={selectClass}
                value={group}
                onChange={(event) => setGroup(event.target.value)}
              >
                <option value="">{copy.none}</option>
                {dataset.columns
                  .filter((c) => c.name !== metric)
                  .map((c) => (
                    <option key={c.name}>{c.name}</option>
                  ))}
              </select>
            </label>
            <label className="text-sm">
              {copy.date}
              <select
                className={selectClass}
                value={date}
                onChange={(event) => setDate(event.target.value)}
              >
                <option value="">{copy.none}</option>
                {dataset.columns
                  .filter((c) => c.type === "date")
                  .map((c) => (
                    <option key={c.name}>{c.name}</option>
                  ))}
              </select>
            </label>
          </div>
          <button
            type="button"
            disabled={loading}
            onClick={run}
            className="min-h-10 rounded-lg bg-primary px-4 text-sm font-medium text-primary-foreground disabled:opacity-40"
          >
            {loading ? copy.running : copy.run}
          </button>
        </>
      )}
      {results && (
        <section aria-live="polite" className="space-y-3">
          <h2 className="font-semibold">{copy.findings}</h2>
          {results.findings.length === 0 && (
            <p className="text-sm text-muted-foreground">{copy.noFindings}</p>
          )}
          {results.findings.map((item) => {
            const e = item.evidence;
            const sentence =
              item.kind === "missing_values"
                ? `${format(e.count)} ${copy.missingIn} ${format(e.column)} (${format(e.percent)}%)`
                : item.kind === "duplicate_rows"
                  ? `${format(e.count)} ${copy.duplicates} (${format(e.percent)}%)`
                  : item.kind === "segment_difference"
                    ? `${format(e.highest_group)}: ${format(e.highest_sum)} · ${format(e.lowest_group)}: ${format(e.lowest_sum)} · ${copy.difference}: ${format(e.difference)}`
                    : item.kind === "concentration"
                      ? `${format(e.group)}: ${format(e.share_percent)}% ${copy.ofTotal} (${format(e.sum)} / ${format(e.total)})`
                      : `${format(e.previous_period)}: ${format(e.previous_sum)} → ${format(e.current_period)}: ${format(e.current_sum)} · ${copy.growth}: ${e.growth_percent == null ? "—" : `${format(e.growth_percent)}%`}`;
            return (
              <article key={item.kind} className="rounded-lg border border-border p-4">
                <h3 className="font-semibold">{copy.kinds[item.kind]}</h3>
                <p className="mt-1 text-sm" dir="auto">
                  {sentence}
                </p>
                <p className="mt-2 text-xs text-muted-foreground">
                  {copy.usedRows}: {format(item.scope.used_rows)} / {format(item.scope.source_rows)}{" "}
                  · {copy.observation}
                </p>
                <p className="mt-2 text-xs text-muted-foreground">{copy.cautions[item.kind]}</p>
                <p className="mt-2 text-sm">
                  <span className="font-medium">{copy.next}:</span> {copy.questions[item.kind]}
                </p>
              </article>
            );
          })}
        </section>
      )}
    </main>
  );
}
