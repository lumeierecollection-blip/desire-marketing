const puppeteer = require('puppeteer-core');
const fs = require('fs');
const path = require('path');
const { pathToFileURL } = require('url');

const CHROME = process.env.CHROME_PATH || '/usr/bin/google-chrome';
const [html, spec, outDir, secs, fps, W, H] = [process.argv[2], JSON.parse(fs.readFileSync(process.argv[3], 'utf8')), process.argv[4], +process.argv[5], +process.argv[6], +process.argv[7], +process.argv[8]];

(async () => {
  fs.mkdirSync(outDir, { recursive: true });
  const browser = await puppeteer.launch({ executablePath: CHROME, headless: true, args: ['--no-sandbox', '--allow-file-access-from-files'] });
  const page = await browser.newPage();
  await page.setViewport({ width: W, height: H });
  await page.goto(pathToFileURL(path.resolve(html)).href, { waitUntil: 'networkidle0', timeout: 90000 });
  await page.evaluate(() => document.fonts.ready);
  await page.evaluate((spec) => {
    const E = { out: 'cubic-bezier(0.16,1,0.3,1)', io: 'ease-in-out', lin: 'linear', back: 'cubic-bezier(0.34,1.56,0.64,1)' };
    window.__anims = [];
    for (const s of spec) {
      const els = document.querySelectorAll(s.sel);
      els.forEach((el, i) => {
        const d = (s.delay || 0) + (s.stagger || 0) * i;
        const a = el.animate(s.frames, { duration: s.dur * 1000, delay: d * 1000, easing: E[s.ease || 'out'] || s.ease, fill: 'both', iterations: s.loop ? Infinity : 1, direction: s.loop && s.alt !== false ? 'alternate' : 'normal' });
        a.pause();
        window.__anims.push(a);
      });
    }
  }, spec);
  const n = Math.round(secs * fps);
  for (let f = 0; f < n; f++) {
    await page.evaluate((t) => {
      window.__anims.forEach(a => { a.currentTime = t; });
      return Promise.all([...document.querySelectorAll('video')].map(v => new Promise(res => {
        const target = ((t / 1000) + (+v.dataset.offset || 0)) % v.duration;
        if (Math.abs(v.currentTime - target) < 0.001) return res();
        v.onseeked = () => res();
        v.currentTime = target;
      })));
    }, (f / fps) * 1000);
    await page.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))));
    await page.screenshot({ path: path.join(outDir, `f${String(f).padStart(4, '0')}.jpg`), type: 'jpeg', quality: 92 });
  }
  await browser.close();
  console.log('frames', n);
})().catch(e => { console.error(e); process.exit(1); });
