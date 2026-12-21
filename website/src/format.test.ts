import { describe, expect, it } from 'vitest';
import { duration, timeAgo } from './format';

describe('format', () => {
  const now = Date.parse('2026-12-20T12:00:00Z');

  it('says how long ago, in the largest unit', () => {
    expect(timeAgo('2026-12-20T11:58:00Z', 'en', now)).toBe('2 minutes ago');
    expect(timeAgo('2026-12-20T09:00:00Z', 'fr', now)).toBe('il y a 3 heures');
    expect(timeAgo('2026-12-19T12:00:00Z', 'en', now)).toBe('yesterday');
    expect(timeAgo('2026-12-20T11:59:59Z', 'en', now)).toBe('now');
  });

  it('gives a run duration, none while it runs', () => {
    expect(duration('2026-12-20T12:00:00Z', '2026-12-20T12:00:00.800Z', 'en')).toBe('0.8 s');
    expect(duration('2026-12-20T12:00:00Z', '2026-12-20T12:01:12Z', 'en')).toBe('1 min 12 s');
    expect(duration('2026-12-20T12:00:00Z', null, 'en')).toBeNull();
  });
});
