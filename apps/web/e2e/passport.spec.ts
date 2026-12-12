import { expect, test } from "@playwright/test";

test("hardware passport reports conditional fit, shortfall and unknowns", async ({ page }) => {
  await page.goto("/");
  const panel = page.getByRole("region", { name: "AI Hardware Passport" });
  const run = panel.getByRole("button", { name: "Generate hardware passport" });
  await run.click();
  await expect(panel.getByRole("heading", { name: "Conditional memory fit" })).toBeVisible();
  await expect(panel.getByText("Experimental · Not saved · Execution not verified")).toBeVisible();
  const computer = page.getByRole("region", { name: "Computer 1", exact: true });
  await computer.getByLabel("Usable VRAM (GiB)").fill("0.125");
  await expect(panel.getByText("Inputs changed. Generate a new passport.")).toBeVisible();
  await run.click();
  await expect(panel.getByRole("heading", { name: "Memory shortfall under assumptions" })).toBeVisible();

  await computer.getByLabel("Usable VRAM (GiB)").fill("12");
  await page.getByLabel("KV heads", { exact: true }).fill("");
  await run.click();
  await expect(panel.getByRole("heading", { name: "More evidence needed" })).toBeVisible();
  await expect(panel.getByText(/Missing: model.kv_heads/)).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
});
