import { MaterialCommunityIcons } from '@expo/vector-icons';
import { router, useFocusEffect } from 'expo-router';
import { useCallback, useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Pressable, RefreshControl, ScrollView, StyleSheet, View } from 'react-native';
import { Button, Snackbar, Switch, Text } from 'react-native-paper';

import { Empty, errorText, Failed, Loading, ServiceMark, StatusLabel } from '@/components/ui';
import {
  api,
  send,
  type About,
  type RecentRuns,
  type UserRun,
  type Workflow,
  type WorkflowSummary,
} from '@/lib/api';
import { nodeName, route, serviceOf } from '@/lib/catalog';
import { timeAgo } from '@/lib/format';
import { useSeenRuns } from '@/lib/seen';
import { useApi } from '@/lib/useApi';
import { fontFamily, useAreaTheme } from '@/theme';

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

// Workflows that start with this Action get a Run button on their card.
const BUTTON = 'area_mobile.button_pressed';

function WorkflowCard({
  workflow,
  about,
  last,
  unseen,
  onToggle,
  onPress,
}: {
  workflow: Workflow;
  about: About | undefined;
  last: UserRun | undefined;
  unseen: number;
  onToggle: (enabled: boolean) => void;
  onPress: () => void;
}) {
  const { t, i18n } = useTranslation();
  const theme = useAreaTheme();
  const { trigger, reactions } = route(workflow);
  const band = serviceOf(about, trigger)?.color ?? theme.colors.primary;
  const words = `${nodeName(about, trigger)} → ${reactions.map((type) => nodeName(about, type)).join(', ')}`;

  return (
    <View
      style={[
        styles.card,
        {
          backgroundColor: theme.area.panel,
          borderColor: unseen ? theme.area.coral : theme.area.line,
        },
      ]}
    >
      <Pressable
        onPress={() => router.push(`/workflows/${workflow.id}`)}
        accessibilityRole="button"
        accessibilityHint={t('workflows.runs')}
        android_ripple={{ color: theme.area.line }}
      >
        <View style={[styles.band, { backgroundColor: `${band}1A` }]}>
          <Text variant="titleMedium" numberOfLines={1} style={styles.flex}>
            {workflow.name}
          </Text>
          {unseen > 0 && (
            <View style={[styles.lit, { backgroundColor: theme.area.coral }]}>
              <Text style={[styles.litText, { color: theme.area.coralInk }]}>
                {t('workflows.unseen', { count: unseen })}
              </Text>
            </View>
          )}
        </View>
        <View style={styles.body}>
          <View style={styles.marks} importantForAccessibility="no-hide-descendants">
            <ServiceMark service={serviceOf(about, trigger)} size={28} />
            <MaterialCommunityIcons
              name="arrow-right"
              size={18}
              color={theme.colors.onSurfaceVariant}
            />
            {reactions.map((type) => (
              <ServiceMark key={type} service={serviceOf(about, type)} size={28} />
            ))}
          </View>
          <Text style={styles.route}>{words}</Text>
          <View style={styles.last}>
            {last ? (
              <>
                <StatusLabel status={last.status} />
                <Text style={{ color: theme.colors.onSurfaceVariant }}>
                  {timeAgo(last.started_at, i18n.language)}
                </Text>
              </>
            ) : (
              <Text style={{ color: theme.colors.onSurfaceVariant }}>{t('workflows.noRun')}</Text>
            )}
          </View>
        </View>
      </Pressable>
      <View style={[styles.toggle, { borderTopColor: theme.area.line }]}>
        <Text style={styles.flex}>{workflow.enabled ? t('workflows.on') : t('workflows.off')}</Text>
        {trigger === BUTTON && (
          <Button
            mode="contained-tonal"
            icon="play"
            compact
            disabled={!workflow.enabled}
            onPress={onPress}
            accessibilityLabel={t('workflows.pressLabel', { name: workflow.name })}
          >
            {t('workflows.press')}
          </Button>
        )}
        <Switch
          value={workflow.enabled}
          onValueChange={onToggle}
          accessibilityLabel={t('workflows.toggle', { name: workflow.name })}
        />
      </View>
    </View>
  );
}

export default function Workflows() {
  const { t } = useTranslation();
  const summaries = useApi<WorkflowSummary[]>('/workflows');
  const about = useApi<About>('/about.json');
  // shortcut: the last run comes from the 50 most recent runs; a quiet workflow shows none.
  const recent = useApi<RecentRuns>('/runs?limit=50');
  const [workflows, setWorkflows] = useFullWorkflows(summaries.data);
  const { isSeen } = useSeenRuns();
  const [notice, setNotice] = useState<string | undefined>();
  const later = useRef<ReturnType<typeof setTimeout>>(undefined);
  useEffect(() => () => clearTimeout(later.current), []);
  const { reload: reloadSummaries } = summaries;
  const { reload: reloadRuns } = recent;
  const reloadAll = useCallback(() => {
    reloadSummaries();
    reloadRuns();
  }, [reloadSummaries, reloadRuns]);
  useFocusEffect(reloadAll);

  // The API has no PATCH: the whole workflow goes back with `enabled` flipped.
  const toggle = async (workflow: Workflow, enabled: boolean) => {
    const swap = (value: boolean) =>
      setWorkflows((list) =>
        list?.map((item) => (item.id === workflow.id ? { ...item, enabled: value } : item)),
      );
    swap(enabled);
    try {
      await api(
        `/workflows/${workflow.id}`,
        send('PUT', { name: workflow.name, enabled, definition: workflow.definition }),
      );
    } catch (caught) {
      swap(!enabled);
      setNotice(errorText(caught, t));
    }
  };

  const press = async (workflow: Workflow) => {
    try {
      await api(`/mobile/workflows/${workflow.id}/press`, send('POST'));
      setNotice(t('workflows.pressed', { name: workflow.name }));
      // The runner starts it at its next tick, every 5 s by default.
      clearTimeout(later.current);
      later.current = setTimeout(reloadRuns, 6000);
    } catch (caught) {
      setNotice(errorText(caught, t));
    }
  };

  const unseenOf = (id: string) =>
    recent.data?.runs.filter(
      (run) => run.workflow_id === id && run.status === 'failed' && !isSeen(run.id),
    ).length ?? 0;
  // Workflows with failures not seen come first.
  const sorted = [...(workflows ?? [])].sort((a, b) => unseenOf(b.id) - unseenOf(a.id));

  return (
    <View style={styles.flex}>
      <ScrollView
        contentContainerStyle={styles.page}
        refreshControl={<RefreshControl refreshing={false} onRefresh={reloadAll} />}
      >
        {summaries.error ? (
          <Failed error={summaries.error} onRetry={summaries.reload} />
        ) : !workflows ? (
          <Loading />
        ) : workflows.length === 0 ? (
          <Empty title={t('workflows.emptyTitle')} text={t('workflows.emptyText')} />
        ) : (
          sorted.map((workflow) => (
            <WorkflowCard
              key={workflow.id}
              workflow={workflow}
              about={about.data}
              last={recent.data?.runs.find((run) => run.workflow_id === workflow.id)}
              unseen={unseenOf(workflow.id)}
              onToggle={(enabled) => void toggle(workflow, enabled)}
              onPress={() => void press(workflow)}
            />
          ))
        )}
      </ScrollView>
      <Snackbar visible={!!notice} onDismiss={() => setNotice(undefined)}>
        {notice}
      </Snackbar>
    </View>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  page: { padding: 16, gap: 12 },
  card: { borderWidth: 1, borderRadius: 16, overflow: 'hidden' },
  band: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    paddingHorizontal: 16,
    paddingVertical: 12,
  },
  lit: { borderRadius: 4, paddingHorizontal: 8, paddingVertical: 2 },
  litText: { fontFamily: fontFamily.boardBold, fontSize: 13 },
  body: { padding: 16, gap: 8 },
  marks: { flexDirection: 'row', alignItems: 'center', gap: 6 },
  route: { fontFamily: fontFamily.board, fontSize: 17 },
  last: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  toggle: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
    borderTopWidth: StyleSheet.hairlineWidth,
    paddingHorizontal: 16,
    paddingVertical: 8,
  },
});
