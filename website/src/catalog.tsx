import { Tooltip } from '@mantine/core';
import type { TFunction } from 'i18next';
import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';
import type { About, AwkflNode, NodeType, Service, Workflow } from './api';
import { useApi } from './useApi';
import { Icon } from './components/Icon';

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
  const nodes: AwkflNode[] = workflow.definition.nodes ?? [];
  const start = nodes.find((node) => node.control === 'start');
  // Two branches often end with the same reaction: show each kind once.
  const reactions = new Set(
    nodes.filter((node) => node.type === 'reaction').map((node) => node['reaction-type'] ?? ''),
  );
  return { trigger: start?.['event-type'], reactions: [...reactions] };
}

export function ServiceMark({
  service,
  size = 32,
  label,
  icon,
}: {
  service: Service | undefined;
  size?: number;
  label?: string;
  icon?: string; // for the builder's own steps (message, condition), which have no service
}) {
  const mark = (
    <span
      className="service-mark"
      style={{
        width: size,
        height: size,
        background: service?.color ?? 'var(--mantine-color-cosmos-7)',
      }}
      role={label ? 'img' : undefined}
      aria-label={label}
    >
      <Icon name={icon ?? service?.icon ?? 'puzzle-outline'} size={Math.round(size * 0.6)} />
    </span>
  );
  return label ? (
    <Tooltip label={label} withArrow>
      {mark}
    </Tooltip>
  ) : (
    mark
  );
}

// The server describes its catalogue in English. The clients translate the services and nodes they
// know (the "catalog" keys, French only) and keep the server's text for the others.
export function localize(about: About, t: TFunction): About {
  const text = (key: string, fallback: string) => t(key, { defaultValue: fallback });
  const node = (item: NodeType): NodeType => ({
    ...item,
    name: text(`catalog.${item.type}.name`, item.name),
    description: text(`catalog.${item.type}.description`, item.description),
  });
  return {
    ...about,
    services: about.services.map((service) => ({
      ...service,
      name: text(`catalog.${service.slug}.name`, service.name),
      description: text(`catalog.${service.slug}.description`, service.description),
      actions: service.actions.map(node),
      reactions: service.reactions.map(node),
    })),
  };
}

// GET /about.json, in the current language.
export function useAbout() {
  const { t } = useTranslation();
  const about = useApi<About>('/about.json');
  const data = useMemo(() => about.data && localize(about.data, t), [about.data, t]);
  return { ...about, data };
}
