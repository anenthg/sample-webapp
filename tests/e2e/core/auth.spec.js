// @ts-check
import { expect, expectNoA11yViolations, login, SEED_EMAIL, test } from "../fixtures.js";

test("anonymous visitor is sent to login from a protected page", async ({ page }) => {
  await page.goto("/tasks");
  await expect(page).toHaveURL(/\/auth\/login\?next=%2Ftasks|\/auth\/login\?next=\/tasks/);
  await expect(page.getByRole("heading", { name: "Sign in" })).toBeVisible();
  await expectNoA11yViolations(page);
});

test("wrong password shows an error and stays on login", async ({ page }) => {
  await page.goto("/auth/login");
  await page.getByLabel("Email").fill(SEED_EMAIL);
  await page.getByLabel("Password").fill("definitely-wrong");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByText("Invalid email or password.")).toBeVisible();
  await expect(page).toHaveURL(/\/auth\/login/);
});

test("user can sign in and sign out", async ({ page }) => {
  await login(page);
  await expect(page.getByRole("heading", { name: "My tasks" })).toBeVisible();
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page.getByText("You have been signed out.")).toBeVisible();
  await page.goto("/tasks");
  await expect(page).toHaveURL(/\/auth\/login/);
});
