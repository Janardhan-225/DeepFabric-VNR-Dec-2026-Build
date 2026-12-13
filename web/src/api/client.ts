/**
 * API client. Unwraps { data, statusCode, message } and throws ApiError, with the
 * API's error code in `code`, for error responses.
 */
export class ApiError extends Error {
  constructor(public status: number, public code: string) {
    super(code);
  }
}

type Envelope<T> = { data: T; statusCode: number; message: string };

async function request<T>(method: string, path: string, body?: unknown, headers?: Record<string, string>, onResponse?: (res: Response) => void): Promise<T> {
  const res = await fetch(`/api/v1${path}`, {
    method,
    signal: AbortSignal.timeout(20000),
    headers: { 'Content-Type': 'application/json', ...headers },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (res.status === 204) return undefined as T;
  onResponse?.(res);
  const json = (await res.json().catch(() => null)) as Envelope<T> | { statusCode: number; message: string } | null;
  if (!res.ok || !json) {
    throw new ApiError(res.status, json?.message ?? 'NETWORK_ERROR');
  }
  return (json as Envelope<T>).data;
}

export const api = {
  get: <T>(path: string, onResponse?: (res: Response) => void) => request<T>('GET', path, undefined, undefined, onResponse),
  post: <T>(path: string, body?: unknown, headers?: Record<string, string>) => request<T>('POST', path, body, headers),
  put: <T>(path: string, body?: unknown) => request<T>('PUT', path, body),
  del: <T>(path: string) => request<T>('DELETE', path),
};
