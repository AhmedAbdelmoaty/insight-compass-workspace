import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { Link } from "@tanstack/react-router";
import { useI18n } from "@/i18n/I18nProvider";
import { ACTIVE_DATASET_KEY, api, type DatasetProfile } from "@/lib/api/endpoints";

export const Route = createFileRoute("/excel")({
  head: () => ({
    meta: [
      { title: "Excel — The Analyst AI" },
      { name: "description", content: "Excel in The Analyst AI, the AI data analysis workspace." },
      { property: "og:title", content: "Excel — The Analyst AI" },
      {
        property: "og:description",
        content: "Excel in The Analyst AI, the AI data analysis workspace.",
      },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: Page,
});

function Page() {
  const { t } = useI18n();
  const c = t.excelPage;
  const [dataset, setDataset] = useState<DatasetProfile | null>(null);
  const [metric, setMetric] = useState("");
  const [group, setGroup] = useState("");
  const [date, setDate] = useState("");
  const [includeData, setIncludeData] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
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
      .catch((cause) => setError(cause instanceof Error ? cause.message : c.failed));
  }, [c.failed]);
  const chooseSheet = async (name: string) => {
    if (!dataset) return;
    try {
      const profile = await api.getDataset(dataset.id, name);
      setDataset(profile);
      setMetric(profile.columns.find((column) => column.type === "number")?.name ?? "");
      setGroup(profile.columns.find((column) => column.type === "text")?.name ?? "");
      setDate(profile.columns.find((column) => column.type === "date")?.name ?? "");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : c.failed);
    }
  };
  const download = async () => {
    if (!dataset || !metric) return;
    setBusy(true);
    setError("");
    try {
      const blob = await api.buildReport(dataset.id, {
        sheet: dataset.sheet,
        metric,
        group_by: group && group !== metric ? group : null,
        date_column: date || null,
        include_data: includeData,
      });
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = "analyst-analysis.xlsx";
      document.body.append(anchor);
      anchor.click();
      anchor.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : c.failed);
    } finally {
      setBusy(false);
    }
  };
  const fieldClass = "mt-1 w-full rounded-lg border border-input bg-background px-3 py-2 text-sm";
  return (
    <main className="mx-auto w-full max-w-4xl space-y-5 px-4 py-6 sm:px-6">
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
          <div className="grid gap-4 sm:grid-cols-2">
            {dataset.sheets.length > 1 && (
              <label className="text-sm">
                {c.sheet}
                <select
                  className={fieldClass}
                  value={dataset.sheet ?? ""}
                  onChange={(event) => void chooseSheet(event.target.value)}
                >
                  {dataset.sheets.map((name) => (
                    <option key={name}>{name}</option>
                  ))}
                </select>
              </label>
            )}
            <label className="text-sm">
              {c.metric}
              <select
                className={fieldClass}
                value={metric}
                onChange={(event) => setMetric(event.target.value)}
              >
                {dataset.columns
                  .filter((x) => x.type === "number")
                  .map((x) => (
                    <option key={x.name}>{x.name}</option>
                  ))}
              </select>
            </label>
            <label className="text-sm">
              {c.group}
              <select
                className={fieldClass}
                value={group}
                onChange={(event) => setGroup(event.target.value)}
              >
                <option value="">{c.none}</option>
                {dataset.columns
                  .filter((x) => x.name !== metric)
                  .map((x) => (
                    <option key={x.name}>{x.name}</option>
                  ))}
              </select>
            </label>
            <label className="text-sm">
              {c.date}
              <select
                className={fieldClass}
                value={date}
                onChange={(event) => setDate(event.target.value)}
              >
                <option value="">{c.none}</option>
                {dataset.columns
                  .filter((x) => x.type === "date")
                  .map((x) => (
                    <option key={x.name}>{x.name}</option>
                  ))}
              </select>
            </label>
          </div>
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={includeData}
              onChange={(event) => setIncludeData(event.target.checked)}
            />
            {c.includeData}
          </label>
          <p className="text-xs text-muted-foreground">{c.contents}</p>
          <button
            type="button"
            disabled={busy || !metric}
            onClick={() => void download()}
            className="min-h-10 rounded-lg bg-primary px-4 text-sm font-medium text-primary-foreground disabled:opacity-40"
          >
            {busy ? c.building : c.download}
          </button>
          <p className="text-xs text-muted-foreground">{c.fidelity}</p>
        </>
      )}
    </main>
  );
}
