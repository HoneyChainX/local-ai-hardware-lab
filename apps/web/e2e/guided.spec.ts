import { expect, test } from "@playwright/test";

test("guided decisions use the actual local API without JSON editing", async ({ page }) => {
  await page.goto("/");
  const panel = page.getByRole("region", { name: "Guided AI decisions" });
  const type = panel.getByLabel("Guided decision type");
  const run = panel.getByRole("button", { name: "Run guided decision" });
  await run.click();
  await expect(panel.getByText("documented · fits", { exact: true })).toBeVisible();

  await type.selectOption("recommend");
  await run.click();
  await expect(panel.getByRole("heading", { name: /conditional_candidate/ })).toBeVisible();

  await type.selectOption("optimize");
  await panel.getByLabel("Alternative context tokens").fill("8192");
  await expect(run).toBeDisabled();
  await panel.getByRole("checkbox", { name: /reviewed the overhead assumptions/ }).check();
  await run.click();
  await expect(panel.getByRole("heading", { name: /Candidate 1 · Group 1/ })).toBeVisible();
  await expect(panel.getByRole("heading", { name: /Candidate 2 · Group 1/ })).toBeVisible();

  await type.selectOption("cost");
  await expect(run).toBeDisabled();
  for (const [label, value] of Object.entries({
    "Purchase price": "1000",
    "Price observation date": "2026-12-12",
    "Currency code": "ILS",
    "Average system power (watts)": "250",
    "Total operating hours": "100",
    "Electricity price per kWh": "0.6",
  })) {
    await panel.getByLabel(label, { exact: true }).fill(value);
  }
  await run.click();
  await expect(panel.getByRole("heading", { name: /^Total: 1015(?:\.0+)? ILS$/ })).toBeVisible();
  await expect(panel.getByText(/no qualified comparable measurements/)).toBeVisible();
  await panel.getByLabel("Purchase price", { exact: true }).fill("1200");
  await expect(panel.getByRole("heading", { name: /Total:/ })).toHaveCount(0);

  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
});
