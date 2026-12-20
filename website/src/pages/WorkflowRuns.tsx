import { Anchor, Button, Group, Text } from '@mantine/core';
import { useTranslation } from 'react-i18next';
import { Link, useParams } from 'react-router';
import type { Run, Workflow } from '../api';
import { Icon } from '../components/Icon';
import { Empty, Failed, Loading, PageHeader } from '../components/PageHeader';
import { RunBoard, useSeenRuns } from '../components/RunBoard';
import { useApi } from '../useApi';

export function WorkflowRuns() {
  const { t } = useTranslation();
  const { id = '' } = useParams();
  const workflow = useApi<Workflow>(`/workflows/${id}`);
  const runs = useApi<Run[]>(`/workflows/${id}/runs`);
  const { seen, markSeen } = useSeenRuns();

  return (
    <>
      <Anchor
        component={Link}
        to="/workflows"
        size="sm"
        mb="xs"
        display="inline-flex"
        style={{ alignItems: 'center', gap: 4 }}
      >
        <Icon name="arrow-left" size={16} />
        {t('nav.workflows')}
      </Anchor>
      <PageHeader
        title={workflow.data?.name ?? t('runs.title')}
        sub={t('runs.sub')}
        actions={
          <Button
            variant="default"
            leftSection={<Icon name="refresh" size={18} />}
            onClick={runs.reload}
            loading={runs.loading && runs.data !== undefined}
          >
            {t('actions.refresh')}
          </Button>
        }
      />
      {workflow.error?.status === 404 ? (
        <Empty icon="help-circle-outline" title={t('runs.notFound')}>
          <Anchor component={Link} to="/workflows">
            {t('nav.workflows')}
          </Anchor>
        </Empty>
      ) : runs.error ? (
        <Failed error={runs.error} onRetry={runs.reload} />
      ) : !runs.data ? (
        <Loading />
      ) : runs.data.length === 0 ? (
        <Empty icon="clock-outline" title={t('runs.emptyTitle')}>
          <Text c="dimmed" maw="36rem">
            {workflow.data?.enabled ? t('runs.emptyOn') : t('runs.emptyOff')}
          </Text>
        </Empty>
      ) : (
        <div className="panel" style={{ overflow: 'hidden' }}>
          <RunBoard runs={runs.data} withWorkflow={false} seen={seen} markSeen={markSeen} />
          <Group p="sm" px="1.25rem" className="board-row">
            <Text size="sm" c="dimmed">
              {t('runs.limit')}
            </Text>
          </Group>
        </div>
      )}
    </>
  );
}
