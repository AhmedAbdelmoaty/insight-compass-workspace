import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { Link } from "@tanstack/react-router";
import { useI18n } from "@/i18n/I18nProvider";
import {
  ACTIVE_DATASET_KEY,
  api,
  type DatasetProfile,
  type PowerBiGuidance,
} from "@/lib/api/endpoints";

export const Route = createFileRoute("/power-bi")({
  head: () => ({
    meta: [
      { title: "Power BI — The Analyst AI" },
      {
        name: "description",
        content: "Power BI in The Analyst AI, the AI data analysis workspace.",
      },
      { property: "og:title", content: "Power BI — The Analyst AI" },
      {
        property: "og:description",
        content: "Power BI in The Analyst AI, the AI data analysis workspace.",
      },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: Page,
});

function Page() {
  const { t } = useI18n();
  const c = t.powerBiPage;
  const [dataset, setDataset] = useState<DatasetProfile | null>(null);
  const [metric, setMetric] = useState("");
  const [guidance, setGuidance] = useState<PowerBiGuidance | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    const id = window.sessionStorage.getItem(ACTIVE_DATASET_KEY);
    if (!id) return;
    api
      .getDataset(id)
      .then((profile) => {
        setDataset(profile);
        setMetric(profile.columns.find((x) => x.type === "number")?.name ?? "");
      })
      .catch((cause) => setError(cause instanceof Error ? cause.message : c.failed));
  }, [c.failed]);
  const run = async () => {
    if (!dataset) return;
    setBusy(true);
    setError("");
    setGuidance(null);
    try {
      setGuidance(await api.getPowerBiGuidance(dataset.id, dataset.sheet, metric));
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : c.failed);
    } finally {
      setBusy(false);
    }
  };
  const switchSheet = async (sheet: string) => {
    if (!dataset) return;
    try {
      const profile = await api.getDataset(dataset.id, sheet);
      setDataset(profile);
      setMetric(profile.columns.find((x) => x.type === "number")?.name ?? "");
      setGuidance(null);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : c.failed);
    }
  };
  const fieldClass = "mt-1 w-full rounded-lg border border-input bg-background px-3 py-2 text-sm";
  return (
    <main className="mx-auto w-full max-w-5xl space-y-5 px-4 py-6 sm:px-6">
      <header>
        <h1 className="text-2xl font-semibold">{c.title}</h1>
        <p className="mt-1 text-sm text-muted-foreground">{c.intro}</p>
      </header>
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
          <div className="grid gap-3 sm:grid-cols-2">
            {dataset.sheets.length > 1 && (
              <label className="text-sm">
                {c.sheet}
                <select
                  className={fieldClass}
                  value={dataset.sheet ?? ""}
                  onChange={(event) => void switchSheet(event.target.value)}
                >
                  {dataset.sheets.map((x) => (
                    <option key={x}>{x}</option>
                  ))}
                </select>
              </label>
            )}
            <label className="text-sm">
              {c.metric}
              <select
                className={fieldClass}
                value={metric}
                onChange={(event) => {
                  setMetric(event.target.value);
                  setGuidance(null);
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
          </div>
          <button
            type="button"
            disabled={busy}
            onClick={() => void run()}
            className="min-h-10 rounded-lg bg-primary px-4 text-sm font-medium text-primary-foreground disabled:opacity-40"
          >
            {busy ? c.running : c.run}
          </button>
        </>
      )}
      {guidance && (
        <div aria-live="polite" className="space-y-4">
          <p className="text-xs text-muted-foreground">
            {c.rows}: {guidance.source_rows} · {c.grain}
          </p>
          <div className="grid gap-4 md:grid-cols-2">
            <section className="rounded-lg border border-border p-4">
              <h2 className="font-semibold">{c.model}</h2>
              <p className="mt-2 text-sm">{c.fact}</p>
              <p className="mt-2 text-sm">
                {c.dims}:{" "}
                <span dir="auto">{guidance.dimension_candidates.join(", ") || c.none}</span>
              </p>
              <p className="mt-2 text-sm">
                {c.dates}: <span dir="auto">{guidance.date_candidates.join(", ") || c.none}</span>
              </p>
              <p className="mt-3 text-xs text-muted-foreground">{c.relationships}</p>
            </section>
            <section className="rounded-lg border border-border p-4">
              <h2 className="font-semibold">{c.quality}</h2>
              {guidance.power_query_checks.length ? (
                <ul className="mt-2 space-y-1 text-sm">
                  {guidance.power_query_checks.map((item) => (
                    <li key={item.column}>
                      <span dir="auto">{item.column}</span>: {item.missing_count} {c.missing}
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="mt-2 text-sm">{c.noMissing}</p>
              )}
              <p className="mt-3 text-xs text-muted-foreground">{c.powerQuery}</p>
            </section>
          </div>
          <section className="rounded-lg border border-border p-4">
            <h2 className="font-semibold">{c.measures}</h2>
            <p className="mt-1 text-xs text-muted-foreground">{c.templateWarning}</p>
            <div className="mt-3 space-y-2">
              {guidance.measures.map((item) => (
                <pre
                  key={item.name}
                  className="overflow-x-auto rounded bg-muted p-3 text-xs"
                  dir="ltr"
                >
                  <code>{item.dax}</code>
                </pre>
              ))}
            </div>
          </section>
          <section className="text-sm">
            <h2 className="font-semibold">{c.checks}</h2>
            <ul className="mt-2 list-inside list-disc space-y-1">
              <li>{c.dateCheck}</li>
              <li>{c.filterCheck}</li>
              <li>{c.additiveCheck}</li>
              <li>{c.performanceCheck}</li>
            </ul>
          </section>
          <p className="text-xs text-muted-foreground">{c.limits}</p>
          <div className="flex flex-wrap gap-3 text-xs">
            {guidance.sources.map((url) => (
              <a key={url} href={url} target="_blank" rel="noreferrer" className="underline">
                {new URL(url).hostname}
              </a>
            ))}
          </div>
        </div>
      )}
    </main>
  );
}
