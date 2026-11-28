import { expect, test } from "@playwright/test";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const apiBase = process.env.E2E_API_URL ?? "http://localhost:8000/api/v1";
const email = `e2e-${Date.now()}@example.com`;
const password = "SecurePass123!";

test.beforeAll(async ({ request }) => {
  const response = await request.post(`${apiBase}/auth/register`, {
    data: { email, password, full_name: "E2E Learner", native_language: "vi" },
  });
  expect(response.ok(), await response.text()).toBeTruthy();
});

test("landing page renders without a backend", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("body")).toContainText(/IELTS/);
});

test("learner can log in and open the dashboard", async ({ page }) => {
  await page.goto("/login");
  await page.locator("#login-email").fill(email);
  await page.locator("#login-password").fill(password);
  await page.locator('button[type="submit"]').click();
  await expect(page).toHaveURL(/\/dashboard$/);
  await expect(page.locator("body")).toContainText(/Band 6|6\.0|IELTS/);
});

test("protected pages redirect unauthenticated visitors to login", async ({ page }) => {
  await page.goto("/dashboard");
  await expect(page).toHaveURL(/\/login$/);
});

test("diagnostic keeps answer keys hidden and returns an estimated-only report", async ({ request }) => {
  const login = await request.post(`${apiBase}/auth/login`, { data: { email, password } });
  expect(login.ok(), await login.text()).toBeTruthy();
  const token = (await login.json()).access_token as string;
  const headers = { Authorization: `Bearer ${token}` };

  const questions = await (await request.get(`${apiBase}/diagnostic/questions`, { headers })).json();
  expect(questions.sections.length).toBeGreaterThan(0);
  // Answer keys must never be exposed by the practice API.
  for (const section of questions.sections) {
    for (const item of section.items) expect(item.answer).toBeUndefined();
  }

  // The test itself loads the local answer keys so it can submit a realistic attempt.
  const file = resolve(__dirname, "../../datasets/diagnostic/questions.json");
  const keys = JSON.parse(readFileSync(file, "utf-8")) as { id: string; answer?: unknown }[];
  const answers = keys
    .filter((item) => item.answer !== undefined)
    .map((item) => ({ item_id: item.id, value: item.answer }));
  expect(answers.length).toBeGreaterThan(0);

  const result = await request.post(`${apiBase}/diagnostic/submit`, {
    headers,
    data: { answers },
  });
  expect(result.ok(), await result.text()).toBeTruthy();
  const body = await result.json();
  expect(body.disclaimer.toLowerCase()).toContain("not an official");
  expect(body.estimates).toBeTruthy();
});
