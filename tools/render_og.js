// Renders the social share card and a raster logo for structured data.
// Usage (needs Playwright + Chromium): node tools/render_og.js
const fs = require("fs");
const path = require("path");
const { chromium } = require("playwright");

(async () => {
  const root = path.resolve(__dirname, "..");
  // Inlined as a data URI: a page made with setContent() is about:blank, and Chromium will not
  // load a file:// image into it (it rendered a broken-image icon into logo-512.png).
  const mark = "data:image/svg+xml;base64," + fs.readFileSync(
    path.join(root, "assets/img/brand/silver-touch-green-re-symbol-full-colour.svg")).toString("base64");
  const browser = await chromium.launch();

  const og = await browser.newPage({ viewport: { width: 1200, height: 630 } });
  await og.goto("file://" + path.join(root, "tools/og/og.html"), { waitUntil: "networkidle" });
  await og.evaluate(() => document.fonts.ready);
  // JPEG keeps the share card small (~70 KB vs ~650 KB as PNG) so links unfurl quickly
  await og.screenshot({ path: path.join(root, "assets/img/og-image.jpg"), type: "jpeg", quality: 84 });

  // Full-colour mark on white: the guidelines' version for light grounds
  async function markTile(size, markWidth, file) {
    const page = await browser.newPage({ viewport: { width: size, height: size } });
    await page.setContent(
      '<body style="margin:0;display:grid;place-items:center;width:' + size + "px;height:" + size + 'px;background:#fff">' +
      '<img src="' + mark + '" style="width:' + markWidth + 'px" /></body>'
    );
    await page.waitForFunction(() => document.images[0].complete && document.images[0].naturalWidth > 0);
    await page.screenshot({ path: path.join(root, file) });
  }
  await markTile(512, 380, "assets/img/silver-touch-green-re-logo-512.png");
  // The Apple touch icon and the favicons are drawn from assets/img/favicon.svg, not here.

  await browser.close();
  console.log("wrote assets/img/og-image.jpg and assets/img/silver-touch-green-re-logo-512.png");
})();
