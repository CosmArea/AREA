import { API_URL } from '../config.ts'
import { getToken } from './token.ts'


export class ApiError extends Error {
  status: number;
  detail: unknown;

  constructor(status: number, detail: unknown) {
    super(`HTTP ${status}`);
    this.status = status;
    this.detail = detail;
  }
}

export async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {

  const headers = new Headers(init.headers)
  headers.set('Accept', 'application/json')
  // Without it, fetch sends a string body as text/plain and FastAPI rejects it (422).
  if (init.body) headers.set('Content-Type', 'application/json')

  const token = getToken()
  if (token)
      headers.set(`Authorization`, `Bearer ${token}`)

  const res: Response = await fetch(`${API_URL}${path}`, {...init, headers})

  if (!res.ok) {
    const body = await res.json().catch(() => null); // check if body s empty
    throw new ApiError(res.status, body?.detail);
  }

  if (res.status === 204)
    return undefined as T

  return res.json() as Promise<T>
}
