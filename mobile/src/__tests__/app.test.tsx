// Tests live outside src/app: expo-router would turn every file there into a route.
import { beforeEach, describe, expect, it, jest } from '@jest/globals';
import { fireEvent, render, screen, waitFor } from '@testing-library/react-native';
import * as SecureStore from 'expo-secure-store';
import type { ReactNode } from 'react';
import { Linking } from 'react-native';
import { PaperProvider, Text } from 'react-native-paper';

import LoginScreen from '@/app/login';
import Services from '@/app/(tabs)/services';
import Workflows from '@/app/(tabs)/workflows';
import { normalizeServer } from '@/lib/api';
import { route } from '@/lib/catalog';
import { timeAgo } from '@/lib/format';
import i18n from '@/lib/i18n';
import { SessionProvider, useSession } from '@/lib/session';
import { lightTheme } from '@/theme';

jest.mock('expo-router', () => ({
  router: { push: jest.fn(), replace: jest.fn(), back: jest.fn() },
  // Screens reload when they come into view; under test they are in view once.
  useFocusEffect: (effect: () => void) => require('react').useEffect(effect, [effect]),
}));

type Reply = { status?: number; body?: unknown };

// A fake server: "METHOD /path" -> reply. Returns the mock to read the calls it got.
function fakeServer(routes: Record<string, Reply>) {
  const fetch = jest.fn(async (url: string, init?: RequestInit) => {
    const key = `${init?.method ?? 'GET'} ${new URL(url).pathname}${new URL(url).search}`;
    const reply = routes[key] ??
      routes[key.split('?')[0]] ?? { status: 404, body: { detail: 'Not Found' } };
    const status = reply.status ?? 200;
    return { ok: status < 400, status, json: async () => reply.body ?? null };
  });
  globalThis.fetch = fetch as unknown as typeof globalThis.fetch;
  return fetch;
}

function Token() {
  return <Text>{useSession().token ?? 'no token'}</Text>;
}

// Like the root layout, screens appear once the stored session is read.
function Ready({ children }: { children: ReactNode }) {
  return useSession().ready ? children : null;
}

const wrap = (children: ReactNode) => (
  <PaperProvider theme={lightTheme}>
    <SessionProvider>
      <Ready>{children}</Ready>
    </SessionProvider>
  </PaperProvider>
);

const store = (SecureStore as unknown as { __store: Map<string, string> }).__store;

beforeEach(() => {
  store.clear();
  store.set('area.server', 'http://10.0.2.2:8000');
  void i18n.changeLanguage('en');
});

describe('helpers', () => {
  it('reads a server address the way people type it', () => {
    expect(normalizeServer(' 192.168.1.20:8000/ ')).toBe('http://192.168.1.20:8000');
    expect(normalizeServer('https://area.example.com')).toBe('https://area.example.com');
    expect(normalizeServer('not an address')).toBeNull();
  });

  it('says how long ago, in the chosen language', () => {
    const now = Date.parse('2026-12-21T12:00:00Z');
    expect(timeAgo('2026-12-21T11:55:00Z', 'en', now)).toBe('5 min ago');
    expect(timeAgo('2026-12-21T09:00:00Z', 'fr', now)).toBe('il y a 3 heures');
    expect(timeAgo('2026-12-20T12:00:00Z', 'fr', now)).toBe('hier');
  });

  it('reads a route once per reaction kind', () => {
    const workflow = {
      id: 'w',
      name: 'w',
      enabled: true,
      created_at: '',
      updated_at: '',
      definition: {
        nodes: [
          {
            id: 'start',
            type: 'control' as const,
            control: 'start' as const,
            'event-type': 'github.issue_opened',
          },
          { id: 'a', type: 'reaction' as const, 'reaction-type': 'telegram.send_message' },
          { id: 'b', type: 'reaction' as const, 'reaction-type': 'telegram.send_message' },
        ],
      },
    };
    expect(route(workflow)).toEqual({
      trigger: 'github.issue_opened',
      reactions: ['telegram.send_message'],
    });
  });
});

describe('login', () => {
  it('explains a wrong password, then keeps the token on success', async () => {
    const fetch = fakeServer({
      'POST /auth/login': { status: 401, body: { detail: 'Wrong email or password' } },
    });
    await render(
      wrap(
        <>
          <LoginScreen />
          <Token />
        </>,
      ),
    );

    await fireEvent.changeText(await screen.findByLabelText('Email'), 'me@example.com');
    await fireEvent.changeText(screen.getByLabelText('Password'), 'not-it');
    await fireEvent.press(screen.getByRole('button', { name: 'Log in' }));
    expect(
      await screen.findByText('Wrong email or password. Check both and try again.'),
    ).toBeOnTheScreen();

    fakeServer({ 'POST /auth/login': { body: { access_token: 'jwt', token_type: 'bearer' } } });
    await fireEvent.press(screen.getByRole('button', { name: 'Log in' }));
    expect(await screen.findByText('jwt')).toBeOnTheScreen();
    expect(store.get('area.token')).toBe('jwt');
    expect(fetch.mock.calls[0][0]).toBe('http://10.0.2.2:8000/auth/login');
  });
});

describe('workflows', () => {
  it('turns a workflow off by sending the whole workflow back', async () => {
    store.set('area.token', 'jwt');
    const workflow = {
      id: 'w1',
      name: 'Bugs to Telegram',
      enabled: true,
      created_at: '2026-12-20T10:00:00Z',
      updated_at: '2026-12-20T10:00:00Z',
      definition: {
        workflow: {},
        nodes: [
          { id: 'start', type: 'control', control: 'start', 'event-type': 'github.issue_opened' },
        ],
      },
    };
    const fetch = fakeServer({
      'GET /workflows': { body: [workflow] },
      'GET /workflows/w1': { body: workflow },
      'GET /about.json': { body: { version: 1, services: [] } },
      'GET /runs': { body: { runs: [], last_24h: { success: 0, failed: 0 } } },
      'PUT /workflows/w1': { body: { ...workflow, enabled: false } },
    });
    await render(wrap(<Workflows />));

    await fireEvent(
      await screen.findByLabelText('Turn Bugs to Telegram on or off'),
      'valueChange',
      false,
    );
    expect(await screen.findByText('Off')).toBeOnTheScreen();
    const put = fetch.mock.calls.find(([, init]) => init?.method === 'PUT');
    expect(JSON.parse(put![1]!.body as string)).toEqual({
      name: 'Bugs to Telegram',
      enabled: false,
      definition: workflow.definition,
    });
    expect(new Headers(put![1]!.headers).get('Authorization')).toBe('Bearer jwt');
  });

  it('presses Run only on workflows started by the mobile button', async () => {
    store.set('area.token', 'jwt');
    const workflow = (id: string, name: string, trigger: string) => ({
      id,
      name,
      enabled: true,
      created_at: '2026-12-20T10:00:00Z',
      updated_at: '2026-12-20T10:00:00Z',
      definition: {
        workflow: {},
        nodes: [{ id: 'start', type: 'control', control: 'start', 'event-type': trigger }],
      },
    });
    const button = workflow('w1', 'Ping me', 'area_mobile.button_pressed');
    const github = workflow('w2', 'Bugs to Telegram', 'github.issue_opened');
    const fetch = fakeServer({
      'GET /workflows': { body: [button, github] },
      'GET /workflows/w1': { body: button },
      'GET /workflows/w2': { body: github },
      'GET /about.json': { body: { version: 1, services: [] } },
      'GET /runs': { body: { runs: [], last_24h: { success: 0, failed: 0 } } },
      'POST /mobile/workflows/w1/press': { status: 202, body: { detail: 'Pressed' } },
    });
    await render(wrap(<Workflows />));

    await fireEvent.press(await screen.findByLabelText('Run Ping me'));
    expect(
      await screen.findByText('Pressed: Ping me starts within a few seconds'),
    ).toBeOnTheScreen();
    expect(screen.queryByLabelText('Run Bugs to Telegram')).toBeNull();
    expect(
      fetch.mock.calls.some(
        ([url, init]) => init?.method === 'POST' && url.endsWith('/mobile/workflows/w1/press'),
      ),
    ).toBe(true);
  });
});

describe('services', () => {
  it('asks to connect again when the service refused the access', async () => {
    const github = {
      slug: 'github',
      name: 'GitHub',
      color: '#24292F',
      icon: 'github',
      description: 'Issues and repositories',
      oauth: true,
      actions: [],
      reactions: [],
    };
    const state = { slug: 'github', name: 'GitHub', available: true, connected: false };
    fakeServer({
      'GET /about.json': { body: { version: 1, services: [github] } },
      'GET /services': { body: [{ ...state, needs_reconnect: true }] },
    });
    await render(wrap(<Services />));

    expect(await screen.findByText('Reconnect needed')).toBeOnTheScreen();
    expect(screen.getByText('Reconnect GitHub')).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Disconnect' })).toBeOnTheScreen();
    expect(screen.queryByText('Connected')).toBeNull();
  });

  it('opens the Telegram app to connect Telegram', async () => {
    const openURL = jest.spyOn(Linking, 'openURL').mockResolvedValue(undefined);
    const telegram = {
      slug: 'telegram',
      name: 'Telegram',
      color: '#1B6FA0',
      icon: 'send',
      description: 'Talk with the AREA bot',
      oauth: true,
      actions: [],
      reactions: [],
    };
    const state = { slug: 'telegram', name: 'Telegram', available: true, connected: false };
    const link = 'https://t.me/AreaBot?start=token';
    fakeServer({
      'GET /about.json': { body: { version: 1, services: [telegram] } },
      'GET /services': { body: [{ ...state, needs_reconnect: false }] },
      'GET /services/telegram/connect': { body: { authorize_url: link } },
    });
    await render(wrap(<Services />));

    await fireEvent.press(await screen.findByText('Connect Telegram'));
    await waitFor(() => expect(openURL).toHaveBeenCalledWith(link));
  });
});
