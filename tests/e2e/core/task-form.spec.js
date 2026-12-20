// @ts-check
import { expect, expectNoA11yViolations, login, test } from "../fixtures.js";

test("server-side validation shows field errors", async ({ page }) => {
  await login(page);
  await page.goto("/tasks/new");
  await page.getByLabel("Due date").fill("2000-01-01");
  await page.getByRole("button", { name: "Create task" }).click();
  await expect(page.getByText("Title is required.")).toBeVisible();
  await expect(page.getByText("Due date cannot be in the past.")).toBeVisible();
  await expect(page.getByLabel("Title")).toHaveAttribute("aria-invalid", "true");
  await expectNoA11yViolations(page);
});

test("valid form creates a task that appears in the list", async ({ page }) => {
  const title = `E2E task ${Date.now()}`;
  await login(page);
  await page.goto("/tasks/new");
  await page.getByLabel("Title").fill(title);
  await page.getByLabel("Priority").selectOption("high");
  await page.getByRole("button", { name: "Create task" }).click();
  await expect(page).toHaveURL(/\/tasks$/);
  await expect(page.getByText("Task created.")).toBeVisible();
  await expect(page.getByText(title)).toBeVisible();
});
