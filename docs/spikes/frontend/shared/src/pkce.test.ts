import { describe, expect, it } from "vitest";
import { challengeS256, createVerifier } from "./pkce";
import { resources } from "./i18n";

describe("pkce", () => {
  it("matches the RFC 7636 Appendix B test vector", async () => {
    expect(await challengeS256("dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk")).toBe(
      "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM",
    );
  });
  it("creates a url-safe verifier of 43 chars (RFC min length)", () => {
    expect(createVerifier()).toMatch(/^[A-Za-z0-9_-]{43}$/);
  });
});

describe("i18n resources", () => {
  it("en and fr have the same keys", () => {
    expect(Object.keys(resources.fr.translation).sort()).toEqual(Object.keys(resources.en.translation).sort());
  });
});
