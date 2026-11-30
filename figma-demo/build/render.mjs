// node build/render.mjs stills t1 t2 ...        -> build/out/still_T.png
// node build/render.mjs chunk k n               -> build/out/chunk_k.mp4 (frames k/n of the film)
import { chromium } from 'playwright';
import { spawn } from 'child_process';
import fs from 'fs';
const [mode, ...rest] = process.argv.slice(2);
fs.mkdirSync('build/out', { recursive: true });
const browser = await chromium.launch({ args: ['--force-color-profile=srgb', '--font-render-hinting=none'] });
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
page.on('pageerror', e => console.log('pageerror', e.message));
await page.goto('http://127.0.0.1:8765/index.html');
await page.waitForFunction(() => window.ready, null, { timeout: 60000 });
const dur = await page.evaluate(() => window.DURATION);
const shot = async t => { await page.evaluate(t => window.seek(t), t); await page.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))); return page.screenshot({ type: 'png' }); };
if (mode === 'stills') {
  for (const t of rest.map(Number)) fs.writeFileSync(`build/out/still_${t.toFixed(2)}.png`, await shot(t));
} else {
  const [k, n] = rest.map(Number), fps = 30, N = Math.ceil(dur * fps);
  const a = Math.floor(N * k / n), b = Math.floor(N * (k + 1) / n);
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', '30', '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '12', '-pix_fmt', 'yuv420p', `build/out/chunk_${k}.mp4`], { stdio: ['pipe', 'inherit', 'inherit'] });
  const t0 = Date.now();
  for (let i = a; i < b; i++) {
    const buf = await shot(i / fps);
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if ((i - a) % 300 === 0) console.log(`chunk ${k}: ${i - a}/${b - a} ${((Date.now() - t0) / 1000).toFixed(0)}s`);
  }
  ff.stdin.end(); await new Promise(r => ff.on('close', r));
  console.log(`chunk ${k} done ${b - a} frames`);
}
await browser.close();
