import { MaterialCommunityIcons } from '@expo/vector-icons';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Pressable, StyleSheet, View } from 'react-native';
import { Button, Text } from 'react-native-paper';

import type { Run, UserRun } from '@/lib/api';
import { dateTime, duration, timeAgo } from '@/lib/format';
import { fontFamily, useAreaTheme } from '@/theme';

import { StatusLabel } from './ui';

// One run on the board: when, what, result. A failure not yet seen stays lit, with its reason.
export function RunRow({
  run,
  lit,
  onSeen,
}: {
  run: Run | UserRun;
  lit: boolean;
  onSeen: () => void;
}) {
  const { t, i18n } = useTranslation();
  const theme = useAreaTheme();
  const [open, setOpen] = useState(false);
  const name = 'workflow_name' in run ? run.workflow_name : t(`runs.summary.${run.status}`);
  const took = duration(run.started_at, run.finished_at, i18n.language);

  return (
    <View
      style={[
        styles.row,
        { borderColor: theme.area.line },
        lit && { backgroundColor: theme.area.failedWash },
      ]}
    >
      <Pressable
        onPress={() => setOpen((value) => !value)}
        accessibilityRole="button"
        accessibilityState={{ expanded: open }}
        style={styles.summary}
      >
        <View style={styles.main}>
          <Text style={styles.when}>{timeAgo(run.started_at, i18n.language)}</Text>
          <Text style={styles.name} numberOfLines={1}>
            {name}
          </Text>
          {run.error && !open && (
            <Text style={{ color: theme.area.failed }} numberOfLines={2}>
              {run.error}
            </Text>
          )}
        </View>
        <View style={styles.side}>
          {lit ? (
            <View style={[styles.lit, { backgroundColor: theme.area.coral }]}>
              <Text style={[styles.litText, { color: theme.area.coralInk }]}>
                {t('status.failed').toUpperCase()}
              </Text>
            </View>
          ) : (
            <StatusLabel status={run.status} />
          )}
          <MaterialCommunityIcons
            name={open ? 'chevron-up' : 'chevron-down'}
            size={20}
            color={theme.colors.onSurfaceVariant}
          />
        </View>
      </Pressable>
      {lit && (
        <Button compact mode="text" onPress={onSeen} style={styles.seen}>
          {t('runs.markSeen')}
        </Button>
      )}
      {open && (
        <View style={styles.details}>
          <Text style={{ color: theme.colors.onSurfaceVariant }}>
            {t('runs.started', { at: dateTime(run.started_at, i18n.language) })}
            {took ? `, ${t('runs.took', { duration: took })}` : ''}
          </Text>
          {run.error && <Text style={{ color: theme.area.failed }}>{run.error}</Text>}
          {run.payload != null && (
            <View style={[styles.payload, { backgroundColor: theme.colors.surfaceVariant }]}>
              <Text style={styles.code} selectable>
                {JSON.stringify(run.payload, null, 2)}
              </Text>
            </View>
          )}
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  row: { borderBottomWidth: StyleSheet.hairlineWidth, paddingHorizontal: 16, paddingVertical: 12 },
  summary: { flexDirection: 'row', gap: 12, alignItems: 'center' },
  main: { flex: 1, gap: 2 },
  when: { fontFamily: fontFamily.board, fontSize: 14, opacity: 0.8 },
  name: { fontFamily: fontFamily.bodyStrong, fontSize: 16 },
  side: { flexDirection: 'row', alignItems: 'center', gap: 6 },
  lit: { borderRadius: 4, paddingHorizontal: 8, paddingVertical: 2 },
  litText: { fontFamily: fontFamily.boardBold, fontSize: 14, letterSpacing: 0.8 },
  seen: { alignSelf: 'flex-start', marginLeft: -8 },
  details: { gap: 8, paddingTop: 8 },
  payload: { borderRadius: 8, padding: 12 },
  code: { fontFamily: 'monospace', fontSize: 12 },
});
