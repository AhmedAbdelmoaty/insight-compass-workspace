import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Download } from "lucide-react";
import { useI18n } from "@/i18n/I18nProvider";
import {
  api,
  ACTIVE_DATASET_KEY,
  type AnalysisOperation,
  type AnalysisResult,
  type DatasetProfile,
} from "@/lib/api/endpoints";
import { datasetErrorMessage } from "@/lib/api/errors";
import { FileDropzone } from "./FileDropzone";
import { AdvancedAnalysis } from "./AdvancedAnalysis";

const selectClass =
  "mt-1 w-full min-w-0 rounded-lg border border-input bg-background px-3 py-2 text-sm focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring";

export function DatasetWorkbench() {
  const { t, locale } = useI18n();
  const [dataset, setDataset] = useState<DatasetProfile | null>(null);
  const [analysis, setAnalysis] = useState<AnalysisResult | null>(null);
  const [groupBy, setGroupBy] = useState("");
  const [metric, setMetric] = useState("");
  const [operation, setOperation] = useState<AnalysisOperation>("count");
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [calculating, setCalculating] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [progress, setProgress] = useState<number | null>(null);
  const [error, setError] = useState<unknown | null>(null);
  const number = new Intl.NumberFormat(locale === "ar" ? "ar-EG" : "en-US", {
    maximumFractionDigits: 12,
  });

  const applyProfile = (profile: DatasetProfile) => {
    setDataset(profile);
    setAnalysis(null);
    setGroupBy(
      profile.columns.find((column) => column.type !== "number")?.name ??
        profile.columns[0]?.name ??
        "",
    );
    setMetric(profile.columns.find((column) => column.type === "number")?.name ?? "");
  };

  useEffect(() => {
    const activeId = window.sessionStorage.getItem(ACTIVE_DATASET_KEY);
    if (!activeId) return;
    setLoading(true);
    api
      .getDataset(activeId)
      .then(applyProfile)
      .catch((cause) => {
        window.sessionStorage.removeItem(ACTIVE_DATASET_KEY);
        setError(cause);
      })
      .finally(() => setLoading(false));
    // The stored ID is loaded once on mount. Locale changes only affect labels.
  }, []);

  const upload = async (file: File | null) => {
    if (!file) return;
    setError(null);
    setUploading(true);
    setProgress(null);
    try {
      const profile = await api.uploadDataset(file, setProgress);
      window.sessionStorage.setItem(ACTIVE_DATASET_KEY, profile.id);
      applyProfile(profile);
    } catch (cause) {
      setError(cause);
    } finally {
      setUploading(false);
    }
  };

  const changeSheet = async (sheet: string) => {
    if (!dataset) return;
    setLoading(true);
    setError(null);
    try {
      applyProfile(await api.getDataset(dataset.id, sheet));
    } catch (cause) {
      setError(cause);
    } finally {
      setLoading(false);
    }
  };

  const calculate = async () => {
    if (!dataset || !groupBy || (operation !== "count" && !metric)) return;
    setCalculating(true);
    setError(null);
    try {
      setAnalysis(
        await api.analyzeDataset(dataset.id, {
          sheet: dataset.sheet,
          group_by: groupBy,
          operation,
          metric: operation === "count" ? null : metric,
        }),
      );
    } catch (cause) {
      setError(cause);
    } finally {
      setCalculating(false);
    }
  };

  const deleteCurrent = async () => {
    if (!dataset || !window.confirm(t.dataset.deleteConfirm)) return;
    setDeleting(true);
    setError(null);
    try {
      await api.deleteDataset(dataset.id);
      window.sessionStorage.removeItem(ACTIVE_DATASET_KEY);
      setDataset(null);
      setAnalysis(null);
    } catch (cause) {
      setError(cause);
    } finally {
      setDeleting(false);
    }
  };

  const typeLabel = (kind: string) =>
    kind === "number"
      ? t.dataset.typeNumber
      : kind === "date"
        ? t.dataset.typeDate
        : t.dataset.typeText;
  const format = (value: string | number | null) =>
    value == null ? "—" : typeof value === "number" ? number.format(value) : value;
  const rawValue = (value: string | number | null) => (value == null ? "—" : String(value));

  return (
    <div className="mx-auto w-full max-w-6xl space-y-6 px-4 py-6 sm:px-6 sm:py-8">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">{t.dataset.title}</h1>
        <p className="mt-1 text-sm text-muted-foreground">{t.dataset.subtitle}</p>
      </div>
      <FileDropzone onFileSelected={upload} busy={uploading} progress={progress} />
      {error != null && (
        <p
          role="alert"
          className="rounded-lg border border-destructive/30 bg-destructive/5 p-3 text-sm text-destructive"
        >
          {datasetErrorMessage(error, t)}
        </p>
      )}
      {loading && (
        <p role="status" className="text-sm text-muted-foreground">
          {t.dataset.loading}
        </p>
      )}
      {!dataset && !loading && <p className="text-sm text-muted-foreground">{t.dataset.empty}</p>}
      {dataset && (
        <>
          <div className="flex flex-wrap items-end justify-between gap-3 border-b border-border pb-4">
            <div className="min-w-0">
              <h2 className="truncate text-lg font-semibold" dir="auto">
                {dataset.name}
              </h2>
              {dataset.sheets.length > 1 && (
                <label className="mt-3 block max-w-xs text-sm font-medium">
                  {t.dataset.sheet}
                  <select
                    value={dataset.sheet ?? ""}
                    onChange={(event) => changeSheet(event.target.value)}
                    disabled={loading}
                    className={selectClass}
                  >
                    {dataset.sheets.map((sheet) => (
                      <option key={sheet} value={sheet}>
                        {sheet}
                      </option>
                    ))}
                  </select>
                </label>
              )}
            </div>
            <div className="flex flex-wrap gap-2">
              <a
                href={api.originalUrl(dataset.id)}
                className="inline-flex min-h-10 items-center gap-2 rounded-lg border border-border px-3 text-sm font-medium hover:bg-muted focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
              >
                <Download className="size-4" aria-hidden />
                {t.dataset.download}
              </a>
              <a
                href={api.exportUrl(dataset.id, dataset.sheet)}
                className="inline-flex min-h-10 items-center gap-2 rounded-lg border border-border px-3 text-sm font-medium hover:bg-muted focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
              >
                <Download className="size-4" aria-hidden />
                {t.dataset.export}
              </a>
              <button
                type="button"
                onClick={() => void deleteCurrent()}
                disabled={deleting || loading || calculating || uploading}
                className="min-h-10 rounded-lg border border-destructive/40 px-3 text-sm font-medium text-destructive hover:bg-destructive/5 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring disabled:opacity-40"
              >
                {deleting ? t.dataset.deleting : t.dataset.delete}
              </button>
            </div>
          </div>

          <dl className="grid grid-cols-2 gap-x-5 gap-y-4 border-b border-border pb-5 sm:grid-cols-4">
            {(
              [
                [t.dataset.rows, dataset.row_count],
                [t.dataset.columns, dataset.column_count],
                [t.dataset.missing, dataset.missing_cells],
                [t.dataset.duplicates, dataset.duplicate_rows],
              ] as const
            ).map(([label, value]) => (
              <div key={label}>
                <dt className="text-xs text-muted-foreground">{label}</dt>
                <dd className="mt-1 text-xl font-semibold tabular-nums">{number.format(value)}</dd>
              </div>
            ))}
          </dl>

          <section aria-labelledby="quality-title">
            <h2 id="quality-title" className="text-base font-semibold">
              {t.dataset.quality}
            </h2>
            {dataset.warnings.length ? (
              <ul className="mt-2 list-inside list-disc space-y-1 text-sm text-foreground">
                {dataset.warnings.map((warning, index) => (
                  <li key={`${warning.kind}-${warning.column ?? ""}-${index}`}>
                    {number.format(warning.count)}{" "}
                    {warning.kind === "missing"
                      ? t.dataset.warningMissing
                      : warning.kind === "duplicate"
                        ? t.dataset.warningDuplicate
                        : warning.kind === "unnamed_header"
                          ? t.dataset.warningUnnamed
                          : t.dataset.warningMixed}
                    {warning.column ? `: ${warning.column}` : ""}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="mt-2 text-sm text-muted-foreground">{t.dataset.noWarnings}</p>
            )}
          </section>

          <section aria-labelledby="schema-title">
            <h2 id="schema-title" className="mb-3 text-base font-semibold">
              {t.dataset.schema}
            </h2>
            <div className="max-w-full overflow-x-auto rounded-lg border border-border">
              <table className="w-full min-w-[640px] text-sm">
                <thead className="bg-muted/60 text-muted-foreground">
                  <tr>
                    {[
                      t.dataset.column,
                      t.dataset.type,
                      t.dataset.missing,
                      t.dataset.unique,
                      t.dataset.min,
                      t.dataset.max,
                      t.dataset.mean,
                    ].map((label) => (
                      <th key={label} scope="col" className="px-3 py-2 text-start font-medium">
                        {label}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {dataset.columns.map((column) => (
                    <tr key={column.name} className="border-t border-border">
                      <th scope="row" className="px-3 py-2 text-start font-medium" dir="auto">
                        {column.name}
                      </th>
                      <td className="px-3 py-2">{typeLabel(column.type)}</td>
                      <td className="px-3 py-2 tabular-nums">
                        {number.format(column.missing_count)}
                      </td>
                      <td className="px-3 py-2 tabular-nums">
                        {number.format(column.unique_count)}
                      </td>
                      <td className="px-3 py-2 tabular-nums">{format(column.min)}</td>
                      <td className="px-3 py-2 tabular-nums">{format(column.max)}</td>
                      <td className="px-3 py-2 tabular-nums">{format(column.mean)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <section aria-labelledby="preview-title">
            <h2 id="preview-title" className="mb-3 text-base font-semibold">
              {t.dataset.preview}
            </h2>
            <div className="max-w-full overflow-x-auto rounded-lg border border-border">
              <table className="w-full min-w-max text-sm">
                <thead className="bg-muted/60">
                  <tr>
                    {dataset.columns.map((column) => (
                      <th
                        key={column.name}
                        scope="col"
                        className="px-3 py-2 text-start font-medium"
                        dir="auto"
                      >
                        {column.name}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {dataset.preview.map((row, rowIndex) => (
                    <tr key={rowIndex} className="border-t border-border">
                      {row.map((value, colIndex) => (
                        <td
                          key={colIndex}
                          className="max-w-64 truncate px-3 py-2"
                          title={value == null ? "" : String(value)}
                          dir="auto"
                        >
                          {rawValue(value)}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <section aria-labelledby="analysis-title" className="border-t border-border pt-5">
            <h2 id="analysis-title" className="text-base font-semibold">
              {t.dataset.analysis}
            </h2>
            <p className="mt-1 text-xs text-muted-foreground">{t.dataset.methodNote}</p>
            <div className="mt-3 grid gap-3 sm:grid-cols-[minmax(0,1fr)_minmax(0,1fr)_minmax(0,1fr)_auto] sm:items-end">
              <label className="text-sm font-medium">
                {t.dataset.groupBy}
                <select
                  value={groupBy}
                  onChange={(event) => {
                    setGroupBy(event.target.value);
                    setAnalysis(null);
                  }}
                  className={selectClass}
                >
                  {dataset.columns.map((column) => (
                    <option key={column.name} value={column.name}>
                      {column.name}
                    </option>
                  ))}
                </select>
              </label>
              <label className="text-sm font-medium">
                {t.dataset.operation}
                <select
                  value={operation}
                  onChange={(event) => {
                    setOperation(event.target.value as AnalysisOperation);
                    setAnalysis(null);
                  }}
                  className={selectClass}
                >
                  <option value="count">{t.dataset.count}</option>
                  <option value="sum">{t.dataset.sum}</option>
                  <option value="mean">{t.dataset.average}</option>
                </select>
              </label>
              <label className="text-sm font-medium">
                {t.dataset.metric}
                <select
                  value={metric}
                  onChange={(event) => {
                    setMetric(event.target.value);
                    setAnalysis(null);
                  }}
                  disabled={operation === "count"}
                  className={selectClass}
                >
                  {dataset.columns
                    .filter((column) => column.type === "number")
                    .map((column) => (
                      <option key={column.name} value={column.name}>
                        {column.name}
                      </option>
                    ))}
                </select>
              </label>
              <button
                type="button"
                onClick={calculate}
                disabled={calculating || !groupBy || (operation !== "count" && !metric)}
                className="min-h-10 rounded-lg bg-primary px-4 text-sm font-medium text-primary-foreground hover:bg-primary/90 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring disabled:opacity-40"
              >
                {calculating ? t.dataset.running : t.dataset.run}
              </button>
            </div>
            {analysis && (
              <div className="mt-6 space-y-4">
                <div>
                  <h3 className="text-base font-semibold">{t.dataset.result}</h3>
                  <p className="mt-1 text-sm text-muted-foreground">
                    {t.dataset.sourceRows}: {number.format(analysis.source_rows)} ·{" "}
                    {t.dataset.usedRows}: {number.format(analysis.used_rows)}
                  </p>
                </div>
                {analysis.rows[0] ? (
                  <>
                    <p className="text-sm">
                      <span className="font-medium">{t.dataset.leading}:</span>{" "}
                      <span dir="auto">{analysis.rows[0].group}</span> —{" "}
                      {number.format(analysis.rows[0].value)}
                    </p>
                    {analysis.truncated && (
                      <p className="text-xs text-muted-foreground">
                        {t.dataset.topGroups} ({number.format(analysis.total_groups)})
                      </p>
                    )}
                    <div role="img" aria-label={t.dataset.result} className="h-64 w-full min-w-0">
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart
                          data={analysis.rows}
                          margin={{ top: 8, right: 8, left: 0, bottom: 8 }}
                        >
                          <CartesianGrid strokeDasharray="3 3" vertical={false} />
                          <XAxis
                            dataKey="group"
                            tick={{ fontSize: 11 }}
                            interval={0}
                            tickFormatter={(value: string) =>
                              value.length > 12 ? `${value.slice(0, 12)}…` : value
                            }
                          />
                          <YAxis tick={{ fontSize: 11 }} />
                          <Tooltip formatter={(value) => number.format(Number(value))} />
                          <Bar
                            dataKey="value"
                            name={t.dataset.result}
                            fill="var(--primary)"
                            maxBarSize={48}
                          />
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                    <div className="max-w-full overflow-x-auto rounded-lg border border-border">
                      <table className="w-full text-sm">
                        <thead className="bg-muted/60">
                          <tr>
                            <th scope="col" className="px-3 py-2 text-start">
                              {analysis.group_by}
                            </th>
                            <th scope="col" className="px-3 py-2 text-end">
                              {analysis.operation === "count"
                                ? t.dataset.count
                                : analysis.operation === "sum"
                                  ? t.dataset.sum
                                  : t.dataset.average}{" "}
                              {analysis.metric ?? ""}
                            </th>
                          </tr>
                        </thead>
                        <tbody>
                          {analysis.rows.map((row) => (
                            <tr key={row.group} className="border-t border-border">
                              <th
                                scope="row"
                                className="px-3 py-2 text-start font-normal"
                                dir="auto"
                              >
                                {row.group}
                              </th>
                              <td className="px-3 py-2 text-end tabular-nums">
                                {number.format(row.value)}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </>
                ) : (
                  <p className="text-sm text-muted-foreground">{t.dataset.noGroups}</p>
                )}
              </div>
            )}
          </section>
          <AdvancedAnalysis key={`${dataset.id}:${dataset.sheet ?? "csv"}`} dataset={dataset} />
        </>
      )}
    </div>
  );
}
