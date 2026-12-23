import { useTranslation } from 'react-i18next';


export function LoginPage() {
  <form onSubmit={handleSubmit} noValidate>
    <h1>{t('login.title')}</h1>

    {error && <p role="alert">{t(`login.errors.${error}`)}</p>}

    <label htmlFor="email">{t('login.email')}</label>
    <input id="email" type="email" autoComplete="email" required
          aria-invalid={!!fieldError.email} aria-describedby="email-error" />

    <label htmlFor="password">{t('login.password')}</label>
    <input id="password" type="password" autoComplete="current-password"
          required minLength={8} />

    <button type="submit" disabled={pending}>{t('login.submit')}</button>
    <Link to="/register">{t('login.noAccount')}</Link>
  </form>
}
