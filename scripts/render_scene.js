// Renders assets/bazarbhav/scene.svg to scene.png (1080x1920) for the शेतीप्रधान बाजारभाव cover.
// Run once after editing the SVG: node scripts/render_scene.js   (needs Playwright with Chromium)
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const dir = path.join(__dirname, '..', 'assets', 'bazarbhav');
  const svg = fs.readFileSync(path.join(dir, 'scene.svg'), 'utf8');
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  await p.setContent(`<html><body style="margin:0">${svg}</body></html>`);
  await p.locator('svg').screenshot({ path: path.join(dir, 'scene.png') });
  await b.close();
})();
