import { MaterialCommunityIcons } from '@expo/vector-icons';
import type { ComponentProps, ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import { StyleSheet, View, type StyleProp, type ViewStyle } from 'react-native';
import { ActivityIndicator, Button, Text } from 'react-native-paper';

import { ApiError, type RunStatus, type Service } from '@/lib/api';
import { fontFamily, useAreaTheme } from '@/theme';

export type IconName = ComponentProps<typeof MaterialCommunityIcons>['name'];

// The service's icon on its own color; names are Material Design Icons, served by about.json.
export function ServiceMark({
  service,
  size = 32,
}: {
  service: Service | undefined;
  size?: number;
}) {
  const theme = useAreaTheme();
  return (
    <View
      style={[
        styles.mark,
        { width: size, height: size, backgroundColor: service?.color ?? theme.colors.primary },
      ]}
    >
      <MaterialCommunityIcons
        name={(service?.icon ?? 'puzzle-outline') as IconName}
        size={Math.round(size * 0.6)}
        color="#FFFFFF"
      />
    </View>
  );
}

// Small caps a board would print above a column.
export function Label({ children, style }: { children: ReactNode; style?: StyleProp<ViewStyle> }) {
  const theme = useAreaTheme();
  return (
    <View style={style}>
      <Text style={[styles.label, { color: theme.colors.onSurfaceVariant }]}>{children}</Text>
    </View>
  );
}

const STATUS_ICON: Record<RunStatus, IconName> = {
  success: 'check-circle',
  failed: 'alert-circle',
  running: 'progress-clock',
  pending: 'clock-outline',
};

// Status as an icon and a word, never by color alone.
export function StatusLabel({ status }: { status: RunStatus }) {
  const { t } = useTranslation();
  const theme = useAreaTheme();
  const color = {
    success: theme.area.success,
    failed: theme.area.failed,
    running: theme.area.running,
    pending: theme.colors.onSurfaceVariant,
  }[status];
  return (
    <View style={styles.status}>
      <MaterialCommunityIcons name={STATUS_ICON[status]} size={16} color={color} />
      <Text style={[styles.statusText, { color }]}>{t(`status.${status}`).toUpperCase()}</Text>
    </View>
  );
}

export function errorText(error: unknown, t: (key: string) => string): string {
  if (error instanceof ApiError && error.status === 0) return t('errors.network');
  return error instanceof ApiError ? error.message : t('errors.unknown');
}

export function Loading() {
  return <ActivityIndicator style={styles.state} accessibilityLabel="…" />;
}

export function Failed({ error, onRetry }: { error: ApiError; onRetry: () => void }) {
  const { t } = useTranslation();
  const theme = useAreaTheme();
  return (
    <View style={styles.state}>
      <Text style={{ color: theme.area.failed }}>
        {error.status === 0 ? t('errors.network') : t('errors.load', { detail: error.message })}
      </Text>
      <Button mode="outlined" onPress={onRetry} style={styles.retry}>
        {t('actions.retry')}
      </Button>
    </View>
  );
}

export function Empty({
  title,
  text,
  children,
}: {
  title: string;
  text: string;
  children?: ReactNode;
}) {
  const theme = useAreaTheme();
  return (
    <View
      style={[styles.empty, { backgroundColor: theme.area.panel, borderColor: theme.area.line }]}
    >
      <Text variant="titleMedium">{title}</Text>
      <Text style={{ color: theme.colors.onSurfaceVariant, textAlign: 'center' }}>{text}</Text>
      {children}
    </View>
  );
}

const styles = StyleSheet.create({
  mark: { borderRadius: 8, alignItems: 'center', justifyContent: 'center' },
  label: {
    fontFamily: fontFamily.board,
    fontSize: 13,
    letterSpacing: 1,
    textTransform: 'uppercase',
  },
  status: { flexDirection: 'row', alignItems: 'center', gap: 4 },
  statusText: { fontFamily: fontFamily.boardBold, fontSize: 14, letterSpacing: 0.8 },
  state: { padding: 24, alignItems: 'center', gap: 12 },
  retry: { alignSelf: 'center' },
  empty: { borderWidth: 1, borderRadius: 16, padding: 24, alignItems: 'center', gap: 8 },
});
