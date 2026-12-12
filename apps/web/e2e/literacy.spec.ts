import { expect, test } from "@playwright/test";

test("academy and capability map preserve evidence boundaries", async ({ page }) => {
  await page.goto("/");
  await page.getByText("Learn the foundations of AI hardware literacy", { exact: true }).click();
  await page.getByText("AI Hardware Academy — check your understanding", { exact: true }).click();
  await page.getByRole("radio", { name: "A conditional memory fit", exact: true }).check();
  await expect(page.getByText(/Correct. Runtime, artifact/)).toBeVisible();
  await page.getByRole("button", { name: "Reset learning exercises" }).click();
  await expect(page.getByRole("radio", { name: "A conditional memory fit", exact: true })).not.toBeChecked();

  const map = page.getByRole("region", { name: "Hardware capability map" });
  await map.getByRole("button", { name: "Map current hardware capabilities" }).click();
  await expect(map.getByText("Readiness: conditional_fit", { exact: true })).toBeVisible();
  await expect(map.getByText("Readiness: needs_evidence", { exact: true })).toBeVisible();
  await expect(map.getByText("Hardware: synthetic · Experimental", { exact: true })).toHaveCount(2);
  await page.getByLabel("KV heads", { exact: true }).fill("");
  await expect(map.getByText("Inputs changed. Generate the map again.")).toBeVisible();
});
