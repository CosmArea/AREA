import { Button, Group, Skeleton, Stack, Text, Title } from '@mantine/core';
import type { ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import { ApiError } from '../api';
import { Icon } from './Icon';

export function PageHeader({
  title,
  sub,
  actions,
}: {
  title: string;
  sub?: ReactNode;
  actions?: ReactNode;
}) {
  return (
    <Group justify="space-between" align="flex-end" mb="xl" gap="md">
      <Stack gap={4}>
        <Title order={1}>{title}</Title>
        {sub && <Text c="dimmed">{sub}</Text>}
      </Stack>
      {actions && <Group gap="sm">{actions}</Group>}
    </Group>
  );
}

// A request that failed: what went wrong, and a way to try again.
export function Failed({ error, onRetry }: { error: ApiError; onRetry: () => void }) {
  const { t } = useTranslation();
  return (
    <Group className="panel" p="lg" justify="space-between" role="alert">
      <Text>
        {error.status === 0 ? t('errors.network') : t('errors.load', { detail: error.message })}
      </Text>
      <Button variant="light" leftSection={<Icon name="refresh" size={18} />} onClick={onRetry}>
        {t('actions.retry')}
      </Button>
    </Group>
  );
}

export function Loading({ rows = 4 }: { rows?: number }) {
  const { t } = useTranslation();
  return (
    <Stack gap="sm" aria-busy="true" aria-label={t('actions.loading')}>
      {Array.from({ length: rows }, (_, index) => (
        <Skeleton key={index} height={48} radius="md" />
      ))}
    </Stack>
  );
}

// An empty list that says what to do next.
export function Empty({
  icon,
  title,
  children,
}: {
  icon: string;
  title: string;
  children?: ReactNode;
}) {
  return (
    <Stack className="panel" p="xl" align="center" gap="sm" ta="center">
      <span style={{ color: 'var(--mantine-color-cosmos-5)' }}>
        <Icon name={icon} size={40} />
      </span>
      <Text fw={700} size="lg">
        {title}
      </Text>
      {children}
    </Stack>
  );
}
