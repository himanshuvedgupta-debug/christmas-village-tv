// Store screenshots: drives headless Chrome over the DevTools protocol (Node 22+, built-in WebSocket).
// Usage: node capture.mjs <cdpPort> <appUrl> <outDir>
// The app's first-run settings are injected into localStorage before any page script runs; app code is untouched.
import { writeFileSync } from 'node:fs';
const [port, base, out] = process.argv.slice(2);
const SETTINGS = { city: { name: 'London', lat: 51.51, lon: -0.13, cc: 'GB' }, cat: 'Yuki', dog: 'Pearl', units: 'C', clock: '24', done: true };
const K = { LEFT: 37, UP: 38, RIGHT: 39, DOWN: 40, ENTER: 13 };
// name, hash, settings (null = first run), keys pressed after `wait` ms, then shot after `after` ms
const SHOTS = [
  { name: 'raw1', hash: '#view=1&from=1&f=2', settings: SETTINGS, ticket: 'done', wait: 14000, keys: [], after: 0 },     // Main Street: tree, nativity, countdown
  { name: 'raw2', hash: '#view=1&from=1&f=2', settings: SETTINGS, ticket: 'new', wait: 4000, until: "(function(e){var c=getComputedStyle(e);return c.display!=='none'&&+c.opacity>0.99})(document.getElementById('tkClose'))", keys: [], after: 1200 },   // today's advent ticket, shot once it is fully up
  { name: 'raw3', hash: '#view=3&from=1&f=2', settings: SETTINGS, ticket: 'done', wait: 14000, keys: [], after: 0 },     // third street: the newer shops
  { name: 'raw4', hash: '', settings: null, ticket: 'new', wait: 16000, keys: ['ENTER'], after: 2500 },                  // first-run setup: choose a city
];
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const list = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
const ws = new WebSocket(list.find((t) => t.type === 'page').webSocketDebuggerUrl);
await new Promise((r) => ws.addEventListener('open', r, { once: true }));
let id = 0; const wait = new Map();
ws.addEventListener('message', (e) => { const m = JSON.parse(e.data); if (m.id && wait.has(m.id)) { wait.get(m.id)(m); wait.delete(m.id); } });
const send = (method, params = {}) => new Promise((r) => { const i = ++id; wait.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
await send('Page.enable');
await send('Emulation.setDeviceMetricsOverride', { width: 1920, height: 1080, deviceScaleFactor: 1, mobile: false });
for (const s of SHOTS) {
  const seed = s.settings ? `localStorage.setItem('xe.settings', ${JSON.stringify(JSON.stringify(s.settings))});` : `localStorage.removeItem('xe.settings');`;
  const { result } = await send('Page.addScriptToEvaluateOnNewDocument', { source: `try{${seed} ${s.ticket === 'done' ? "localStorage.setItem('tkPunched','99');" : "localStorage.removeItem('tkPunched');"}}catch(e){}` });
  await send('Page.navigate', { url: 'about:blank' }); await sleep(300);
  await send('Page.navigate', { url: base + s.hash }); await sleep(s.wait);
  if (s.until) {   // poll the page until the moment is on screen (max 40 s)
    for (let t = 0; t < 160; t++) { const r = await send('Runtime.evaluate', { expression: s.until }); if (r.result && r.result.result && r.result.result.value) break; await sleep(250); }
  }
  for (const k of s.keys) {
    for (const type of ['keyDown', 'keyUp']) await send('Input.dispatchKeyEvent', { type, windowsVirtualKeyCode: K[k], nativeVirtualKeyCode: K[k], key: k === 'ENTER' ? 'Enter' : 'Arrow' + k[0] + k.slice(1).toLowerCase(), code: k === 'ENTER' ? 'Enter' : '' });
    await sleep(600);
  }
  await sleep(s.after);
  const shot = await send('Page.captureScreenshot', { format: 'png' });
  writeFileSync(`${out}/${s.name}.png`, Buffer.from(shot.result.data, 'base64'));
  await send('Page.removeScriptToEvaluateOnNewDocument', { identifier: result.identifier });
  console.log('captured', s.name);
}
ws.close();
