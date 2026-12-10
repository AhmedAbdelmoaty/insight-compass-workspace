import { API_BASE_URL, ApiError, apiRequest } from "./client";

export type ColumnProfile = {
  name: string;
  type: "number" | "date" | "text";
  missing_count: number;
  unique_count: number;
  min: number | null;
  max: number | null;
  mean: number | null;
};

export type QualityWarning = {
  kind: "missing" | "duplicate" | "mixed_types" | "unnamed_header";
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
};
