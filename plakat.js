// npm install playwright
const path = require("path");
const { chromium } = require("playwright");

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.goto("file://" + path.resolve(__dirname, "plakat.html"));
  await page.evaluate(() => document.fonts.ready);
  await page.pdf({ path: path.resolve(__dirname, "plakat.pdf"), preferCSSPageSize: true, printBackground: true, tagged: true });
  await browser.close();
})();
