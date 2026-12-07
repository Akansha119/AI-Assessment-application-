import { expect, test } from "@playwright/test";

test.beforeEach(async ({ page }) => {
  await page.goto("/login");
  await page.getByLabel("Email").fill("admin@example.com");
  await page.getByLabel("Password").fill("AdminPass123");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/admin$/);
  await expect(page.getByRole("heading", { name: "Admin dashboard" })).toBeVisible();
  await page.waitForLoadState("networkidle");
});

test("admin AI console shows usage and generation jobs", async ({ page }) => {
  await page.goto("/admin/ai");
  await expect(page.getByRole("heading", { name: /AI question generation/i })).toBeVisible();
  await expect(page.getByText(/Generation jobs/i).first()).toBeVisible();
});

test("admin gamification console lists badges", async ({ page }) => {
  await page.goto("/admin/gamification");
  await expect(page.getByRole("heading", { name: /Gamification/i })).toBeVisible();
  await expect(page.getByText("First Steps").first()).toBeVisible();
});
