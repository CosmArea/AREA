import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';
import { ScrollView, StyleSheet, View } from 'react-native';
import { Button, SegmentedButtons, Text } from 'react-native-paper';

import { Label } from '@/components/ui';
import { LANGUAGES, setLanguage } from '@/lib/i18n';
import { useSession } from '@/lib/session';
import { useAreaTheme } from '@/theme';

const NAMES = { en: 'English', fr: 'Français' };

export default function Settings() {
  const { t, i18n } = useTranslation();
  const theme = useAreaTheme();
  const { server, logOut } = useSession();
  const panel = [styles.panel, { backgroundColor: theme.area.panel, borderColor: theme.area.line }];

  return (
    <ScrollView contentContainerStyle={styles.page}>
      <View style={panel}>
        <Label>{t('settings.language')}</Label>
        <SegmentedButtons
          value={i18n.language}
          onValueChange={(lang) => setLanguage(lang as (typeof LANGUAGES)[number])}
          buttons={LANGUAGES.map((lang) => ({ value: lang, label: NAMES[lang] }))}
        />
        <Text style={{ color: theme.colors.onSurfaceVariant }}>{t('settings.theme')}</Text>
      </View>
      <View style={panel}>
        <Label>{t('settings.server')}</Label>
        <Text selectable>{server}</Text>
        <Button mode="outlined" onPress={() => router.push('/server')} style={styles.start}>
          {t('settings.change')}
        </Button>
      </View>
      <View style={panel}>
        <Label>{t('settings.account')}</Label>
        <Button mode="outlined" icon="logout" onPress={() => void logOut()} style={styles.start}>
          {t('settings.logout')}
        </Button>
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  page: { padding: 16, gap: 12 },
  panel: { borderWidth: 1, borderRadius: 16, padding: 16, gap: 10 },
  start: { alignSelf: 'flex-start' },
});
