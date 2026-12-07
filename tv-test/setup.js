/* First-run setup: city (weather + air widgets), the cat's and dog's names, °C/°F and the clock. Saved on the TV only (localStorage).
   Runs before main.js: sets window.WEATHER_CITY, window.XE_F (°F) and window.XE_12 (12-hour clock). Plain ES5 for Tizen 5.5.
   Look: a frosted glass card (assets/setup_card.png) over a blurred village still (assets/setup_bg.jpg), both baked by
   tools/setup_bake.sh so the TV never blurs live. One question per screen; OK on every screen keeps our pick. */
(function () {
  'use strict';
  var STORE = 'xe.settings', s = null;
  try { s = JSON.parse(localStorage.getItem(STORE) || 'null'); } catch (e) { s = null; }
  var DEF = { cat: 'Yuki', dog: 'Pearl' };
  var ready = !!(s && s.done && s.city);
  window.WEATHER_CITY = ready ? s.city : null;
  window.XE_F = ready && s.units === 'F';
  window.XE_12 = !ready || s.clock !== '24';
  window.XE_NAMES = { cat: (s && s.cat) || DEF.cat, dog: (s && s.dog) || DEF.dog };

  function applyNames() {
    var c = document.querySelector('#palYuki .nm'), d = document.querySelector('#palPearl .nm');
    if (c) c.textContent = window.XE_NAMES.cat; if (d) d.textContent = window.XE_NAMES.dog;
  }
  applyNames();

  /* quick picks across the launch markets: [name, region, country code, lat, lon] */
  var QUICK = [['New York', 'United States', 'US', 40.71, -74.01], ['Los Angeles', 'United States', 'US', 34.05, -118.24],
    ['Chicago', 'United States', 'US', 41.88, -87.63], ['London', 'United Kingdom', 'GB', 51.51, -0.13],
    ['Paris', 'France', 'FR', 48.86, 2.35], ['Berlin', 'Germany', 'DE', 52.52, 13.41], ['Madrid', 'Spain', 'ES', 40.42, -3.70],
    ['Rome', 'Italy', 'IT', 41.90, 12.50], ['Amsterdam', 'Netherlands', 'NL', 52.37, 4.90], ['Sydney', 'Australia', 'AU', -33.87, 151.21],
    ['Melbourne', 'Australia', 'AU', -37.81, 144.96], ['Mumbai', 'India', 'IN', 19.08, 72.88], ['Delhi', 'India', 'IN', 28.61, 77.21],
    ['Bengaluru', 'India', 'IN', 12.97, 77.59], ['Istanbul', 'Türkiye', 'TR', 41.01, 28.98], ['Ankara', 'Türkiye', 'TR', 39.93, 32.86]];
  var TWELVE_HOUR = { US: 1, IN: 1, AU: 1, CA: 1 };
  /* best guess for the default city: the TV's time zone, then its language's country */
  var TZ = { 'America/New_York': 0, 'America/Detroit': 0, 'America/Los_Angeles': 1, 'America/Chicago': 2, 'Europe/London': 3,
    'Europe/Paris': 4, 'Europe/Berlin': 5, 'Europe/Madrid': 6, 'Europe/Rome': 7, 'Europe/Amsterdam': 8, 'Australia/Sydney': 9,
    'Australia/Melbourne': 10, 'Asia/Kolkata': 12, 'Asia/Calcutta': 12, 'Europe/Istanbul': 14 };
  function guessCity() {
    try { var z = Intl.DateTimeFormat().resolvedOptions().timeZone; if (TZ[z] != null) return TZ[z]; } catch (e) {}
    var cc = ((/-([A-Za-z]{2})/.exec(navigator.language || '') || [0, 'US'])[1]).toUpperCase();
    for (var i = 0; i < QUICK.length; i++) if (QUICK[i][2] === cc) return i;
    return 0;
  }

  var STEPS = ['city', 'pets', 'units', 'clock'], NAMES = { city: 'Your city', pets: 'Pets', units: 'Temperature', clock: 'Clock' };
  var LATER = 'You can change any of this later from About in the village.';
  var K = { LEFT: 37, UP: 38, RIGHT: 39, DOWN: 40, ENTER: 13, BACK: 10009, DONE: 65376, CANCEL: 65385 };
  var root, card, step = null, items = [], fi = 0, draft = {}, results = null, busy = false, offline = false, lastQ = '', asking = false, askYes = false;

  function el(tag, cls, html) { var e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; }
  function esc(t) { return String(t).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }

  /* gentle snow over the blurred village: a few flake PNGs drifting down (translate only, no live scaling) */
  function snow() {
    var h = '', f = ['a', 'b', 'c'];
    for (var i = 0; i < 16; i++) {
      var sz = 14 + (i * 7) % 26, x = (i * 127 + 40) % 1900, dur = 14 + (i * 5) % 11, dl = -((i * 3.7) % dur);
      h += '<i class="suFlk" style="left:' + x + 'px;width:' + sz + 'px;height:' + sz + 'px;background-image:url(assets/flake_' + f[i % 3] +
        '.png);opacity:' + (0.35 + (i % 4) * 0.13).toFixed(2) + ';animation-duration:' + dur + 's;animation-delay:' + dl.toFixed(1) + 's"></i>';
    }
    return h;
  }

  function open() {
    if (!root) {
      root = el('div', '', '<div class="suSnow">' + snow() + '</div><div class="suBrand">Christmas Village <span>North Pole Express</span></div>' +
        '<div class="suCard"></div><div class="suHint"></div>');
      root.id = 'setup'; document.body.appendChild(root); card = root.querySelector('.suCard');
    }
    root.style.display = 'block';
    var g = QUICK[guessCity()];
    draft = { city: s && s.city, cat: window.XE_NAMES.cat, dog: window.XE_NAMES.dog,
      units: (s && s.units) || (g[2] === 'US' ? 'F' : 'C'), clock: (s && s.clock) || (TWELVE_HOUR[g[2]] ? '12' : '24'), guess: g };
    results = null; show('welcome');
  }
  window.XE_openSetup = open;
  window.XE_setupOpen = function () { return !!(root && root.style.display === 'block'); };

  function progress() {
    var n = STEPS.indexOf(step);
    if (n < 0) return '<div class="suProg"><span class="suStepTx">About 30 seconds</span></div>';
    return '<div class="suProg">' + STEPS.map(function (k, i) {
      return '<i class="' + (i < n ? 'done' : i === n ? 'now' : '') + '"></i>';
    }).join('') + '<span class="suStepTx">Step ' + (n + 1) + ' of ' + STEPS.length + ' · ' + NAMES[step] + '</span></div>';
  }

  function frame(title, sub, body, foot) {
    card.className = 'suCard st-' + step;
    card.innerHTML = progress() + '<h1>' + title + '</h1><p class="suSub">' + sub + '</p><div class="suBody">' + body + '</div>' +
      (foot ? '<p class="suFoot">' + foot + '</p>' : '');
    root.querySelector('.suHint').innerHTML = '<span><b class="key arrows">◀ ▲ ▼ ▶</b>Move</span><span><b class="key ok">OK</b>Select</span>' +
      '<span><b class="key">Back</b>' + (step === 'welcome' ? (ready ? 'Close' : 'Exit') : 'Go back') + '</span>';
  }

  function choiceTile(k, sel, big, label, note) {
    return '<div class="suChoice' + (sel ? ' sel' : '') + '" data-k="' + k + '"><div class="big tn">' + big + '</div><div class="tt">' + label +
      '</div><div class="ss">' + note + '</div><i class="tick"></i></div>';
  }

  function show(which, focusKey) {
    step = which;
    var start = 0;
    if (which === 'welcome') {
      frame('Welcome to Christmas Village', 'A few quick choices and the village is yours.<br>Just press OK to keep our picks.',
        '<div class="suPals">' + [['pal_pip2', 'Aeris'], ['pal_yuki', draft.cat], ['pal_pearl', draft.dog]].map(function (p) {
          return '<div class="suPal"><div class="disc"><i style="background-image:url(assets/' + p[0] + '.png)"></i></div><span>' + esc(p[1]) + '</span></div>';
        }).join('') + '</div><div class="suBtn" data-k="go">Let’s begin</div>');
    } else if (which === 'city') {
      var list = results || QUICK.map(function (q) { return { name: q[0], region: q[1], cc: q[2], lat: q[3], lon: q[4] }; });
      if (!results) {                                                  // our best guess first, marked "Suggested"
        var gi = QUICK.indexOf(draft.guess); list.unshift(list.splice(gi, 1)[0]);
      }
      draft._list = list;
      frame('Where do you live?', offline ? '<span class="suWarn">No internet connection. Pick a city below or try again.</span>' : 'For your local weather and tonight’s air.',
        '<div class="suSearch" data-k="q"><i class="mag"></i><input id="suQ" type="text" maxlength="40" placeholder="Search for your city" value="' + (offline ? esc(lastQ) : '') + '"></div>' +
        (results && !results.length ? '<p class="suNote">No match. Try another spelling.</p>' : '') +
        '<div class="suGrid">' + list.map(function (c, i) {
          return '<div class="suCity" data-k="c' + i + '"><i class="cc">' + esc(c.cc || '') + '</i><b>' + esc(c.name) + '</b><span>' +
            (!results && i === 0 ? '<em>Suggested</em>' : esc(c.region)) + '</span></div>';
        }).join('') + '</div>' + (results ? '<div class="suLink" data-k="popular">Show popular cities</div>' : ''),
        'Only the city’s map position is sent to Open-Meteo for the forecast.');
      start = 1;                                                       // the first city tile
      if (draft.city && !results) for (var i = 0; i < list.length; i++) if (list[i].name === draft.city.name) start = i + 1;
      if (results && !results.length) start = 0;
    } else if (which === 'pets') {
      frame('Name the village pets', 'They appear in the air quality widget. Keep ours or type your own.',
        '<div class="suPet" data-k="cat"><i class="art" style="background-image:url(assets/pal_yuki.png)"></i><span class="lb">Cat</span>' +
        '<input id="suCat" type="text" maxlength="14" value="' + esc(draft.cat) + '"><i class="pen"></i></div>' +
        '<div class="suPet" data-k="dog"><i class="art" style="background-image:url(assets/pal_pearl.png)"></i><span class="lb">Dog</span>' +
        '<input id="suDog" type="text" maxlength="14" value="' + esc(draft.dog) + '"><i class="pen"></i></div>' +
        '<div class="suBtn" data-k="next">Continue</div>', LATER);
      start = 2;
    } else if (which === 'units') {
      frame('Celsius or Fahrenheit?', 'How should the weather read?',
        '<div class="suPair">' + choiceTile('C', draft.units === 'C', '−2°', 'Celsius', '°C') + choiceTile('F', draft.units === 'F', '28°', 'Fahrenheit', '°F') + '</div>', LATER);
      start = draft.units === 'F' ? 1 : 0;
    } else if (which === 'clock') {
      frame('Which clock do you like?', 'Last one. Pick a clock and the village opens.',
        '<div class="suPair">' + choiceTile('12', draft.clock === '12', '7:30<small>pm</small>', '12 hour', 'am and pm') +
        choiceTile('24', draft.clock === '24', '19:30', '24 hour', '00 to 23') + '</div>', LATER);
      start = draft.clock === '24' ? 1 : 0;
    }
    items = Array.prototype.slice.call(card.querySelectorAll('[data-k]'));
    if (focusKey != null) for (var j = 0; j < items.length; j++) if (items[j].getAttribute('data-k') === focusKey) start = j;
    focus(start);
  }

  function focus(i) {
    fi = Math.max(0, Math.min(items.length - 1, i));
    items.forEach(function (e, j) { e.classList[j === fi ? 'add' : 'remove']('on'); });
    if (document.activeElement && document.activeElement.tagName === 'INPUT') document.activeElement.blur();
  }

  /* spatial navigation: the nearest item in the pressed direction (works for the grid, rows and the side-by-side pair) */
  function move(dir) {
    var a = items[fi].getBoundingClientRect(), ax = a.left + a.width / 2, ay = a.top + a.height / 2, best = -1, bd = 1e9;
    items.forEach(function (e, j) {
      if (j === fi) return;
      var b = e.getBoundingClientRect(), bx = b.left + b.width / 2, by = b.top + b.height / 2, dx = bx - ax, dy = by - ay, main, side;
      if (dir === K.LEFT) { if (b.right > a.left + 4) return; main = -dx; side = Math.abs(dy); }
      else if (dir === K.RIGHT) { if (b.left < a.right - 4) return; main = dx; side = Math.abs(dy); }
      else if (dir === K.UP) { if (b.bottom > a.top + 4) return; main = -dy; side = Math.abs(dx); }
      else { if (b.top < a.bottom - 4) return; main = dy; side = Math.abs(dx); }
      var d = main + side * 2.5;
      if (d < bd) { bd = d; best = j; }
    });
    if (best >= 0) focus(best);
  }

  function save(done) {
    var o = { city: draft.city, cat: (draft.cat || DEF.cat).trim() || DEF.cat, dog: (draft.dog || DEF.dog).trim() || DEF.dog,
      units: draft.units, clock: draft.clock, done: !!done };
    try { localStorage.setItem(STORE, JSON.stringify(o)); } catch (e) {}
    return o;
  }

  function search(q) {
    q = (q || '').trim(); if (q.length < 2 || busy) return; busy = true; lastQ = q;
    var x = new XMLHttpRequest();
    x.open('GET', 'https://geocoding-api.open-meteo.com/v1/search?count=8&language=en&format=json&name=' + encodeURIComponent(q));
    x.timeout = 12000;
    x.onload = function () {
      busy = false;
      if (x.status !== 200) { fail(); return; }
      offline = false;
      try {
        var r = (JSON.parse(x.responseText).results || []);
        results = r.map(function (c) { return { name: c.name, region: [c.admin1, c.country].filter(Boolean).join(', '), cc: c.country_code, lat: c.latitude, lon: c.longitude }; });
      } catch (e) { results = []; }
      show('city');
    };
    function fail() { busy = false; offline = true; results = null; show('city'); }   // keep the quick picks usable
    x.onerror = x.ontimeout = fail;
    x.send();
  }

  function choose(c) {
    var changed = !draft.city || draft.city.name !== c.name;
    draft.city = { name: c.name, lat: +(+c.lat).toFixed(3), lon: +(+c.lon).toFixed(3), cc: c.cc };
    if (changed) { draft.units = c.cc === 'US' ? 'F' : 'C'; draft.clock = TWELVE_HOUR[c.cc] ? '12' : '24'; }
    show('pets');
  }

  function activate() {
    var it = items[fi]; if (!it) return;
    var k = it.getAttribute('data-k'), inp = it.querySelector('input');
    if (inp) { inp.focus(); return; }                                  // the TV keyboard opens
    if (k === 'go') show('city');
    else if (k === 'popular') { results = null; offline = false; show('city'); }
    else if (/^c\d+$/.test(k)) choose(draft._list[+k.slice(1)]);
    else if (k === 'next') { draft.cat = document.getElementById('suCat').value; draft.dog = document.getElementById('suDog').value; show('units'); }
    else if (step === 'units') { draft.units = k; show('clock'); }
    else if (step === 'clock') { draft.clock = k; save(true); location.reload(); }
  }

  function back() {
    if (step === 'welcome') {
      if (ready) { root.style.display = 'none'; return; }
      ask(true);                                                       // first run: confirm before leaving
    } else if (step === 'city') { results = null; offline = false; show('welcome'); }
    else if (step === 'pets') show('city');
    else if (step === 'units') show('pets');
    else if (step === 'clock') show('units', draft.units);
  }

  /* the app's own "Leave Christmas Village?" popup (#exitAsk in index.html), lifted above setup and driven from here */
  function askRender() {
    document.getElementById('exitYes').className = askYes ? 'focus' : ''; document.getElementById('exitNo').className = askYes ? '' : 'focus';
  }
  function ask(on) {
    var b = document.getElementById('exitAsk'); if (!b) { try { tizen.application.getCurrentApplication().exit(); } catch (e) {} return; }
    asking = on; askYes = false; askRender(); b.className = on ? 'overSetup' : 'hidden';
  }
  function askKey(k) {
    if (k === K.LEFT || k === K.RIGHT) { askYes = !askYes; askRender(); }
    else if (k === K.BACK) ask(false);
    else if (k === K.ENTER) { if (!askYes) { ask(false); return; } try { tizen.application.getCurrentApplication().exit(); } catch (e) { ask(false); } }
  }

  /* capture phase on window: runs before every app key handler, so the village ignores the remote while setup is open */
  window.addEventListener('keydown', function (e) {
    if (!window.XE_setupOpen()) return;
    var a = document.activeElement, typing = a && a.tagName === 'INPUT';
    if (typing) {
      if (e.keyCode === K.DONE || e.keyCode === K.ENTER || e.keyCode === K.CANCEL || e.keyCode === K.BACK) {
        e.preventDefault(); a.blur();
        if (a.id === 'suCat') draft.cat = a.value; if (a.id === 'suDog') draft.dog = a.value;
        if (a.id === 'suQ' && e.keyCode !== K.CANCEL && e.keyCode !== K.BACK) search(a.value);
        else if (a.id === 'suCat' || a.id === 'suDog') focus(items.length - 1);   // straight to Continue
      }
      e.stopImmediatePropagation(); return;                             // everything else belongs to the TV keyboard
    }
    e.preventDefault(); e.stopImmediatePropagation();
    if (asking) askKey(e.keyCode);
    else if (e.keyCode === K.BACK) back();
    else if (e.keyCode === K.ENTER) activate();
    else if (e.keyCode >= 37 && e.keyCode <= 40) move(e.keyCode);
  }, true);

  if (!ready) {
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', open); else open();
  }
})();
