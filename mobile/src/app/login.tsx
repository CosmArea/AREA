import { router } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { StyleSheet, View } from 'react-native';
import { Button, Text } from 'react-native-paper';
import { SafeAreaView } from 'react-native-safe-area-context';

import { AuthPage, EmailField, FormError, PasswordField } from '@/components/AuthForm';
import { errorText } from '@/components/ui';
import { api, ApiError, send } from '@/lib/api';
import { useSession } from '@/lib/session';
import { useAreaTheme } from '@/theme';

export default function LoginScreen() {
  const { t } = useTranslation();
  const theme = useAreaTheme();
  const { server, logIn } = useSession();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<ApiError | undefined>();
  const [busy, setBusy] = useState(false);

  // Once logged in, the router leaves this screen by itself.
  const submit = async () => {
    setBusy(true);
    setError(undefined);
    try {
      const body = await api<{ access_token: string }>(
        '/auth/login',
        send('POST', { email: email.trim(), password }),
      );
      await logIn(body.access_token);
    } catch (caught) {
      setError(caught as ApiError);
      setBusy(false);
    }
  };

  const message =
    error?.status === 401
      ? t('login.wrong')
      : error?.status === 403
        ? t('login.unconfirmed')
        : error && errorText(error, t);

  return (
    <SafeAreaView style={styles.fill}>
      <AuthPage>
        <View style={[styles.hero, { backgroundColor: '#0B1030', borderColor: theme.area.line }]}>
          <Text variant="displaySmall" style={styles.logo}>
            AREA
          </Text>
          <Text variant="titleLarge" style={styles.pitch}>
            {t('auth.pitch')}
          </Text>
          <Text style={styles.pitchSub}>{t('auth.pitchSub')}</Text>
        </View>
        <Text variant="headlineSmall" accessibilityRole="header">
          {t('login.title')}
        </Text>
        <EmailField value={email} onChange={setEmail} />
        <PasswordField value={password} onChange={setPassword} onSubmit={submit} />
        <FormError message={message} />
        {error?.status === 403 && (
          <Button mode="text" onPress={() => router.push('/confirm')} style={styles.start}>
            {t('login.confirmLink')}
          </Button>
        )}
        <Button mode="contained" onPress={submit} loading={busy} disabled={busy}>
          {t('login.submit')}
        </Button>
        <View style={styles.line}>
          <Text>{t('login.noAccount')}</Text>
          <Button mode="text" compact onPress={() => router.push('/register')}>
            {t('login.register')}
          </Button>
        </View>
        <Button
          mode="text"
          compact
          icon="server"
          onPress={() => router.push('/server')}
          textColor={theme.colors.onSurfaceVariant}
          style={styles.start}
        >
          {t('server.shown', { server: server?.replace(/^https?:\/\//, '') })}
        </Button>
      </AuthPage>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  fill: { flex: 1 },
  hero: { borderRadius: 16, borderWidth: 1, padding: 20, gap: 6, marginBottom: 8 },
  logo: { color: '#F1EFFF', letterSpacing: 2 },
  pitch: { color: '#F1EFFF' },
  pitchSub: { color: '#B8B3E8' },
  line: { flexDirection: 'row', alignItems: 'center', flexWrap: 'wrap' },
  start: { alignSelf: 'flex-start' },
});
