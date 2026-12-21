import { Alert, Anchor, Button, PasswordInput, Stack, Text, TextInput } from '@mantine/core';
import { useState, type FormEvent } from 'react';
import { useTranslation } from 'react-i18next';
import { Link, useNavigate } from 'react-router';
import { api, ApiError, send } from '../api';
import { useAuth } from '../auth';
import { AuthLayout } from './AuthLayout';
import { errorText } from './Login';

const MIN_PASSWORD = 8;

export function Register() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { logIn } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | undefined>();
  const [busy, setBusy] = useState(false);
  const tooShort = password.length > 0 && password.length < MIN_PASSWORD;

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (password.length < MIN_PASSWORD) return setError(t('register.tooShort'));
    setBusy(true);
    setError(undefined);
    try {
      await api('/auth/register', send('POST', { email, password }));
    } catch (caught) {
      setError(
        caught instanceof ApiError && caught.status === 409
          ? t('register.taken')
          : errorText(caught, t),
      );
      return setBusy(false);
    }
    // The server confirms accounts at registration unless it asks for the email confirmation.
    try {
      const body = await api<{ access_token: string }>(
        '/auth/login',
        send('POST', { email, password }),
      );
      logIn(body.access_token);
      void navigate('/', { replace: true });
    } catch {
      void navigate('/confirm', { state: { registered: true } });
    }
  };

  return (
    <AuthLayout title={t('register.title')}>
      <form onSubmit={(event) => void submit(event)} noValidate>
        <Stack gap="md">
          {error && (
            <Alert color="red" variant="light" role="alert">
              {error}
            </Alert>
          )}
          <TextInput
            label={t('fields.email')}
            type="email"
            autoComplete="email"
            required
            value={email}
            onChange={(event) => setEmail(event.currentTarget.value)}
          />
          <PasswordInput
            visibilityToggleButtonProps={{ 'aria-label': t('fields.showPassword') }}
            label={t('fields.password')}
            description={t('register.passwordHint', { count: MIN_PASSWORD })}
            autoComplete="new-password"
            required
            error={tooShort ? t('register.tooShort') : undefined}
            value={password}
            onChange={(event) => setPassword(event.currentTarget.value)}
          />
          <Button type="submit" loading={busy} size="md">
            {t('register.submit')}
          </Button>
          <Text size="sm">
            {t('register.haveAccount')}{' '}
            <Anchor component={Link} to="/login">
              {t('register.login')}
            </Anchor>
          </Text>
        </Stack>
      </form>
    </AuthLayout>
  );
}
