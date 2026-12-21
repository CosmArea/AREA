import { MaterialCommunityIcons } from '@expo/vector-icons';
import { Tabs } from 'expo-router/js-tabs';
import { useTranslation } from 'react-i18next';

import type { IconName } from '@/components/ui';
import { fontFamily, useAreaTheme } from '@/theme';

const TABS: [name: string, label: string, icon: IconName][] = [
  ['index', 'tabs.dashboard', 'view-dashboard-outline'],
  ['workflows', 'tabs.workflows', 'transit-connection-variant'],
  ['services', 'tabs.services', 'puzzle-outline'],
  ['settings', 'tabs.settings', 'cog-outline'],
];

export default function TabsLayout() {
  const { t } = useTranslation();
  const theme = useAreaTheme();
  return (
    <Tabs
      screenOptions={{
        tabBarActiveTintColor: theme.colors.primary,
        tabBarInactiveTintColor: theme.colors.onSurfaceVariant,
        tabBarStyle: { backgroundColor: theme.colors.surface, borderTopColor: theme.area.line },
        tabBarLabelStyle: { fontFamily: fontFamily.board, fontSize: 13 },
        headerStyle: { backgroundColor: theme.colors.surface },
        headerTitleStyle: { fontFamily: fontFamily.boardBold, fontSize: 22 },
        headerShadowVisible: false,
      }}
    >
      {TABS.map(([name, label, icon]) => (
        <Tabs.Screen
          key={name}
          name={name}
          options={{
            title: t(label),
            tabBarIcon: ({ color, size }) => (
              <MaterialCommunityIcons name={icon} color={color as string} size={size} />
            ),
          }}
        />
      ))}
    </Tabs>
  );
}
