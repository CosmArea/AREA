import { API_URL } from '../config.ts'
import { getToken } from './token.ts'


export class ApiError extends Error {
  constructor(
    public status: number,
    public detail: unknown,
  ) {
    super(`HTTP ${status}`);
  }
}

export async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {

  const headers = new Headers(init.headers)
  headers.set('Accept', 'application/json')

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
