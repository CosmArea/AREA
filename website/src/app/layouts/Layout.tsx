import { Plug, User, Workflow } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { Link, Outlet } from 'react-router';
import { LanguageSwitcher } from '../../shared/ui/LanguageSwitcher';
import { SkipLink } from '../../shared/ui/SkipLink';

const navLink =
  'flex items-center gap-2 rounded-md px-3 py-2 font-medium text-ink-muted no-underline aria-[current=page]:bg-accent-subtle aria-[current=page]:text-accent';

export function Layout() {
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

        <p className="text-sm tracking-[0.2rem] text-ink-muted">{t('app.owner')}</p>

        <div className="me-auto flex items-center gap-4 ps-8">
          <Link to="/workflows" className={navLink}>
            <Workflow size={20} aria-hidden="true" />
            {t('navigation.workflows')}
          </Link>
          <Link to="/connections" className={navLink}>
            <Plug size={20} aria-hidden="true" />
            {t('navigation.connections')}
          </Link>
        </div>
        <LanguageSwitcher />
        <Link to="/profile" className={navLink}>
          <User size={20} aria-hidden="true" />
          {t('navigation.account')}
        </Link>
      </header>

      <div className="flex items-start justify-between bg-sidebar">{t('')}</div>

      <main id="main" tabIndex={-1} className="mx-auto max-w-5xl p-4">
        <Outlet />
      </main>
    </>
  );
}
