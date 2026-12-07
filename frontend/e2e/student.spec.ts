import { expect, test } from "@playwright/test";

test.beforeEach(async ({ page }) => {
  await page.goto("/login");
  await page.getByLabel("Email").fill("demo@example.com");
  await page.getByLabel("Password").fill("DemoPass123");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/dashboard$/);
  await expect(page.getByRole("heading", { name: "Dashboard", level: 1 })).toBeVisible();
  await page.waitForLoadState("networkidle");
});

test("student opens achievements and gamification summary", async ({ page }) => {
  await page.goto("/achievements");
  await expect(page.getByRole("heading", { name: "Achievements" })).toBeVisible();
  await expect(page.getByText("First Steps")).toBeVisible();
});

test("student can ask the grounded AI tutor a question", async ({ page }) => {
  await page.goto("/ai-tutor");
  await expect(page.getByRole("heading", { name: "AI study tutor" })).toBeVisible();
  await page.getByPlaceholder("Ask your tutor a question…").fill(
    "How am I doing in my preparation so far?"
  );
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.getByText(/Using only your recorded results|I do not have enough/i)).toBeVisible({
    timeout: 20_000,
  });
});
