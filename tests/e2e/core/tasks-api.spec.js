// @ts-check
import { expect, expectNoA11yViolations, login, test } from "../fixtures.js";

test("task list is loaded from the JSON API by JavaScript", async ({ page }) => {
  const apiResponse = page.waitForResponse((r) => r.url().includes("/api/tasks"));
  await login(page);
  const response = await apiResponse;
  expect(response.status()).toBe(200);
  await expect(page.locator("#task-list li").first()).toBeVisible();
  await expect(page.locator("#task-status")).toContainText("task(s)");
  await expectNoA11yViolations(page);
});

test("toggling a task posts to the API and moves it between filters", async ({ page }) => {
  await login(page);
  await page.getByRole("button", { name: "Open", exact: true }).click();
  const first = page.locator("#task-list li").first();
  const title = (await first.locator(".task-title").textContent()) ?? "";
  expect(title).not.toBe("");

  const toggle = page.waitForResponse(
    (r) => r.url().includes("/toggle") && r.request().method() === "POST",
  );
  await first.getByRole("checkbox").check();
  expect((await toggle).status()).toBe(200);

  await expect(page.locator("#task-list").getByText(title, { exact: true })).toHaveCount(0);
  await page.getByRole("button", { name: "Done", exact: true }).click();
  await expect(page.locator("#task-list").getByText(title, { exact: true })).toBeVisible();
});

test("API rejects anonymous requests with 401 JSON", async ({ request }) => {
  const response = await request.get("/api/tasks");
  expect(response.status()).toBe(401);
  expect(await response.json()).toEqual({ error: "authentication required" });
});
