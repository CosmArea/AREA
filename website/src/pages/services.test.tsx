import { screen } from '@testing-library/react';
import { beforeEach, describe, expect, it } from 'vitest';
import { fakeServer, renderApp } from '../test/render';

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

beforeEach(() => localStorage.setItem('area.token', 'jwt'));

describe('services', () => {
  it.each([
    { connected: true, needs_reconnect: false, buttons: ['Disconnect'] },
    { connected: false, needs_reconnect: true, buttons: ['Reconnect GitHub', 'Disconnect'] },
    { connected: false, needs_reconnect: false, buttons: ['Connect GitHub'] },
  ])(
    'offers $buttons when connected=$connected, needs_reconnect=$needs_reconnect',
    async ({ buttons, ...state }) => {
      fakeServer({
        'GET /about.json': { body: { version: 1, services: [github] } },
        'GET /services': { body: [{ slug: 'github', name: 'GitHub', available: true, ...state }] },
      });
      renderApp('/services');

      for (const name of buttons) {
        expect(await screen.findByRole('button', { name })).toBeInTheDocument();
      }
      expect(screen.queryAllByRole('button', { name: /connect/i })).toHaveLength(buttons.length);
      expect(screen.queryAllByText('Reconnect needed')).toHaveLength(state.needs_reconnect ? 1 : 0);
    },
  );
});
