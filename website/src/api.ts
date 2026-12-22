// The AREA server's HTTP API, as described by its OpenAPI document (GET /openapi.json).

export const API_URL: string = import.meta.env.VITE_API_URL ?? 'http://localhost:8000';

const TOKEN_KEY = 'area.token';

// shortcut: the token lives in localStorage (readable by any script on the page); move it to an
// httpOnly cookie when the server sets one.
export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (token: string) => localStorage.setItem(TOKEN_KEY, token),
  clear: () => localStorage.removeItem(TOKEN_KEY),
};

export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

// Errors are {"detail": "..."}; validation errors (422) carry a list of {"msg": "..."}.
function detailOf(body: unknown): string | undefined {
  const detail = (body as { detail?: unknown } | null)?.detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) return detail.map((item: { msg?: string }) => item.msg).join(', ');
  return undefined;
}

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = tokenStore.get();
  const headers = new Headers(init.headers);
  if (init.body !== undefined) headers.set('Content-Type', 'application/json');
  if (token) headers.set('Authorization', `Bearer ${token}`);

  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, { ...init, headers });
  } catch {
    throw new ApiError(0, 'network');
  }
  if (response.status === 204) return undefined as T;
  const body: unknown = await response.json().catch(() => null);
  if (!response.ok) throw new ApiError(response.status, detailOf(body) ?? response.statusText);
  return body as T;
}

export const send = (method: string, body?: unknown): RequestInit => ({
  method,
  body: body === undefined ? undefined : JSON.stringify(body),
});

// Response bodies.

export type RunStatus = 'pending' | 'running' | 'success' | 'failed';

export interface Run {
  id: string;
  status: RunStatus;
  started_at: string;
  finished_at: string | null;
  payload: unknown;
  error: string | null;
}

export interface UserRun extends Run {
  workflow_id: string;
  workflow_name: string;
}

export interface RecentRuns {
  runs: UserRun[];
  last_24h: { success: number; failed: number };
}

export interface WorkflowSummary {
  id: string;
  name: string;
  enabled: boolean;
  created_at: string;
  updated_at: string;
}

export interface AwkflNode {
  id: string;
  type: 'control' | 'transform' | 'reaction';
  next?: string;
  control?: 'start' | 'end' | 'if';
  'event-type'?: string;
  'reaction-type'?: string;
  config?: Record<string, unknown>;
  condition?: string;
  next_true?: string;
  next_false?: string;
  transform?: string;
}

export interface Workflow extends WorkflowSummary {
  definition: { workflow?: Record<string, unknown>; nodes: AwkflNode[] };
}

export interface Connection {
  slug: string;
  name: string;
  available: boolean;
  connected: boolean;
  /** The service refused the access it gave (revoked, expired): connect again. */
  needs_reconnect: boolean;
}

export interface NodeType {
  type: string;
  name: string;
  description: string;
  config: Record<string, unknown>;
  published_keys: string[] | null;
}

export interface Service {
  slug: string;
  name: string;
  description: string;
  color: string;
  icon: string;
  oauth: boolean;
  actions: NodeType[];
  reactions: NodeType[];
}

export interface About {
  version: number;
  services: Service[];
}
