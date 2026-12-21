import * as SecureStore from 'expo-secure-store';
import { useCallback, useEffect, useState } from 'react';

const KEY = 'area.seenRuns';
// shortcut: SecureStore warns past 2 KB, so only the latest 40 seen run ids are kept; move to a
// file or a server-side "seen" flag if older failures must stay acknowledged.
const KEEP = 40;

let seen: string[] = [];
const listeners = new Set<(ids: string[]) => void>();
let loaded: Promise<void> | undefined;
const load = () =>
  (loaded ??= SecureStore.getItemAsync(KEY).then((raw) => {
    seen = raw ? (JSON.parse(raw) as string[]) : [];
  }));

// A failed run stays lit until the user marks it as seen, on this phone.
export function useSeenRuns() {
  const [ids, setIds] = useState(seen);
  useEffect(() => {
    listeners.add(setIds);
    void load().then(() => setIds(seen));
    return () => {
      listeners.delete(setIds);
    };
  }, []);

  const markSeen = useCallback((runIds: string[]) => {
    seen = [...runIds.filter((id) => !seen.includes(id)), ...seen].slice(0, KEEP);
    listeners.forEach((listener) => listener(seen));
    void SecureStore.setItemAsync(KEY, JSON.stringify(seen));
  }, []);

  return { isSeen: (id: string) => ids.includes(id), markSeen };
}
