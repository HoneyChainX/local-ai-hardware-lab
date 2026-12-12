import { expect, test } from "@playwright/test";
import { readFile } from "node:fs/promises";

test("hardware passport reports conditional fit, shortfall and unknowns", async ({ page }) => {
  await page.goto("/");
  const panel = page.getByRole("region", { name: "AI Hardware Passport" });
  const run = panel.getByRole("button", { name: "Generate hardware passport" });
  await run.click();
  await expect(panel.getByRole("heading", { name: "Conditional memory fit" })).toBeVisible();
  await expect(panel.getByText("Experimental · Not saved · Execution not verified")).toBeVisible();
  await panel.getByText("Preview local export", { exact: true }).click();
  const downloadPromise = page.waitForEvent("download");
  await panel.getByRole("button", { name: "Download passport JSON" }).click();
  const download = await downloadPromise;
  expect(download.suggestedFilename()).toBe("runatlas-hardware-passport.json");
  const data = JSON.parse(await readFile(await download.path(), "utf8"));
  expect(data.verified_execution).toBe(false);
  expect(data.hardware_origin).toBe("synthetic");
  expect(data.compatibility_reasons).toBeUndefined();
  const computer = page.getByRole("region", { name: "Computer 1", exact: true });
  await computer.getByLabel("Usable VRAM (GiB)").fill("0.125");
  await expect(panel.getByText("Inputs changed. Generate a new passport.")).toBeVisible();
  await expect(panel.getByRole("button", { name: "Download passport JSON" })).toHaveCount(0);
  await run.click();
  await expect(panel.getByRole("heading", { name: "Memory shortfall under assumptions" })).toBeVisible();
  await panel.getByText("Explore capacity alternatives", { exact: true }).click();
  await panel.getByLabel("GPU memory proposed capacity (GiB)").fill("32");
  await expect(panel.getByText("Original runtime compatibility: documented. Not requalified.")).toBeVisible();
  await expect(panel.getByRole("heading", { name: "Memory shortfall under assumptions" })).toBeVisible();

  await computer.getByLabel("Usable VRAM (GiB)").fill("12");
  await page.getByLabel("KV heads", { exact: true }).fill("");
  await run.click();
  await expect(panel.getByRole("heading", { name: "More evidence needed" })).toBeVisible();
  await expect(panel.getByText(/Missing: model.kv_heads/)).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
});
