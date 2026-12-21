import { Anchor, Badge, Button, Group, Stack, Text, UnstyledButton } from '@mantine/core';
import { useState, type CSSProperties } from 'react';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router';
import type { About, Connection, Service } from '../api';
import { ServiceMark } from '../catalog';
import { Icon } from '../components/Icon';
import classes from './Builder.module.css';

// Services as colored cards, then the chosen service's triggers or reactions.
export function NodePicker({
  about,
  connections,
  side,
  onPick,
}: {
  about: About;
  connections: Connection[] | undefined;
  side: 'actions' | 'reactions';
  onPick: (type: string) => void;
}) {
  const { t } = useTranslation();
  const services = about.services.filter((service) => service[side].length > 0);
  const [open, setOpen] = useState<Service | undefined>(
    services.length === 1 ? services[0] : undefined,
  );

  if (!open)
    return (
      <div className={classes.services} role="group" aria-label={t('builder.pickService')}>
        {services.map((service) => (
          <UnstyledButton
            key={service.slug}
            className={classes.service}
            style={{ '--service': service.color } as CSSProperties}
            onClick={() => setOpen(service)}
          >
            <ServiceMark service={service} size={36} />
            <Text fw={700}>{service.name}</Text>
          </UnstyledButton>
        ))}
      </div>
    );

  const needsAccount =
    open.oauth && !connections?.find((connection) => connection.slug === open.slug)?.connected;
  return (
    <Stack gap="sm">
      <Group justify="space-between">
        <Group gap="sm">
          <ServiceMark service={open} size={32} />
          <Text fw={700}>{open.name}</Text>
          {needsAccount && (
            <Badge variant="light" color="yellow">
              {t('builder.toConnect')}
            </Badge>
          )}
        </Group>
        {services.length > 1 && (
          <Button
            variant="subtle"
            size="xs"
            leftSection={<Icon name="arrow-left" size={16} />}
            onClick={() => setOpen(undefined)}
          >
            {t('builder.otherService')}
          </Button>
        )}
      </Group>
      {needsAccount && (
        <Text size="sm" c="dimmed">
          {t('builder.connectFirst', { name: open.name })}{' '}
          <Anchor component={Link} to="/services" target="_blank">
            {t('nav.services')}
          </Anchor>
        </Text>
      )}
      {open[side].map((node) => (
        <UnstyledButton key={node.type} className={classes.node} onClick={() => onPick(node.type)}>
          <Text fw={600}>{node.name}</Text>
          <Text size="sm" c="dimmed">
            {node.description}
          </Text>
        </UnstyledButton>
      ))}
    </Stack>
  );
}
