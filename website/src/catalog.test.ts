import { describe, expect, it } from 'vitest';
import type { About, Workflow } from './api';
import { nodeName, route, serviceOf } from './catalog';

import demoText from '../../docs/examples/github-issue-to-telegram.awkfl?raw';

const demo = JSON.parse(demoText) as Workflow['definition'];

const about = {
  version: 1,
  services: [
    {
      slug: 'github',
      name: 'GitHub',
      actions: [{ type: 'github.issue_opened', name: 'Issue opened' }],
      reactions: [],
    },
  ],
} as unknown as About;

describe('catalog', () => {
  it('reads the route of the demo workflow: one trigger, each reaction kind once', () => {
    const workflow = { definition: demo } as Workflow;
    expect(route(workflow)).toEqual({
      trigger: 'github.issue_opened',
      reactions: ['telegram.send_message'],
    });
  });

  it('names a node type from the catalogue, or shows the raw type', () => {
    expect(serviceOf(about, 'github.issue_opened')?.name).toBe('GitHub');
    expect(nodeName(about, 'github.issue_opened')).toBe('Issue opened');
    expect(nodeName(about, 'telegram.send_message')).toBe('telegram.send_message');
  });
});
