import * as SecureStore from "expo-secure-store";

// On Android, expo-secure-store encrypts values with a key held in the Android Keystore.
const KEY = "area.accessToken";

export const saveToken = (token: string) => SecureStore.setItemAsync(KEY, token);
export const loadToken = () => SecureStore.getItemAsync(KEY);
export const clearToken = () => SecureStore.deleteItemAsync(KEY);
