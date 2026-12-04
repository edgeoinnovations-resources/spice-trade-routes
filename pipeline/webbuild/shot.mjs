// usage: node shot.mjs <url> <out.png> [jsToRunAfterLoad]
import puppeteer from 'puppeteer-core';
const [url, out, js] = process.argv.slice(2);
const b = await puppeteer.launch({ executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  headless: 'new', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--window-size=1500,950'] });
const p = await b.newPage();
await p.setViewport({ width: 1500, height: 950 });
p.on('console', m => { if (!/GL Driver/.test(m.text())) console.log('[console]', m.type(), m.text().slice(0, 400)); });
p.on('pageerror', e => console.log('[pageerror]', e.message));
p.on('requestfailed', r => console.log('[reqfail]', r.url(), r.failure()?.errorText));
await p.goto(url, { waitUntil: 'networkidle0', timeout: 60000 });
await new Promise(r => setTimeout(r, 4000));
if (js) { console.log('[js]', JSON.stringify(await p.evaluate(js)).slice(0, 2000)); await new Promise(r => setTimeout(r, 2500)); }
await p.screenshot({ path: out });
await b.close();
