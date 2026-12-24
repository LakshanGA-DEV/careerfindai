export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly fields: { field: string; message: string }[] = [],
  ) {
    super(message);
  }
}

const OFFLINE = "We could not reach the server. Check your connection and try again.";

export async function api<T = void>(path: string, options: { method?: string; body?: unknown; form?: FormData } = {}): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api/v1${path}`, {
      method: options.method ?? (options.body || options.form ? "POST" : "GET"),
      headers: { ...(options.body === undefined ? undefined : { "Content-Type": "application/json" }), "X-Timezone": Intl.DateTimeFormat().resolvedOptions().timeZone },
      body: options.form ?? (options.body === undefined ? undefined : JSON.stringify(options.body)),
      credentials: "same-origin",
    });
  } catch {
    throw new ApiError(OFFLINE, 0);
  }
  if (response.status === 204) return undefined as T;
  const payload: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const problem = payload as { detail?: unknown; fields?: { field: string; message: string }[] } | null;
    const message = typeof problem?.detail === "string" ? problem.detail : response.status >= 500 ? "The server is not available right now. Please try again shortly." : "That did not work. Please try again.";
    throw new ApiError(message, response.status, problem?.fields);
  }
  return payload as T;
}

export function errorText(error: unknown): string {
  return error instanceof ApiError ? error.message : "Something went wrong. Please try again.";
}
