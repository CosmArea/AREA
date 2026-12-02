import { useState } from "react";
import { useTranslation } from "react-i18next";

// `serverError` simulates an untrusted string coming from the API.
export function Login({ serverError }: { serverError?: string }) {
  const { t, i18n } = useTranslation();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [failed, setFailed] = useState(false);
  const other = i18n.language === "en" ? "fr" : "en";

  return (
    <main>
      <h1>{t("title")}</h1>
      <button type="button" onClick={() => i18n.changeLanguage(other)} lang={other} aria-label={`${t("language")}: ${t("switchTo")}`}>
        {t("switchTo")}
      </button>
      <form onSubmit={(e) => { e.preventDefault(); setFailed(true); }}>
        <label htmlFor="email">{t("email")}</label>
        <input id="email" type="email" autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} />
        <label htmlFor="password">{t("password")}</label>
        <input id="password" type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} />
        <button type="submit">{t("submit")}</button>
      </form>
      <div role="alert">{serverError ?? (failed ? t("error") : "")}</div>
    </main>
  );
}
