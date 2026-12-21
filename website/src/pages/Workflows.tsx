import {
  ActionIcon,
  Button,
  FileButton,
  Group,
  Menu,
  Modal,
  Stack,
  Switch,
  Text,
} from '@mantine/core';
import { useEffect, useState, type CSSProperties } from 'react';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router';
import {
  api,
  ApiError,
  send,
  type About,
  type RecentRuns,
  type Workflow,
  type WorkflowSummary,
} from '../api';
import { nodeName, route, serviceOf, ServiceMark } from '../catalog';
import { Icon } from '../components/Icon';
import { Empty, Failed, Loading, PageHeader } from '../components/PageHeader';
import { StatusLabel, useSeenRuns } from '../components/RunBoard';
import { timeAgo } from '../format';
import { useApi } from '../useApi';
import { errorText } from './Login';

// The full workflows: the list only gives summaries, and the card shows the route.
// shortcut: one GET per workflow; add the definition to GET /workflows if lists grow past ~30.
function useFullWorkflows(summaries: WorkflowSummary[] | undefined) {
  const [workflows, setWorkflows] = useState<Workflow[] | undefined>();
  useEffect(() => {
    if (!summaries) return;
    let current = true;
    Promise.all(summaries.map((summary) => api<Workflow>(`/workflows/${summary.id}`))).then(
      (loaded) => current && setWorkflows(loaded),
      () => current && setWorkflows([]),
    );
    return () => {
      current = false;
    };
  }, [summaries]);
  return [workflows, setWorkflows] as const;
}

// A workflow is shared as a plain .awkfl file (the format of docs/examples), named after it.
// Secrets are only paths into the platform's store, so the file holds no secret value.
function exportWorkflow(workflow: Workflow) {
  const file = new Blob([`${JSON.stringify(workflow.definition, null, 2)}\n`], {
    type: 'application/json',
  });
  const link = document.createElement('a');
  link.href = URL.createObjectURL(file);
  link.download = `${workflow.name.replace(/[\\/:*?"<>|]/g, '-')}.awkfl`;
  link.click();
  URL.revokeObjectURL(link.href);
}

// Where a workflow goes: the trigger's service, then its reactions', named in words.
function Route({ workflow, about }: { workflow: Workflow; about: About | undefined }) {
  const { trigger, reactions } = route(workflow);
  return (
    <Stack gap={6}>
      <Group gap={6} wrap="nowrap" aria-hidden="true">
        <ServiceMark service={serviceOf(about, trigger)} />
        <span style={{ color: 'var(--mantine-color-dimmed)' }}>
          <Icon name="arrow-right" size={18} />
        </span>
        {reactions.map((type) => (
          <ServiceMark key={type} service={serviceOf(about, type)} />
        ))}
      </Group>
      <Text className="route-words">
        {nodeName(about, trigger)} → {reactions.map((type) => nodeName(about, type)).join(', ')}
      </Text>
    </Stack>
  );
}

function WorkflowCard({
  workflow,
  about,
  last,
  unseen,
  onToggle,
  onDelete,
}: {
  workflow: Workflow;
  about: About | undefined;
  last: RecentRuns['runs'][number] | undefined;
  unseen: number;
  onToggle: (enabled: boolean) => Promise<void>;
  onDelete: () => void;
}) {
  const { t, i18n } = useTranslation();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | undefined>();

  const toggle = async (enabled: boolean) => {
    setBusy(true);
    setError(undefined);
    try {
      await onToggle(enabled);
    } catch (caught) {
      setError(errorText(caught, t));
    } finally {
      setBusy(false);
    }
  };

  return (
    <li
      className="panel card"
      data-failed={unseen > 0 || undefined}
      style={{ '--service': serviceOf(about, route(workflow).trigger)?.color } as CSSProperties}
    >
      <Group className="card-band" justify="space-between" wrap="nowrap">
        <Text fw={700} size="lg" truncate>
          {workflow.name}
        </Text>
        <Menu position="bottom-end" withinPortal>
          <Menu.Target>
            <ActionIcon
              variant="subtle"
              color="gray"
              size="lg"
              aria-label={t('workflows.menu', { name: workflow.name })}
            >
              <Icon name="dots-vertical" />
            </ActionIcon>
          </Menu.Target>
          <Menu.Dropdown>
            <Menu.Item
              component={Link}
              to={`/workflows/${workflow.id}/edit`}
              leftSection={<Icon name="pencil-outline" size={18} />}
            >
              {t('workflows.edit')}
            </Menu.Item>
            <Menu.Item
              component={Link}
              to={`/workflows/${workflow.id}/runs`}
              leftSection={<Icon name="history" size={18} />}
            >
              {t('workflows.runs')}
            </Menu.Item>
            <Menu.Item
              onClick={() => exportWorkflow(workflow)}
              leftSection={<Icon name="tray-arrow-down" size={18} />}
            >
              {t('workflows.export')}
            </Menu.Item>
            <Menu.Item
              color="red"
              onClick={onDelete}
              leftSection={<Icon name="trash-can-outline" size={18} />}
            >
              {t('workflows.delete')}
            </Menu.Item>
          </Menu.Dropdown>
        </Menu>
      </Group>
      <Stack p="lg" gap="md">
        <Route workflow={workflow} about={about} />
        <Group justify="space-between" gap="sm">
          <Switch
            checked={workflow.enabled}
            disabled={busy}
            onChange={(event) => void toggle(event.currentTarget.checked)}
            label={workflow.enabled ? t('workflows.on') : t('workflows.off')}
            aria-label={t('workflows.toggle', { name: workflow.name })}
          />
          {unseen > 0 ? (
            <Link to={`/workflows/${workflow.id}/runs`} className="lit-chip">
              {t('workflows.unseen', { count: unseen })}
            </Link>
          ) : last ? (
            <Link
              to={`/workflows/${workflow.id}/runs`}
              style={{
                display: 'flex',
                gap: 8,
                alignItems: 'center',
                textDecoration: 'none',
                color: 'inherit',
              }}
            >
              <StatusLabel status={last.status} />
              <Text span size="sm" c="dimmed">
                {timeAgo(last.started_at, i18n.language)}
              </Text>
            </Link>
          ) : (
            <Text size="sm" c="dimmed">
              {t('workflows.noRun')}
            </Text>
          )}
        </Group>
        {error && (
          <Text size="sm" c="var(--area-failed)" role="alert">
            {error}
          </Text>
        )}
      </Stack>
    </li>
  );
}

export function Workflows() {
  const { t } = useTranslation();
  const list = useApi<WorkflowSummary[]>('/workflows');
  const about = useApi<About>('/about.json');
  // shortcut: the last run comes from the 50 most recent runs; a quiet workflow shows none.
  const recent = useApi<RecentRuns>('/runs?limit=50');
  const [workflows, setWorkflows] = useFullWorkflows(list.data);
  const [deleting, setDeleting] = useState<Workflow | undefined>();
  const [deleteError, setDeleteError] = useState<string | undefined>();
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<{ text: string; failed?: boolean } | undefined>();

  // An imported workflow starts off: its config (a chat id, a repository) may be someone else's.
  const importFile = async (file: File | null) => {
    if (!file) return;
    setNotice(undefined);
    let definition: unknown;
    try {
      definition = JSON.parse(await file.text());
    } catch {
      setNotice({ failed: true, text: t('workflows.importNotJson', { file: file.name }) });
      return;
    }
    const name =
      file.name
        .replace(/\.(awkfl|json)$/i, '')
        .trim()
        .slice(0, 100) || t('workflows.importedName');
    try {
      const saved = await api<Workflow>(
        '/workflows',
        send('POST', { name, enabled: false, definition }),
      );
      setWorkflows((all) => [...(all ?? []), saved]);
      setNotice({ text: t('workflows.imported', { name }) });
    } catch (caught) {
      const reason = errorText(caught as ApiError, t);
      setNotice({ failed: true, text: t('workflows.importRefused', { file: file.name, reason }) });
    }
  };
  const importButton = (
    <FileButton onChange={(file) => void importFile(file)} accept=".awkfl,.json,application/json">
      {(props) => (
        <Button {...props} variant="default" leftSection={<Icon name="tray-arrow-up" size={18} />}>
          {t('workflows.import')}
        </Button>
      )}
    </FileButton>
  );

  // PUT takes the whole workflow: send it back with only "enabled" changed.
  const toggle = async (workflow: Workflow, enabled: boolean) => {
    const saved = await api<Workflow>(
      `/workflows/${workflow.id}`,
      send('PUT', { name: workflow.name, enabled, definition: workflow.definition }),
    );
    setWorkflows((all) => all?.map((item) => (item.id === saved.id ? saved : item)));
  };

  const remove = async () => {
    if (!deleting) return;
    setBusy(true);
    try {
      await api(`/workflows/${deleting.id}`, send('DELETE'));
      setWorkflows((all) => all?.filter((item) => item.id !== deleting.id));
      setDeleting(undefined);
    } catch (caught) {
      setDeleteError(errorText(caught as ApiError, t));
    } finally {
      setBusy(false);
    }
  };

  const { seen } = useSeenRuns();
  const unseenOf = (id: string) =>
    recent.data?.runs.filter(
      (run) => run.workflow_id === id && run.status === 'failed' && !seen.has(run.id),
    ).length ?? 0;
  // What failed comes first.
  const sorted =
    workflows &&
    [...workflows].sort((a, b) => Number(unseenOf(b.id) > 0) - Number(unseenOf(a.id) > 0));
  const active = workflows?.filter((workflow) => workflow.enabled).length ?? 0;

  return (
    <>
      <PageHeader
        title={t('workflows.title')}
        sub={workflows && t('workflows.count', { count: workflows.length, active })}
        actions={
          <Group gap="sm">
            {importButton}
            <Button
              component={Link}
              to="/workflows/new"
              leftSection={<Icon name="plus" size={18} />}
            >
              {t('workflows.new')}
            </Button>
          </Group>
        }
      />
      {notice && (
        <Text
          mb="md"
          role={notice.failed ? 'alert' : 'status'}
          c={notice.failed ? 'var(--area-failed)' : undefined}
        >
          {notice.text}
        </Text>
      )}
      {list.error ? (
        <Failed error={list.error} onRetry={list.reload} />
      ) : !workflows ? (
        <Loading rows={3} />
      ) : workflows.length === 0 ? (
        <Empty icon="transit-connection-variant" title={t('workflows.emptyTitle')}>
          <Text c="dimmed" maw="36rem">
            {t('workflows.emptyText')}
          </Text>
          <Group justify="center">
            <Button component={Link} to="/workflows/new">
              {t('workflows.new')}
            </Button>
            {importButton}
            <Button component={Link} to="/services" variant="default">
              {t('dashboard.connect')}
            </Button>
          </Group>
        </Empty>
      ) : (
        <ul
          style={{
            listStyle: 'none',
            margin: 0,
            padding: 0,
            display: 'grid',
            gap: 'var(--mantine-spacing-md)',
            gridTemplateColumns: 'repeat(auto-fill, minmax(min(100%, 22rem), 1fr))',
          }}
        >
          {sorted?.map((workflow) => (
            <WorkflowCard
              key={workflow.id}
              workflow={workflow}
              about={about.data}
              last={recent.data?.runs.find((run) => run.workflow_id === workflow.id)}
              unseen={unseenOf(workflow.id)}
              onToggle={(enabled) => toggle(workflow, enabled)}
              onDelete={() => {
                setDeleteError(undefined);
                setDeleting(workflow);
              }}
            />
          ))}
        </ul>
      )}

      <Modal
        opened={deleting !== undefined}
        onClose={() => setDeleting(undefined)}
        title={t('workflows.deleteTitle', { name: deleting?.name })}
        centered
      >
        <Stack>
          <Text>{t('workflows.deleteText')}</Text>
          {deleteError && (
            <Text c="var(--area-failed)" role="alert">
              {deleteError}
            </Text>
          )}
          <Group justify="flex-end">
            <Button variant="default" onClick={() => setDeleting(undefined)}>
              {t('actions.cancel')}
            </Button>
            <Button color="red" loading={busy} onClick={() => void remove()}>
              {t('workflows.deleteConfirm')}
            </Button>
          </Group>
        </Stack>
      </Modal>
    </>
  );
}
