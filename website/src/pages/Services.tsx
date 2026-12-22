import { Badge, Button, Group, Modal, Stack, Text } from '@mantine/core';
import { useEffect, useState, type CSSProperties } from 'react';
import { useTranslation } from 'react-i18next';
import { api, send, type Connection, type Service } from '../api';
import { ServiceMark, useAbout } from '../catalog';
import { Failed, Loading, PageHeader } from '../components/PageHeader';
import { useApi } from '../useApi';
import { errorText } from './Login';

function ServiceCard({
  service,
  connection,
  onConnect,
  onDisconnect,
}: {
  service: Service;
  connection: Connection | undefined;
  onConnect: () => Promise<void>;
  onDisconnect: () => void;
}) {
  const { t } = useTranslation();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | undefined>();

  const connect = async () => {
    setBusy(true);
    setError(undefined);
    try {
      await onConnect();
    } catch (caught) {
      setError(errorText(caught, t));
    } finally {
      setBusy(false);
    }
  };

  const names = (list: Service['actions']) => list.map((node) => node.name).join(' · ');

  return (
    <li className="panel card" style={{ '--service': service.color } as CSSProperties}>
      <Group className="card-band" wrap="nowrap" align="flex-start">
        <ServiceMark service={service} size={44} />
        <Stack gap={2} miw={0} style={{ flex: 1 }}>
          <Group gap="xs">
            <Text fw={700} size="lg">
              {service.name}
            </Text>
            {connection?.connected && (
              <Badge
                variant="light"
                style={{
                  color: 'var(--area-success)',
                  background: 'color-mix(in srgb, var(--area-success) 14%, transparent)',
                }}
              >
                {t('services.connected')}
              </Badge>
            )}
            {connection?.needs_reconnect && (
              <Badge
                variant="light"
                style={{ color: 'var(--area-failed)', background: 'var(--area-failed-bg)' }}
              >
                {t('services.needsReconnect')}
              </Badge>
            )}
          </Group>
          <Text size="sm" c="dimmed">
            {service.description}
          </Text>
        </Stack>
      </Group>
      <Stack p="lg" gap="md" style={{ flex: 1 }}>
        <Stack gap={6}>
          {service.actions.length > 0 && (
            <Text size="sm">
              <span className="label">{t('services.triggers')}</span> {names(service.actions)}
            </Text>
          )}
          {service.reactions.length > 0 && (
            <Text size="sm">
              <span className="label">{t('services.reactions')}</span> {names(service.reactions)}
            </Text>
          )}
        </Stack>
        {service.oauth && (
          <Group mt="auto">
            {connection?.connected ? (
              <Button variant="default" onClick={onDisconnect}>
                {t('services.disconnect')}
              </Button>
            ) : connection && !connection.available ? (
              <Text size="sm" c="dimmed">
                {t('services.unavailable')}
              </Text>
            ) : (
              <>
                <Button loading={busy} onClick={() => void connect()}>
                  {t(connection?.needs_reconnect ? 'services.reconnect' : 'services.connect', {
                    name: service.name,
                  })}
                </Button>
                {connection?.needs_reconnect && (
                  <Button variant="default" onClick={onDisconnect}>
                    {t('services.disconnect')}
                  </Button>
                )}
              </>
            )}
          </Group>
        )}
        {error && (
          <Text size="sm" c="var(--area-failed)" role="alert">
            {error}
          </Text>
        )}
      </Stack>
    </li>
  );
}

export function Services() {
  const { t } = useTranslation();
  const about = useAbout();
  const connections = useApi<Connection[]>('/services');
  const [leaving, setLeaving] = useState<Service | undefined>();
  const [busy, setBusy] = useState(false);
  const [leaveError, setLeaveError] = useState<string | undefined>();
  const reloadConnections = connections.reload;

  // The provider's page opens in a new tab: refresh when the visitor comes back.
  useEffect(() => {
    const onVisible = () => document.visibilityState === 'visible' && reloadConnections();
    document.addEventListener('visibilitychange', onVisible);
    return () => document.removeEventListener('visibilitychange', onVisible);
  }, [reloadConnections]);

  const connect = async (service: Service) => {
    // Opened before the await, while the click still counts, or popup blockers refuse it.
    const tab = window.open('', '_blank');
    try {
      const { authorize_url } = await api<{ authorize_url: string }>(
        `/services/${service.slug}/connect`,
      );
      if (!tab) return window.location.assign(authorize_url);
      tab.opener = null;
      tab.location.href = authorize_url;
    } catch (caught) {
      tab?.close();
      throw caught;
    }
  };

  const disconnect = async () => {
    if (!leaving) return;
    setBusy(true);
    try {
      await api(`/services/${leaving.slug}`, send('DELETE'));
      setLeaving(undefined);
      reloadConnections();
    } catch (caught) {
      setLeaveError(errorText(caught, t));
    } finally {
      setBusy(false);
    }
  };

  const error = about.error ?? connections.error;
  // Services that need an account first, then the others, each in the server's order.
  const services = [...(about.data?.services ?? [])].sort(
    (a, b) => Number(b.oauth) - Number(a.oauth),
  );

  return (
    <>
      <PageHeader title={t('services.title')} sub={t('services.sub')} />
      {error ? (
        <Failed
          error={error}
          onRetry={() => {
            about.reload();
            connections.reload();
          }}
        />
      ) : !about.data ? (
        <Loading rows={3} />
      ) : (
        <ul
          style={{
            listStyle: 'none',
            margin: 0,
            padding: 0,
            display: 'grid',
            gap: 'var(--mantine-spacing-md)',
            gridTemplateColumns: 'repeat(auto-fill, minmax(min(100%, 22rem), 1fr))',
          }}
        >
          {services.map((service) => (
            <ServiceCard
              key={service.slug}
              service={service}
              connection={connections.data?.find((item) => item.slug === service.slug)}
              onConnect={() => connect(service)}
              onDisconnect={() => {
                setLeaveError(undefined);
                setLeaving(service);
              }}
            />
          ))}
        </ul>
      )}

      <Modal
        opened={leaving !== undefined}
        onClose={() => setLeaving(undefined)}
        title={t('services.disconnectTitle', { name: leaving?.name })}
        centered
      >
        <Stack>
          <Text>{t('services.disconnectText')}</Text>
          {leaveError && (
            <Text c="var(--area-failed)" role="alert">
              {leaveError}
            </Text>
          )}
          <Group justify="flex-end">
            <Button variant="default" onClick={() => setLeaving(undefined)}>
              {t('actions.cancel')}
            </Button>
            <Button color="red" loading={busy} onClick={() => void disconnect()}>
              {t('services.disconnect')}
            </Button>
          </Group>
        </Stack>
      </Modal>
    </>
  );
}
