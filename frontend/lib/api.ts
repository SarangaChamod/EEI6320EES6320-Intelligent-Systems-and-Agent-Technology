const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api";

export class ApiError extends Error {
  constructor(public status: number, message: string, public fieldErrors: Record<string, string> = {}) {
    super(message);
    this.name = "ApiError";
  }
}

export async function apiRequest<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers: { "Content-Type": "application/json", ...options?.headers },
  });

  if (!response.ok) {
    const body = await response.json().catch(() => null) as { detail?: unknown } | null;
    const fields: Record<string, string> = {};
    let message = `API request failed: ${response.status}`;
    if (typeof body?.detail === "string") message = body.detail;
    else if (Array.isArray(body?.detail)) {
      const messages = body.detail.map((entry: unknown) => {
        const item = entry && typeof entry === "object" ? entry as { loc?: unknown; msg?: unknown } : {};
        const field = Array.isArray(item.loc) ? item.loc.filter((part) => typeof part === "string" && part !== "body").join(".") : "";
        const detail = typeof item.msg === "string" ? item.msg : "Invalid value";
        if (field) fields[field] = detail;
        return field ? `${field.replaceAll("_", " ")}: ${detail}` : detail;
      });
      if (messages.length) message = messages.join("; ");
    }
    throw new ApiError(response.status, message, fields);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

export { API_BASE_URL };
