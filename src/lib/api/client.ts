/**
 * Thin HTTP client for the future independent backend API.
 * Set VITE_API_BASE_URL (e.g. https://api.example.com) to point the app at it.
 * No endpoints are called yet.
 */
export const API_BASE_URL: string = import.meta.env["VITE_API_BASE_URL"] ?? "";

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

export async function apiRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  if (!API_BASE_URL) throw new ApiError(0, "API base URL is not configured (VITE_API_BASE_URL).");
  const isForm = init.body instanceof FormData;
  const res = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: { Accept: "application/json", ...(isForm ? {} : { "Content-Type": "application/json" }), ...init.headers },
  });
  if (!res.ok) throw new ApiError(res.status, res.statusText);
  return (await res.json()) as T;
}
