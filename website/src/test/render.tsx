import { MantineProvider } from '@mantine/core';
import { render } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import { vi } from 'vitest';
import { AppRoutes } from '../App';
import { AuthProvider } from '../auth';
import i18n from '../i18n';
import { theme } from '../theme';

// Renders the whole app at a path, in English.
export function renderApp(path: string) {
  void i18n.changeLanguage('en');
  return render(
    <MantineProvider theme={theme}>
      <AuthProvider>
        <MemoryRouter initialEntries={[path]}>
          <AppRoutes />
        </MemoryRouter>
      </AuthProvider>
    </MantineProvider>,
  );
}

type Reply = { status?: number; body?: unknown };

// A fake server: "METHOD /path" -> reply. Returns the mock to read the calls it got.
export function fakeServer(routes: Record<string, Reply | ((init: RequestInit) => Reply)>) {
  const fetch = vi.fn(async (url: string, init: RequestInit) => {
    const key = `${init?.method ?? 'GET'} ${new URL(url).pathname}${new URL(url).search}`;
    const route = routes[key] ?? routes[key.split('?')[0]];
    const reply = typeof route === 'function' ? route(init) : route;
    if (!reply) return new Response(JSON.stringify({ detail: 'Not Found' }), { status: 404 });
    const status = reply.status ?? 200;
    return new Response(status === 204 ? null : JSON.stringify(reply.body ?? null), { status });
  });
  vi.stubGlobal('fetch', fetch);
  return fetch;
}
