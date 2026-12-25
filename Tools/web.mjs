#!/usr/bin/env node
// Plays the web page of the game in a browser without a window, and says how it went.
//
//   node Tools/web.mjs DIRECTORY PICTURES [SCENE] [KEYS]
//
// DIRECTORY holds index.html, as `cmake --install` wrote it; pictures of the page go to PICTURES. SCENE is one to begin
// with instead of the project's own; KEYS is what is done after the first picture: names of keys pressed one after
// another, NAME:SECONDS for one that is held, wait:SECONDS for nothing. Whatever the page says in its console that is an error, and an exception, fails it.
//
// Needs Playwright (NODE_PATH names where it is), Google Chrome, and a screen, if only one of `xvfb-run -a`: without one
// Chrome has no WebGL. It is drawn by SwiftShader, on the processor: so it
// says whether the page works and nothing about how fast it is.
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { mkdirSync, createReadStream, existsSync, statSync } from 'node:fs';
import { extname, join, normalize, resolve } from 'node:path';

const [root, pictures] = process.argv.slice(2, 4).map((path) => resolve(path));
const scene = process.argv[4] ?? '', keys = (process.argv[5] ?? '').split(/\s+/).filter(Boolean);
const { chromium } = createRequire(import.meta.url)('playwright');
const types = { '.html': 'text/html', '.js': 'text/javascript', '.wasm': 'application/wasm' };
mkdirSync(pictures, { recursive: true });

const server = createServer((request, response) => {
    const asked = normalize(new URL(request.url, 'http://localhost').pathname);
    const path = join(root, asked === '/' ? '/index.html' : asked);
    if (!existsSync(path)) { response.writeHead(asked === '/favicon.ico' ? 204 : 404).end(); return; }
    response.writeHead(200, { 'content-type': types[extname(path)] ?? 'application/octet-stream', 'content-length': statSync(path).size });
    createReadStream(path).pipe(response);
});
await new Promise((done) => server.listen(0, '127.0.0.1', done));

const browser = await chromium.launch({
    executablePath: process.env.PLAYWRIGHT_CHROMIUM ?? '/usr/bin/google-chrome',
    args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox', '--autoplay-policy=no-user-gesture-required'],
});
const problems = [], began = Date.now(), at = () => ((Date.now() - began) / 1000).toFixed(1).padStart(6);
try {
    const page = await browser.newPage({ viewport: { width: 960, height: 540 } });
    let loaded = false;
    page.on('console', (message) => {
        const text = message.text();
        console.log(`${at()} s  ${message.type()}: ${text.slice(0, 300)}`);
        if (text.includes('loaded scene')) { loaded = true; }
        if (message.type() === 'error' && !text.includes('GL Driver Message')) { problems.push(text); }
    });
    page.on('pageerror', (error) => { console.log(`${at()} s  exception: ${error.message}`); problems.push(error.message); });
    page.on('crash', () => { problems.push('the page crashed'); });
    await page.goto(`http://127.0.0.1:${server.address().port}/?play${scene ? `&arg=--scene=${scene}` : ''}`);
    for (let tries = 0; tries < 240 && !loaded && problems.length === 0; ++tries) { await page.waitForTimeout(500); }
    if (!loaded) { problems.push('no scene was loaded within two minutes'); }
    const picture = async (name) => { await page.screenshot({ path: join(pictures, `${name}.png`), timeout: 120000 }); console.log(`${at()} s  picture ${name}`); };
    await page.waitForTimeout(8000);
    await picture('1');
    let shot = 1;
    for (const key of keys) {
        const [name, seconds] = key.split(':');
        if (name === 'wait') { await page.waitForTimeout(1000 * Number(seconds)); }
        else if (seconds) { await page.keyboard.down(name); await page.waitForTimeout(1000 * Number(seconds)); await page.keyboard.up(name); }
        else { await page.keyboard.press(name, { delay: Number(process.env.KEY_MS ?? 250) }); await page.waitForTimeout(1200); }
        await picture(String(++shot));
    }
    const memory = await page.evaluate(() => (globalThis.Module?.HEAPU8 ?? globalThis.HEAPU8)?.length ?? 0).catch(() => 0);
    if (memory) { console.log(`${at()} s  the game's memory: ${(memory / 1048576).toFixed(0)} MB`); }
} finally {
    await browser.close();
    server.close();
}
if (problems.length > 0) { console.error(`\nnot right:\n${problems.slice(0, 8).join('\n')}`); process.exit(1); }
console.log('Last Tram: the page loads, draws and says nothing is wrong');
