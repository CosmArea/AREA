import { router } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { KeyboardAvoidingView, ScrollView, StyleSheet } from 'react-native';
import { Button, HelperText, Text, TextInput } from 'react-native-paper';
import { SafeAreaView } from 'react-native-safe-area-context';

import { api, normalizeServer } from '@/lib/api';
import { useSession } from '@/lib/session';

// The Android emulator reaches the computer it runs on at 10.0.2.2.
const EMULATOR = 'http://10.0.2.2:8000';

export default function ServerScreen() {
  const { t } = useTranslation();
  const { server, setServer } = useSession();
  const [address, setAddress] = useState(server ?? EMULATOR);
  const [error, setError] = useState<string | undefined>();
  const [busy, setBusy] = useState(false);

  const submit = async () => {
    const next = normalizeServer(address);
    if (!next) return setError(t('server.invalid'));
    if (next === server) return router.back();
    setBusy(true);
    setError(undefined);
    try {
      // An address nobody answers can hang for minutes: give up after 5 s.
      const abort = new AbortController();
      const timer = setTimeout(() => abort.abort(), 5000);
      await api('/health', { signal: abort.signal }, next).finally(() => clearTimeout(timer));
      await setServer(next);
      router.replace('/login');
    } catch {
      setError(t('server.unreachable'));
    } finally {
      setBusy(false);
    }
  };

  return (
    <SafeAreaView style={styles.safe} edges={server ? ['bottom'] : ['top', 'bottom']}>
      <KeyboardAvoidingView behavior="padding" style={styles.safe}>
        <ScrollView contentContainerStyle={styles.page} keyboardShouldPersistTaps="handled">
          {!server && (
            <Text variant="headlineMedium" accessibilityRole="header">
              {t('server.title')}
            </Text>
          )}
          <Text variant="bodyLarge">{t('server.sub')}</Text>
          <TextInput
            mode="outlined"
            label={t('server.address')}
            accessibilityLabel={t('server.address')}
            value={address}
            onChangeText={setAddress}
            autoCapitalize="none"
            autoCorrect={false}
            keyboardType="url"
            onSubmitEditing={submit}
            error={!!error}
          />
          <HelperText type="error" visible={!!error}>
            {error}
          </HelperText>
          <Button mode="contained" onPress={submit} loading={busy} disabled={busy}>
            {t('server.check')}
          </Button>
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1 },
  page: { padding: 24, gap: 12 },
});
