import i18n from 'i18next';
import LanguageDetector from 'i18next-browser-languagedetector';
import { initReactI18next } from 'react-i18next';
import en from './locales/en.json';
import fr from './locales/fr.json';

export const languages = ['en', 'fr'] as const;

// Screen readers pick their voice from <html lang>, so it follows the active language.
i18n.on('languageChanged', (lng) => {
  document.documentElement.lang = lng;
});

void i18n
  .use(LanguageDetector)
  .use(initReactI18next)
  .init({
    resources: { en: { translation: en }, fr: { translation: fr } },
    supportedLngs: languages,
    fallbackLng: 'en',
    // Keep the user's choice between visits; otherwise use the browser's language.
    detection: { order: ['localStorage', 'navigator'], caches: ['localStorage'] },
    // React already escapes rendered strings.
    interpolation: { escapeValue: false },
  });

export default i18n;
