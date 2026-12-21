import { getLocales } from 'expo-localization';
import * as SecureStore from 'expo-secure-store';
import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';

import en from '@/locales/en.json';
import fr from '@/locales/fr.json';

export const LANGUAGES = ['en', 'fr'] as const;
const KEY = 'area.lang';

// The chosen language, else the phone's when it's French, else English.
const phone = getLocales()[0]?.languageCode === 'fr' ? 'fr' : 'en';

void i18n.use(initReactI18next).init({
  resources: { en: { translation: en }, fr: { translation: fr } },
  lng: phone,
  fallbackLng: 'en',
  interpolation: { escapeValue: false },
  initAsync: false,
});

// Called once the app runs: native storage doesn't exist while Metro renders routes on the server.
export async function loadLanguage() {
  const saved = await SecureStore.getItemAsync(KEY);
  if (saved && saved !== i18n.language) await i18n.changeLanguage(saved);
}

export function setLanguage(lang: (typeof LANGUAGES)[number]) {
  void i18n.changeLanguage(lang);
  void SecureStore.setItemAsync(KEY, lang);
}

export default i18n;
