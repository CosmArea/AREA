import { useTranslation } from 'react-i18next';
import { Link, Outlet } from 'react-router';
import { LanguageSwitcher } from '../../shared/ui/LanguageSwitcher';
import { Workflow, Plug, User} from 'lucide-react';


export function Layout() {
  const { t } = useTranslation();

  return (
    <>
      <a className="skip-link" href="#main">
        {t('app.skipToContent')}
      </a>
        <header className="app-header">
          <Link to="/" className="app-name">
            <img src="/area-logo.svg" alt="" width="32" height="32" />
            {t('app.name')}
          </Link>

          <p className="app-owner">
            {t('app.owner')}
          </p>

          <div className="primary-navigation">
            <Link to="/workflows">
              <Workflow size={20} aria-hidden="true" />
              {t('navigation.workflows')}
            </Link>
            <Link to="/connections">
              <Plug size={20} aria-hidden="true" />
              {t('navigation.connections')}
            </Link>
          </div>
          <LanguageSwitcher />
          <div className="profile">
            <Link to="/profile">
              <User size={20} aria-hidden="true" />
              {t('navigation.account')}
            </Link>
          </div>
        </header>

      <div className="app-sidebar">
        {t('')}
      </div>

      <main id="main" tabIndex={-1}>
        <Outlet />
      </main>
    </>
  );
}
