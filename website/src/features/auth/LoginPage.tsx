import { useId, useState, type SubmitEvent } from 'react';
import { Trans, useTranslation } from 'react-i18next';
import { Link, useLocation, useNavigate } from 'react-router';
import { ApiError } from '../../shared/api/client';
import { login } from './api';


type LoginError = 'wrongCredentials' | 'notConfirmed' | 'invalid' | 'unknown';

const input =
  'w-full rounded-sm border border-line-strong bg-white px-3 py-2.5 text-sm text-ink placeholder:text-ink-muted';

export function LoginPage() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const location = useLocation();
  const [error, setError] = useState<LoginError | null>(null);
  const [pending, setPending] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const passwordId = useId();

  async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {

    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setError(null);
    setPending(true);

    try {
      await login(String(form.get('email')), String(form.get('password')));
      navigate(location.state?.from?.pathname ?? '/', { replace: true });
    } catch (err) {
      if (err instanceof ApiError && err.status === 401 || err.status === 422) setError('wrongCredentials');
      else if (err instanceof ApiError && err.status === 403) setError('notConfirmed');
      // else if (err instanceof ApiError && err.status === 422) setError('invalid');
      else setError('unknown');
    } finally {
      setPending(false);
    }
  }

  return (

    <div className="flex w-full max-w-md flex-col gap-6">
      <p className="text-center text-2xl font-semibold"><Trans i18nKey="app.tagline" components={{ brand: <span className="text-accent text-3xl tracking-[0.2rem]" /> }} />
      </p>

      <form
        className="flex flex-col gap-5 rounded border border-line bg-surface p-7"
        onSubmit={handleSubmit}
        noValidate
      >
        <h1 className="text-2xl font-semibold">{t('login.title')}</h1>
        <p className="-mt-3 text-sm text-ink-muted">{t('login.subtitle')}</p>

        {error && (
          <p className="text-sm text-danger" role="alert">
            {t(`login.errors.${error}`)}
          </p>
        )}

        <div className="flex flex-col gap-1.5">
          <label htmlFor="email" className="text-sm font-medium">
            {t('login.email')}
          </label>
          <input
            id="email"
            className={input}
            name="email"
            type="email"
            autoComplete="email"
            placeholder={t('login.emailPlaceholder')}
            required
          />
        </div>

        <div className="flex flex-col gap-1.5">
          <label htmlFor={passwordId} className="text-sm font-medium">
            {t('login.password')}
          </label>
          <div className="relative">
            <input
              id={passwordId}
              className={`${input} pe-20`}
              name="password"
              type={showPassword ? 'text' : 'password'}
              autoComplete="current-password"
              placeholder={t('login.passwordPlaceholder')}
              required
              minLength={8}
            />
            <button
              type="button"
              className="absolute top-1/2 right-2 -translate-y-1/2 cursor-pointer px-1.5 py-1 text-[0.8rem] font-medium text-accent"
              aria-controls={passwordId}
              aria-pressed={showPassword}
              onClick={() => setShowPassword((value) => !value)}
            >
              {t('login.showPassword')}
            </button>
          </div>
        </div>

        <button
          type="submit"
          className="cursor-pointer rounded-sm bg-accent p-3 text-sm font-medium text-white disabled:cursor-wait disabled:opacity-60"
          disabled={pending}
        >
          {t('login.submit')}
        </button>

        <p className="border-t border-line pt-5 text-center text-sm text-ink-muted">
          {t('login.noAccount')}{' '}
          <Link to="/register" className="ms-1 font-medium no-underline hover:underline">
            {t('login.register')}
          </Link>
        </p>
      </form>
    </div>
  );
}
