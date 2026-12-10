import { API_BASE_URL, ApiError, apiRequest } from "./client";

export type ColumnProfile = {
  name: string;
  role?: "identifier" | "dimension" | "measure" | "date";
  type: "number" | "date" | "text";
  missing_count: number;
  unique_count: number;
  min: number | null;
  max: number | null;
  mean: number | null;
};

export type QualityWarning = {
  kind: string;
  column?: string;
  count: number;
};

export type DatasetProfile = {
  id: string;
  name: string;
  sheets: string[];
  sheet: string | null;
  row_count: number;
  column_count: number;
  missing_cells: number;
  duplicate_rows: number;
  columns: ColumnProfile[];
  warnings: QualityWarning[];
  preview: (string | number | null)[][];
  structure?: {
    header_row: number;
    skipped_leading_rows: number;
    header_confidence: string;
    inferred_headers: boolean;
    duplicate_header_aliases: string[];
  };
};

export type AnalysisOperation = "count" | "sum" | "mean";
export type AnalysisResult = {
  dataset_id: string;
  sheet: string | null;
  group_by: string;
  metric: string | null;
  operation: AnalysisOperation;
  rows: { group: string; value: number }[];
  total_groups: number;
  truncated: boolean;
  source_rows: number;
  used_rows: number;
};

export type ToolResult = {
  tool: string;
  result: {
    columns?: { name: string; type: string }[];
    column?: string;
    rows?: number;
    missing_by_column?: Record<string, number>;
    duplicate_rows?: number;
    groups?: { group: string; value: number; share_percent?: number }[];
    periods?: { period: string; value: number; growth_percent: number | null }[];
    total_groups?: number;
    non_missing?: number;
    missing?: number;
    mean?: number;
    median?: number;
    sum?: number;
    min?: number;
    max?: number;
    std_sample?: number | null;
    paired_rows?: number;
    pearson_r?: number | null;
    first?: string;
    second?: string;
    points?: { x: number; y: number }[];
    outlier_count?: number | null;
    lower_bound?: number;
    upper_bound?: number;
    q1?: number;
    q3?: number;
    whisker_low?: number;
    whisker_high?: number;
    total_difference?: number | null;
    mean_difference?: number | null;
    bins?: { lower: number; upper: number; count: number }[];
    findings?: { kind: string; column?: string; count?: number; percent?: number }[];
    rows_before?: number;
    rows_after?: number;
    removed_rows?: number;
  };
  provenance: {
    source_rows: number;
    filtered_rows: number;
    limitations: string[];
    missing_treatment: string;
  };
};

export const ACTIVE_DATASET_KEY = "analyst-ai-active-dataset";

export type Insight = {
  kind:
    "missing_values" | "duplicate_rows" | "segment_difference" | "concentration" | "period_change";
  score: number;
  evidence: {
    count?: number;
    column?: string;
    percent?: number;
    highest_group?: string;
    highest_sum?: number;
    lowest_group?: string;
    lowest_sum?: number;
    difference?: number;
    group?: string;
    share_percent?: number;
    sum?: number;
    total?: number;
    previous_period?: string;
    previous_sum?: number;
    current_period?: string;
    current_sum?: number;
    growth_percent?: number | null;
  };
  scope: { source_rows: number; used_rows: number };
  limitations: string[];
  classification: "observation";
};

export type InsightResponse = {
  dataset_id: string;
  sheet: string | null;
  findings: Insight[];
  method: string;
};

export type PowerBiGuidance = {
  dataset_id: string;
  sheet: string | null;
  source_rows: number;
  grain: string;
  numeric_candidates: string[];
  dimension_candidates: string[];
  date_candidates: string[];
  measures: { name: string; dax: string; status: string }[];
  power_query_checks: { column: string; missing_count: number; action: string }[];
  limitations: string[];
  sources: string[];
};

export type WorkflowResponse = {
  ai_answer?: string | null;
  mode: "analyst" | "thinking";
  provider_state: "unconfigured" | "configured";
  ai_status: "local_only" | "unavailable" | "responded" | "failed";
  usage: { input_tokens: number | null; output_tokens: number | null } | null;
  plan: { step: number; tool: string; parameters: Record<string, unknown> }[];
  knowledge: { id: string; guidance: string; source: string; verification: string }[];
  evidence: ToolResult[];
  thinking_prompts: string[];
  interpretation:
    | {
        kind: "hypothesis" | "recommendation" | "limitation";
        text: string;
        evidence_ids: string[];
      }[]
    | null;
  limitations: string[];
  clarification_questions: string[];
  clarification_codes: string[];
  assumptions: string[];
  story: {
    question: string;
    executive_summary: null;
    findings: {
      kind: string;
      evidence_id: string;
      values: Record<string, unknown>;
      classification: "computed_fact";
    }[];
    chart_specs: {
      type: string;
      evidence_id: string;
      category: string;
      value: string;
      limit: number;
    }[];
    limitations: string[];
    clarification_questions: string[];
    interpretation_status: "deterministic_evidence_only";
  };
};

export type AiStatus = {
  state: "configured" | "missing_key" | "missing_model";
  provider: "gemini";
  model: string | null;
  calls_enabled: boolean;
  consent_required: boolean;
  message: string;
};

export const api = {
  uploadDataset(file: File, onProgress?: (percent: number) => void): Promise<DatasetProfile> {
    if (!API_BASE_URL) return Promise.reject(new ApiError(0, "API base URL is not configured"));
    return new Promise((resolve, reject) => {
      const request = new XMLHttpRequest();
      request.open("POST", `${API_BASE_URL}/datasets`);
      request.responseType = "json";
      request.upload.onprogress = (event) => {
        if (event.lengthComputable) onProgress?.(Math.round((event.loaded / event.total) * 100));
      };
      request.onload = () => {
        if (request.status >= 200 && request.status < 300)
          resolve(request.response as DatasetProfile);
        else reject(new ApiError(request.status, request.response?.detail ?? "Upload failed"));
      };
      request.onerror = () => reject(new ApiError(0, "Could not reach the API"));
      const body = new FormData();
      body.append("file", file);
      request.send(body);
    });
  },
  getDataset: (id: string, sheet?: string) =>
    apiRequest<DatasetProfile>(
      `/datasets/${encodeURIComponent(id)}${sheet ? `?sheet=${encodeURIComponent(sheet)}` : ""}`,
    ),
  deleteDataset: (id: string) =>
    apiRequest<void>(`/datasets/${encodeURIComponent(id)}`, { method: "DELETE" }),
  analyzeDataset: (
    id: string,
    input: {
      sheet?: string | null;
      group_by: string;
      operation: AnalysisOperation;
      metric?: string | null;
    },
  ) =>
    apiRequest<AnalysisResult>(`/datasets/${encodeURIComponent(id)}/analyze`, {
      method: "POST",
      body: JSON.stringify(input),
    }),
  originalUrl: (id: string) => `${API_BASE_URL}/datasets/${encodeURIComponent(id)}/original`,
  exportUrl: (id: string, sheet?: string | null) =>
    `${API_BASE_URL}/datasets/${encodeURIComponent(id)}/export.xlsx${sheet ? `?sheet=${encodeURIComponent(sheet)}` : ""}`,
  runTool: (id: string, sheet: string | null, tool: string, parameters: Record<string, unknown>) =>
    apiRequest<ToolResult>(`/datasets/${encodeURIComponent(id)}/tools`, {
      method: "POST",
      body: JSON.stringify({ sheet, tool, parameters }),
    }),
  async exportCleaned(
    id: string,
    input: {
      sheet: string | null;
      parameters: Record<string, unknown>;
      expected_rows_after: number;
      confirm: true;
      reason?: string;
    },
  ): Promise<Blob> {
    if (!API_BASE_URL) throw new ApiError(0, "API base URL is not configured");
    const response = await fetch(
      `${API_BASE_URL}/datasets/${encodeURIComponent(id)}/cleaned.xlsx`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(input),
      },
    );
    if (!response.ok) {
      const body = await response.json().catch(() => null);
      throw new ApiError(response.status, body?.detail ?? "Cleaned export failed");
    }
    return response.blob();
  },
  createCleaned: (
    id: string,
    input: {
      sheet: string | null;
      parameters: Record<string, unknown>;
      expected_rows_after: number;
      confirm: true;
      reason: string;
    },
  ) =>
    apiRequest<DatasetProfile>(`/datasets/${encodeURIComponent(id)}/cleaned`, {
      method: "POST",
      body: JSON.stringify(input),
    }),
  discoverInsights: (
    id: string,
    input: {
      sheet: string | null;
      metric?: string | undefined;
      group_by?: string | undefined;
      date_column?: string | undefined;
    },
  ) =>
    apiRequest<InsightResponse>(`/datasets/${encodeURIComponent(id)}/insights`, {
      method: "POST",
      body: JSON.stringify(input),
    }),
  async buildReport(
    id: string,
    input: {
      sheet: string | null;
      metric: string;
      group_by: string | null;
      date_column: string | null;
      include_data: boolean;
    },
  ): Promise<Blob> {
    if (!API_BASE_URL) throw new ApiError(0, "API base URL is not configured");
    const response = await fetch(`${API_BASE_URL}/datasets/${encodeURIComponent(id)}/report.xlsx`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(input),
    });
    if (!response.ok) {
      const body = await response.json().catch(() => null);
      throw new ApiError(response.status, body?.detail ?? "Report generation failed");
    }
    return response.blob();
  },
  getPowerBiGuidance: (id: string, sheet?: string | null, metric?: string | null) => {
    const query = new URLSearchParams();
    if (sheet) query.set("sheet", sheet);
    if (metric) query.set("metric", metric);
    return apiRequest<PowerBiGuidance>(`/datasets/${encodeURIComponent(id)}/power-bi?${query}`);
  },
  runWorkflow: (
    id: string,
    input: {
      sheet: string | null;
      question: string;
      mode: "analyst" | "thinking";
      language?: "en" | "ar";
      steps: { tool: string; parameters: Record<string, unknown> }[];
      metric?: string | null;
      group_by?: string | null;
      date_column?: string | null;
      aggregation?: "count" | "sum" | "mean" | null;
      business_context?: string | null;
      previous_questions?: string[];
      consent_external_ai?: boolean;
      share_column_names?: boolean;
    },
  ) =>
    apiRequest<WorkflowResponse>(`/datasets/${encodeURIComponent(id)}/workflow`, {
      method: "POST",
      body: JSON.stringify(input),
    }),
  getAiStatus: () => apiRequest<AiStatus>("/ai/status"),
};
