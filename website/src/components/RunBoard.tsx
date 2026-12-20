import { Button, Collapse, Stack, Text } from '@mantine/core';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import type { Run, RunStatus, UserRun } from '../api';
import { dateTime, duration, timeAgo } from '../format';
import { Icon } from './Icon';

const SEEN_KEY = 'area.seenRuns';
const STATUS_ICON: Record<RunStatus, string> = {
  success: 'check-circle',
  failed: 'alert-circle',
  running: 'progress-clock',
  pending: 'clock-outline',
};

// The failed runs this browser has already acknowledged: they stop being lit.
function readSeen(): Set<string> {
  try {
    return new Set(JSON.parse(localStorage.getItem(SEEN_KEY) ?? '[]') as string[]);
  } catch {
    return new Set();
  }
}

export function useSeenRuns() {
  const [seen, setSeen] = useState(readSeen);
  const markSeen = (ids: string[]) => {
    const next = new Set([...seen, ...ids]);
    // shortcut: kept per browser and never pruned; move to the server if it grows past a few KB.
    localStorage.setItem(SEEN_KEY, JSON.stringify([...next]));
    setSeen(next);
  };
  return { seen, markSeen };
}

export function StatusLabel({ status }: { status: RunStatus }) {
  const { t } = useTranslation();
  return (
    <span className="status" data-status={status}>
      <Icon name={STATUS_ICON[status]} size={18} />
      {t(`status.${status}`)}
    </span>
  );
}

function BoardRow({
  run,
  unseen,
  onSeen,
}: {
  run: Run | UserRun;
  unseen: boolean;
  onSeen: () => void;
}) {
  const { t, i18n } = useTranslation();
  const [open, setOpen] = useState(false);
  const lang = i18n.language;
  const took = duration(run.started_at, run.finished_at, lang);
  const name = 'workflow_name' in run ? run.workflow_name : undefined;
  const detailId = `run-${run.id}`;

  return (
    <li className="board-row" data-failed={unseen || undefined}>
      <button
        type="button"
        className="board-summary"
        aria-expanded={open}
        aria-controls={detailId}
        onClick={() => setOpen((value) => !value)}
      >
        <span className="board-when" title={dateTime(run.started_at, lang)}>
          {timeAgo(run.started_at, lang)}
        </span>
        <span className="board-name">
          <Text fw={600} truncate>
            {name ?? run.error ?? t(`runs.summary.${run.status}`)}
          </Text>
          {name && run.error && (
            <Text size="sm" truncate className="board-error">
              {run.error}
            </Text>
          )}
        </span>
        <span className="board-status">
          <StatusLabel status={run.status} />
        </span>
        <Text size="sm" c="dimmed" className="board-duration">
          {took ?? t('runs.notYet')}
        </Text>
        <span className="board-chevron">
          <Icon name={open ? 'chevron-up' : 'chevron-down'} />
        </span>
      </button>
      {/* Beside the row's button, not inside it: a button can't hold another. */}
      {unseen && (
        <Button className="board-seen" variant="white" color="dark" size="xs" onClick={onSeen}>
          {t('runs.markSeen')}
        </Button>
      )}
      <Collapse expanded={open} id={detailId} transitionDuration={200}>
        <Stack gap="sm" px="1.25rem" pb="md">
          <Text size="sm" c="dimmed">
            {t('runs.started', { at: dateTime(run.started_at, lang) })}
            {took && ` · ${t('runs.took', { duration: took })}`}
          </Text>
          {run.error && (
            <Text c="var(--area-failed)" fw={600}>
              {run.error}
            </Text>
          )}
          {run.payload != null && (
            <Stack gap={4}>
              <span className="label">{t('runs.payload')}</span>
              <pre className="payload">{JSON.stringify(run.payload, null, 2)}</pre>
            </Stack>
          )}
        </Stack>
      </Collapse>
    </li>
  );
}

export function RunBoard({
  runs,
  withWorkflow,
  seen,
  markSeen,
}: {
  runs: (Run | UserRun)[];
  withWorkflow: boolean;
  seen: Set<string>;
  markSeen: (ids: string[]) => void;
}) {
  const { t } = useTranslation();
  return (
    <div>
      <div className="board-head" aria-hidden="true">
        <span className="label">{t('runs.when')}</span>
        <span className="label">{withWorkflow ? t('runs.workflow') : t('runs.result')}</span>
        <span className="label">{t('runs.status')}</span>
        <span className="label board-duration">{t('runs.duration')}</span>
      </div>
      <ul style={{ listStyle: 'none', margin: 0, padding: 0 }}>
        {runs.map((run) => (
          <BoardRow
            key={run.id}
            run={run}
            unseen={run.status === 'failed' && !seen.has(run.id)}
            onSeen={() => markSeen([run.id])}
          />
        ))}
      </ul>
    </div>
  );
}
