# Frontend technology spike
Throwaway evidence for the frontend decision (React + TypeScript web, React Native / Expo Android). Not production code. Run `npm install` in each package first (Node 22).

- `shared/`: EN/FR i18n resources and PKCE (RFC 7636, S256) helper, used by both clients via `file:`.
- `web/`: Vite + React login screen, react-i18next, strict CSP meta, axe tests.
- `mobile/`: Expo login screen, `expo-secure-store` token helper, `expo-auth-session` with `usePKCE: true`.

## Checks (run from the package directory)
| Package | Command | Proves |
| --- | --- | --- |
| `shared` | `npm test` | PKCE challenge matches the RFC 7636 Appendix B vector; EN/FR keys match |
| `web` | `npm test` | axe WCAG A/AA: 0 violations in EN and FR; language switch updates text and `<html lang>`; XSS string renders as text |
| `web` | `npm run build` | Typecheck and production build work under the strict CSP |
| `web` | `npm run preview -- --port 4319`, then `npx lighthouse@12 http://localhost:4319 --only-categories=accessibility --chrome-flags="--headless=new"` | Real-browser audit, including colour contrast |
| `mobile` | `npm test` | Controls found by role and accessible name in EN and FR; language switch works |
| `mobile` | `npx tsc --noEmit` | Types check |
| `mobile` | `npx expo export --platform android` | Android Hermes bundle builds (no APK: no Android SDK here) |
| all | `npm audit --omit=dev` | Runtime dependency vulnerabilities |

## Results (measured 2026-12-02)

| Check | Result |
| --- | --- |
| shared tests | 3 passed |
| web tests | 4 passed (axe EN 0 violations, axe FR 0 violations, i18n switch, XSS) |
| web build | JS 276.62 kB (87.00 kB gzip), CSS 0.45 kB |
| Lighthouse accessibility (Chrome headless, Lighthouse 12.8.2) | 100 |
| mobile tests | 3 passed |
| mobile `tsc --noEmit` | passes |
| Android export | `index-*.hbc` 1.7 MB (Hermes bytecode), 658 modules |
| `npm audit --omit=dev` | shared 0, web 0, mobile 3 moderate (`minimatch` via `expo` > `@expo/fingerprint`, build tooling) |

Versions: React 19.3, Vite 8.4, Expo SDK 58 (expo 58.1.0), React Native 0.88.1, react-i18next 18.0.3.

## Limits

- jsdom cannot compute colour contrast, so the axe tests disable that rule; Lighthouse covers contrast on the built page.
- The OAuth login is configured, not run end to end: the discovery URLs are placeholders.

- Android is proven only to bundle (no device or emulator run); manual screen-reader testing is still needed.
