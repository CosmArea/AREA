// Native modules don't exist under Jest: the secure store is replaced by a map in memory.
import { jest } from '@jest/globals';

jest.mock('expo-secure-store', () => {
  const store = new Map<string, string>();
  return {
    getItemAsync: async (key: string) => store.get(key) ?? null,
    setItemAsync: async (key: string, value: string) => void store.set(key, value),
    deleteItemAsync: async (key: string) => void store.delete(key),
    __store: store,
  };
});
