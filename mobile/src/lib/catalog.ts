import type { About, Service, Workflow } from './api';

// A node type belongs to the service named by its prefix: github.issue_opened -> github.
export function serviceOf(about: About | undefined, type: string | undefined): Service | undefined {
  return about?.services.find((service) => service.slug === type?.split('.')[0]);
}

export function nodeName(about: About | undefined, type: string | undefined): string {
  const service = serviceOf(about, type);
  const node = [...(service?.actions ?? []), ...(service?.reactions ?? [])].find(
    (candidate) => candidate.type === type,
  );
  return node?.name ?? type ?? '';
}

// The trigger's type, then the reactions' types, in the order the nodes are listed.
export function route(workflow: Workflow): { trigger?: string; reactions: string[] } {
  const nodes = workflow.definition.nodes ?? [];
  const start = nodes.find((node) => node.control === 'start');
  // Two branches often end with the same reaction: show each kind once.
  const reactions = new Set(
    nodes.filter((node) => node.type === 'reaction').map((node) => node['reaction-type'] ?? ''),
  );
  return { trigger: start?.['event-type'], reactions: [...reactions] };
}
