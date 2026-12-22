// The AREA server's HTTP API, as described by its OpenAPI document (GET /openapi.json).
// The app talks to the server whose address the user typed; the session sets it here.

let server = '';
let token: string | null = null;

export const connection = {
  set(next: { server?: string; token?: string | null }) {
    if (next.server !== undefined) server = next.server;
    if (next.token !== undefined) token = next.token;
  },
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

export async function api<T>(path: string, init: RequestInit = {}, base = server): Promise<T> {
  const headers = new Headers(init.headers);
  if (init.body !== undefined) headers.set('Content-Type', 'application/json');
  if (token) headers.set('Authorization', `Bearer ${token}`);

  let response: Response;
  try {
    response = await fetch(`${base}${path}`, { ...init, headers });
  } catch {
    throw new ApiError(0, 'network');
  }
  if (response.status === 204) return undefined as T;
  const body: unknown = await response.json().catch(() => null);
  if (!response.ok) throw new ApiError(response.status, detailOf(body) ?? String(response.status));
  return body as T;
}

export const send = (method: string, body?: unknown): RequestInit => ({
  method,
  body: body === undefined ? undefined : JSON.stringify(body),
});

// "192.168.1.20:8000/" -> "http://192.168.1.20:8000"; null when it can't be an address.
export function normalizeServer(input: string): string | null {
  const trimmed = input.trim().replace(/\/+$/, '');
  const withScheme = /^https?:\/\//i.test(trimmed) ? trimmed : `http://${trimmed}`;
  return /^https?:\/\/[^\s/?#]+$/i.test(withScheme) ? withScheme : null;
}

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
  control?: 'start' | 'end' | 'if';
  'event-type'?: string;
  'reaction-type'?: string;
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
