import { router } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Button, HelperText } from 'react-native-paper';

import { AuthPage, EmailField, FormError, PasswordField } from '@/components/AuthForm';
import { errorText } from '@/components/ui';
import { api, ApiError, send } from '@/lib/api';

const MIN_PASSWORD = 8;

export default function RegisterScreen() {
  const { t } = useTranslation();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | undefined>();
  const [busy, setBusy] = useState(false);

  const submit = async () => {
    if (password.length < MIN_PASSWORD) return setError(t('register.tooShort'));
    setBusy(true);
    setError(undefined);
    try {
      await api('/auth/register', send('POST', { email: email.trim(), password }));
      router.replace({ pathname: '/confirm', params: { registered: '1' } });
    } catch (caught) {
      setError(
        caught instanceof ApiError && caught.status === 409
          ? t('register.taken')
          : errorText(caught, t),
      );
    } finally {
      setBusy(false);
    }
  };

  return (
    <AuthPage>
      <EmailField value={email} onChange={setEmail} />
      <PasswordField value={password} onChange={setPassword} onSubmit={submit} isNew />
      <HelperText type="info">{t('register.passwordHint', { count: MIN_PASSWORD })}</HelperText>
      <FormError message={error} />
      <Button mode="contained" onPress={submit} loading={busy} disabled={busy}>
        {t('register.submit')}
      </Button>
    </AuthPage>
  );
}
