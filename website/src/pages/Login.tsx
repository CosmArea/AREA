import {
  Alert,
  Anchor,
  Button,
  Divider,
  PasswordInput,
  Stack,
  Text,
  TextInput,
} from '@mantine/core';
import { useEffect, useState, type FormEvent } from 'react';
import { useTranslation } from 'react-i18next';
import { Link, Navigate, useLocation, useNavigate } from 'react-router';
import { api, ApiError, send } from '../api';
import { useAuth } from '../auth';
import { Icon } from '../components/Icon';
import { AuthLayout } from './AuthLayout';

export function errorText(error: unknown, t: (key: string) => string): string {
  if (error instanceof ApiError && error.status === 0) return t('errors.network');
  return error instanceof ApiError ? error.message : t('errors.unknown');
}

export function Login() {
  const { t } = useTranslation();
  const { token, logIn } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const from = (location.state as { from?: string } | null)?.from ?? '/';
  // The server sends a login with GitHub back here, with #token=… or #error=….
  const back = new URLSearchParams(location.hash.slice(1));
  const returned = back.get('token');
  const githubError = back.get('error');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<ApiError | undefined>();
  const [busy, setBusy] = useState(false);
  const [leaving, setLeaving] = useState(false);

  useEffect(() => {
    if (returned) logIn(returned);
  }, [returned, logIn]);

  if (token) return <Navigate to={from} replace />;

  const withGitHub = async () => {
    setLeaving(true);
    setError(undefined);
    try {
      const { authorize_url } = await api<{ authorize_url: string }>('/auth/github');
      window.location.assign(authorize_url);
    } catch (caught) {
      setError(caught as ApiError);
      setLeaving(false);
    }
  };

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
        : error?.status === 404
          ? t('login.githubErrors.off')
          : error
            ? errorText(error, t)
            : githubError &&
              t(`login.githubErrors.${githubError}`, {
                defaultValue: t('login.githubErrors.refused'),
              });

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
          <Divider label={t('login.or')} />
          <Button
            variant="default"
            size="md"
            loading={leaving}
            onClick={() => void withGitHub()}
            leftSection={<Icon name="github" size={20} />}
          >
            {t('login.github')}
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
