# Front-end technology selection

| Status | Decided | Source |
|---|---|---|
| Accepted | Meeting #1, 30 Nov 2026 | "Stacks comparison" document in Linear, made by the whole team |

## Context

AREA has two clients, built in parallel against the server's OpenAPI contract:

- a **web client**: registration, service subscriptions and the workflow builder;
- an **Android client**: login to a configurable server, then listing, enabling and monitoring workflows
  (no builder on mobile).

## Criteria

Each candidate is checked against the constraints that both clients share:

| Criterion | What we check |
|---|---|
| **Target** | Runs in current browsers (web), or builds an installable APK from `docker compose up --build` (mobile). |
| **WCAG AA** | Can reach WCAG 2.1 AA, with maintained accessible components and standard audit tools. |
| **Two languages** | Every screen of the main flow translated, language switchable at runtime. |
| **Security** | Safe rendering of untrusted data (XSS); OAuth2 / OIDC with PKCE; tokens in secure storage; an auditable dependency tree. |
| **Other client** | What it shares with the other client: language, API client generated from OpenAPI, translation files. |
| **Ecosystem** | Documentation, libraries (node-graph editor for the builder), how easily the team can get help. |

**Yes**: meets the criterion. **Partly**: meets it with a real cost. **No**: does not meet it.

## Web client

| | Target | WCAG AA | Two languages | Security | Other client | Ecosystem |
|---|---|---|---|---|---|---|
| **React (TS)** | Yes | Yes: React Aria, Radix | Yes: i18next | Yes | Yes: same TS and i18n files as React Native | Yes: React Flow, the reference for node builders |
| **Vue (TS)** | Yes | Partly: fewer vetted a11y libs | Yes: vue-i18n | Yes | Partly: no mature native mobile counterpart | Partly: smaller; template typing weaker than TSX |
| **Svelte** | Yes | Partly: compiler warnings, few component libs | Partly: community libs | Partly | No: no mature native mobile counterpart | No: little documentation for recent features (runes) |

**Security, per candidate:**

- **React:** JSX escapes output by default. Only `dangerouslySetInnerHTML` opts out, and a lint rule bans it.
  The OAuth/OIDC libraries are mature. The cost is a larger npm tree to audit (`npm audit`, Dependabot).
- **Vue:** templates escape output by default, and `v-html` opts out. There are fewer vetted auth and
  accessibility libraries.
- **Svelte:** output is escaped by default, and `{@html}` opts out. Few security write-ups or audited
  libraries cover its recent features.

## Android client

| | Target | WCAG AA | Two languages | Security | Other client | Ecosystem |
|---|---|---|---|---|---|---|
| **React Native (Expo)** | Yes: APK via `expo prebuild` + Gradle | Yes: roles and labels mapped to TalkBack | Yes: same i18next files as the web | Yes | Yes: shares TS, API client and translations | Yes: mature PKCE libs; iOS almost free |
| **Flutter** | Yes: larger APK | Yes: Semantics widgets | Yes: ARB files | Partly | No: Dart, nothing shared | Partly: harder to master; UI not truly native |
| **.NET MAUI** | Partly: slower startup, larger size | Yes: SemanticProperties | Yes: .resx files | Partly | No: C#, nothing shared | No: small mobile community |

**Security, per candidate:**

- **React Native (Expo):** tokens go in the Android Keystore through `expo-secure-store`. OAuth2 runs
  with PKCE through the system browser through `expo-auth-session`. The dependency tree is audited with
  `npm audit` and Dependabot.
- **Flutter:** `flutter_secure_storage` keeps the tokens, and Dart is compiled. There is a smaller choice of
  audited OAuth2 packages.
- **.NET MAUI:** `SecureStorage` is built in, but its login library (MSAL) is centred on Microsoft identity.
  That gives less help with Google and GitHub, our two login providers.

## Decision

**React + TypeScript for the web client, React Native with Expo for the Android client.**

- These are the only two candidates that meet every criterion.
- They share one language. The API client generated from the OpenAPI contract, the translation files and
  the PKCE helper are written once and used on both clients. The two clients are built in parallel, so
  this matters.
- Their security defaults match our threats: escaping in React, PKCE through the system browser, and the
  Keystore for tokens. These are the protections SEC-AUTH (#14, #68) has to show on both clients.
- React Flow covers the workflow builder (#42), and React Aria and Radix cover WCAG AA (#47).

The rejected options are rejected for this project, not in general. Flutter would suit a heavy UI that
doesn't need to share code with a web client. Vue would be a sound web choice without a mobile client
to share with.

## Evidence

The exploratory code is in
[`docs/spikes/frontend/`](https://github.com/CosmArea/AREA/tree/main/docs/spikes/frontend).
It builds the same login screen on both clients and checks each criterion:

| Criterion | Check | Result (2 Dec 2026) |
|---|---|---|
| Target: web | `vite build` under a strict Content-Security-Policy | Builds and runs, 87 kB gzipped JS |
| Target: Android | `expo export --platform android` | Hermes bundle built (1.7 MB, 658 modules) |
| WCAG AA: web | Axe (WCAG 2.1 A/AA) in both languages; Lighthouse in Chrome | 0 violations; Lighthouse accessibility 100 |
| WCAG AA: Android | Controls found by role and accessible name, as TalkBack reads them | 3 tests pass |
| Two languages | EN/FR files shared by both clients; runtime switch, `<html lang>` updated | Same keys checked by a test; switch works on both clients |
| Security: XSS | Server string `<img src=x onerror=alert(1)>` rendered by the web client | Shown as text, no element created |
| Security: PKCE | Shared S256 helper against the RFC 7636 vector; `usePKCE: true` on mobile | Vector matches |
| Security: tokens | `expo-secure-store` helper (Android Keystore) | In place, mocked in tests |
| Security: dependencies | `npm audit --omit=dev` | Web 0, shared 0; mobile 3 moderate, all in Expo's build tooling (`minimatch`), none in the app |

Limits: the OAuth login is configured but not run end to end, and the Android app was bundled but not run
on a device. Building the APK in Docker (#31) and screen-reader testing with TalkBack (#47) cover these.

## Consequences

- The screens are written twice, with React DOM and React Native components. Only logic, types and
  translations are shared.
- The APK is built locally with `expo prebuild` and Gradle in an Android SDK container, so the Docker
  Compose build doesn't depend on Expo's cloud service (EAS).
- CI runs `npm audit` and the accessibility tests on both clients. Lockfiles are committed, and one
  Expo SDK version is pinned until the final delivery.
