import { APP_CONFIG } from "../config";

export class ApiError extends Error {
  status: number;
  errors: string[];

  constructor(message: string, status: number, errors: string[] = []) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.errors = errors;
  }
}

export async function apiFetch<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const url = `${APP_CONFIG.apiBaseUrl}${path}`;
  const res = await fetch(url, options);

  if (!res.ok) {
    let message = `HTTP ${res.status}`;
    let errors: string[] = [];
    try {
      const body = await res.json();
      if (typeof body?.detail === "string") {
        message = body.detail;
      } else if (body?.detail && typeof body.detail === "object") {
        message = body.detail.message || message;
        if (Array.isArray(body.detail.errors)) {
          errors = body.detail.errors;
        }
      }
    } catch {
      // keep default HTTP status message
    }
    throw new ApiError(message, res.status, errors);
  }

  return (await res.json()) as T;
}

export function buildQueryString(params: Record<string, string | number | boolean | undefined | null>): string {
  const sp = new URLSearchParams();
  for (const [key, val] of Object.entries(params)) {
    if (val !== undefined && val !== null && val !== "" && val !== false) {
      sp.set(key, String(val));
    }
  }
  const str = sp.toString();
  return str ? `?${str}` : "";
}
