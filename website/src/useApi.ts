import { useCallback, useEffect, useState } from 'react';
import { api, ApiError } from './api';
import { useAuth } from './auth';

interface Loaded<T> {
  data: T | undefined;
  error: ApiError | undefined;
  loading: boolean;
  reload: () => void;
}

// GETs a path, and logs out when the server no longer accepts the token.
export function useApi<T>(path: string): Loaded<T> {
  const { logOut } = useAuth();
  const [state, setState] = useState<Omit<Loaded<T>, 'reload'>>({
    data: undefined,
    error: undefined,
    loading: true,
  });
  const [tick, setTick] = useState(0);
  const reload = useCallback(() => setTick((n) => n + 1), []);

  useEffect(() => {
    let current = true;
    setState((previous) => ({ ...previous, loading: true }));
    api<T>(path).then(
      (data) => current && setState({ data, error: undefined, loading: false }),
      (error: ApiError) => {
        if (!current) return;
        if (error.status === 401) logOut();
        setState((previous) => ({ ...previous, error, loading: false }));
      },
    );
    return () => {
      current = false;
    };
  }, [path, tick, logOut]);

  return { ...state, reload };
}
