import { Group, Stack, Text, Title } from '@mantine/core';
import type { ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import { LanguageSwitch, Logo } from '../components/Shell';
import classes from './AuthLayout.module.css';

export function AuthLayout({ title, children }: { title: string; children: ReactNode }) {
  const { t } = useTranslation();
  return (
    <div className={classes.page}>
      <aside className={classes.brand}>
        <Logo />
        <Stack gap="xs" className={classes.pitch}>
          <Text className={classes.line}>{t('auth.pitch')}</Text>
          <Text c="#C9C4F0">{t('auth.pitchSub')}</Text>
        </Stack>
      </aside>
      <main className={classes.formSide}>
        <Group justify="flex-end">
          <LanguageSwitch />
        </Group>
        <Stack className={classes.form} gap="lg">
          <Title order={1}>{title}</Title>
          {children}
        </Stack>
      </main>
    </div>
  );
}
