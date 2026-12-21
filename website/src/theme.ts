import { createTheme, type CSSVariablesResolver, type MantineColorsTuple } from '@mantine/core';

// Violet carries what is on: primary actions, the current page, enabled workflows.
const cosmos: MantineColorsTuple = [
  '#F1EDFF',
  '#E2DAFF',
  '#C6B6FF',
  '#A994FF',
  '#9278FF',
  '#7C5CFF',
  '#6D4DF2',
  '#5B3FD9',
  '#4A31B5',
  '#3A2690',
];

// Night blue: Mantine reads dark[0] as text, dark[2] as dimmed text and dark[7] as the page.
const night: MantineColorsTuple = [
  '#F1EFFF',
  '#C9C4F0',
  '#B8B3E8',
  '#7E79B8',
  '#2B3270',
  '#1B2357',
  '#131A44',
  '#0B1030',
  '#080C25',
  '#05081A',
];

export const theme = createTheme({
  primaryColor: 'cosmos',
  primaryShade: { light: 7, dark: 6 },
  colors: { cosmos, dark: night },
  fontFamily: 'Barlow, system-ui, sans-serif',
  headings: {
    fontFamily: '"Barlow Semi Condensed", Barlow, system-ui, sans-serif',
    fontWeight: '700',
    sizes: {
      h1: { fontSize: '2.25rem', lineHeight: '1.15' },
      h2: { fontSize: '1.5rem', lineHeight: '1.2' },
      h3: { fontSize: '1.2rem', lineHeight: '1.3' },
    },
  },
  defaultRadius: 'md',
  cursorType: 'pointer',
});

export const resolver: CSSVariablesResolver = () => ({
  variables: {},
  light: {
    '--mantine-color-body': '#F3F2FA',
    '--mantine-color-text': '#12163A',
    '--mantine-color-dimmed': '#4E4B78',
    '--area-panel': '#FFFFFF',
    '--area-sidebar': '#0B1030',
    '--area-line': '#E1DFF0',
    '--area-failed': '#B42318',
    '--area-failed-bg': '#FFD3CC',
    '--area-coral': '#FF6B5A',
    '--area-success': '#1E7A46',
    '--area-running': '#8A5A00',
  },
  dark: {
    '--area-panel': '#131A44',
    '--area-sidebar': '#080C25',
    '--area-line': '#2B3270',
    '--area-failed': '#FF7A6B',
    '--area-failed-bg': '#4A1C2C',
    '--area-coral': '#FF7A6B',
    '--area-success': '#3DD68C',
    '--area-running': '#FFC24B',
  },
});
