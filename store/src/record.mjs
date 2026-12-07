// Promo recording: first-run setup, then Main Street. Drives headless Chrome over CDP and saves screencast frames.
// Usage: node record.mjs <cdpPort> <appUrl> <outDir>   (writes frame_NNNNN.jpg + frames.txt with timestamps)
import { writeFileSync, appendFileSync } from 'node:fs';
const [port, base, out, mode = 'setup'] = process.argv.slice(2);   // mode: setup | village
const K = { LEFT: 37, UP: 38, RIGHT: 39, DOWN: 40, ENTER: 13 };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const list = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
const ws = new WebSocket(list.find((t) => t.type === 'page').webSocketDebuggerUrl);
await new Promise((r) => ws.addEventListener('open', r, { once: true }));
let id = 0, n = 0, rec = false; const wait = new Map();
const send = (method, params = {}) => new Promise((r) => { const i = ++id; wait.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
ws.addEventListener('message', (e) => {
  const m = JSON.parse(e.data);
  if (m.id && wait.has(m.id)) { wait.get(m.id)(m); wait.delete(m.id); }
  if (m.method === 'Page.screencastFrame') {
    const p = m.params; ws.send(JSON.stringify({ id: ++id, method: 'Page.screencastFrameAck', params: { sessionId: p.sessionId } }));
    if (!rec) return;
    const f = `frame_${String(n++).padStart(5, '0')}.jpg`;
    writeFileSync(`${out}/${f}`, Buffer.from(p.data, 'base64')); appendFileSync(`${out}/frames.txt`, `${f} ${p.metadata.timestamp}\n`);
  }
});
const key = async (k, pause = 900) => {
  for (const type of ['keyDown', 'keyUp']) await send('Input.dispatchKeyEvent', { type, windowsVirtualKeyCode: K[k], nativeVirtualKeyCode: K[k], key: k === 'ENTER' ? 'Enter' : 'Arrow' + k[0] + k.slice(1).toLowerCase(), code: k === 'ENTER' ? 'Enter' : '' });
  await sleep(pause);
};
const mark = (t) => appendFileSync(`${out}/frames.txt`, `# ${t} ${Date.now() / 1000}\n`);
await send('Page.enable');
await send('Emulation.setDeviceMetricsOverride', { width: 1920, height: 1080, deviceScaleFactor: 1, mobile: false });
const SETTINGS = { city: { name: 'New York', lat: 40.71, lon: -74.01, cc: 'US' }, cat: 'Yuki', dog: 'Pearl', units: 'F', clock: '12', done: true };
const seed = mode === 'village' ? `localStorage.setItem('xe.settings', ${JSON.stringify(JSON.stringify(SETTINGS))});`
  : "if(!sessionStorage.getItem('rec')){sessionStorage.setItem('rec','1');localStorage.removeItem('xe.settings');}";
await send('Page.addScriptToEvaluateOnNewDocument', { source: `try{${seed}localStorage.setItem('tkPunched','99');}catch(e){}` });
await send('Page.navigate', { url: 'about:blank' }); await sleep(300);
await send('Page.startScreencast', { format: 'jpeg', quality: 88, maxWidth: 1920, maxHeight: 1080, everyNthFrame: 1 });
await send('Page.navigate', { url: base }); await sleep(15000);   // splash and loading
rec = true;
if (mode === 'setup') {
  mark('setup'); await sleep(2500);
  await key('ENTER', 2200);                 // welcome: Let's begin
  await key('RIGHT', 700); await key('RIGHT', 700); await key('LEFT', 700); await key('LEFT', 1200);
  await key('ENTER', 2200);                 // city: New York (suggested)
  await key('ENTER', 2000);                 // pets: Continue (Yuki and Pearl)
  await key('ENTER', 2000);                 // units: °F
  await key('ENTER', 24000);                // clock: 12 h -> village opens (Main Street, no arrow keys:
                                          // they stall the headless screencast)
} else {
  mark('village'); await sleep(24000);      // Main Street only: arrow keys stall the headless screencast
}
mark('end');
await send('Page.stopScreencast'); ws.close();
