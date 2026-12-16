import { chromium } from "@playwright/test";
import fs from "node:fs";
const browser = await chromium.launch({
  executablePath: "/usr/bin/chromium",
  args: ["--no-sandbox"],
});
try {
  const page = await browser.newPage({
    viewport: { width: 1440, height: 990 },
  });
  page.setDefaultTimeout(8000);
  page.on("pageerror", (e) => console.error(e.message));
  await page.goto("http://127.0.0.1:5173/");
  await page
    .getByLabel("Access key")
    .fill(fs.readFileSync("../backend/demo.key", "utf8"));
  await page.getByText("Open workspace").click();
  await page.getByLabel("Dataset").selectOption("1");
  await page.getByText("Overview", { exact: true }).click();
  await page.getByText("50,000", { exact: true }).waitFor();
  await page.locator(".recharts-area-curve").waitFor();
  await page.screenshot({ path: "../docs/overview.png", fullPage: true });
  await page.getByText(/^JE-/).first().click();
  await page.getByText(/First debit/).waitFor();
  await page.screenshot({ path: "../docs/journal.png" });
  await page.getByLabel("Close", { exact: true }).click();
  const downloaded = page.waitForEvent("download");
  await page.getByText("Export report").click();
  const report = JSON.parse(
    fs.readFileSync(await (await downloaded).path(), "utf8"),
  );
  if (report.run.summary.overall.n !== 50000) throw Error("Report");
  await page.getByText("Reconciliation", { exact: true }).click();
  await page.getByText("Population reconciliation").waitFor();
  if (process.env.TEST_IMPORT) {
    await page.getByText("Import center").click();
    const id = Date.now();
    const journal =
      "journal,date,posted,user,approver,kind,description,document,sequence,account,debit,credit\n" +
      [1, 2]
        .map(
          (i) =>
            "S" +
            id +
            ",2025-01-31,2025-01-31T23:00,Reviewer,Reviewer,Manual,Test payment,Ref," +
            i +
            "," +
            (i === 1 ? "2000,2.01,0" : "1000,0,2.01"),
        )
        .join("\n");
    await page
      .locator("[name=ledger]")
      .setInputFiles({
        name: "review.csv",
        mimeType: "text/csv",
        buffer: Buffer.from(journal),
      });
    await page
      .locator("[name=control]")
      .setInputFiles({
        name: "control.json",
        mimeType: "application/json",
        buffer: Buffer.from(
          JSON.stringify({
            entries: 1,
            lines: 2,
            debit: 201,
            credit: 201,
            balances: { 2000: 201, 1000: -201 },
          }),
        ),
      });
    await page.getByText("Validate import").click();
    await page.getByText("Configure analysis").click();
    await page.getByText("Run detection").click();
    await page.getByText("S" + id).click();
    await page.getByLabel("Note").fill("Inspect approval evidence");
    await page.getByText("Save decision").click();
    await page.getByText(/Inspect approval evidence/).waitFor();
    await page.getByLabel("Close", { exact: true }).click();
    await page.getByText("Investigations").click();
    await page.getByText("Selected", { exact: true }).waitFor();
    console.log("Import, detection and review passed");
  }
  console.log("Dashboard, drilldown, report, reconciliation passed");
} finally {
  await browser.close();
}
