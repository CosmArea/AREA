import { useFocusEffect, router } from 'expo-router';
import { useCallback } from 'react';
import { useTranslation } from 'react-i18next';
import { RefreshControl, ScrollView, StyleSheet, View } from 'react-native';
import { Button, Text } from 'react-native-paper';

import { RunRow } from '@/components/RunRow';
import { Empty, Failed, Label, Loading } from '@/components/ui';
import type { Connection, RecentRuns, WorkflowSummary } from '@/lib/api';
import { timeAgo } from '@/lib/format';
import { useSeenRuns } from '@/lib/seen';
import { useApi } from '@/lib/useApi';
import { fontFamily, useAreaTheme } from '@/theme';

function partOfDay(hour: number) {
  return hour < 12 ? 'morning' : hour < 18 ? 'afternoon' : 'evening';
}

export default function Dashboard() {
  const { t, i18n } = useTranslation();
  const theme = useAreaTheme();
  const recent = useApi<RecentRuns>('/runs?limit=10');
  const workflows = useApi<WorkflowSummary[]>('/workflows');
  const services = useApi<Connection[]>('/services');
  const { isSeen, markSeen } = useSeenRuns();
  const { reload: reloadRuns } = recent;
  const { reload: reloadWorkflows } = workflows;
  const { reload: reloadServices } = services;
  const reloadAll = useCallback(() => {
    reloadRuns();
    reloadWorkflows();
    reloadServices();
  }, [reloadRuns, reloadWorkflows, reloadServices]);
  useFocusEffect(reloadAll);

  const runs = recent.data?.runs ?? [];
  const unseen = runs.filter((run) => run.status === 'failed' && !isSeen(run.id));
  const latest = unseen[0];
  const figures: [number | undefined, string, string?][] = [
    [workflows.data?.filter((workflow) => workflow.enabled).length, t('dashboard.active')],
    [services.data?.filter((service) => service.connected).length, t('dashboard.services')],
    [recent.data?.last_24h.success, t('dashboard.success24')],
    [recent.data?.last_24h.failed, t('dashboard.failed24'), theme.area.failed],
  ];

  return (
    <ScrollView
      contentContainerStyle={styles.page}
      refreshControl={<RefreshControl refreshing={false} onRefresh={reloadAll} />}
    >
      <Text variant="headlineMedium" accessibilityRole="header">
        {t(`dashboard.greeting.${partOfDay(new Date().getHours())}`)}
      </Text>
      {latest ? (
        <View
          style={[styles.notice, { backgroundColor: theme.area.failedWash }]}
          accessibilityRole="alert"
        >
          <Text style={styles.noticeTitle}>
            {t('dashboard.failed', { count: unseen.length })} {latest.workflow_name},{' '}
            {timeAgo(latest.started_at, i18n.language)}
          </Text>
          {latest.error && <Text style={{ color: theme.area.failed }}>{latest.error}</Text>}
          <View style={styles.noticeActions}>
            <Button
              mode="contained"
              compact
              onPress={() => router.push(`/workflows/${latest.workflow_id}`)}
            >
              {t('workflows.runs')}
            </Button>
            <Button mode="text" compact onPress={() => markSeen(unseen.map((run) => run.id))}>
              {t('dashboard.allSeen')}
            </Button>
          </View>
        </View>
      ) : (
        recent.data && (
          <Text style={{ color: theme.colors.onSurfaceVariant }}>{t('dashboard.calm')}</Text>
        )
      )}

      <View
        style={[
          styles.segments,
          { backgroundColor: theme.area.line, borderColor: theme.area.line },
        ]}
        accessibilityLabel={t('dashboard.summary')}
      >
        {figures.map(([value, label, color]) => (
          <View key={label} style={[styles.segment, { backgroundColor: theme.area.panel }]}>
            <Text style={[styles.figure, color && value ? { color } : null]}>{value ?? '–'}</Text>
            <Text style={{ color: theme.colors.onSurfaceVariant }}>{label}</Text>
          </View>
        ))}
      </View>

      <Label>{t('dashboard.recent')}</Label>
      {recent.error ? (
        <Failed error={recent.error} onRetry={recent.reload} />
      ) : !recent.data ? (
        <Loading />
      ) : runs.length === 0 ? (
        <Empty
          title={t('dashboard.emptyTitle')}
          text={workflows.data?.length ? t('dashboard.emptyWaiting') : t('dashboard.emptyNew')}
        />
      ) : (
        <View
          style={[
            styles.board,
            { backgroundColor: theme.area.panel, borderColor: theme.area.line },
          ]}
        >
          {runs.map((run) => (
            <RunRow
              key={run.id}
              run={run}
              lit={run.status === 'failed' && !isSeen(run.id)}
              onSeen={() => markSeen([run.id])}
            />
          ))}
        </View>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  page: { padding: 16, gap: 16 },
  notice: { borderRadius: 16, padding: 16, gap: 6 },
  noticeTitle: { fontFamily: fontFamily.bodyStrong, fontSize: 16 },
  noticeActions: { flexDirection: 'row', gap: 8, marginTop: 4 },
  segments: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 1,
    borderWidth: 1,
    borderRadius: 16,
    overflow: 'hidden',
  },
  segment: { flexGrow: 1, flexBasis: '45%', padding: 14, gap: 2 },
  figure: { fontFamily: fontFamily.boardBold, fontSize: 30 },
  board: { borderWidth: 1, borderRadius: 16, overflow: 'hidden' },
});
