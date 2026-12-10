import { useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { useI18n } from "@/i18n/I18nProvider";
import { api, type DatasetProfile, type ToolResult } from "@/lib/api/endpoints";

type Kind =
  | "describe_column"
  | "group_and_aggregate"
  | "analyze_contribution"
  | "analyze_trends"
  | "analyze_correlation"
  | "analyze_variance"
  | "analyze_distribution"
  | "detect_outliers"
  | "clean_dataset";

const fieldClass =
  "mt-1 w-full min-w-0 rounded-lg border border-input bg-background px-3 py-2 text-sm focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring";

export function AdvancedAnalysis({ dataset }: { dataset: DatasetProfile }) {
  const { t, locale } = useI18n();
  const a = t.advanced;
  const numeric = dataset.columns.filter((column) => column.type === "number");
  const dates = dataset.columns.filter((column) => column.type === "date");
  const [kind, setKind] = useState<Kind>("describe_column");
  const [metric, setMetric] = useState(numeric[0]?.name ?? "");
  const [second, setSecond] = useState(numeric[1]?.name ?? "");
  const [dimension, setDimension] = useState(
    dataset.columns.find((column) => column.type === "text")?.name ??
      dataset.columns[0]?.name ??
      "",
  );
  const [dateColumn, setDateColumn] = useState(dates[0]?.name ?? "");
  const [operation, setOperation] = useState<"count" | "sum" | "mean">("count");
  const [period, setPeriod] = useState<"month" | "quarter" | "year">("month");
  const [filterColumn, setFilterColumn] = useState("");
  const [filterValue, setFilterValue] = useState("");
  const [cleanMissing, setCleanMissing] = useState(false);
  const [cleanDuplicates, setCleanDuplicates] = useState(false);
  const [result, setResult] = useState<ToolResult | null>(null);
  const [cleanPreviewParameters, setCleanPreviewParameters] = useState<Record<
    string,
    unknown
  > | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const format = (value: number | null | undefined) =>
    value == null
      ? "—"
      : new Intl.NumberFormat(locale === "ar" ? "ar-EG" : "en-US", {
          maximumFractionDigits: 12,
        }).format(value);
  const grouped = kind === "group_and_aggregate" || kind === "analyze_contribution";
  const trend = kind === "analyze_trends";
  const needsMetric =
    kind !== "clean_dataset" &&
    ((kind !== "analyze_trends" && kind !== "group_and_aggregate") || operation !== "count");
  const groupOptions = dataset.columns.filter((column) => !needsMetric || column.name !== metric);
  const selectedDimension = groupOptions.some((column) => column.name === dimension)
    ? dimension
    : (groupOptions[0]?.name ?? "");
  const unavailable =
    (trend && !dateColumn) ||
    (needsMetric && !metric) ||
    (grouped && !selectedDimension) ||
    ((kind === "analyze_correlation" || kind === "analyze_variance") &&
      (!second || second === metric));

  const run = async () => {
    if (unavailable) return;
    const filters =
      filterColumn && filterValue.trim()
        ? [{ column: filterColumn, operator: "eq", value: filterValue.trim() }]
        : [];
    let parameters: Record<string, unknown> = { filters };
    if (kind === "describe_column" || kind === "detect_outliers" || kind === "analyze_distribution")
      parameters = { ...parameters, column: metric };
    if (grouped)
      parameters = {
        ...parameters,
        group_by: selectedDimension,
        operation: kind === "analyze_contribution" ? "sum" : operation,
        metric: kind === "analyze_contribution" || operation !== "count" ? metric : null,
      };
    if (trend)
      parameters = {
        ...parameters,
        date_column: dateColumn,
        period,
        operation,
        metric: operation === "count" ? null : metric,
      };
    if (kind === "analyze_correlation" || kind === "analyze_variance")
      parameters = { ...parameters, first: metric, second };
    if (kind === "clean_dataset")
      parameters = {
        ...parameters,
        drop_duplicates: cleanDuplicates,
        drop_missing_in: cleanMissing && metric ? [metric] : [],
      };
    setBusy(true);
    setError("");
    setResult(null);
    try {
      const response = await api.runTool(dataset.id, dataset.sheet, kind, parameters);
      setResult(response);
      setCleanPreviewParameters(kind === "clean_dataset" ? parameters : null);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : a.failed);
    } finally {
      setBusy(false);
    }
  };
  const exportCleaned = async () => {
    if (
      !cleanPreviewParameters ||
      result?.tool !== "clean_dataset" ||
      result.result.rows_after == null
    )
      return;
    const approved = window.confirm(
      a.confirmCleaning
        .replace("{rows}", format(result.result.rows_after))
        .replace("{source}", format(result.provenance.source_rows)),
    );
    if (!approved) return;
    setBusy(true);
    setError("");
    try {
      const blob = await api.exportCleaned(dataset.id, {
        sheet: dataset.sheet,
        parameters: cleanPreviewParameters,
        expected_rows_after: result.result.rows_after,
        confirm: true,
      });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = "analyst-cleaned.xlsx";
      link.click();
      window.setTimeout(() => URL.revokeObjectURL(url), 60_000);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : a.failed);
    } finally {
      setBusy(false);
    }
  };

  const groups = result?.result.groups ?? [];
  const periods = result?.result.periods ?? [];
  const bins = result?.result.bins ?? [];
  const details: [string, number | null | undefined][] =
    kind === "describe_column"
      ? [
          [a.nonMissing, result?.result.non_missing],
          [a.missing, result?.result.missing],
          [a.mean, result?.result.mean],
          [a.median, result?.result.median],
          [a.sum, result?.result.sum],
          [a.minimum, result?.result.min],
          [a.maximum, result?.result.max],
          [a.std, result?.result.std_sample],
        ]
      : kind === "analyze_correlation"
        ? [
            [a.pairedRows, result?.result.paired_rows],
            [a.correlation, result?.result.pearson_r],
          ]
        : kind === "detect_outliers"
          ? [
              [a.outlierCount, result?.result.outlier_count],
              [a.lowerBound, result?.result.lower_bound],
              [a.upperBound, result?.result.upper_bound],
            ]
          : kind === "analyze_variance"
            ? [
                [a.pairedRows, result?.result.paired_rows],
                [a.totalDifference, result?.result.total_difference],
                [a.meanDifference, result?.result.mean_difference],
              ]
            : kind === "clean_dataset"
              ? [
                  [a.rowsBefore, result?.result.rows_before],
                  [a.rowsAfter, result?.result.rows_after],
                  [a.removedRows, result?.result.removed_rows],
                ]
              : [];

  return (
    <section aria-labelledby="advanced-title" className="border-t border-border pt-5">
      <h2 id="advanced-title" className="text-base font-semibold">
        {a.title}
      </h2>
      <p className="mt-1 text-sm text-muted-foreground">{a.intro}</p>
      <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <label className="text-sm font-medium">
          {a.objective}
          <select
            className={fieldClass}
            value={kind}
            onChange={(event) => {
              setKind(event.target.value as Kind);
              setResult(null);
            }}
          >
            <option value="describe_column">{a.describe}</option>
            <option value="group_and_aggregate">{a.group}</option>
            <option value="analyze_contribution">{a.contribution}</option>
            <option value="analyze_trends" disabled={!dates.length}>
              {a.trend}
            </option>
            <option value="analyze_correlation" disabled={numeric.length < 2}>
              {a.correlation}
            </option>
            <option value="analyze_variance" disabled={numeric.length < 2}>
              {a.variance}
            </option>
            <option value="analyze_distribution" disabled={!numeric.length}>
              {a.distribution}
            </option>
            <option value="detect_outliers">{a.outliers}</option>
            <option value="clean_dataset">{a.clean}</option>
          </select>
        </label>
        {(kind !== "clean_dataset" || cleanMissing) && (
          <label className="text-sm font-medium">
            {a.metric}
            <select
              className={fieldClass}
              value={metric}
              onChange={(event) => {
                setMetric(event.target.value);
                setResult(null);
              }}
            >
              {numeric.map((column) => (
                <option key={column.name} value={column.name}>
                  {column.name}
                </option>
              ))}
            </select>
          </label>
        )}
        {grouped && (
          <label className="text-sm font-medium">
            {a.dimension}
            <select
              className={fieldClass}
              value={selectedDimension}
              onChange={(event) => {
                setDimension(event.target.value);
                setResult(null);
              }}
            >
              {groupOptions.map((column) => (
                <option key={column.name} value={column.name}>
                  {column.name}
                </option>
              ))}
            </select>
          </label>
        )}
        {(kind === "group_and_aggregate" || trend) && (
          <label className="text-sm font-medium">
            {a.calculation}
            <select
              className={fieldClass}
              value={operation}
              onChange={(event) => {
                setOperation(event.target.value as typeof operation);
                setResult(null);
              }}
            >
              <option value="count">{a.count}</option>
              <option value="sum">{a.sum}</option>
              <option value="mean">{a.mean}</option>
            </select>
          </label>
        )}
        {trend && (
          <>
            <label className="text-sm font-medium">
              {a.date}
              <select
                className={fieldClass}
                value={dateColumn}
                onChange={(event) => {
                  setDateColumn(event.target.value);
                  setResult(null);
                }}
              >
                {dates.map((column) => (
                  <option key={column.name} value={column.name}>
                    {column.name}
                  </option>
                ))}
              </select>
            </label>
            <label className="text-sm font-medium">
              {a.period}
              <select
                className={fieldClass}
                value={period}
                onChange={(event) => {
                  setPeriod(event.target.value as typeof period);
                  setResult(null);
                }}
              >
                <option value="month">{a.month}</option>
                <option value="quarter">{a.quarter}</option>
                <option value="year">{a.year}</option>
              </select>
            </label>
          </>
        )}
        {(kind === "analyze_correlation" || kind === "analyze_variance") && (
          <label className="text-sm font-medium">
            {a.secondMetric}
            <select
              className={fieldClass}
              value={second}
              onChange={(event) => {
                setSecond(event.target.value);
                setResult(null);
              }}
            >
              {numeric
                .filter((column) => column.name !== metric)
                .map((column) => (
                  <option key={column.name} value={column.name}>
                    {column.name}
                  </option>
                ))}
            </select>
          </label>
        )}
        <label className="text-sm font-medium">
          {a.filterColumn}
          <select
            className={fieldClass}
            value={filterColumn}
            onChange={(event) => {
              setFilterColumn(event.target.value);
              setResult(null);
            }}
          >
            <option value="">{a.allRows}</option>
            {dataset.columns
              .filter((column) => column.type !== "date")
              .map((column) => (
                <option key={column.name} value={column.name}>
                  {column.name}
                </option>
              ))}
          </select>
        </label>
        {filterColumn && (
          <label className="text-sm font-medium">
            {a.filterValue}
            <input
              className={fieldClass}
              value={filterValue}
              onChange={(event) => {
                setFilterValue(event.target.value);
                setResult(null);
              }}
            />
          </label>
        )}
      </div>
      {kind === "clean_dataset" && (
        <div className="mt-3 flex flex-wrap gap-4 text-sm">
          <label>
            <input
              type="checkbox"
              checked={cleanDuplicates}
              onChange={(event) => {
                setCleanDuplicates(event.target.checked);
                setResult(null);
              }}
            />{" "}
            {a.removeDuplicates}
          </label>
          <label>
            <input
              type="checkbox"
              checked={cleanMissing}
              onChange={(event) => {
                setCleanMissing(event.target.checked);
                setResult(null);
              }}
            />{" "}
            {a.removeMissing}
          </label>
        </div>
      )}
      <button
        type="button"
        onClick={run}
        disabled={busy || unavailable}
        className="mt-4 min-h-10 rounded-lg bg-primary px-4 text-sm font-medium text-primary-foreground disabled:opacity-40"
      >
        {busy ? a.running : a.run}
      </button>
      {error && (
        <p role="alert" className="mt-3 text-sm text-destructive">
          {error}
        </p>
      )}
      {result && (
        <div className="mt-5 space-y-3" aria-live="polite">
          <h3 className="font-semibold">{a.result}</h3>
          <p className="text-xs text-muted-foreground">
            {a.sourceRows}: {format(result.provenance.source_rows)} · {a.filteredRows}:{" "}
            {format(result.provenance.filtered_rows)}
          </p>
          {groups.length > 0 && (
            <>
              <div className="h-64 w-full" role="img" aria-label={a.group}>
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={groups.slice(0, 12)}>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} />
                    <XAxis dataKey="group" tick={{ fontSize: 11 }} />
                    <YAxis />
                    <Tooltip />
                    <Bar dataKey="value" fill="var(--primary)" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr>
                      <th scope="col" className="p-2 text-start">
                        {a.dimension}
                      </th>
                      <th scope="col" className="p-2 text-end">
                        {a.value}
                      </th>
                      {kind === "analyze_contribution" && (
                        <th scope="col" className="p-2 text-end">
                          {a.share}
                        </th>
                      )}
                    </tr>
                  </thead>
                  <tbody>
                    {groups.map((row) => (
                      <tr key={row.group} className="border-t">
                        <th scope="row" className="p-2 text-start font-normal" dir="auto">
                          {row.group}
                        </th>
                        <td className="p-2 text-end tabular-nums">{format(row.value)}</td>
                        {kind === "analyze_contribution" && (
                          <td className="p-2 text-end tabular-nums">
                            {format(row.share_percent)}%
                          </td>
                        )}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
          {periods.length > 0 && (
            <>
              <div className="h-64 w-full" role="img" aria-label={a.trend}>
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={periods}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="period" />
                    <YAxis />
                    <Tooltip />
                    <Line dataKey="value" stroke="var(--primary)" dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr>
                      <th className="p-2 text-start">{a.period}</th>
                      <th className="p-2 text-end">{a.value}</th>
                      <th className="p-2 text-end">{a.growth}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {periods.map((row) => (
                      <tr key={row.period} className="border-t">
                        <th scope="row" className="p-2 text-start font-normal">
                          {row.period}
                        </th>
                        <td className="p-2 text-end">{format(row.value)}</td>
                        <td className="p-2 text-end">
                          {row.growth_percent == null ? "—" : `${format(row.growth_percent)}%`}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
          {bins.length > 0 && (
            <>
              <div className="h-64 w-full" role="img" aria-label={a.distribution}>
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={bins.map((bin) => ({
                      range: `${format(bin.lower)}–${format(bin.upper)}`,
                      count: bin.count,
                    }))}
                  >
                    <CartesianGrid strokeDasharray="3 3" vertical={false} />
                    <XAxis dataKey="range" tick={{ fontSize: 10 }} />
                    <YAxis allowDecimals={false} />
                    <Tooltip />
                    <Bar dataKey="count" fill="var(--primary)" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr>
                      <th scope="col" className="p-2 text-start">
                        {a.range}
                      </th>
                      <th scope="col" className="p-2 text-end">
                        {a.count}
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    {bins.map((bin, index) => (
                      <tr key={index} className="border-t">
                        <th scope="row" className="p-2 text-start font-normal">
                          {format(bin.lower)} – {format(bin.upper)}
                        </th>
                        <td className="p-2 text-end">{format(bin.count)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
          {details.length > 0 && (
            <dl className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              {details.map(([label, value]) => (
                <div key={label}>
                  <dt className="text-xs text-muted-foreground">{label}</dt>
                  <dd className="font-semibold tabular-nums">{format(value)}</dd>
                </div>
              ))}
            </dl>
          )}
          {kind === "clean_dataset" && (
            <div className="space-y-2">
              <p className="text-xs text-muted-foreground">{a.previewOnly}</p>
              <button
                type="button"
                disabled={busy || !cleanPreviewParameters}
                onClick={() => void exportCleaned()}
                className="min-h-10 rounded-lg border border-primary px-4 text-sm font-medium text-primary disabled:opacity-40"
              >
                {a.exportCleaned}
              </button>
            </div>
          )}
          {result.provenance.limitations.map((limitation) => (
            <p key={limitation} className="text-xs text-muted-foreground">
              {limitation}
            </p>
          ))}
          <p className="text-xs text-muted-foreground">{a.unitsNote}</p>
        </div>
      )}
    </section>
  );
}
