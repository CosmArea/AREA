import { useId, useState, type SubmitEvent } from 'react';
import { Trans, useTranslation } from 'react-i18next';
import { Link, useNavigate } from 'react-router';
import { ApiError } from '../../shared/api/client';
import { login, register } from './api';


type RegisterError = 'missingEmail' | 'missingPassword' | 'wrongPassword' | 'emailTaken' | 'invalid' | 'unknown';

const input =
  'w-full rounded-sm border border-line-strong bg-white px-3 py-2.5 text-sm text-ink placeholder:text-ink-muted';

export function RegisterPage() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [error, setError] = useState<RegisterError | null>(null);
  const [pending, setPending] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const passwordId = useId();
  const confirmId = useId();

  async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const email = String(form.get('email')).trim();
    const password = String(form.get('password'));

    if (!email)
      return setError('missingEmail');
    if (!password)
      return setError('missingPassword');
    if (password !== String(form.get('confirmPassword')))
      return setError('wrongPassword');

    setError(null);
    setPending(true);

    try {
      await register(email, password);
    } catch (err) {
      if (err instanceof ApiError && err.status === 409) setError('emailTaken');
      else if (err instanceof ApiError && err.status === 422) setError('invalid');
      else setError('unknown');
      setPending(false);
      return;
    }

    try {
      await login(email, password);
      navigate('/', { replace: true });
    } catch {
      navigate('/login', { replace: true });
    }
  }

  return (
    <div className="flex w-full max-w-md flex-col gap-6">
      <p className="text-center text-2xl font-semibold"><Trans i18nKey="app.tagline" components={{ brand: <span className="text-accent text-3xl tracking-[0.2rem]" /> }} /></p>

      <form
        className="flex flex-col gap-5 rounded border border-line bg-surface p-7"
        onSubmit={handleSubmit}
        noValidate
      >
        <h1 className="text-2xl font-semibold">{t('register.title')}</h1>
        <p className="-mt-3 text-sm text-ink-muted">{t('register.subtitle')}</p>

        {error && (
          <p className="text-sm text-danger" role="alert">
            {t(`register.errors.${error}`)}
          </p>
        )}

        <div className="flex flex-col gap-1.5">
          <label htmlFor="email" className="text-sm font-medium">
            {t('register.email')}
          </label>
          <input
            id="email"
            className={input}
            name="email"
            type="email"
            autoComplete="email"
            placeholder={t('register.emailPlaceholder')}
            required
          />
        </div>

        <div className="flex flex-col gap-1.5">
          <label htmlFor={passwordId} className="text-sm font-medium">
            {t('register.password')}
          </label>
          <div className="relative">
            <input
              id={passwordId}
              className={`${input} pe-20`}
              name="password"
              type={showPassword ? 'text' : 'password'}
              autoComplete="new-password"
              placeholder={t('register.passwordPlaceholder')}
              required
              minLength={8}
            />
            <button
              type="button"
              className="absolute top-1/2 right-2 -translate-y-1/2 cursor-pointer px-1.5 py-1 text-[0.8rem] font-medium text-accent"
              aria-controls={`${passwordId} ${confirmId}`}
              aria-pressed={showPassword}
              onClick={() => setShowPassword((value) => !value)}
            >
              {t('register.showPassword')}
            </button>
          </div>
        </div>

        <div className="flex flex-col gap-1.5">
          <label htmlFor={confirmId} className="text-sm font-medium">
            {t('register.confirmPassword')}
          </label>
          <input
            id={confirmId}
            className={input}
            name="confirmPassword"
            type={showPassword ? 'text' : 'password'}
            autoComplete="new-password"
            placeholder={t('register.confirmPasswordPlaceholder')}
            required
          />
        </div>

        <button
          type="submit"
          className="cursor-pointer rounded-sm bg-accent p-3 text-sm font-medium text-white disabled:cursor-wait disabled:opacity-60"
          disabled={pending}
        >
          {t('register.submit')}
        </button>

        <p className="border-t border-line pt-5 text-center text-sm text-ink-muted">
          {t('register.hasAccount')}{' '}
          <Link to="/login" className="ms-1 font-medium no-underline hover:underline">
            {t('register.signIn')}
          </Link>
        </p>
      </form>
    </div>
  );
}
