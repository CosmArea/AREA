import { Plug, User, Workflow } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { Link, NavLink, Outlet } from 'react-router';
import { LanguageSwitcher } from '../../shared/ui/LanguageSwitcher';
import { SkipLink } from '../../shared/ui/SkipLink';

// NavLink sets aria-current="page" on the link of the current route: the aria-[current=page] variants style it.
const navLink =
  'flex items-center gap-2 rounded-md px-3 py-2 font-medium text-ink-muted no-underline aria-[current=page]:bg-accent-subtle aria-[current=page]:text-accent';

const sideLink =
  'flex items-center gap-3 rounded-md border border-transparent px-3 py-2 text-sm font-medium text-ink no-underline hover:bg-surface/60 aria-[current=page]:border-line aria-[current=page]:bg-surface aria-[current=page]:text-accent';

const navItems = [
  { to: '/workflows', icon: Workflow, label: 'navigation.workflows' },
  { to: '/connections', icon: Plug, label: 'navigation.connections' },
  { to: '/profile', icon: User, label: 'navigation.account' },
] as const;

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

        <nav aria-label={t('navigation.main')} className="me-auto flex items-center gap-4 ps-8">
          <NavLink to="/workflows" className={navLink}>
            <Workflow size={20} aria-hidden="true" />
            {t('navigation.workflows')}
          </NavLink>
          <NavLink to="/connections" className={navLink}>
            <Plug size={20} aria-hidden="true" />
            {t('navigation.connections')}
          </NavLink>
        </nav>
        <LanguageSwitcher />
        <NavLink to="/profile" className={navLink}>
          <User size={20} aria-hidden="true" />
          {t('navigation.account')}
        </NavLink>
      </header>

      <div className="flex min-h-[calc(100vh-4.5rem)]">
        <aside className="flex w-60 shrink-0 flex-col border-e border-line bg-sidebar p-4">
          <nav aria-labelledby="sidebar-title">
            <p id="sidebar-title" className="mb-3 px-2 text-xs tracking-wide text-ink-muted uppercase">
              {t('navigation.title')}
            </p>
            <ul className="flex flex-col gap-1">
              {navItems.map(({ to, icon: Icon, label }) => (
                <li key={to}>
                  <NavLink to={to} className={sideLink}>
                    <Icon size={18} aria-hidden="true" />
                    {t(label)}
                  </NavLink>
                </li>
              ))}
            </ul>
          </nav>

          <div className="mt-auto border-t border-line px-2 pt-4 text-sm text-ink-muted">
            <p className="text-xs tracking-wide">
              {t('app.rights')}
            </p>
            <p className="mt-1">{t('navigation.console')}</p>
          </div>
        </aside>

        <main id="main" tabIndex={-1} className="flex-1 p-8">
          <Outlet />
        </main>
      </div>
    </>
  );
}
