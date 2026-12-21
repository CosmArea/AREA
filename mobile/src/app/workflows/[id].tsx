import { Stack, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';
import { RefreshControl, ScrollView, StyleSheet, View } from 'react-native';
import { Text } from 'react-native-paper';

import { RunRow } from '@/components/RunRow';
import { Empty, Failed, Loading } from '@/components/ui';
import type { Run, WorkflowSummary } from '@/lib/api';
import { useSeenRuns } from '@/lib/seen';
import { useApi } from '@/lib/useApi';
import { useAreaTheme } from '@/theme';

export default function WorkflowRuns() {
  const { t } = useTranslation();
  const theme = useAreaTheme();
  const { id } = useLocalSearchParams<{ id: string }>();
  const workflow = useApi<WorkflowSummary>(`/workflows/${id}`);
  const runs = useApi<Run[]>(`/workflows/${id}/runs`);
  const { isSeen, markSeen } = useSeenRuns();
  const reload = () => (workflow.reload(), runs.reload());

  const error = workflow.error ?? runs.error;
  return (
    <ScrollView
      contentContainerStyle={styles.page}
      refreshControl={<RefreshControl refreshing={false} onRefresh={reload} />}
    >
      <Stack.Screen options={{ title: workflow.data?.name ?? t('runs.title') }} />
      {error?.status === 404 ? (
        <Empty title={t('runs.notFound')} text="" />
      ) : error ? (
        <Failed error={error} onRetry={reload} />
      ) : !runs.data || !workflow.data ? (
        <Loading />
      ) : runs.data.length === 0 ? (
        <Empty
          title={t('runs.emptyTitle')}
          text={workflow.data.enabled ? t('runs.emptyOn') : t('runs.emptyOff')}
        />
      ) : (
        <>
          <Text style={{ color: theme.colors.onSurfaceVariant }}>{t('runs.sub')}</Text>
          <View
            style={[
              styles.board,
              { backgroundColor: theme.area.panel, borderColor: theme.area.line },
            ]}
          >
            {runs.data.map((run) => (
              <RunRow
                key={run.id}
                run={run}
                lit={run.status === 'failed' && !isSeen(run.id)}
                onSeen={() => markSeen([run.id])}
              />
            ))}
          </View>
          {runs.data.length >= 50 && (
            <Text style={{ color: theme.colors.onSurfaceVariant }}>{t('runs.limit')}</Text>
          )}
        </>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  page: { padding: 16, gap: 12 },
  board: { borderWidth: 1, borderRadius: 16, overflow: 'hidden' },
});
