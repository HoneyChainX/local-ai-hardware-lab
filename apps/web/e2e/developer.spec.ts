import { expect, test } from "@playwright/test";

test("developer tools reach the local stateless API through the web proxy", async ({ page }) => {
  await page.goto("/");
  const panel = page.getByRole("region", { name: "Developer decision tools" });
  const tool = panel.getByLabel("Decision tool");
  const load = panel.getByRole("button", { name: "Load decision inputs" });
  const run = panel.getByRole("button", { name: "Run decision tool" });

  await load.click();
  await run.click();
  await expect(panel.getByText("documented · fits", { exact: true })).toBeVisible();

  await tool.selectOption("recommend");
  await load.click();
  await run.click();
  await expect(panel.getByRole("heading", { name: /conditional_candidate/ })).toBeVisible();

  await tool.selectOption("optimize");
  await load.click();
  await run.click();
  await expect(panel.getByText("Conditional frontier candidate", { exact: true }).first()).toBeVisible();
  await expect(panel.getByRole("heading", { name: /Candidate 1 · Group 1/ })).toBeVisible();

  await tool.selectOption("cost");
  await panel.getByLabel("Decision request (JSON)").fill(JSON.stringify({
    purchase_price: "1000", price_date: "2026-12-12", currency: "ILS",
    average_watts: "250", hours: "100", tariff_per_kwh: "0.6",
  }));
  await run.click();
  await expect(panel.getByRole("heading", { name: /^Total: 1015(?:\.0+)? ILS$/ })).toBeVisible();
  await expect(panel.getByText(/no qualified comparable measurements/)).toBeVisible();
  await panel.getByLabel("Decision request (JSON)").fill("{}");
  await expect(panel.getByRole("heading", { name: /Total:/ })).toHaveCount(0);
  await run.click();
  await expect(panel.getByRole("alert")).toBeVisible();

  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
});
