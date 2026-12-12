import { expect, test } from "@playwright/test";

test("simulate, compare, and explain missing metadata through the real API", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toContainText(
    "Know your AI.",
  );
  await page.getByText("Learn the foundations of AI hardware literacy", { exact: true }).click();
  await expect(page.getByRole("heading", { name: "RAM and VRAM", exact: true })).toBeVisible();
  await page.getByText("Learn the foundations of AI hardware literacy", { exact: true }).click();
  await page.getByRole("button", { name: "Estimate first computer" }).click();
  const first = page.getByRole("article", { name: /Result for Synthetic 12/ });
  await expect(
    first.getByText("Supported under assumptions", { exact: true }),
  ).toBeVisible();
  await expect(first.getByText("experimental", { exact: true })).toBeVisible();
  await expect(
    first.getByText(/not a verified hardware or model result/),
  ).toBeVisible();
  await page.getByRole("button", { name: /Compare computers/ }).click();
  await expect(page.getByRole("table")).toBeVisible();
  await expect(page.getByRole("article")).toHaveCount(2);
  await expect(
    page
      .getByRole("article", { name: /Result for Synthetic 6/ })
      .getByText("Unknown / unsupported", { exact: true }),
  ).toBeVisible();
  await page.getByLabel("KV heads", { exact: true }).fill("");
  await page.getByRole("button", { name: "Estimate first computer" }).click();
  await expect(page.getByRole("article")).toHaveCount(1);
  await expect(
    first.getByText("Unknown / unsupported", { exact: true }),
  ).toBeVisible();
  await expect(
    first.getByRole("heading", { name: "Missing inputs" }),
  ).toBeVisible();
  await expect(
    first.getByText("model / kv heads", { exact: true }),
  ).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(
    page.getByRole("button", { name: "Estimate first computer" }),
  ).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBe(true);
  expect(errors).toEqual([]);
});
