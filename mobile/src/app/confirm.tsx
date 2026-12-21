import { router, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Button, Text, TextInput } from 'react-native-paper';

import { AuthPage, FormError } from '@/components/AuthForm';
import { errorText } from '@/components/ui';
import { api, ApiError, send } from '@/lib/api';
import { useAreaTheme } from '@/theme';

export default function ConfirmScreen() {
  const { t } = useTranslation();
  const theme = useAreaTheme();
  const { registered } = useLocalSearchParams<{ registered?: string }>();
  const [token, setToken] = useState('');
  const [error, setError] = useState<string | undefined>();
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);

  const submit = async () => {
    setBusy(true);
    setError(undefined);
    try {
      await api('/auth/confirm', send('POST', { token: token.trim() }));
      setDone(true);
    } catch (caught) {
      setError(
        caught instanceof ApiError && caught.status === 400
          ? t('confirm.invalid')
          : errorText(caught, t),
      );
    } finally {
      setBusy(false);
    }
  };

  if (done)
    return (
      <AuthPage>
        <Text variant="headlineSmall" accessibilityRole="header">
          {t('confirm.doneTitle')}
        </Text>
        <Text variant="bodyLarge">{t('confirm.done')}</Text>
        <Button mode="contained" onPress={() => router.dismissTo('/login')}>
          {t('confirm.toLogin')}
        </Button>
      </AuthPage>
    );

  return (
    <AuthPage>
      {registered && (
        <Text variant="titleMedium" style={{ color: theme.area.success }}>
          {t('confirm.registered')}
        </Text>
      )}
      <Text variant="bodyLarge">{t('confirm.where')}</Text>
      <TextInput
        mode="outlined"
        label={t('confirm.token')}
        accessibilityLabel={t('confirm.token')}
        value={token}
        onChangeText={setToken}
        autoCapitalize="none"
        autoCorrect={false}
        onSubmitEditing={submit}
      />
      <FormError message={error} />
      <Button mode="contained" onPress={submit} loading={busy} disabled={busy || !token.trim()}>
        {t('confirm.submit')}
      </Button>
    </AuthPage>
  );
}
