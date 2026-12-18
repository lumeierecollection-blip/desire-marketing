const puppeteer = require('puppeteer-core');
const fs = require('fs');
const path = require('path');
const { pathToFileURL } = require('url');

const CHROME = process.env.CHROME_PATH || '/usr/bin/google-chrome';
const jobs = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));

(async () => {
  const browser = await puppeteer.launch({ executablePath: CHROME, headless: true, args: ['--no-sandbox', '--disable-setuid-sandbox', '--allow-file-access-from-files'] });
  for (const j of jobs) {
    const page = await browser.newPage();
    await page.setViewport({ width: j.width, height: j.height || 800, deviceScaleFactor: j.scale || 1 });
    await page.goto(pathToFileURL(path.resolve(j.html)).href, { waitUntil: 'networkidle0', timeout: 90000 });
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: j.png, fullPage: !j.height, omitBackground: !!j.omit });
    await page.close();
    console.log('shot', j.png);
  }
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
