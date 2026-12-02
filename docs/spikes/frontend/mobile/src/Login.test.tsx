import { act, fireEvent, render, screen } from "@testing-library/react-native";
import i18n from "./i18n";
import { Login } from "./Login";

jest.mock("expo-auth-session", () => ({
  makeRedirectUri: () => "area://redirect",
  useAuthRequest: () => [{}, null, jest.fn()],
}));
jest.mock("expo-secure-store", () => ({ setItemAsync: jest.fn() }));

beforeEach(async () => { await act(() => i18n.changeLanguage("en")); });

const names: Record<string, { submit: string; email: string; password: string }> = {
  en: { submit: "Sign in", email: "Email address", password: "Password" },
  fr: { submit: "Se connecter", email: "Adresse e-mail", password: "Mot de passe" },
};

describe.each(["en", "fr"])("controls are reachable by role and name (%s)", (lng) => {
  it("exposes header, buttons and labelled inputs", async () => {
    await act(() => i18n.changeLanguage(lng));
    await render(<Login />);
    expect(screen.getByRole("header")).toBeOnTheScreen();
    expect(screen.getByRole("button", { name: names[lng].submit })).toBeOnTheScreen();
    expect(screen.getByLabelText(names[lng].email)).toBeOnTheScreen();
    expect(screen.getByLabelText(names[lng].password)).toBeOnTheScreen();
  });
});

it("language switch changes the visible text", async () => {
  await render(<Login />);
  expect(screen.getByText("Sign in to AREA")).toBeOnTheScreen();
  await fireEvent.press(screen.getByRole("button", { name: /Français/ }));
  expect(await screen.findByText("Se connecter à AREA")).toBeOnTheScreen();
});
