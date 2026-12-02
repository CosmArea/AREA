import { render, screen, act } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { axe } from "vitest-axe";
import { beforeEach, describe, expect, it } from "vitest";
import i18n from "./i18n";
import { Login } from "./Login";

// jsdom has no layout engine, so axe's colour-contrast rule cannot run here (Lighthouse covers it).
const axeOpts = {
  runOnly: { type: "tag" as const, values: ["wcag2a", "wcag2aa", "wcag21aa"] },
  rules: { "color-contrast": { enabled: false } },
};

beforeEach(async () => { await act(() => i18n.changeLanguage("en")); });

describe("accessibility", () => {
  for (const lng of ["en", "fr"]) {
    it(`axe: 0 WCAG A/AA violations (${lng}), with error shown`, async () => {
      await act(() => i18n.changeLanguage(lng));
      const { container } = render(<Login />);
      await userEvent.click(screen.getByRole("button", { name: lng === "en" ? "Sign in" : "Se connecter" }));
      expect(screen.getByRole("alert")).not.toBeEmptyDOMElement();
      expect((await axe(container, axeOpts)).violations).toEqual([]);
    });
  }
});

describe("i18n", () => {
  it("switching language changes text and <html lang>", async () => {
    render(<Login />);
    expect(screen.getByRole("heading")).toHaveTextContent("Sign in to AREA");
    await userEvent.click(screen.getByRole("button", { name: /Français/ }));
    expect(screen.getByRole("heading")).toHaveTextContent("Se connecter à AREA");
    expect(screen.getByLabelText("Mot de passe")).toBeInTheDocument();
    expect(document.documentElement.lang).toBe("fr");
  });
});

describe("security", () => {
  it("renders an untrusted server string as text, not HTML", () => {
    const { container } = render(<Login serverError="<img src=x onerror=alert(1)>" />);
    expect(container.querySelector("img")).toBeNull();
    expect(screen.getByRole("alert")).toHaveTextContent("<img src=x onerror=alert(1)>");
  });
});
