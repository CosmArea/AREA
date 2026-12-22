import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it } from 'vitest';
import demoText from '../../../docs/examples/github-issue-to-telegram.awkfl?raw';
import { fakeServer, renderApp } from '../test/render';

const text = { type: 'string' };
const about = {
  version: 1,
  services: [
    {
      slug: 'github',
      name: 'GitHub',
      description: '',
      color: '#24292F',
      icon: 'github',
      oauth: true,
      actions: [
        {
          type: 'github.issue_opened',
          name: 'Issue opened',
          description: 'Starts on a new issue.',
          config: { properties: { owner: text, repo: text }, required: ['owner', 'repo'] },
          published_keys: ['number', 'title', 'labels', 'url'],
        },
      ],
      reactions: [],
    },
    {
      slug: 'telegram',
      name: 'Telegram',
      description: '',
      color: '#1B6FA0',
      icon: 'send',
      oauth: false,
      actions: [],
      reactions: [
        {
          type: 'telegram.send_message',
          name: 'Send message',
          description: 'Sends a text.',
          config: { properties: { chat_id: { type: 'integer' } }, required: ['chat_id'] },
          published_keys: ['message_id'],
        },
      ],
    },
  ],
};
const demo = {
  id: 'w1',
  name: 'Bugs to Telegram',
  enabled: true,
  created_at: '2026-12-20T10:00:00Z',
  updated_at: '2026-12-20T10:00:00Z',
  definition: JSON.parse(demoText),
};
// jsdom can leave a reopened menu's fade-in at display: none; the menu is open all the same.
const menuItem = (name: string) => screen.findByRole('menuitem', { name, hidden: true });

const base = {
  'GET /about.json': { body: about },
  'GET /services': {
    body: [
      { slug: 'github', name: 'GitHub', available: true, connected: true, needs_reconnect: false },
    ],
  },
  'GET /workflows': { body: [] },
  'GET /runs': { body: { runs: [], last_24h: { success: 0, failed: 0 } } },
};

beforeEach(() => localStorage.setItem('area.token', 'jwt'));

describe('workflow builder', () => {
  it('creates a workflow: trigger, message with a piece of data, reaction', async () => {
    const fetch = fakeServer({ ...base, 'POST /workflows': { status: 201, body: demo } });
    renderApp('/workflows/new');

    await userEvent.type(await screen.findByLabelText(/Name/), 'New issues');
    // GitHub is the only service with triggers: its list opens right away.
    await userEvent.click(screen.getByRole('button', { name: /Issue opened/ }));
    await userEvent.type(screen.getByLabelText(/Owner/), 'CosmArea');
    await userEvent.type(screen.getByLabelText(/Repository/), 'testrepo');

    await userEvent.click(screen.getByRole('button', { name: 'Add a step' }));
    await userEvent.click(await menuItem('Message'));
    await userEvent.type(screen.getByLabelText('Text'), 'New: ');
    await userEvent.click(screen.getByRole('button', { name: 'title' }));

    await userEvent.click(screen.getByRole('button', { name: 'Add a step' }));
    await userEvent.click(await menuItem('Reaction'));
    // Telegram is the only service with reactions: its list opens right away.
    await userEvent.click(screen.getByRole('button', { name: /Send message/ }));
    await userEvent.type(screen.getByLabelText(/Chat ID/), '42');

    await userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(await screen.findByRole('heading', { name: 'My workflows' })).toBeInTheDocument();
    const post = fetch.mock.calls.find(([, init]) => init.method === 'POST');
    expect(JSON.parse(post![1].body as string)).toEqual({
      name: 'New issues',
      enabled: true,
      definition: {
        workflow: {},
        nodes: [
          {
            id: 'start',
            type: 'control',
            control: 'start',
            'event-type': 'github.issue_opened',
            config: { owner: 'CosmArea', repo: 'testrepo' },
            next: 'step_1',
          },
          {
            id: 'step_1',
            type: 'transform',
            transform: '{"text": "New: " & input.title}',
            next: 'step_2',
          },
          {
            id: 'step_2',
            type: 'reaction',
            'reaction-type': 'telegram.send_message',
            config: { chat_id: 42 },
            next: 'end',
          },
          { id: 'end', type: 'control', control: 'end' },
        ],
      },
    });
  });

  it('says what is missing instead of sending an incomplete workflow', async () => {
    const fetch = fakeServer(base);
    renderApp('/workflows/new');
    await userEvent.click(await screen.findByRole('button', { name: 'Save' }));

    expect(screen.getByText('Pick a trigger first.')).toBeInTheDocument();
    expect(screen.getByText('Required')).toBeInTheDocument(); // the name
    expect(fetch.mock.calls.some(([, init]) => init.method === 'POST')).toBe(false);
  });

  it('opens the demo workflow and shows the server refusal on the step it names', async () => {
    fakeServer({
      ...base,
      'GET /workflows/w1': { body: demo },
      'PUT /workflows/w1': {
        status: 400,
        body: { detail: "Invalid workflow: node 'true_2' has an invalid config" },
      },
    });
    renderApp('/workflows/w1/edit');

    const branch = await screen.findByRole('region', { name: 'If yes' });
    expect(
      within(branch).getByDisplayValue('Bug #{{number}}: {{title}} {{url}}'),
    ).toBeInTheDocument();
    expect(screen.getByDisplayValue('bug')).toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: 'Save' }));
    const alert = await within(branch).findByRole('alert');
    expect(alert).toHaveTextContent("node 'true_2' has an invalid config");
  });
});
