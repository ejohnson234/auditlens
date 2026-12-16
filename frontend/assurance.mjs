import { chromium } from "@playwright/test";
import fs from "node:fs";
const browser = await chromium.launch({
  executablePath: "/usr/bin/chromium",
  args: ["--no-sandbox"],
});
try {
  const page = await browser.newPage({
    viewport: { width: 1540, height: 1050 },
  });
  page.setDefaultTimeout(18000);
  page.on("pageerror", (e) => console.error(e.message));
  await page.goto("http://127.0.0.1:5173/");
  await page
    .getByLabel("Access key")
    .fill(fs.readFileSync("../backend/demo.key", "utf8"));
  const click = (name) => page.getByText(name, { exact: true }).first().click();
  await click("Open workspace");
  await click("Evaluation");
  await page.getByText(/Synthetic holdouts/).waitFor();
  await page.screenshot({ path: "../docs/evaluation.png", fullPage: true });
  await page.getByLabel("Holdout seed").selectOption("2");
  await page.getByLabel("Ranking").selectOption("amount");
  if (process.env.MONTHLY_ID)
    await page.getByLabel("Dataset").selectOption(process.env.MONTHLY_ID);
  else {
    await click("Import center");
    await page
      .locator("[name=ledger]")
      .setInputFiles("../backend/demo/monthly/ledger.csv");
    await page
      .locator("[name=control]")
      .setInputFiles("../backend/demo/monthly/controls.json");
    await click("Validate import");
  }
  await page.getByText(/Trial balance ·/).waitFor();
  await page.getByLabel("Entity filter").fill("Northstar");
  await page.getByLabel("Period filter").fill("2025-05");
  await page.getByLabel("Exceptions only").check();
  await page.getByLabel("Exceptions only").uncheck();
  await page.screenshot({ path: "../docs/trial.png", fullPage: true });
  await click("Configure analysis");
  await click("Run detection");
  await page.getByText(/High priority/).waitFor();
  const download = page.waitForEvent("download");
  await click("Excel");
  if (
    fs
      .readFileSync(await (await download).path())
      .subarray(0, 2)
      .toString() !== "PK"
  )
    throw Error("Excel download");
  await click("Journal explorer");
  await page.getByPlaceholder("Rule ID").fill("R012");
  await page.getByText("JE-000503", { exact: true }).click();
  await page.getByText(/Original · JE-000501/).waitFor();
  await page.getByLabel("Close", { exact: true }).click();
  await click("Activity");
  await page.getByText("Report export").first().waitFor();
  console.log(
    "Evaluation, monthly import, filters, workbook, linked reversal and activity passed",
  );
} finally {
  await browser.close();
}
