import { expect, test } from "@playwright/test";

test("model explorer reviews caller metadata before applying it", async ({ page }) => {
  await page.goto("/");
  const panel = page.getByRole("region", { name: "Model Explorer" });
  await panel.getByLabel("Model repository ID").fill("example/model");
  await panel.getByLabel("Exact model commit SHA").fill("a".repeat(40));
  await panel.getByLabel("Model config.json").fill(JSON.stringify({
    model_type: "llama", num_hidden_layers: 32,
  }));
  await panel.getByRole("button", { name: "Inspect metadata" }).click();
  await expect(panel.getByText("Layers: 32 · KV heads: Unknown · Head dimension: Unknown")).toBeVisible();
  await panel.getByRole("button", { name: "Replace current model inputs" }).click();
  await expect(page.getByLabel("Model label", { exact: true })).toHaveValue("example/model");
  await expect(page.getByLabel("KV heads", { exact: true })).toHaveValue("");
});
