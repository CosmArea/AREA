import * as SecureStore from 'expo-secure-store';
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';

import { connection } from './api';
import { loadLanguage } from './i18n';

// On Android, expo-secure-store encrypts values with a key held in the Android Keystore.
const SERVER = 'area.server';
const TOKEN = 'area.token';

interface Session {
  ready: boolean;
  server: string | null;
  token: string | null;
  setServer: (server: string) => Promise<void>;
  logIn: (token: string) => Promise<void>;
  logOut: () => Promise<void>;
}

const SessionContext = createContext<Session | null>(null);

export function SessionProvider({ children }: { children: ReactNode }) {
  const [ready, setReady] = useState(false);
  const [server, setServerState] = useState<string | null>(null);
  const [token, setToken] = useState<string | null>(null);

  useEffect(() => {
    void Promise.all([
      SecureStore.getItemAsync(SERVER),
      SecureStore.getItemAsync(TOKEN),
      loadLanguage(),
    ]).then(([storedServer, storedToken]) => {
      connection.set({ server: storedServer ?? '', token: storedToken });
      setServerState(storedServer);
      setToken(storedToken);
      setReady(true);
    });
  }, []);

  // Another server means another account: the token goes with the old address.
  const setServer = useCallback(async (next: string) => {
    await SecureStore.setItemAsync(SERVER, next);
    await SecureStore.deleteItemAsync(TOKEN);
    connection.set({ server: next, token: null });
    setServerState(next);
    setToken(null);
  }, []);

  const logIn = useCallback(async (next: string) => {
    await SecureStore.setItemAsync(TOKEN, next);
    connection.set({ token: next });
    setToken(next);
  }, []);

  const logOut = useCallback(async () => {
    await SecureStore.deleteItemAsync(TOKEN);
    connection.set({ token: null });
    setToken(null);
  }, []);

  const value = useMemo(
    () => ({ ready, server, token, setServer, logIn, logOut }),
    [ready, server, token, setServer, logIn, logOut],
  );
  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>;
}

export function useSession(): Session {
  const session = useContext(SessionContext);
  if (!session) throw new Error('useSession outside SessionProvider');
  return session;
}
