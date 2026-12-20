// @ts-check
/**
 * Shared fixtures for every e2e test, including tests/e2e/features/<slug>/.
 * Fails any test that logs a console error, page error or CSP violation.
 */
import AxeBuilder from "@axe-core/playwright";
import { test as base, expect } from "@playwright/test";

export const SEED_EMAIL = "demo@example.com";

/** @returns {string} */
export function seedPassword() {
  const password = process.env.SEED_PASSWORD;
  if (!password) throw new Error("SEED_PASSWORD must be set for e2e tests");
  return password;
}

export const test = base.extend({
  page: async ({ page }, use) => {
    /** @type {string[]} */
    const problems = [];
    page.on("console", (msg) => {
      // HTTP status errors are checked precisely via the response listener below;
      // a 401/422 page is an intended outcome in some tests.
      if (msg.type() === "error" && !msg.text().startsWith("Failed to load resource")) {
        problems.push(`console: ${msg.text()}`);
      }
    });
    page.on("pageerror", (err) => problems.push(`pageerror: ${err.message}`));
    page.on("response", (response) => {
      const kind = response.request().resourceType();
      const status = response.status();
      if (
        status >= 500 ||
        (status >= 400 && ["script", "stylesheet", "image", "font"].includes(kind))
      ) {
        problems.push(`http ${status}: ${kind} ${response.url()}`);
      }
    });
    await use(page);
    expect(problems, "browser console errors or CSP violations").toEqual([]);
  },
});

/** @param {import("@playwright/test").Page} page */
export async function login(page) {
  await page.goto("/auth/login");
  await page.getByLabel("Email").fill(SEED_EMAIL);
  await page.getByLabel("Password").fill(seedPassword());
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/tasks$/);
}

/** @param {import("@playwright/test").Page} page */
export async function expectNoA11yViolations(page) {
  const results = await new AxeBuilder({ page }).analyze();
  expect(results.violations.map((v) => `${v.id}: ${v.help}`)).toEqual([]);
}

export { expect };
