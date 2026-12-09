import type { Dictionary } from "@/i18n/translations";
import { ApiError } from "./client";

export function datasetErrorMessage(error: unknown, t: Dictionary): string {
  if (!(error instanceof ApiError)) return t.dataset.failed;
  if (error.status === 0) return t.dataset.unavailable;
  if (error.status === 404) return t.dataset.notFound;
  if (error.status === 413) return t.dataset.tooLarge;
  if (error.status === 415) return t.dataset.unsupported;
  if (error.status === 422) return t.dataset.invalid;
  return t.dataset.failed;
}
