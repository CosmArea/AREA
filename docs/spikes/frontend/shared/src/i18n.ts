export const resources = {
  en: {
    translation: {
      title: "Sign in to AREA",
      email: "Email address",
      password: "Password",
      submit: "Sign in",
      language: "Language",
      switchTo: "Français",
      error: "Incorrect email or password.",
    },
  },
  fr: {
    translation: {
      title: "Se connecter à AREA",
      email: "Adresse e-mail",
      password: "Mot de passe",
      submit: "Se connecter",
      language: "Langue",
      switchTo: "English",
      error: "E-mail ou mot de passe incorrect.",
    },
  },
} as const;

export type Lang = keyof typeof resources;
