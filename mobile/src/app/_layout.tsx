import { Barlow_400Regular, Barlow_600SemiBold } from '@expo-google-fonts/barlow';
import {
  BarlowSemiCondensed_600SemiBold,
  BarlowSemiCondensed_700Bold,
} from '@expo-google-fonts/barlow-semi-condensed';
import { DarkTheme, DefaultTheme, Stack, ThemeProvider } from 'expo-router';
import * as SplashScreen from 'expo-splash-screen';
import { StatusBar } from 'expo-status-bar';
import { useFonts } from 'expo-font';
import { useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { useColorScheme } from 'react-native';
import { PaperProvider } from 'react-native-paper';

import '@/lib/i18n';
import { SessionProvider, useSession } from '@/lib/session';
import { darkTheme, fontFamily, lightTheme } from '@/theme';

void SplashScreen.preventAutoHideAsync();

function Routes() {
  const { ready, server, token } = useSession();
  const { t } = useTranslation();
  const [fontsLoaded] = useFonts({
    Barlow_400Regular,
    Barlow_600SemiBold,
    BarlowSemiCondensed_600SemiBold,
    BarlowSemiCondensed_700Bold,
  });
  const done = ready && fontsLoaded;
  useEffect(() => {
    if (done) void SplashScreen.hideAsync();
  }, [done]);
  if (!done) return null;

  // Each group exists only in its state; leaving one sends the user to the first group open to them.
  return (
    <Stack screenOptions={{ headerTitleStyle: { fontFamily: fontFamily.boardBold } }}>
      <Stack.Protected guard={!!server && !!token}>
        <Stack.Screen name="(tabs)" options={{ headerShown: false }} />
        <Stack.Screen name="workflows/[id]" options={{ title: t('runs.title') }} />
      </Stack.Protected>
      <Stack.Protected guard={!!server && !token}>
        <Stack.Screen name="login" options={{ headerShown: false }} />
        <Stack.Screen name="register" options={{ title: t('register.title') }} />
        <Stack.Screen name="confirm" options={{ title: t('confirm.title') }} />
      </Stack.Protected>
      <Stack.Screen name="server" options={{ title: t('server.title'), headerShown: !!server }} />
    </Stack>
  );
}

export default function RootLayout() {
  const dark = useColorScheme() === 'dark';
  const paper = dark ? darkTheme : lightTheme;
  const navigation = dark ? DarkTheme : DefaultTheme;
  return (
    <PaperProvider theme={paper}>
      <ThemeProvider
        value={{
          ...navigation,
          colors: {
            ...navigation.colors,
            primary: paper.colors.primary,
            background: paper.colors.background,
            card: paper.colors.surface,
            text: paper.colors.onSurface,
            border: paper.area.line,
          },
        }}
      >
        <SessionProvider>
          <StatusBar style={dark ? 'light' : 'dark'} />
          <Routes />
        </SessionProvider>
      </ThemeProvider>
    </PaperProvider>
  );
}
