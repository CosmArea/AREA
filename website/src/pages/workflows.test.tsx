import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fakeServer, renderApp } from '../test/render';

const workflow = {
  id: 'w1',
  name: 'Bugs to Telegram',
  enabled: true,
  created_at: '2026-12-20T10:00:00Z',
  updated_at: '2026-12-20T10:00:00Z',
  definition: {
    nodes: [
      {
        id: 'start',
        type: 'control',
        control: 'start',
        'event-type': 'github.issue_opened',
        next: 'send',
      },
      { id: 'send', type: 'reaction', 'reaction-type': 'telegram.send_message', next: 'end' },
      { id: 'end', type: 'control', control: 'end' },
    ],
  },
};
const { definition: _definition, ...summary } = workflow;
const failedRun = {
  id: 'r1',
  workflow_id: 'w1',
  workflow_name: 'Bugs to Telegram',
  status: 'failed',
  started_at: '2026-12-20T11:00:00Z',
  finished_at: '2026-12-20T11:00:01Z',
  payload: { number: 7 },
  error: 'Telegram refused the message',
};
const about = { version: 1, services: [] };

beforeEach(() => localStorage.setItem('area.token', 'jwt'));

describe('workflows', () => {
  it('turns a workflow off by sending it back whole', async () => {
    const fetch = fakeServer({
      'GET /workflows': { body: [summary] },
      'GET /workflows/w1': { body: workflow },
      'GET /about.json': { body: about },
      'GET /runs': { body: { runs: [], last_24h: { success: 0, failed: 0 } } },
      'PUT /workflows/w1': (init) => ({
        body: { ...workflow, ...JSON.parse(init.body as string) },
      }),
    });
    renderApp('/workflows');

    const toggle = await screen.findByRole('switch', { name: 'Turn Bugs to Telegram on or off' });
    expect(toggle).toBeChecked();
    await userEvent.click(toggle);

    expect(await screen.findByRole('switch', { checked: false })).toBeInTheDocument();
    const put = fetch.mock.calls.find(([, init]) => init?.method === 'PUT');
    expect(JSON.parse(put![1].body as string)).toEqual({
      name: 'Bugs to Telegram',
      enabled: false,
      definition: workflow.definition,
    });
  });

  it('deletes a workflow only after confirming', async () => {
    const fetch = fakeServer({
      'GET /workflows': { body: [summary] },
      'GET /workflows/w1': { body: workflow },
      'GET /about.json': { body: about },
      'GET /runs': { body: { runs: [], last_24h: { success: 0, failed: 0 } } },
      'DELETE /workflows/w1': { status: 204 },
    });
    renderApp('/workflows');

    await userEvent.click(
      await screen.findByRole('button', { name: 'Actions for Bugs to Telegram' }),
    );
    await userEvent.click(await screen.findByRole('menuitem', { name: 'Delete' }));
    const dialog = await screen.findByRole('dialog');
    expect(fetch.mock.calls.some(([, init]) => init?.method === 'DELETE')).toBe(false);

    await userEvent.click(within(dialog).getByRole('button', { name: 'Delete for good' }));
    expect(await screen.findByText('No workflow yet')).toBeInTheDocument();
  });

  it('exports a workflow as an .awkfl file named after it', async () => {
    fakeServer({
      'GET /workflows': { body: [summary] },
      'GET /workflows/w1': { body: workflow },
      'GET /about.json': { body: about },
      'GET /runs': { body: { runs: [], last_24h: { success: 0, failed: 0 } } },
    });
    const files: Blob[] = [];
    URL.createObjectURL = (file: Blob) => (files.push(file), 'blob:area');
    URL.revokeObjectURL = () => {};
    const click = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {});
    renderApp('/workflows');

    await userEvent.click(
      await screen.findByRole('button', { name: 'Actions for Bugs to Telegram' }),
    );
    await userEvent.click(await screen.findByRole('menuitem', { name: 'Export as a file' }));

    expect((click.mock.contexts[0] as HTMLAnchorElement).download).toBe('Bugs to Telegram.awkfl');
    expect(JSON.parse(await files[0].text())).toEqual(workflow.definition);
    click.mockRestore();
  });

  it('imports a file as a new workflow that starts off', async () => {
    const fetch = fakeServer({
      'GET /workflows': { body: [] },
      'GET /about.json': { body: about },
      'GET /runs': { body: { runs: [], last_24h: { success: 0, failed: 0 } } },
      'POST /workflows': (init) => ({
        status: 201,
        body: { ...workflow, id: 'w2', ...JSON.parse(init.body as string) },
      }),
    });
    const { container } = renderApp('/workflows');
    await screen.findByText('No workflow yet');
    const input = container.ownerDocument.querySelector('input[type=file]') as HTMLInputElement;

    await userEvent.upload(input, new File(['not json'], 'notes.json'));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      "notes.json isn't a workflow file (.awkfl).",
    );

    const file = JSON.stringify(workflow.definition);
    await userEvent.upload(input, new File([file], 'Bugs to Telegram.awkfl'));
    expect(await screen.findByRole('status')).toHaveTextContent(
      'Bugs to Telegram imported. It stays off until you turn it on.',
    );
    const post = fetch.mock.calls.find(([, init]) => init?.method === 'POST');
    expect(JSON.parse(post![1].body as string)).toEqual({
      name: 'Bugs to Telegram',
      enabled: false,
      definition: workflow.definition,
    });
    expect(
      screen.getByRole('switch', { name: 'Turn Bugs to Telegram on or off' }),
    ).not.toBeChecked();
  });
});

describe('dashboard', () => {
  it('keeps a failed run lit until it is marked as seen', async () => {
    fakeServer({
      'GET /runs': { body: { runs: [failedRun], last_24h: { success: 2, failed: 1 } } },
      'GET /workflows': { body: [summary] },
      'GET /services': {
        body: [
          {
            slug: 'github',
            name: 'GitHub',
            available: true,
            connected: true,
            needs_reconnect: false,
          },
        ],
      },
    });
    renderApp('/');

    const notice = await screen.findByRole('status');
    expect(notice).toHaveTextContent('1 run failed, latest in Bugs to Telegram');
    expect(screen.getAllByText('1/1', { selector: '.figure' })).toHaveLength(2); // workflows, services

    // The reason shows without opening anything: in the notice and on the lit row.
    expect(within(notice).getByText('Telegram refused the message')).toBeInTheDocument();
    const row = screen.getByRole('button', { name: /Bugs to Telegram/, expanded: false });
    expect(row).toHaveTextContent('Telegram refused the message');

    await userEvent.click(within(notice).getByRole('button', { name: 'Mark as seen' }));
    expect(screen.queryByRole('status')).not.toBeInTheDocument();
    expect(localStorage.getItem('area.seenRuns')).toBe('["r1"]');
  });
});
