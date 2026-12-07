/* First-run setup: city (weather + air widgets) and the cat's and dog's names. Saved on the TV only (localStorage).
   Runs before main.js: sets window.WEATHER_CITY, window.XE_F (°F) and window.XE_12 (12-hour clock). Plain ES5 for Tizen 5.5. */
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

  var K = { LEFT: 37, UP: 38, RIGHT: 39, DOWN: 40, ENTER: 13, BACK: 10009, DONE: 65376, CANCEL: 65385 };
  var root, step = null, items = [], cols = 1, fi = 0, draft = {}, results = null, busy = false;

  function el(tag, cls, html) { var e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; }
  function esc(t) { return String(t).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }

  function open() {
    if (!root) { root = el('div', '', ''); root.id = 'setup'; document.body.appendChild(root); }
    root.style.display = 'block';
    draft = { city: s && s.city, cat: window.XE_NAMES.cat, dog: window.XE_NAMES.dog, units: (s && s.units) || 'C', clock: (s && s.clock) || '12' };
    show('welcome');
  }
  window.XE_openSetup = open;
  window.XE_setupOpen = function () { return !!(root && root.style.display === 'block'); };

  function frame(title, sub, body) {
    root.innerHTML = '<div class="suBox"><div class="suStep">' + { welcome: '', city: 'Step 1 of 3', pets: 'Step 2 of 3', done: 'Step 3 of 3' }[step] +
      '</div><h1>' + title + '</h1><p class="suSub">' + sub + '</p><div class="suBody">' + body + '</div>' +
      '<p class="suHint">← → ↑ ↓ move · OK select · Back ' + (step === 'welcome' ? 'exit' : 'go back') + '</p></div>';
  }

  function show(which) {
    step = which; fi = 0; cols = 1;
    if (which === 'welcome') {
      frame('Welcome to Christmas Village', 'Two quick questions and the village is yours.', '<div class="suBtn" data-k="go">Let’s begin</div>');
    } else if (which === 'city') {
      var list = results || QUICK.map(function (q) { return { name: q[0], region: q[1], cc: q[2], lat: q[3], lon: q[4] }; });
      draft._list = list; cols = 4;
      frame('Where do you live?', 'We show your weather and tonight’s air quality. Only the city’s map position is sent to Open-Meteo.',
        '<div class="suSearch"><input id="suQ" type="text" maxlength="40" placeholder="Search for your city"><div class="suBtn small" data-k="search">Search</div></div>' +
        (results && !results.length ? '<p class="suNote">No match. Try another spelling.</p>' : '') +
        '<div class="suGrid">' + list.map(function (c, i) {
          return '<div class="suCity" data-k="c' + i + '"><b>' + esc(c.name) + '</b><span>' + esc(c.region) + '</span></div>';
        }).join('') + '</div>' + (results ? '<div class="suLink" data-k="popular">Show popular cities</div>' : ''));
    } else if (which === 'pets') {
      frame('Meet the village pets', 'Give the cat and the dog your own names. They’ll show up in the air-quality widget.',
        '<label class="suLbl">Cat</label><input id="suCat" class="suIn" type="text" maxlength="14" value="' + esc(draft.cat) + '">' +
        '<label class="suLbl">Dog</label><input id="suDog" class="suIn" type="text" maxlength="14" value="' + esc(draft.dog) + '">' +
        '<div class="suBtn" data-k="next">Continue</div>');
    } else if (which === 'done') {
      frame('All set', esc(draft.city.name) + ' · ' + esc(draft.cat) + ' the cat · ' + esc(draft.dog) + ' the dog',
        '<div class="suRow" data-k="units">Temperature <b>' + (draft.units === 'F' ? '°F' : '°C') + '</b></div>' +
        '<div class="suRow" data-k="clock">Clock <b>' + (draft.clock === '24' ? '24-hour' : '12-hour') + '</b></div>' +
        '<div class="suBtn" data-k="start">Start the journey</div>');
    }
    items = Array.prototype.slice.call(root.querySelectorAll('[data-k], input'));
    items.sort(function (a, b) { return a.compareDocumentPosition(b) & 2 ? 1 : -1; });
    focus(which === 'city' && !results ? 2 : 0);
  }

  function focus(i) {
    fi = Math.max(0, Math.min(items.length - 1, i));
    items.forEach(function (e, j) { e.classList[j === fi ? 'add' : 'remove']('on'); });
    if (document.activeElement && document.activeElement.tagName === 'INPUT') document.activeElement.blur();
  }

  function save(done) {
    var o = { city: draft.city, cat: (draft.cat || DEF.cat).trim() || DEF.cat, dog: (draft.dog || DEF.dog).trim() || DEF.dog,
      units: draft.units, clock: draft.clock, done: !!done };
    try { localStorage.setItem(STORE, JSON.stringify(o)); } catch (e) {}
    return o;
  }

  function search(q) {
    q = (q || '').trim(); if (q.length < 2 || busy) return; busy = true;
    var x = new XMLHttpRequest();
    x.open('GET', 'https://geocoding-api.open-meteo.com/v1/search?count=8&language=en&format=json&name=' + encodeURIComponent(q));
    x.timeout = 12000;
    x.onload = function () {
      busy = false;
      try {
        var r = (JSON.parse(x.responseText).results || []);
        results = r.map(function (c) { return { name: c.name, region: [c.admin1, c.country].filter(Boolean).join(', '), cc: c.country_code, lat: c.latitude, lon: c.longitude }; });
      } catch (e) { results = []; }
      show('city');
    };
    x.onerror = x.ontimeout = function () { busy = false; results = []; show('city'); };
    x.send();
  }

  function choose(c) {
    draft.city = { name: c.name, lat: +(+c.lat).toFixed(3), lon: +(+c.lon).toFixed(3), cc: c.cc };
    draft.units = c.cc === 'US' ? 'F' : 'C'; draft.clock = TWELVE_HOUR[c.cc] ? '12' : '24';
    show('pets');
  }

  function activate() {
    var it = items[fi]; if (!it) return;
    if (it.tagName === 'INPUT') { it.focus(); return; }               // the TV keyboard opens
    var k = it.getAttribute('data-k');
    if (k === 'go') show('city');
    else if (k === 'search') search(document.getElementById('suQ').value);
    else if (k === 'popular') { results = null; show('city'); }
    else if (k.charAt(0) === 'c' && k !== 'clock') choose(draft._list[+k.slice(1)]);
    else if (k === 'next') { draft.cat = document.getElementById('suCat').value; draft.dog = document.getElementById('suDog').value; show('done'); }
    else if (k === 'units') { draft.units = draft.units === 'F' ? 'C' : 'F'; show('done'); focus(0); }
    else if (k === 'clock') { draft.clock = draft.clock === '24' ? '12' : '24'; show('done'); focus(1); }
    else if (k === 'start') { save(true); location.reload(); }
  }

  function back() {
    if (step === 'welcome') {
      if (ready) { root.style.display = 'none'; return; }
      try { tizen.application.getCurrentApplication().exit(); } catch (e) {}
    } else if (step === 'city') show('welcome');
    else if (step === 'pets') show('city');
    else if (step === 'done') show('pets');
  }

  /* capture phase on window: runs before every app key handler, so the village ignores the remote while setup is open */
  window.addEventListener('keydown', function (e) {
    if (!window.XE_setupOpen()) return;
    var a = document.activeElement, typing = a && a.tagName === 'INPUT';
    if (typing) {
      if (e.keyCode === K.DONE || e.keyCode === K.ENTER || e.keyCode === K.CANCEL || e.keyCode === K.BACK) {
        e.preventDefault(); a.blur();
        if (a.id === 'suQ' && e.keyCode !== K.CANCEL && e.keyCode !== K.BACK) search(a.value);
        if (a.id === 'suCat') draft.cat = a.value; if (a.id === 'suDog') draft.dog = a.value;
      }
      e.stopImmediatePropagation(); return;                             // everything else belongs to the TV keyboard
    }
    e.preventDefault(); e.stopImmediatePropagation();
    var n = items.length;
    if (e.keyCode === K.BACK) back();
    else if (e.keyCode === K.ENTER) activate();
    else if (step === 'city' && items[fi] && items[fi].className.indexOf('suCity') >= 0) {
      var g = items.filter(function (x) { return x.className.indexOf('suCity') >= 0; }), gi = g.indexOf(items[fi]), first = items.indexOf(g[0]);
      if (e.keyCode === K.LEFT) focus(first + Math.max(0, gi - 1));
      if (e.keyCode === K.RIGHT) focus(Math.min(first + g.length - 1, first + gi + 1));
      if (e.keyCode === K.UP) focus(gi - cols >= 0 ? first + gi - cols : 0);
      if (e.keyCode === K.DOWN) focus(gi + cols < g.length ? first + gi + cols : (first + g.length < n ? first + g.length : fi));
    } else {
      if (e.keyCode === K.UP || e.keyCode === K.LEFT) focus(fi - 1);
      if (e.keyCode === K.DOWN || e.keyCode === K.RIGHT) focus(fi + 1);
    }
  }, true);

  if (!ready) {
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', open); else open();
  }
})();
