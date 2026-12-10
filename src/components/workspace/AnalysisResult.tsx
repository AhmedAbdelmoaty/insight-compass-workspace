import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { useState } from "react";
import { useI18n } from "@/i18n/I18nProvider";
import type { WorkflowResponse } from "@/lib/api/endpoints";

export function AnalysisResult({ analysis, dashboard = false }: { analysis: WorkflowResponse; dashboard?: boolean }) {
  const [selectedGroup, setSelectedGroup] = useState("");
  const { t, locale } = useI18n();
  const c = t.chat;
  const format = (value: number | null | undefined) =>
    value == null
      ? "—"
      : new Intl.NumberFormat(locale === "ar" ? "ar-EG" : "en-US", {
          maximumFractionDigits: 3,
        }).format(value);
  const quality = analysis.evidence.find((item) => item.tool === "check_data_quality");
  const summary = analysis.evidence.find((item) =>
    ["describe_column", "calculate_kpis"].includes(item.tool),
  );
  const group = analysis.evidence.find((item) => item.tool === "group_and_aggregate");
  const trend = analysis.evidence.find((item) => item.tool === "analyze_trends");
  const distribution = analysis.evidence.find((item) => item.tool === "analyze_distribution");
  const outliers = analysis.evidence.find((item) => item.tool === "detect_outliers");
  const correlation = analysis.evidence.find((item) => item.tool === "analyze_correlation");
  const missing = quality?.result.missing_by_column
    ? Object.values(quality.result.missing_by_column).reduce((sum, count) => sum + count, 0)
    : 0;
  const groupRows = group?.result.groups?.slice(0, 10) ?? [];
  const visibleGroups = selectedGroup
    ? groupRows.filter((row) => row.group === selectedGroup)
    : groupRows;
  const leadingGroup = groupRows[0];
  const trendRows = trend?.result.periods?.slice(-12) ?? [];
  const bins = distribution?.result.bins ?? [];
  const label = (text: string) => (text.length > 12 ? `${text.slice(0, 11)}…` : text);
  return (
    <div className={dashboard ? "grid grid-cols-1 gap-4 text-sm xl:grid-cols-2 [&>div]:col-span-full [&>p]:col-span-full [&>section]:bg-card" : "space-y-4 text-sm"}>
      {analysis.ai_answer && (
        <p dir="auto" className={dashboard ? "whitespace-pre-wrap rounded-xl border border-border bg-card p-4" : "whitespace-pre-wrap"}>
          {analysis.ai_answer}
        </p>
      )}
      {(analysis.ai_status === "failed" || analysis.ai_status === "unavailable") && (
        <p
          role="alert"
          className="rounded-lg border border-destructive/30 bg-destructive/5 p-3 text-destructive"
        >
          {c.providerFailed}{" "}
          {analysis.limitations?.[0]?.includes("429") ? analysis.limitations[0] : ""}
        </p>
      )}
      {analysis.ai_status === "local_only" && (
        <p className="text-muted-foreground">{c.localOnly}</p>
      )}
      <div className={dashboard ? "grid grid-cols-2 gap-3 sm:grid-cols-3 xl:grid-cols-5 [&>span]:rounded-xl [&>span]:border [&>span]:border-border [&>span]:bg-card [&>span]:p-4 [&>span]:text-base [&>span]:font-medium" : "flex flex-wrap gap-2"}>
        {quality && (
          <>
            <span className="rounded-lg bg-muted px-3 py-1.5">
              {c.missing}: {format(missing)}
            </span>
            <span className="rounded-lg bg-muted px-3 py-1.5">
              {c.duplicates}: {format(quality.result.duplicate_rows)}
            </span>
          </>
        )}
        {summary?.result.non_missing != null && summary.result.mean != null && (
          <>
            <span className="rounded-lg bg-muted px-3 py-1.5">
              {summary.result.column} · {c.total}: {format(summary.result.sum)}
            </span>
            <span className="rounded-lg bg-muted px-3 py-1.5">
              {c.values}: {format(summary.result.non_missing)}
            </span>
            <span className="rounded-lg bg-muted px-3 py-1.5">
              {c.mean}: {format(summary.result.mean)}
            </span>
          </>
        )}
        {outliers?.result.outlier_count != null && (
          <span className="rounded-lg bg-muted px-3 py-1.5">
            {c.potentialOutliers}: {format(outliers.result.outlier_count)}
          </span>
        )}
      </div>
      {(missing > 0 || (outliers?.result.outlier_count ?? 0) > 0) && (
        <p className="rounded-lg border border-border bg-muted/40 p-3 text-muted-foreground">
          {c.cleaningProposal} {missing > 0 ? c.missingProposal : ""}{" "}
          {(outliers?.result.outlier_count ?? 0) > 0 ? c.outlierProposal : ""}
        </p>
      )}
      {groupRows.length > 0 && (
        <section
          aria-label={c.comparison}
          className="min-w-0 space-y-2 rounded-xl border border-border p-3"
        >
          <h3 className="font-semibold">{c.comparison}</h3>
          {groupRows.length > 1 && (
            <label className="flex items-center gap-2 text-xs text-muted-foreground">
              {c.filterGroup}
              <select
                className="max-w-48 rounded-md border border-border bg-background px-2 py-1"
                value={selectedGroup}
                onChange={(event) => setSelectedGroup(event.target.value)}
              >
                <option value="">{c.allGroups}</option>
                {groupRows.map((row) => (
                  <option key={row.group} value={row.group}>
                    {row.group}
                  </option>
                ))}
              </select>
            </label>
          )}
          <p className="text-muted-foreground">
            {c.leading}: <span dir="auto">{leadingGroup?.group}</span> (
            {format(leadingGroup?.value)}
            ). {c.compareCaution}
          </p>
          <div className="h-64 min-w-0" role="img" aria-label={c.comparison}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={visibleGroups} margin={{ top: 8, right: 12, bottom: 15, left: 0 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis
                  dataKey="group"
                  tickFormatter={label}
                  angle={-25}
                  textAnchor="end"
                  height={70}
                  interval={0}
                  tick={{ fontSize: 11 }}
                />
                <YAxis width={48} tick={{ fontSize: 11 }} />
                <Tooltip formatter={(value) => format(Number(value))} />
                <Bar dataKey="value" fill="#A61E25" maxBarSize={56} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <p className="text-xs text-muted-foreground">{c.followUpComparison}</p>
        </section>
      )}
      {trendRows.length > 0 && (
        <section
          aria-label={c.trend}
          className="min-w-0 space-y-2 rounded-xl border border-border p-3"
        >
          <h3 className="font-semibold">{c.trend}</h3>
          <p className="text-muted-foreground">
            {c.latestPeriod}: {trendRows.at(-1)?.period} · {format(trendRows.at(-1)?.value)}.{" "}
            {c.trendCaution}
          </p>
          <div className="h-64 min-w-0" role="img" aria-label={c.trend}>
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={trendRows} margin={{ top: 8, right: 12, bottom: 8, left: 0 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="period" tick={{ fontSize: 11 }} />
                <YAxis width={48} tick={{ fontSize: 11 }} />
                <Tooltip formatter={(value) => format(Number(value))} />
                <Line
                  dataKey="value"
                  stroke="#A61E25"
                  strokeWidth={2}
                  dot={{ r: 3 }}
                  activeDot={{ r: 5 }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
          <p className="text-xs text-muted-foreground">{c.followUpTrend}</p>
        </section>
      )}
      {bins.length > 0 && (
        <section
          aria-label={c.distribution}
          className="min-w-0 space-y-2 rounded-xl border border-border p-3"
        >
          <h3 className="font-semibold">{c.distribution}</h3>
          <p className="text-muted-foreground">{c.distributionNote}</p>
          <div className="h-64 min-w-0" role="img" aria-label={c.distribution}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={bins.map((bin) => ({
                  range: `${format(bin.lower)}–${format(bin.upper)}`,
                  count: bin.count,
                }))}
                margin={{ top: 8, right: 12, bottom: 15, left: 0 }}
              >
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis
                  dataKey="range"
                  tickFormatter={label}
                  angle={-25}
                  textAnchor="end"
                  height={70}
                  tick={{ fontSize: 11 }}
                />
                <YAxis width={48} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#A61E25" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>
      )}
      {!!correlation?.result.points?.length && (
        <section
          aria-label={c.relationship}
          className="min-w-0 space-y-2 rounded-xl border border-border p-3"
        >
          <h3 className="font-semibold">{c.relationship}</h3>
          <p className="text-muted-foreground">
            {c.correlation}: {format(correlation.result.pearson_r)}. {c.correlationCaution}
          </p>
          <div className="h-64 min-w-0" role="img" aria-label={c.relationship}>
            <ResponsiveContainer width="100%" height="100%">
              <ScatterChart margin={{ top: 8, right: 12, bottom: 16, left: 0 }}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis
                  type="number"
                  dataKey="x"
                  name={correlation.result.first ?? "x"}
                  tick={{ fontSize: 11 }}
                />
                <YAxis
                  type="number"
                  dataKey="y"
                  name={correlation.result.second ?? "y"}
                  width={48}
                  tick={{ fontSize: 11 }}
                />
                <Tooltip
                  cursor={{ strokeDasharray: "3 3" }}
                  formatter={(value) => format(Number(value))}
                />
                <Scatter data={correlation.result.points} fill="#A61E25" />
              </ScatterChart>
            </ResponsiveContainer>
          </div>
          <p className="text-xs text-muted-foreground">{c.followUpRelationship}</p>
        </section>
      )}
      {outliers?.result.q1 != null &&
        outliers.result.q3 != null &&
        outliers.result.whisker_low != null &&
        outliers.result.whisker_high != null &&
        (() => {
          const result = outliers.result;
          const low = result.min ?? result.whisker_low!;
          const high = result.max ?? result.whisker_high!;
          const position = (value: number) => 35 + ((value - low) / (high - low || 1)) * 330;
          return (
            <section
              aria-label={c.boxPlot}
              className="min-w-0 space-y-2 rounded-xl border border-border p-3"
            >
              <h3 className="font-semibold">{c.boxPlot}</h3>
              <p className="text-muted-foreground">
                {format(result.outlier_count)} {c.potentialOutliers}. {c.outlierCaution}
              </p>
              <div className="overflow-x-auto">
                <svg
                  viewBox="0 0 400 110"
                  className="h-28 min-w-[300px] w-full"
                  role="img"
                  aria-label={c.boxPlot}
                >
                  <line
                    x1={position(result.whisker_low!)}
                    x2={position(result.whisker_high!)}
                    y1="50"
                    y2="50"
                    stroke="#A61E25"
                    strokeWidth="2"
                  />
                  <line
                    x1={position(result.whisker_low!)}
                    x2={position(result.whisker_low!)}
                    y1="34"
                    y2="66"
                    stroke="#A61E25"
                    strokeWidth="2"
                  />
                  <line
                    x1={position(result.whisker_high!)}
                    x2={position(result.whisker_high!)}
                    y1="34"
                    y2="66"
                    stroke="#A61E25"
                    strokeWidth="2"
                  />
                  <rect
                    x={position(result.q1!)}
                    y="29"
                    width={Math.max(1, position(result.q3!) - position(result.q1!))}
                    height="42"
                    fill="#A61E2526"
                    stroke="#A61E25"
                    strokeWidth="2"
                  />
                  <line
                    x1={position(result.median!)}
                    x2={position(result.median!)}
                    y1="29"
                    y2="71"
                    stroke="#A61E25"
                    strokeWidth="2"
                  />
                  <text x="35" y="99" fontSize="11" fill="currentColor">
                    {format(low)}
                  </text>
                  <text x="365" y="99" textAnchor="end" fontSize="11" fill="currentColor">
                    {format(high)}
                  </text>
                </svg>
              </div>
              <p className="text-xs text-muted-foreground">{c.followUpOutliers}</p>
            </section>
          );
        })()}
      {analysis.assumptions?.length > 0 && (
        <div>
          <h3 className="font-medium">{c.assumptions}</h3>
          <ul className="mt-1 list-inside list-disc text-muted-foreground">
            {analysis.assumptions.map((item) => (
              <li key={item} dir="auto">
                {item}
              </li>
            ))}
          </ul>
        </div>
      )}
      {analysis.interpretation && analysis.interpretation.length > 0 && (
        <div className="space-y-2">
          <h3 className="font-semibold">{c.aiInsights}</h3>
          {analysis.interpretation.map((item, index) => (
            <p key={index} className="border-s-2 border-primary ps-3" dir="auto">
              {item.text}
            </p>
          ))}
        </div>
      )}
      {analysis.clarification_questions.length > 0 && (
        <div>
          <h3 className="font-medium">{c.clarify}</h3>
          <ul className="mt-1 list-inside list-disc">
            {analysis.clarification_questions.map((item, index) => (
              <li key={index} dir="auto">
                {item}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
