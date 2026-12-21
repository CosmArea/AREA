import { Alert, Anchor, Button, PasswordInput, Stack, Text, TextInput } from '@mantine/core';
import { useState, type FormEvent } from 'react';
import { useTranslation } from 'react-i18next';
import { Link, Navigate, useLocation, useNavigate } from 'react-router';
import { api, ApiError, send } from '../api';
import { useAuth } from '../auth';
import { AuthLayout } from './AuthLayout';

export function errorText(error: unknown, t: (key: string) => string): string {
  if (error instanceof ApiError && error.status === 0) return t('errors.network');
  return error instanceof ApiError ? error.message : t('errors.unknown');
}

export function Login() {
  const { t } = useTranslation();
  const { token, logIn } = useAuth();
  const navigate = useNavigate();
  const from = (useLocation().state as { from?: string } | null)?.from ?? '/';
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<ApiError | undefined>();
  const [busy, setBusy] = useState(false);

  if (token) return <Navigate to={from} replace />;

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError(undefined);
    try {
      const body = await api<{ access_token: string }>(
        '/auth/login',
        send('POST', { email, password }),
      );
      logIn(body.access_token);
      void navigate(from, { replace: true });
    } catch (caught) {
      setError(caught as ApiError);
    } finally {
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
    <AuthLayout title={t('login.title')}>
      <form onSubmit={(event) => void submit(event)} noValidate>
        <Stack gap="md">
          {message && (
            <Alert color="red" variant="light" role="alert">
              {message}{' '}
              {error?.status === 403 && (
                <Anchor component={Link} to="/confirm">
                  {t('login.confirmLink')}
                </Anchor>
              )}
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
            autoComplete="current-password"
            required
            value={password}
            onChange={(event) => setPassword(event.currentTarget.value)}
          />
          <Button type="submit" loading={busy} size="md">
            {t('login.submit')}
          </Button>
          <Text size="sm">
            {t('login.noAccount')}{' '}
            <Anchor component={Link} to="/register">
              {t('login.register')}
            </Anchor>
          </Text>
        </Stack>
      </form>
    </AuthLayout>
  );
}
