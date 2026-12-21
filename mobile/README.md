# AREA mobile

The Android client of AREA (Expo, React Native Paper). It lists your workflows, turns them on and off, shows their runs and connects your services. Workflows are built on the web client.

## Run it in development

```bash
npm ci
npx expo start --android
```

`--android` opens the app in Expo Go on a running emulator or a phone plugged in with USB debugging.

On first launch the app asks for the AREA server's address and checks it with `GET /health`. It can be changed later in Settings.

- Android emulator: the computer is `http://10.0.2.2:8000`. If that address doesn't answer, run `adb reverse tcp:8000 tcp:8000` and use `http://127.0.0.1:8000`.
- Phone on the same Wi-Fi: the computer's local address, for example `http://192.168.1.20:8000`.

The server address and the login token are kept with `expo-secure-store` (Android Keystore). Plain `http://` is allowed (`usesCleartextTraffic` in `app.json`), since the server usually runs on a local network.

## Check it

```bash
npm run typecheck
npm test
```

ESLint and Prettier run from the repository root: `npx eslint mobile` and `npx prettier --check mobile`.

## Build the APK

`docker compose up --build mobile-build` writes `artifacts/area.apk` at the repository root. The build runs under amd64 emulation on Apple Silicon and takes a while.
