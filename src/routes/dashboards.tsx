import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { Link } from "@tanstack/react-router";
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
import { ACTIVE_DATASET_KEY, api, type DatasetProfile, type ToolResult } from "@/lib/api/endpoints";

export const Route = createFileRoute("/dashboards")({
  head: () => ({
    meta: [
      { title: "Dashboards — The Analyst AI" },
      {
        name: "description",
        content: "Dashboards in The Analyst AI, the AI data analysis workspace.",
      },
      { property: "og:title", content: "Dashboards — The Analyst AI" },
      {
        property: "og:description",
        content: "Dashboards in The Analyst AI, the AI data analysis workspace.",
      },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: Page,
});

function Page() {
  const { t, locale } = useI18n();
  const c = t.dashboardPage;
  const [dataset, setDataset] = useState<DatasetProfile | null>(null);
  const [metric, setMetric] = useState("");
  const [group, setGroup] = useState("");
  const [date, setDate] = useState("");
  const [filterColumn, setFilterColumn] = useState("");
  const [filterValue, setFilterValue] = useState("");
  const [kpi, setKpi] = useState<ToolResult | null>(null);
  const [groups, setGroups] = useState<ToolResult | null>(null);
  const [trend, setTrend] = useState<ToolResult | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const format = (value: number | null | undefined) =>
    value == null
      ? "—"
      : new Intl.NumberFormat(locale === "ar" ? "ar-EG" : "en-US", {
          maximumFractionDigits: 4,
        }).format(value);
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
  const reset = () => {
    setKpi(null);
    setGroups(null);
    setTrend(null);
  };
  const calculate = async () => {
    if (!dataset || !metric) return;
    setBusy(true);
    setError("");
    reset();
    const filters =
      filterColumn && filterValue.trim()
        ? [{ column: filterColumn, operator: "eq", value: filterValue.trim() }]
        : [];
    try {
      const [summary, comparison, timeline] = await Promise.all([
        api.runTool(dataset.id, dataset.sheet, "calculate_kpis", { column: metric, filters }),
        group && group !== metric
          ? api.runTool(dataset.id, dataset.sheet, "group_and_aggregate", {
              group_by: group,
              metric,
              operation: "sum",
              filters,
            })
          : Promise.resolve(null),
        date
          ? api.runTool(dataset.id, dataset.sheet, "analyze_trends", {
              date_column: date,
              metric,
              operation: "sum",
              period: "month",
              filters,
            })
          : Promise.resolve(null),
      ]);
      setKpi(summary);
      setGroups(comparison);
      setTrend(timeline);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : c.failed);
    } finally {
      setBusy(false);
    }
  };
  const fieldClass = "mt-1 w-full rounded-lg border border-input bg-background px-3 py-2 text-sm";
  const groupRows = groups?.result.groups ?? [];
  const trendRows = trend?.result.periods ?? [];
  return (
    <main className="mx-auto w-full max-w-6xl space-y-5 px-4 py-6 sm:px-6">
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
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <label className="text-sm">
              {c.metric}
              <select
                className={fieldClass}
                value={metric}
                onChange={(event) => {
                  setMetric(event.target.value);
                  reset();
                }}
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
                onChange={(event) => {
                  setGroup(event.target.value);
                  reset();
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
            <label className="text-sm">
              {c.date}
              <select
                className={fieldClass}
                value={date}
                onChange={(event) => {
                  setDate(event.target.value);
                  reset();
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
            <label className="text-sm">
              {c.filter}
              <select
                className={fieldClass}
                value={filterColumn}
                onChange={(event) => {
                  setFilterColumn(event.target.value);
                  reset();
                }}
              >
                <option value="">{c.allRows}</option>
                {dataset.columns
                  .filter((x) => x.type !== "date")
                  .map((x) => (
                    <option key={x.name}>{x.name}</option>
                  ))}
              </select>
            </label>
            {filterColumn && (
              <label className="text-sm">
                {c.exactValue}
                <input
                  className={fieldClass}
                  value={filterValue}
                  onChange={(event) => {
                    setFilterValue(event.target.value);
                    reset();
                  }}
                />
              </label>
            )}
          </div>
          <button
            type="button"
            disabled={busy || !metric}
            onClick={calculate}
            className="min-h-10 rounded-lg bg-primary px-4 text-sm font-medium text-primary-foreground disabled:opacity-40"
          >
            {busy ? c.running : c.update}
          </button>
        </>
      )}
      {kpi && (
        <div aria-live="polite" className="space-y-5">
          <p className="text-xs text-muted-foreground">
            {c.scope}: {format(kpi.provenance.filtered_rows)} / {format(kpi.provenance.source_rows)}{" "}
            · {c.units}
          </p>
          <dl className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            {(
              [
                [c.total, kpi.result.sum],
                [c.average, kpi.result.mean],
                [c.median, kpi.result.median],
                [c.records, kpi.result.non_missing],
              ] satisfies [string, number | null | undefined][]
            ).map(([label, value]) => (
              <div key={label} className="rounded-lg border border-border p-3">
                <dt className="text-xs text-muted-foreground">{label}</dt>
                <dd className="mt-1 text-xl font-semibold tabular-nums">{format(value)}</dd>
              </div>
            ))}
          </dl>
          <div className="grid gap-5 lg:grid-cols-2">
            {groupRows.length > 0 && (
              <section className="min-w-0 rounded-lg border border-border p-4">
                <h2 className="font-semibold">{c.comparison}</h2>
                <p className="text-xs text-muted-foreground">{c.topGroups}</p>
                <div className="mt-3 h-64" role="img" aria-label={c.comparison}>
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={groupRows.slice(0, 10)}>
                      <CartesianGrid strokeDasharray="3 3" vertical={false} />
                      <XAxis dataKey="group" tick={{ fontSize: 11 }} />
                      <YAxis />
                      <Tooltip />
                      <Bar dataKey="value" fill="var(--primary)" />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
                <div className="max-h-48 overflow-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr>
                        <th className="p-2 text-start">{group}</th>
                        <th className="p-2 text-end">{c.total}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {groupRows.map((row) => (
                        <tr key={row.group} className="border-t">
                          <th scope="row" className="p-2 text-start font-normal" dir="auto">
                            {row.group}
                          </th>
                          <td className="p-2 text-end tabular-nums">{format(row.value)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            )}
            {trendRows.length > 0 && (
              <section className="min-w-0 rounded-lg border border-border p-4">
                <h2 className="font-semibold">{c.trend}</h2>
                <p className="text-xs text-muted-foreground">{c.missingPeriods}</p>
                <div className="mt-3 h-64" role="img" aria-label={c.trend}>
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={trendRows}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="period" />
                      <YAxis />
                      <Tooltip />
                      <Line dataKey="value" stroke="var(--primary)" dot={false} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
                <div className="max-h-48 overflow-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr>
                        <th className="p-2 text-start">{c.period}</th>
                        <th className="p-2 text-end">{c.total}</th>
                        <th className="p-2 text-end">{c.growth}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {trendRows.map((row) => (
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
              </section>
            )}
          </div>
          <p className="text-xs text-muted-foreground">{c.method}</p>
        </div>
      )}
    </main>
  );
}
