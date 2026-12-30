import { test, expect, type Page } from "@playwright/test";
async function sign(page: Page, role: string) {
  await page.goto("/#login");
  await page.getByLabel("Username").fill(role);
  await page.getByLabel("Password").fill(process.env.E2E_PASSWORD!);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByText("Fixture", { exact: true })).toBeVisible();
}
test("responsive public entry and offline shell", async ({ page, context }) => {
  await page.setViewportSize({ width: 360, height: 800 });
  await page.goto("/");
  await expect(page.getByText("Open workspace")).toBeVisible();
  expect(
    await page.evaluate(() => document.body.scrollWidth),
  ).toBeLessThanOrEqual(360);
  await page.evaluate(async () => {
    await navigator.serviceWorker.ready;
  });
  await page.reload();
  await context.setOffline(true);
  await page.reload();
  await expect(page.getByText("Open workspace")).toBeVisible();
});
test("offline registration, bilateral quality rejection, report and doctor review", async ({
  page,
  context,
}) => {
  await sign(page, "worker");
  await page.locator('nav a[href="#register"]').click();
  await context.setOffline(true);
  await page.getByLabel("Patient alias").fill("Synthetic-38");
  await page.getByRole("checkbox").check();
  await page.getByText("Save patient").click();
  await expect(page.getByText(/Encrypted submissions pending/)).toBeVisible();
  await context.setOffline(false);
  await expect(page.getByText(/Encrypted submissions pending/)).toHaveCount(0);
  await page.getByRole("link", { name: "Screen", exact: true }).click();
  for (const [i, shade] of ["black", "white"].entries()) {
    const png = await page.evaluate((color) => {
      const c = document.createElement("canvas");
      c.width = c.height = 256;
      const ctx = c.getContext("2d")!;
      ctx.fillStyle = color;
      ctx.fillRect(0, 0, 256, 256);
      return c.toDataURL().split(",")[1];
    }, shade);
    await page
      .locator("input[type=file]")
      .nth(i)
      .setInputFiles({
        name: shade + ".png",
        mimeType: "image/png",
        buffer: Buffer.from(png, "base64"),
      });
  }
  await context.setOffline(true);
  await page.getByText("Check quality").first().click();
  await expect(page.getByText(/Central field dark/)).toBeVisible();
  await context.setOffline(false);
  await page.getByText("Check quality").first().click();
  await expect(page.getByText(/Image too dark/)).toBeVisible();
  await page.getByRole("checkbox").check();
  await page.getByText("Submit both eyes for analysis").click();
  await expect(page.getByText("No AI grade available")).toHaveCount(2);
  await expect(page.getByText(/No completed AI grades/)).toBeVisible();
  await expect(page.getByText("Model grade over time")).toHaveCount(0);
  await expect(page.getByRole("tab", { name: "Model Attention" })).toHaveCount(
    0,
  );
  const card = page.locator("article.card").first();
  await expect(card).toHaveCSS("background-color", "rgb(255, 255, 255)");
  await page.getByLabel("Toggle theme").click();
  await expect(card).toHaveCSS("background-color", "rgb(20, 44, 53)");
  await expect(card).toHaveCSS("color", "rgb(239, 250, 250)");
  await page.setViewportSize({ width: 360, height: 800 });
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(360);
  await page.setViewportSize({ width: 1280, height: 800 });
  const pdf = page.waitForEvent("download");
  await page.getByText("Download PDF").click();
  expect((await pdf).suggestedFilename()).toBe("screening.pdf");
  await context.setOffline(true);
  await page.locator('nav a[href="#dashboard"]').click();
  await expect(page.getByText("Recent synced summaries")).toBeVisible();
  await page.locator("summary").first().click();
  await expect(page.getByText(/LEFT · Image too dark/)).toBeVisible();
  await context.setOffline(false);
  await page.getByText("Sign out").click();
  await sign(page, "ophthalmologist");
  await expect(page.getByText("Recent synced summaries")).toHaveCount(0);
  await page.getByText("Doctor review").click();
  await page.getByText("Synthetic-38").click();
  await page.getByLabel("Clinical notes").fill("Repeat capture");
  await page.getByText("Save signed-in clinician decision").click();
  await expect(page.getByText("Repeat capture")).toBeVisible();
});
test("district and admin roles", async ({ page }) => {
  await sign(page, "district");
  await expect(
    page.getByText("No groups available for disclosure."),
  ).toBeVisible();
  await expect(page.getByText("Patients", { exact: true })).toHaveCount(0);
  await page.getByText("Sign out").click();
  await sign(page, "admin");
  await expect(page.getByText(/recorded audit events/)).toBeVisible();
});

test("administrator checks local ONNX numerical parity", async ({ page }) => {
  test.skip(!process.env.PROBE_DIR, "Requires a local numerical test export");
  await sign(page, "admin");
  await page.locator('nav a[href="#settings"]').click();
  await page
    .locator("input[name=weights]")
    .setInputFiles(process.env.PROBE_DIR + "/classifier.onnx");
  await page
    .locator("input[name=probe]")
    .setInputFiles(process.env.PROBE_DIR + "/probe.json");
  await page.getByText("Verify export").click();
  await expect(page.getByText(/Numerical probe passed/)).toBeVisible({
    timeout: 15000,
  });
});

test("narrow browser dashboard, registration and eye uploads fit the viewport", async ({
  page,
}) => {
  await page.setViewportSize({ width: 360, height: 800 });
  await sign(page, "worker");
  const fits = async () =>
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBeLessThanOrEqual(360);
  await fits();
  await page.getByRole("link", { name: "Register patient" }).click();
  await page.getByLabel("Patient alias").fill("Narrow-screen");
  await page.getByRole("checkbox").check();
  await fits();
  await page.getByText("Save patient").click();
  await page.getByText("New screening").click();
  await expect(page.locator("input[type=file]")).toHaveCount(2);
  await fits();
});
