import { useTranslation } from 'react-i18next';
import { Link, Outlet } from 'react-router';
import { LanguageSwitcher } from '../../shared/ui/LanguageSwitcher';
import { SkipLink } from '../../shared/ui/SkipLink';


export function PublicLayout() {
  const { t } = useTranslation();

  return (
    <>
      <SkipLink />

      <header className="flex items-center gap-4 border-b border-line bg-surface p-4">
        <Link
          to="/"
          className="flex items-center gap-4 text-lg font-bold tracking-[0.2rem] text-ink no-underline"
        >
          <img src="/area-logo.svg" alt="" width="32" height="32" />
          {t('app.name')}
        </Link>

        <p className="me-auto text-sm tracking-[0.2rem] text-ink-muted">{t('app.owner')}</p>

        <LanguageSwitcher />
      </header>

      <main
        id="main"
        tabIndex={-1}
        className="grid min-h-[calc(100vh-4.5rem)] place-items-center px-4 py-8"
      >
        <Outlet />
      </main>
    </>
  );
}
