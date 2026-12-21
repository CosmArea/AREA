import { Alert, Anchor, Button, Stack, Text, TextInput } from '@mantine/core';
import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react';
import { useTranslation } from 'react-i18next';
import { Link, useLocation, useSearchParams } from 'react-router';
import { api, ApiError, send } from '../api';
import { AuthLayout } from './AuthLayout';
import { errorText } from './Login';

// The token comes from the confirmation link (?token=...) or is pasted by hand: no e-mail is sent
// yet, so for now it is printed in the server logs.
export function Confirm() {
  const { t } = useTranslation();
  const [params] = useSearchParams();
  const registered = (useLocation().state as { registered?: boolean } | null)?.registered;
  const [token, setToken] = useState(params.get('token') ?? '');
  const [error, setError] = useState<string | undefined>();
  const [done, setDone] = useState(false);
  const [busy, setBusy] = useState(false);

  const confirm = useCallback(
    async (value: string) => {
      setBusy(true);
      setError(undefined);
      try {
        await api('/auth/confirm', send('POST', { token: value.trim() }));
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
    },
    [t],
  );

  // A link with ?token= confirms on arrival, once.
  const fromLink = useRef(params.get('token'));
  useEffect(() => {
    if (fromLink.current) void confirm(fromLink.current);
    fromLink.current = null;
  }, [confirm]);

  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (token.trim()) void confirm(token);
  };

  if (done) {
    return (
      <AuthLayout title={t('confirm.doneTitle')}>
        <Text>{t('confirm.done')}</Text>
        <Button component={Link} to="/login" size="md">
          {t('confirm.toLogin')}
        </Button>
      </AuthLayout>
    );
  }

  return (
    <AuthLayout title={t('confirm.title')}>
      {registered && (
        <Alert color="cosmos" variant="light">
          {t('confirm.registered')}
        </Alert>
      )}
      <Text c="dimmed">{t('confirm.where')}</Text>
      <form onSubmit={submit} noValidate>
        <Stack gap="md">
          {error && (
            <Alert color="red" variant="light" role="alert">
              {error}
            </Alert>
          )}
          <TextInput
            label={t('confirm.token')}
            required
            autoComplete="one-time-code"
            value={token}
            onChange={(event) => setToken(event.currentTarget.value)}
          />
          <Button type="submit" loading={busy} size="md">
            {t('confirm.submit')}
          </Button>
          <Text size="sm">
            <Anchor component={Link} to="/login">
              {t('confirm.toLogin')}
            </Anchor>
          </Text>
        </Stack>
      </form>
    </AuthLayout>
  );
}
