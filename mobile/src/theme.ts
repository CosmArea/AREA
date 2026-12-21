import {
  configureFonts,
  MD3DarkTheme,
  MD3LightTheme,
  useTheme,
  type MD3Theme,
} from 'react-native-paper';

// The same pairs as the web client (DESIGN.md): violet means "on", coral means "failed, not seen".
const area = {
  light: {
    panel: '#FFFFFF',
    line: '#E1DFF0',
    dimmed: '#4E4B78',
    failed: '#B42318',
    failedWash: '#FFD3CC',
    coral: '#FF6B5A',
    coralInk: '#2A0A06',
    success: '#1E7A46',
    running: '#8A5A00',
  },
  dark: {
    panel: '#131A44',
    line: '#2B3270',
    dimmed: '#B8B3E8',
    failed: '#FF7A6B',
    failedWash: '#4A1C2C',
    coral: '#FF7A6B',
    coralInk: '#2A0A06',
    success: '#3DD68C',
    running: '#FFC24B',
  },
};

export const fontFamily = {
  body: 'Barlow_400Regular',
  bodyStrong: 'Barlow_600SemiBold',
  board: 'BarlowSemiCondensed_600SemiBold',
  boardBold: 'BarlowSemiCondensed_700Bold',
};

// Barlow for reading, Barlow Semi Condensed for what a departure board would print.
const fonts = configureFonts({
  config: {
    ...Object.fromEntries(
      ['bodyLarge', 'bodyMedium', 'bodySmall'].map((variant) => [
        variant,
        { fontFamily: fontFamily.body, fontWeight: '400' },
      ]),
    ),
    ...Object.fromEntries(
      ['labelLarge', 'labelMedium', 'labelSmall'].map((variant) => [
        variant,
        { fontFamily: fontFamily.bodyStrong, fontWeight: '400' },
      ]),
    ),
    ...Object.fromEntries(
      [
        'displayLarge',
        'displayMedium',
        'displaySmall',
        'headlineLarge',
        'headlineMedium',
        'headlineSmall',
        'titleLarge',
        'titleMedium',
        'titleSmall',
      ].map((variant) => [variant, { fontFamily: fontFamily.boardBold, fontWeight: '400' }]),
    ),
  },
});

export type AreaTheme = MD3Theme & { area: typeof area.light };

export const lightTheme: AreaTheme = {
  ...MD3LightTheme,
  fonts,
  roundness: 2,
  colors: {
    ...MD3LightTheme.colors,
    primary: '#5B3FD9',
    onPrimary: '#FFFFFF',
    primaryContainer: '#E2DAFF',
    onPrimaryContainer: '#1C0E5C',
    secondaryContainer: '#E2DAFF',
    onSecondaryContainer: '#1C0E5C',
    background: '#F3F2FA',
    onBackground: '#12163A',
    surface: '#FFFFFF',
    onSurface: '#12163A',
    surfaceVariant: '#ECEAF7',
    onSurfaceVariant: '#4E4B78',
    outline: '#7E79B8',
    outlineVariant: '#E1DFF0',
    error: '#B42318',
    elevation: { ...MD3LightTheme.colors.elevation, level2: '#FFFFFF' },
  },
  area: area.light,
};

export const darkTheme: AreaTheme = {
  ...MD3DarkTheme,
  fonts,
  roundness: 2,
  colors: {
    ...MD3DarkTheme.colors,
    primary: '#9278FF',
    onPrimary: '#0B1030',
    primaryContainer: '#3A2690',
    onPrimaryContainer: '#F1EDFF',
    secondaryContainer: '#3A2690',
    onSecondaryContainer: '#F1EDFF',
    background: '#0B1030',
    onBackground: '#F1EFFF',
    surface: '#131A44',
    onSurface: '#F1EFFF',
    surfaceVariant: '#1B2357',
    onSurfaceVariant: '#B8B3E8',
    outline: '#7E79B8',
    outlineVariant: '#2B3270',
    error: '#FF7A6B',
    elevation: { ...MD3DarkTheme.colors.elevation, level2: '#131A44' },
  },
  area: area.dark,
};

export const useAreaTheme = () => useTheme<AreaTheme>();
