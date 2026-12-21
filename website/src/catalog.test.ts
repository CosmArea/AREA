import { describe, expect, it } from 'vitest';
import type { About, Workflow } from './api';
import { localize, nodeName, route, serviceOf } from './catalog';
import i18n from './i18n';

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

describe('localize', () => {
  const served: About = {
    version: 1,
    services: [
      {
        slug: 'github',
        name: 'GitHub',
        description: 'Issues of your repositories, with your GitHub account.',
        color: '#24292F',
        icon: 'github',
        oauth: true,
        actions: [
          {
            type: 'github.issue_opened',
            name: 'Issue opened',
            description: 'Starts the workflow when an issue is opened on a repository.',
            config: {},
            published_keys: null,
          },
          {
            type: 'github.new_star',
            name: 'New star',
            description: 'A node the clients do not know yet.',
            config: {},
            published_keys: null,
          },
        ],
        reactions: [],
      },
    ],
  };

  it('translates the nodes it knows and keeps the server text for the others', () => {
    const french = localize(served, i18n.getFixedT('fr'));
    const [github] = french.services;
    expect(github.description).toBe('Les issues de tes dépôts, avec ton compte GitHub.');
    expect(github.actions.map((node) => node.name)).toEqual(['Issue ouverte', 'New star']);

    // English is the server's own text.
    expect(localize(served, i18n.getFixedT('en'))).toEqual(served);
  });
});
