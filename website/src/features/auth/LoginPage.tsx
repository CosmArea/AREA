import { useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Link, useLocation, useNavigate } from 'react-router'
import { ApiError } from '../../shared/api/client'
import { login } from './api'


type LoginError = 'wrongCredentials' | 'notConfirmed' | 'invalid' | 'unknown'

export function LoginPage() {

  const { t } = useTranslation();
  const navigate = useNavigate();
  const location = useLocation();
  const [error, setError] = useState<LoginError | null>(null);
  const [pending, setPending] = useState(false);

  async function handleSubmit(event: FormData<HTMLFormElement>) {

    event.preventDefault()
    const form = new FormData(event.currentTarget)
    setError(null)
    setPending(true)
    try {
      await login(String(form.get('email')), String(form.get('password')))
      navigate(location.state?.from?.pathname ?? '/', { replace: true })
    } catch(err) {
      if (err instanceof ApiError && err.status === 401)
        setError('wrongCredentials')
      else if (err instanceof ApiError && err.status === 403)
        setError('notConfirmed')
      else if (err instanceof ApiError && err.status === 422)
        setError('invalid')
      else
        setError('unknown')
    } finally {
      setPending(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} noValidate>
      <h1>{t('login.title')}</h1>
      <p>{t('login.subtitle')}</p>

      {error && <p role="alert">{t(`login.errors.${error}`)}</p>}

      <label htmlFor="email">{t('login.email')}</label>
      <input id="email" name="email" type="email" autoComplete="email" required />

      <label htmlFor="password">{t('login.password')}</label>
      <input
        id="password"
        name="password"
        type="password"
        autoComplete="current-password"
        required
        minLength={8}
      />

      <button type="submit" disabled={pending}>
        {t('login.submit')}
      </button>

      <p>
        {t('login.noAccount')} <Link to="/register">{t('login.register')}</Link>
      </p>
    </form>
  )
}
