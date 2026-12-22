import { useFocusEffect } from 'expo-router';
import * as WebBrowser from 'expo-web-browser';
import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { AppState, Linking, RefreshControl, ScrollView, StyleSheet, View } from 'react-native';
import { Button, Chip, Dialog, Portal, Snackbar, Text } from 'react-native-paper';

import { errorText, Failed, Label, Loading, ServiceMark } from '@/components/ui';
import { api, send, type Connection, type Service } from '@/lib/api';
import { useAbout } from '@/lib/catalog';
import { useApi } from '@/lib/useApi';
import { useAreaTheme } from '@/theme';

export default function Services() {
  const { t } = useTranslation();
  const theme = useAreaTheme();
  const about = useAbout();
  const connections = useApi<Connection[]>('/services');
  const [leaving, setLeaving] = useState<Service | undefined>();
  const [problem, setProblem] = useState<string | undefined>();
  const reloadConnections = connections.reload;
  useFocusEffect(reloadConnections);

  // Telegram opens as another app: refresh when the user comes back to this one.
  useEffect(() => {
    const listener = AppState.addEventListener(
      'change',
      (state) => state === 'active' && reloadConnections(),
    );
    return () => listener.remove();
  }, [reloadConnections]);

  // The provider's page opens in the phone's browser; the list refreshes once it closes.
  const connect = async (service: Service) => {
    try {
      const { authorize_url } = await api<{ authorize_url: string }>(
        `/services/${service.slug}/connect`,
      );
      // The in-app browser would show Telegram's web page instead of opening its app.
      if (authorize_url.startsWith('https://t.me/')) await Linking.openURL(authorize_url);
      else await WebBrowser.openBrowserAsync(authorize_url);
    } catch (caught) {
      setProblem(errorText(caught, t));
    }
    connections.reload();
  };

  const disconnect = async () => {
    if (!leaving) return;
    try {
      await api(`/services/${leaving.slug}`, send('DELETE'));
    } catch (caught) {
      setProblem(errorText(caught, t));
    }
    setLeaving(undefined);
    connections.reload();
  };

  const error = about.error ?? connections.error;
  return (
    <View style={styles.flex}>
      <ScrollView
        contentContainerStyle={styles.page}
        refreshControl={
          <RefreshControl
            refreshing={false}
            onRefresh={() => (about.reload(), connections.reload())}
          />
        }
      >
        <Text style={{ color: theme.colors.onSurfaceVariant }}>{t('services.sub')}</Text>
        {error ? (
          <Failed error={error} onRetry={() => (about.reload(), connections.reload())} />
        ) : !about.data ? (
          <Loading />
        ) : (
          about.data.services.map((service) => {
            const state = connections.data?.find((item) => item.slug === service.slug);
            return (
              <View
                key={service.slug}
                style={[
                  styles.card,
                  { backgroundColor: theme.area.panel, borderColor: theme.area.line },
                ]}
              >
                <View style={[styles.band, { backgroundColor: `${service.color}1A` }]}>
                  <ServiceMark service={service} size={36} />
                  <Text variant="titleMedium" style={styles.flex}>
                    {service.name}
                  </Text>
                  {state?.connected && (
                    <Chip compact icon="check" textStyle={{ color: theme.area.success }}>
                      {t('services.connected')}
                    </Chip>
                  )}
                  {state?.needs_reconnect && (
                    <Chip compact icon="alert" textStyle={{ color: theme.area.failed }}>
                      {t('services.needsReconnect')}
                    </Chip>
                  )}
                </View>
                <View style={styles.body}>
                  <Text>{service.description}</Text>
                  {service.actions.length > 0 && (
                    <View>
                      <Label>{t('services.triggers')}</Label>
                      <Text>{service.actions.map((node) => node.name).join(' · ')}</Text>
                    </View>
                  )}
                  {service.reactions.length > 0 && (
                    <View>
                      <Label>{t('services.reactions')}</Label>
                      <Text>{service.reactions.map((node) => node.name).join(' · ')}</Text>
                    </View>
                  )}
                  {service.oauth &&
                    (state?.available === false ? (
                      <Text style={{ color: theme.colors.onSurfaceVariant }}>
                        {t('services.unavailable')}
                      </Text>
                    ) : state?.connected ? (
                      <Button
                        mode="outlined"
                        onPress={() => setLeaving(service)}
                        style={styles.start}
                      >
                        {t('services.disconnect')}
                      </Button>
                    ) : (
                      <>
                        <Button
                          mode="contained"
                          icon="open-in-new"
                          onPress={() => void connect(service)}
                          style={styles.start}
                        >
                          {t(state?.needs_reconnect ? 'services.reconnect' : 'services.connect', {
                            name: service.name,
                          })}
                        </Button>
                        {state?.needs_reconnect && (
                          <Button
                            mode="outlined"
                            onPress={() => setLeaving(service)}
                            style={styles.start}
                          >
                            {t('services.disconnect')}
                          </Button>
                        )}
                      </>
                    ))}
                </View>
              </View>
            );
          })
        )}
      </ScrollView>
      <Portal>
        <Dialog visible={!!leaving} onDismiss={() => setLeaving(undefined)}>
          <Dialog.Title>{t('services.disconnectTitle', { name: leaving?.name })}</Dialog.Title>
          <Dialog.Content>
            <Text>{t('services.disconnectText')}</Text>
          </Dialog.Content>
          <Dialog.Actions>
            <Button onPress={() => setLeaving(undefined)}>{t('actions.cancel')}</Button>
            <Button textColor={theme.area.failed} onPress={() => void disconnect()}>
              {t('services.disconnect')}
            </Button>
          </Dialog.Actions>
        </Dialog>
      </Portal>
      <Snackbar visible={!!problem} onDismiss={() => setProblem(undefined)}>
        {problem}
      </Snackbar>
    </View>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  page: { padding: 16, gap: 12 },
  card: { borderWidth: 1, borderRadius: 16, overflow: 'hidden' },
  band: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
    paddingHorizontal: 16,
    paddingVertical: 12,
  },
  body: { padding: 16, gap: 10 },
  start: { alignSelf: 'flex-start' },
});
