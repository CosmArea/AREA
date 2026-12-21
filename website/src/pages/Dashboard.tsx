import { Anchor, Button, Group, Stack, Text, Title } from '@mantine/core';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router';
import type { Connection, RecentRuns, WorkflowSummary } from '../api';
import { Icon } from '../components/Icon';
import { Empty, Failed, Loading, PageHeader } from '../components/PageHeader';
import { RunBoard, useSeenRuns } from '../components/RunBoard';
import { useApi } from '../useApi';
import classes from './Dashboard.module.css';

function Figure({ value, label, tone }: { value: string; label: string; tone?: 'failed' }) {
  return (
    <div>
      <div className="figure" style={tone ? { color: 'var(--area-failed)' } : undefined}>
        {value}
      </div>
      <Text size="sm" c="dimmed">
        {label}
      </Text>
    </div>
  );
}

function partOfDay(hour: number): 'morning' | 'afternoon' | 'evening' {
  if (hour >= 5 && hour < 12) return 'morning';
  return hour >= 12 && hour < 18 ? 'afternoon' : 'evening';
}

export function Dashboard() {
  const { t } = useTranslation();
  const recent = useApi<RecentRuns>('/runs?limit=10');
  const workflows = useApi<WorkflowSummary[]>('/workflows');
  const connections = useApi<Connection[]>('/services');
  const { seen, markSeen } = useSeenRuns();

  const runs = recent.data?.runs ?? [];
  const unseen = runs.filter((run) => run.status === 'failed' && !seen.has(run.id));
  const active = workflows.data?.filter((workflow) => workflow.enabled).length;
  const connected = connections.data?.filter((connection) => connection.connected).length;
  const reachable = connections.data?.filter((connection) => connection.available).length;
  const dash = '–';

  return (
    <>
      <PageHeader
        title={t(`dashboard.greeting.${partOfDay(new Date().getHours())}`)}
        sub={recent.data && (unseen.length === 0 ? t('dashboard.calm') : t('dashboard.attention'))}
        actions={
          <>
            <Button
              component={Link}
              to="/workflows"
              variant="default"
              leftSection={<Icon name="transit-connection-variant" size={18} />}
            >
              {t('dashboard.workflows')}
            </Button>
            <Button
              component={Link}
              to="/services"
              variant="default"
              leftSection={<Icon name="puzzle-plus-outline" size={18} />}
            >
              {t('dashboard.connect')}
            </Button>
            <Button
              component={Link}
              to="/workflows/new"
              leftSection={<Icon name="plus" size={18} />}
            >
              {t('workflows.new')}
            </Button>
          </>
        }
      />

      <Stack gap="lg">
        {unseen.length > 0 && (
          <Group className={classes.notice} justify="space-between" role="status">
            <Group gap="sm" wrap="nowrap">
              <Icon name="alert-circle" size={24} />
              <Stack gap={2} miw={0}>
                <Text fw={600}>
                  {t('dashboard.failed', { count: unseen.length })}{' '}
                  <Anchor component={Link} to={`/workflows/${unseen[0].workflow_id}/runs`} inherit>
                    {unseen[0].workflow_name}
                  </Anchor>
                </Text>
                {unseen[0].error && <Text size="sm">{unseen[0].error}</Text>}
              </Stack>
            </Group>
            <Button
              variant="white"
              color="dark"
              size="xs"
              onClick={() => markSeen(unseen.map((run) => run.id))}
            >
              {t('dashboard.allSeen')}
            </Button>
          </Group>
        )}

        <section className="panel segments" aria-label={t('dashboard.summary')}>
          <Figure
            value={active === undefined ? dash : `${active}/${workflows.data?.length ?? 0}`}
            label={t('dashboard.active')}
          />
          <Figure
            value={connected === undefined ? dash : `${connected}/${reachable ?? 0}`}
            label={t('dashboard.services')}
          />
          <Figure
            value={recent.data ? String(recent.data.last_24h.success) : dash}
            label={t('dashboard.success24')}
          />
          <Figure
            value={recent.data ? String(recent.data.last_24h.failed) : dash}
            label={t('dashboard.failed24')}
            tone={recent.data?.last_24h.failed ? 'failed' : undefined}
          />
        </section>

        <section aria-labelledby="recent-runs">
          <Group justify="space-between" mb="sm">
            <Title order={2} id="recent-runs">
              {t('dashboard.recent')}
            </Title>
            <Button
              variant="subtle"
              size="xs"
              leftSection={<Icon name="refresh" size={16} />}
              onClick={recent.reload}
            >
              {t('actions.refresh')}
            </Button>
          </Group>
          {recent.error ? (
            <Failed error={recent.error} onRetry={recent.reload} />
          ) : !recent.data ? (
            <Loading />
          ) : runs.length === 0 ? (
            <Empty icon="clock-outline" title={t('dashboard.emptyTitle')}>
              <Text c="dimmed" maw="36rem">
                {workflows.data?.length ? t('dashboard.emptyWaiting') : t('dashboard.emptyNew')}
              </Text>
            </Empty>
          ) : (
            <div className="panel" style={{ overflow: 'hidden' }}>
              <RunBoard runs={runs} withWorkflow seen={seen} markSeen={markSeen} />
            </div>
          )}
        </section>
      </Stack>
    </>
  );
}
