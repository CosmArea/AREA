// Dates and durations in the reader's language.

import i18n from './i18n';

// Hermes, React Native's engine, has no Intl.RelativeTimeFormat: "5 min ago" comes from the strings.
export function timeAgo(iso: string, lang: string, now = Date.now()): string {
  const t = (key: string, count?: number) => i18n.t(key, { count, lng: lang });
  const minutes = Math.max(0, Math.round((now - new Date(iso).getTime()) / 60_000));
  if (minutes < 1) return t('time.now');
  if (minutes < 60) return t('time.minutes', minutes);
  const hours = Math.round(minutes / 60);
  if (hours < 24) return t('time.hours', hours);
  return t('time.days', Math.round(hours / 24));
}

export function dateTime(iso: string, lang: string): string {
  return new Intl.DateTimeFormat(lang, { dateStyle: 'medium', timeStyle: 'medium' }).format(
    new Date(iso),
  );
}

// "0.8 s", "1 min 12 s"; null while the run is not finished.
export function duration(start: string, end: string | null, lang: string): string | null {
  if (!end) return null;
  const ms = new Date(end).getTime() - new Date(start).getTime();
  const number = (value: number, digits = 0) =>
    new Intl.NumberFormat(lang, { maximumFractionDigits: digits }).format(value);
  if (ms < 60_000) return `${number(ms / 1000, 1)} s`;
  return `${number(Math.floor(ms / 60_000))} min ${number(Math.round((ms % 60_000) / 1000))} s`;
}
