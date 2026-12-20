import {
  AppShell,
  Burger,
  Group,
  SegmentedControl,
  Stack,
  Text,
  UnstyledButton,
  VisuallyHidden,
} from '@mantine/core';
import { useDisclosure, useLocalStorage } from '@mantine/hooks';
import { NavLink, Outlet } from 'react-router';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../auth';
import { LANGUAGES } from '../i18n';
import { Icon } from './Icon';
import classes from './Shell.module.css';

const PAGES = [
  { to: '/', icon: 'view-dashboard-outline', key: 'nav.dashboard' },
  { to: '/workflows', icon: 'transit-connection-variant', key: 'nav.workflows' },
  { to: '/services', icon: 'puzzle-outline', key: 'nav.services' },
];

export function Logo({ compact = false }: { compact?: boolean }) {
  return (
    <span className={classes.logo}>
      <span className={classes.dot} aria-hidden="true" />
      {!compact && 'AREA'}
      {compact && <VisuallyHidden>AREA</VisuallyHidden>}
    </span>
  );
}

export function LanguageSwitch({ dark = false }: { dark?: boolean }) {
  const { t, i18n } = useTranslation();
  return (
    <SegmentedControl
      size="xs"
      aria-label={t('nav.language')}
      value={i18n.language}
      onChange={(lng) => void i18n.changeLanguage(lng)}
      data={LANGUAGES.map((lng) => ({ value: lng, label: lng.toUpperCase() }))}
      classNames={
        dark
          ? { root: classes.langRoot, label: classes.langLabel, indicator: classes.langIndicator }
          : undefined
      }
    />
  );
}

export function Shell() {
  const { t } = useTranslation();
  const { logOut } = useAuth();
  const [mobileOpen, { toggle: toggleMobile, close: closeMobile }] = useDisclosure();
  const [compact, setCompact] = useLocalStorage({ key: 'area.compactNav', defaultValue: false });

  return (
    <AppShell
      header={{ height: { base: 56, sm: 0 } }}
      navbar={{
        width: compact ? 76 : 240,
        breakpoint: 'sm',
        collapsed: { mobile: !mobileOpen },
      }}
      padding={{ base: 'md', sm: 'xl' }}
      classNames={{ navbar: classes.navbar, header: classes.header }}
    >
      <AppShell.Header hiddenFrom="sm">
        <Group h="100%" px="md" justify="space-between">
          <Logo />
          <Burger
            opened={mobileOpen}
            onClick={toggleMobile}
            color="#F1EFFF"
            aria-label={t(mobileOpen ? 'nav.close' : 'nav.open')}
          />
        </Group>
      </AppShell.Header>

      <AppShell.Navbar p="sm" aria-label={t('nav.main')}>
        <Group justify={compact ? 'center' : 'space-between'} px="xs" py="md" visibleFrom="sm">
          <Logo compact={compact} />
        </Group>
        <Stack gap={4} component="nav" aria-label={t('nav.main')} mt={{ base: 'md', sm: 0 }}>
          {PAGES.map((page) => (
            <NavLink
              key={page.to}
              to={page.to}
              end={page.to === '/'}
              className={classes.link}
              data-compact={compact || undefined}
              onClick={closeMobile}
              aria-label={compact ? t(page.key) : undefined}
            >
              <Icon name={page.icon} size={22} />
              {!compact && <span>{t(page.key)}</span>}
            </NavLink>
          ))}
        </Stack>
        <Stack gap="sm" mt="auto" align={compact ? 'center' : 'stretch'}>
          {!compact && <LanguageSwitch dark />}
          <UnstyledButton
            className={classes.link}
            data-compact={compact || undefined}
            onClick={logOut}
            aria-label={compact ? t('nav.logout') : undefined}
          >
            <Icon name="logout" size={22} />
            {!compact && <span>{t('nav.logout')}</span>}
          </UnstyledButton>
          <UnstyledButton
            className={classes.link}
            data-compact={compact || undefined}
            onClick={() => setCompact(!compact)}
            aria-label={t(compact ? 'nav.expand' : 'nav.collapse')}
            aria-expanded={!compact}
            visibleFrom="sm"
          >
            <Icon name={compact ? 'chevron-double-right' : 'chevron-double-left'} size={22} />
            {!compact && (
              <Text span size="sm">
                {t('nav.collapse')}
              </Text>
            )}
          </UnstyledButton>
        </Stack>
      </AppShell.Navbar>

      <AppShell.Main>
        <Outlet />
      </AppShell.Main>
    </AppShell>
  );
}
