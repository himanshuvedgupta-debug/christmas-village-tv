/* Christmas Express — Samsung Tizen 5.5 TV app. Plain ES5 (Chromium ~69), no build step. */
(function () {
  'use strict';
  var $ = function (id) { return document.getElementById(id); };
  var status = function (m) { $('status').textContent = m; LOG('status: ' + m); };
  if (!window.SHOW_HUD) $('hud').style.display = 'none';

  /* ---------- background video: only ONE <video> may play at a time on this TV ---------- */
  var HASH = {}; location.hash.replace(/^#/, '').split('&').forEach(function (kv) { var p = kv.split('='); if (p[0]) HASH[p[0]] = p[1] || ''; });
  var VIEW = HASH.view === '2' && window.STREET2 ? 2 : 1;
  var VIDEOS = { homeImage: null, homeFallbackImage: 'assets/street' + VIEW + '.jpg', home: 'assets/street.mp4', arrival: 'assets/scene-arrival.mp4' };
  var bg = $('bg'), mode = 'home', onSceneEnd = null;
  /* both sides of Main Street live in ONE 72 s video (view 1 = 0-36 s, view 2 = 36-72 s): changing street is a seek, not a reload */
  var SEG = 36, BLOCK = 36.5;            // each half = 36 s loop + a 0.5 s copy of its first frames (so a late loop check is invisible)
  function segStart() { return (VIEW - 1) * BLOCK; }
  function playHome() {
    mode = 'home';
    if (VIDEOS.homeImage) { bg.pause(); bg.removeAttribute('src'); bg.style.display = 'none'; document.body.style.background = '#05080f url(' + VIDEOS.homeImage + ') center/cover no-repeat'; return; }
    bg.style.display = ''; bg.loop = false; bg.removeAttribute('loop');
    var ui = [$('top'), $('shelfwrap'), $('pip'), $('vignette')];
    if (!HASH.from) ui.forEach(function (el) { el.style.visibility = 'hidden'; });   // first launch: nothing over the player; after a pan the shelf stays up over the still (no dead moment)
    var showUI = function () { ui.forEach(function (el) { el.style.visibility = ''; }); };
    bg.addEventListener('loadedmetadata', function lm() { bg.removeEventListener('loadedmetadata', lm); if (segStart()) bg.currentTime = segStart(); });
    bg.addEventListener('playing', function once() { bg.removeEventListener('playing', once); LOG('village playing'); setTimeout(showUI, 200); setTimeout(ambientSync, 3000); if (window.onVillage) { var go = window.onVillage; window.onVillage = null; setTimeout(go, 500); } });
    setTimeout(showUI, 6000);                                                 // never leave the UI hidden
    bg.src = VIDEOS.home; try { bg.play(); } catch (e) {}
    clearTimeout(bg.watch);
    bg.watch = setTimeout(function () {            // safety net: if the TV never loads the loop, show the still village
      if (mode === 'home' && bg.readyState < 2) { LOG('village loop not loading - using still'); VIDEOS.homeImage = VIDEOS.homeFallbackImage; playHome(); }
    }, 15000);
  }
  bg.addEventListener('error', function () {
    LOG('video error ' + bg.src);
    if (mode === 'home') { VIDEOS.homeImage = VIDEOS.homeFallbackImage; playHome(); }   // video failed: show the still
    else if (mode === 'scene') { endScene(); }
  });
  bg.addEventListener('ended', function () { if (mode === 'scene') endScene(); else if (mode === 'home' || mode === 'nativity') { bg.currentTime = segStart(); try { bg.play(); } catch (e) {} if (mode === 'home') setTimeout(ambientSync, 120); } });   // manual loop; ambience re-locks to the picture
  ['canplay', 'loadeddata', 'canplaythrough'].forEach(function (ev) {          // the TV ignores play() before loading finishes
    bg.addEventListener(ev, function () { if (bg.paused && (mode === 'home' || mode === 'scene' || mode === 'nativity')) { try { bg.play(); } catch (e) {} } });
  });
  setInterval(function () {                // loop inside this street's half; checked 10x a second (reading the clock every frame is costly on this TV)
    if (mode !== 'home' && mode !== 'nativity') return;
    var t = bg.currentTime, s0 = segStart();
    if (t >= s0 + SEG) { bg.currentTime = s0 + (t - s0 - SEG); if (mode === 'home') setTimeout(ambientSync, 120); }
  }, 100);
  setInterval(function () { if ((mode === 'home' || mode === 'nativity') && !VIDEOS.homeImage && bg.paused && bg.readyState >= 2) { try { bg.play(); } catch (e) {} } }, 2000);
  function playScene(src, done) {
    fade(true, function () {
      mode = 'scene'; choirOff(); ambientOff(); onSceneEnd = done || null; bg.style.display = ''; bg.loop = false; bg.src = src; try { bg.play(); } catch (e) {}
      document.body.className = 'scene'; $('top').style.display = $('shelfwrap').style.display = $('pip').style.display = 'none';
      fade(false);
    });
  }
  function endScene() {
    if (mode !== 'scene') return;
    location.reload(); return;      // this TV can't swap one video for another reliably: restart cleanly into the village
    fade(true, function () {
      document.body.className = ''; $('top').style.display = $('shelfwrap').style.display = $('pip').style.display = '';
      playHome(); fade(false);
      var cb = onSceneEnd; onSceneEnd = null; if (cb) cb();
    });
  }
  function fade(on, then, glow) {
    var f = $('fade'); f.className = (on ? 'on' : '') + (glow ? ' glow' : '');
    if (then) setTimeout(then, 620);
  }

  /* ---------- Main Street: the shops are baked into the video; these are invisible focus targets on top ---------- */
  var SHELF, ST, focus = 0, tiles = [];
  var shelf = $('shelf');
  function anchor(i) { var k = SHELF[i].key; for (var j = 0; j < ST.shops.length; j++) if (ST.shops[j].key === k) return ST.shops[j]; return ST.shops[0]; }
  function buildShelf() {                  // shop focus frames for the current side of the street
    SHELF = VIEW === 2 ? window.SHELF2 : window.SHELF; ST = VIEW === 2 ? window.STREET2 : window.STREET1;
    tiles.forEach(function (t) { shelf.removeChild(t); }); tiles = [];
    SHELF.forEach(function (it, i) {
      var a = anchor(i), x0 = Math.max(0, a.rect[0]), x1 = Math.min(1920, a.rect[2]), cx = (x0 + x1) / 2, w = (x1 - x0) * 1.15;
      var t = document.createElement('div'); t.className = 'shop';
      t.style.left = Math.round(cx - w / 2) + 'px'; t.style.top = Math.round(a.rect[1] - 30) + 'px';
      t.style.width = Math.round(w) + 'px'; t.style.height = Math.round(a.rect[3] - a.rect[1] + 60) + 'px';
      t.innerHTML = '<b style="top:' + Math.round(a.base[1] - a.rect[1] + 64) + 'px">' + it.name + '</b>';
      shelf.appendChild(t); tiles.push(t);
    });
    var adv1 = VIEW === 1 ? '' : 'none'; $('advent').style.display = adv1; $('doors').style.display = adv1;
  }
  buildShelf();
  setTimeout(function () { ['assets/street1.jpg', 'assets/street2.jpg'].forEach(function (u) { var im = new Image(); im.src = u; }); }, 8000);   // pan stills ready in memory (after startup)
  function tileScreenX(i) { return Math.max(10, Math.min(1716, anchor(i).base[0] + (SHELF[i].key === 'nativity' ? 175 : 70))); }   // beside the door, never covering the crib
  function setFocus(i) {
    var dir = i < focus ? -1 : 1;
    focus = Math.max(0, Math.min(SHELF.length - 1, i));
    tiles.forEach(function (t, j) { t.className = 'shop' + (j === focus ? ' focus' : ''); });
    pip.goTo(focus, dir, false);
  }

  /* ---------- launching other apps ---------- */
  function launch(item) {
    var ids = (item.ids || []).slice();
    if (!(window.tizen && tizen.application)) { status('Not on a TV'); return; }
    (function next() {
      var id = ids.shift();
      if (!id) { status(item.name + ': could not open'); return; }
      tizen.application.launch(id, function () { status(item.name + ' opened (' + id + ')'); },
        function (err) { LOG(item.name + ' ' + id + ' failed ' + err.name); next(); });
    })();
  }
  function act(it) {
    it = it || SHELF[focus];
    sfx('assets/sfx-chime.wav');
    if (it.internal === 'nativity') { nativity(); return; }
    if (it.ids) { pip.present(function () { fade(true, function () { launch(it); fade(false); }, true); }); return; }
    if (it.internal === 'ride') { pip.present(function () { playScene(VIDEOS.arrival); }); return; }
    if (it.internal === 'carols') { openCarols(); return; }
    if (it.internal === 'about') { openAbout(); return; }
  }

  /* ---------- sound through Web Audio: this TV allows only ONE media element (the background video) ---------- */
  var AC = null, BUF = {}, music = null;
  function ac() { if (!AC) { var C = window.AudioContext || window.webkitAudioContext; AC = C ? new C() : null; } return AC; }
  function loadBuf(url, cb) {
    if (BUF[url]) return cb(BUF[url]);
    var x = new XMLHttpRequest(); x.open('GET', url, true); x.responseType = 'arraybuffer';
    x.onload = function () { if (!ac()) return; ac().decodeAudioData(x.response, function (b) { BUF[url] = b; cb(b); }, function () { LOG('decode failed ' + url); }); };
    x.onerror = function () { LOG('audio load failed ' + url); };
    x.send();
  }
  function playSound(url, vol, loop, onstart) {
    if (!ac()) return null; var node = { src: null };
    loadBuf(url, function (b) {
      if (node.stopped) return;
      node.dur = b.duration;
      var src = ac().createBufferSource(), g = ac().createGain(); g.gain.value = vol; src.buffer = b; src.loop = !!loop;
      src.connect(g); g.connect(ac().destination); src.start(0); node.src = src; node.gain = g;
      if (onstart) onstart(b.duration);
    });
    return node;
  }
  /* the carollers' choir: clearly audible on the carollers' side of the street, distant on the other; hushes for Pip and for music */
  var choir = null, CHOIR_VOL = VIEW === 1 ? 0.9 : 0.35;
  function choirOn() { if (!choir && !music && !hush && mode === 'home') choir = playSound('assets/carol-choir.mp3', CHOIR_VOL, true); }
  function choirOff() { stopSound(choir); choir = null; }
  function duck(secs) {                    // smooth fade under Pip's line for exactly its length, then back up
    if (!choir || !choir.gain) return; var g = choir.gain.gain, t = ac().currentTime;
    try { g.cancelScheduledValues(t); g.setValueAtTime(g.value, t); g.linearRampToValueAtTime(CHOIR_VOL * 0.22, t + 0.25);
          g.setValueAtTime(CHOIR_VOL * 0.22, t + secs); g.linearRampToValueAtTime(CHOIR_VOL, t + secs + 0.8); } catch (e) { g.value = CHOIR_VOL; }
  }
  /* street ambience (footsteps, dog, wind) is built on the video's 36 s timeline: started at the video's own clock, re-synced every loop */
  var amb = null;
  function ambientSync() {
    if (mode !== 'home' || !ac()) return;
    loadBuf('assets/ambient' + VIEW + '.mp3', function (b) {
      ambientOff(); if (mode !== 'home') return;
      var s = ac().createBufferSource(), g = ac().createGain(); g.gain.value = 0.15; s.buffer = b; s.loop = true;
      s.connect(g); g.connect(ac().destination); s.start(0, Math.max(0, (bg.currentTime || 0) - segStart()) % b.duration); amb = s;
    });
  }
  function ambientOff() { try { if (amb) amb.stop(); } catch (e) {} amb = null; }
  function stopSound(node) { if (node) node.stopped = true; try { if (node && node.src) node.src.stop(); } catch (e) {} }

  /* ---------- panels ---------- */
  var panelOpen = null, songFocus = 0;
  function openPanel(kind, title, html) {
    panelOpen = kind; $('panelTitle').textContent = title; $('panelBody').innerHTML = html; $('panel').className = '';
  }
  function closePanel() { panelOpen = null; $('panel').className = 'hidden'; }
  function openAbout() {
    openPanel('about', 'About Christmas Express',
      'A Christmas journey for your TV, guided by Aeris the lantern elf.<br><br>' +
      '<b>Remote:</b> ← → move · Enter open · Red · Aeris throws a snowball · Back close/exit<br><br>' +
      '<small>Pip is based on the Snow Rig (CC) Blender Foundation | studio.blender.org, modified (CC BY 4.0).<br>' +
      'Textures: Poly Haven (CC0). Pip\u2019s voice: macOS speech. Carols: traditional public-domain melodies, newly arranged.<br>' +
      'Made with Blender, ffmpeg and Samsung Tizen Studio.</small>');
  }
  /* ---------- more apps (until view 2 of the street arrives) ---------- */
  var MORE = window.MORE || [], moreFocus = 0;
  function renderMore() {
    $('panelBody').innerHTML = MORE.map(function (m, i) { return '<div class="song' + (i === moreFocus ? ' focus' : '') + '">' + m.name + '</div>'; }).join('');
  }
  function openMore() { openPanel('more', 'Further down the street', ''); renderMore(); }

  /* ---------- camera pan between the two sides of Main Street (reload: this TV can't swap videos reliably) ---------- */
  function goView(v, f) {
    if (mode !== 'home') return;
    mode = 'pan'; sfx('assets/sfx-chime.wav'); LOG('pan to ' + v);
    var im = $('panimg'), from = v > VIEW ? 1920 : -1920, ui = $('shelfwrap');
    im.style.transition = 'none'; im.style.opacity = 1; im.src = 'assets/street' + v + '.jpg';
    im.style.transform = 'translate3d(' + from + 'px,0,0)'; im.style.display = 'block'; void im.offsetWidth;
    im.style.transition = 'transform 900ms cubic-bezier(0.55, 0, 0.25, 1)'; im.style.transform = 'translate3d(0,0,0)';   // the next side of the street sweeps in (ease in-out camera move)
    ui.style.transition = 'opacity 300ms'; ui.style.opacity = 0; pip.el.style.visibility = 'hidden'; pip.sh.style.visibility = 'hidden';
    ambientOff();
    setTimeout(function () {
      VIEW = v; buildShelf(); if (window.setGlass) window.setGlass(); CHOIR_VOL = VIEW === 1 ? 0.9 : 0.35; if (choir && choir.gain) choir.gain.gain.value = CHOIR_VOL;
      VIDEOS.homeFallbackImage = 'assets/street' + v + '.jpg';
      var shown = false, reveal = function () {
        if (shown) return; shown = true; mode = 'home';
        focus = f; tiles.forEach(function (t, j) { t.className = 'shop' + (j === focus ? ' focus' : ''); });
        pip.tile = f; pip.place(tileScreenX(f), false); pip.sitDown(); pip.el.style.visibility = ''; pip.sh.style.visibility = '';
        ui.style.opacity = 1; ambientSync(); armDwell();
        im.style.transition = 'opacity 450ms'; im.style.opacity = 0; setTimeout(function () { im.style.display = 'none'; }, 480);
      };
      bg.addEventListener('seeked', function sk() { bg.removeEventListener('seeked', sk); setTimeout(reveal, 200); });
      bg.currentTime = segStart(); try { bg.play(); } catch (e) {}
      setTimeout(reveal, 2500);                                             // never get stuck behind the still
    }, 920);
  }


  /* ---------- the Nativity: the street hushes, the star brightens, Silent Night on the music box ---------- */
  var hush = null;
  function nativity() {
    mode = 'nativity'; stopSound(music); music = null; playingSong = -1; choirOff(); ambientOff();
    var a = anchor(2), cx = Math.round((a.rect[0] + a.rect[2]) / 2), cy = Math.round((a.rect[1] + a.rect[3]) / 2);
    $('fade').style.background = 'radial-gradient(ellipse 420px 330px at ' + cx + 'px ' + cy + 'px, rgba(0,0,0,0) 0, rgba(0,0,0,0.78) 100%)';
    $('fade').className = 'on'; $('shelf').style.opacity = 0;
    var g = $('starglow'); g.style.left = (cx - 90) + 'px'; g.style.top = (a.rect[1] - 70) + 'px'; g.className = 'on';
    hush = playSound('assets/carol-silent-night.mp3', 0.7, true);
    pip.sitDown(); LOG('nativity moment');
  }
  function endNativity() {
    stopSound(hush); hush = null; mode = 'home'; setTimeout(choirOn, 800); setTimeout(ambientSync, 300);
    $('fade').className = ''; $('starglow').className = ''; $('shelf').style.opacity = 1;
    setTimeout(function () { $('fade').style.background = ''; }, 700);
  }

  var SONGS = window.CAROLS || [];
  function renderSongs() {
    var html = SONGS.map(function (s, i) {
      return '<div class="song' + (i === songFocus ? ' focus' : '') + '"><i class="art" style="background-image:url(assets/art/' + s.art + '.jpg)"></i>' +
        '<div class="tt">' + s.title + '</div><div class="ss">' + s.sub + '</div>' + (playingSong === i ? '<span class="eq"><i></i><i></i><i></i></span>' : '') + '</div>';
    }).join('') || 'No carols yet.';
    $('panelBody').innerHTML = html + '<div class="song stop' + (songFocus === SONGS.length ? ' focus' : '') + '"><div class="tt">' + (playingSong >= 0 ? 'Stop music' : 'Back to the street') + '</div></div>';
  }
  var playingSong = -1;
  function openCarols() { openPanel('carols', 'Carols', ''); $('panel').className = 'carols v' + VIEW; renderSongs(); }
  function chooseSong() {
    stopSound(music); music = null;
    if (songFocus >= SONGS.length && playingSong < 0) { closePanel(); setTimeout(choirOn, 400); return; }
    if (songFocus >= SONGS.length) { playingSong = -1; }
    else { choirOff(); music = playSound(SONGS[songFocus].src, 0.6, true); playingSong = songFocus; }
    if (!music) setTimeout(choirOn, 400);
    renderSongs();
  }

  /* ---------- Pip ---------- */
  var BASE_Y = ST && ST.pip ? Math.round(ST.pip.ground - 278) : 585;   // Pip's soles on his own spot in the street, in front of every walking lane (depth-correct over the video)
  var pip = new window.Pip($('pip'), function (i) { return tileScreenX(i); }, BASE_Y, LOG);   // beside the front-right corner, emblem stays visible
  function splat() { var s = $('splat'); s.className = ''; void s.offsetWidth; s.className = 'show'; sfx('assets/sfx-splat.wav'); }
  function sfx(src) { playSound(src, 0.8, false); }

  /* ---------- Pip's voice: greeting on launch, a festive question after 3 s on an app ---------- */
  var QUESTIONS = ['q1', 'q2', 'q3', 'q4', 'q5'], qi = 0, dwellTimer = null;
  var voice = null, lastAsk = 0, touched = false;
  function say(name, onstart) { stopSound(voice); var t0 = Date.now(); voice = playSound('assets/vo-' + name + '.mp3', 0.75, false, function (d) { duck(d); if (onstart) onstart(); LOG('voice ' + name + ' +' + (Date.now() - t0) + 'ms'); }); }   // gesture starts with the first syllable   // one voice at a time
  function armDwell() {
    clearTimeout(dwellTimer);
    if (!touched) return;                               // no questions until the viewer has used the remote
    dwellTimer = setTimeout(function () {
      if (!panelOpen && mode === 'home' && Date.now() - lastAsk > 90000 && !music) { lastAsk = Date.now(); say(QUESTIONS[qi % QUESTIONS.length], function () { pip.ask(); }); qi++; }
    }, 3000);
  }

  /* ---------- remote ---------- */
  var KEY = { LEFT: 37, UP: 38, RIGHT: 39, DOWN: 40, ENTER: 13, BACK: 10009, RED: 403 };
  try { if (window.tizen && tizen.tvinputdevice) tizen.tvinputdevice.registerKey('ColorF0Red'); } catch (e) { LOG('registerKey ' + e.message); }
  document.addEventListener('keydown', function (e) {
    $('key').textContent = e.keyCode; pip.poke(); touched = true;
    if (mode === 'scene') { e.preventDefault(); endScene(); return; }
    if (mode === 'nativity') { e.preventDefault(); endNativity(); return; }
    if (panelOpen) {
      if (e.keyCode === KEY.BACK) { e.preventDefault(); closePanel(); }
      if (panelOpen === 'more') {
        if (e.keyCode === KEY.UP || e.keyCode === KEY.LEFT) { moreFocus = Math.max(0, moreFocus - 1); renderMore(); }
        if (e.keyCode === KEY.DOWN || e.keyCode === KEY.RIGHT) { moreFocus = Math.min(MORE.length - 1, moreFocus + 1); renderMore(); }
        if (e.keyCode === KEY.ENTER) { var m = MORE[moreFocus]; closePanel(); act(m); }
        return;
      }
      if (panelOpen === 'carols') {
        if (e.keyCode === KEY.UP || e.keyCode === KEY.LEFT) { songFocus = Math.max(0, songFocus - 1); renderSongs(); }
        if (e.keyCode === KEY.DOWN || e.keyCode === KEY.RIGHT) { songFocus = Math.min(SONGS.length, songFocus + 1); renderSongs(); }
        if (e.keyCode === KEY.ENTER) chooseSong();
      }
      return;
    }
    switch (e.keyCode) {
      case KEY.RIGHT: if (focus === SHELF.length - 1) { if (VIEW === 1) goView(2, 0); } else { setFocus(focus + 1); armDwell(); } break;
      case KEY.LEFT: if (focus === 0 && VIEW === 2) { goView(1, SHELF.length - 1); break; } setFocus(focus - 1); armDwell(); break;
      case KEY.ENTER: act(); break;
      case KEY.RED: pip.snowball(splat); break;
      case KEY.BACK:
        e.preventDefault();
        try { tizen.application.getCurrentApplication().exit(); } catch (err) { status('Back'); }
        break;
    }
  });

  /* ---------- widgets ---------- */
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  var DAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
  var MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  function tickWidgets() {
    var d = new Date(), h = d.getHours() % 12 || 12;
    $('clock').textContent = h + ':' + pad(d.getMinutes());
    $('wdate').textContent = DAYS[d.getDay()] + ', ' + d.getDate() + ' ' + MONTHS[d.getMonth()];
  }
  tickWidgets(); setInterval(tickWidgets, 5000);

  /* ---------- Advent tower: live split-flap countdown in the tower's brass display + glowing advent doors ---------- */
  var S1 = window.STREET1;                 // the Gift Tower is on street 1; buildShelf() shows/hides it per view
  var adv = $('advent'), P = S1.panel, flaps = [], lastTxt = '';
  adv.style.left = Math.round(P[0][0]) + 'px'; adv.style.top = Math.round(P[0][1]) + 'px';
  adv.style.width = Math.round(P[1][0] - P[0][0]) + 'px'; adv.style.height = Math.round(P[1][1] - P[0][1]) + 'px';
  (function () {
    var html = '';
    for (var i = 0; i < 11; i++) html += (i % 3 === 2) ? '<i>:</i>' : '<span>0</span>';
    $('flaps').innerHTML = html; flaps = $('flaps').getElementsByTagName('span');
    var lw = adv.offsetWidth || (P[1][0] - P[0][0]);
    ['DAYS', 'HRS', 'MIN', 'SEC'].forEach(function (t, k) { var b = document.createElement('b'); b.textContent = t; b.style.left = Math.round(lw * (0.06 + 0.245 * k)) + 'px'; adv.appendChild(b); });
  })();
  function renderDoors(day) {
    var html = '';
    S1.doors.forEach(function (p, i) {
      var n = i + 1, cls = n < day ? 'door open' : (n === day ? 'door today' : '');
      if (cls) html += '<div class="' + cls + '" style="left:' + Math.round(p[0] - 24) + 'px;top:' + Math.round(p[1] - 22) + 'px"></div>';
    });
    $('doors').innerHTML = html;
  }
  var doorDay = -1;
  function tickAdvent() {
    var d = new Date(), y = d.getFullYear(), xmas = new Date(y, 11, 25);
    if (d.getMonth() === 11 && d.getDate() === 25) {
      if (lastTxt !== 'xmas') { $('flaps').innerHTML = '<em>Merry Christmas!</em>'; lastTxt = 'xmas'; }
      return;
    }
    if (d > xmas) xmas = new Date(y + 1, 11, 25);
    var s = Math.floor((xmas - d) / 1000), dd = Math.floor(s / 86400), hh = Math.floor(s % 86400 / 3600), mm = Math.floor(s % 3600 / 60), ss = s % 60;
    var txt = pad(Math.min(dd, 99)) + pad(hh) + pad(mm) + pad(ss);
    for (var i = 0; i < 8; i++) {
      if (txt.charAt(i) !== lastTxt.charAt(i)) { var f = flaps[i]; f.textContent = txt.charAt(i); f.className = ''; void f.offsetWidth; f.className = 'flip'; }
    }
    lastTxt = txt;
    var day = d.getMonth() === 11 ? d.getDate() : 0;
    if (day !== doorDay) { doorDay = day; renderDoors(day); }
  }
  tickAdvent(); setInterval(tickAdvent, 1000);
  /* ---------- live weather + air (Open-Meteo: free, no key, no account; only the city's coordinates are sent) ---------- */
  var WEATHER = window.WEATHER_CITY || null;   // { name, lat, lon } in apps.js
  function setGlass() { $('wx').style.backgroundImage = 'url(assets/glass_v' + VIEW + '_wx.png)';
    $('aq').style.backgroundImage = 'url(assets/glass_v' + VIEW + '_aq.png)'; }
  window.setGlass = setGlass;
  var WMO = { 0: 'Clear', 1: 'Mostly clear', 2: 'Partly cloudy', 3: 'Cloudy', 45: 'Fog', 48: 'Freezing fog', 51: 'Light drizzle', 53: 'Drizzle', 55: 'Heavy drizzle',
    61: 'Light rain', 63: 'Rain', 65: 'Heavy rain', 71: 'Light snow', 73: 'Snow', 75: 'Heavy snow', 80: 'Showers', 81: 'Showers', 82: 'Heavy showers', 95: 'Thunderstorm', 96: 'Thunderstorm', 99: 'Thunderstorm' };
  var wxFrame = 0; setInterval(function () { if (mode !== 'home' || !WEATHER) return; wxFrame = (wxFrame + 1) % 48;
    $('wxIco').style.backgroundPosition = (-(wxFrame % 8) * 184) + 'px ' + (-Math.floor(wxFrame / 8) * 184) + 'px'; }, 83);
  function getJSON(url, cb) { var x = new XMLHttpRequest(); x.open('GET', url); x.timeout = 15000; x.onload = function () { try { cb(JSON.parse(x.responseText)); } catch (e) {} }; x.send(); }
  function fmtTime(iso) { var t = iso.split('T')[1].split(':'), h = +t[0]; return (h % 12 || 12) + ':' + t[1] + (h < 12 ? ' am' : ' pm'); }
  /* how tonight's air feels for each of them: [ring, Pip, Yuki, Pearl] per US-AQI band */
  var AIR = [[50, 'Good', '#5ee08a', ['#5ee08a', 'Perfect air'], ['#5ee08a', 'Window open'], ['#5ee08a', 'Long walk']],
             [100, 'Moderate', '#ffd36b', ['#5ee08a', 'Fine outside'], ['#ffd36b', 'Window shut'], ['#5ee08a', 'Normal walk']],
             [150, 'Sensitive', '#ff9f43', ['#ffd36b', 'Take it easy'], ['#ff9f43', 'Stay indoors'], ['#ffd36b', 'Short walk']],
             [200, 'Unhealthy', '#ff6b4a', ['#ff9f43', 'Limit outside'], ['#ff6b4a', 'Purifier on'], ['#ff9f43', 'Quick break']],
             [9999, 'Hazardous', '#d65cff', ['#ff6b4a', 'Stay indoors'], ['#d65cff', 'Purifier on'], ['#ff6b4a', 'Indoor play']]];
  function setPal(id, r) { var el = $(id); el.style.setProperty('--ring', r[0]); el.querySelector('.st').textContent = r[1]; }
  function loadWeather() {
    var q = 'latitude=' + WEATHER.lat + '&longitude=' + WEATHER.lon + '&timezone=auto';
    getJSON('https://api.open-meteo.com/v1/forecast?' + q + '&current=temperature_2m,weather_code&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max,sunset&forecast_days=1', function (j) {
      $('wxCity').textContent = WEATHER.name; $('wxTemp').textContent = Math.round(j.current.temperature_2m) + '°';
      $('wxCond').textContent = WMO[j.current.weather_code] || 'Fair';
      $('wxHL').textContent = 'H ' + Math.round(j.daily.temperature_2m_max[0]) + '°  L ' + Math.round(j.daily.temperature_2m_min[0]) + '°';
      $('wxRain').textContent = (j.daily.precipitation_probability_max[0] || 0) + '%'; $('wxSun').textContent = fmtTime(j.daily.sunset[0]);
      $('wx').style.display = '';
    });
    getJSON('https://air-quality-api.open-meteo.com/v1/air-quality?' + q + '&current=us_aqi', function (j) {
      var v = Math.round(j.current.us_aqi), b = AIR[0];
      for (var i = 0; i < AIR.length; i++) { if (v <= AIR[i][0]) { b = AIR[i]; break; } }
      $('aqNum').textContent = v; $('aqLvl').textContent = b[1]; $('aqLvl').style.color = b[2];
      $('aqBar').style.width = Math.min(96, Math.round(v / 300 * 96)) + 'px';
      setPal('palPip', b[3]); setPal('palYuki', b[4]); setPal('palPearl', b[5]); $('aq').style.display = '';
    });
  }
  if (WEATHER) { setGlass(); loadWeather(); setInterval(loadWeather, 30 * 60000); }

  /* ---------- main loop + dev stats ---------- */
  var frames = 0, t0 = Date.now(), start = Date.now();
  function loop() {
    frames++; var now = Date.now(); pip.tick(now);
    if (now - t0 >= 1000) {
      $('fps').textContent = Math.round(frames * 1000 / (now - t0));
      $('pfps').textContent = pip.draws; pip.draws = 0;
      if (performance && performance.memory) $('mem').textContent = Math.round(performance.memory.usedJSHeapSize / 1048576) + 'MB';
      $('up').textContent = Math.round((now - start) / 1000) + 's'; frames = 0; t0 = now;
    }
    requestAnimationFrame(loop);
  }
  setInterval(function () { LOG('alive fps=' + $('fps').textContent + ' mode=' + mode + ' pip=' + pip.anim + ' bg=' + (bg.currentSrc || bg.src || 'none').split('/').pop() + ' t=' + bg.currentTime.toFixed(1) + ' paused=' + bg.paused + ' disp=' + bg.style.display + ' ready=' + bg.readyState); }, 10000);

  /* ---------- start: opening scene, then home ---------- */
  setFocus(HASH.f ? parseInt(HASH.f, 10) || 0 : 0);
  if (HASH.from) { document.body.className = HASH.from === '1' ? 'panInR' : 'panInL'; setTimeout(function () { document.body.className = ''; }, 60); }
  if (location.hash.indexOf('preview') >= 0) {      // dev only: design screenshots (#preview=<tile index>)
    $('hud').style.display = 'none'; $('pip').style.visibility = 'hidden';
    setTimeout(function () { setFocus(parseInt(location.hash.split('=')[1] || '1', 10)); }, 50);
  }
  requestAnimationFrame(loop);
  /* start straight in the village (the TV's player needs a moment after launch before it accepts a video) */
  setTimeout(playHome, 800);
  /* decode every voice line and effect up front (no first-play lag), the long choir last */
  function preloadAudio() {
  ['vo-hello', 'vo-q1', 'vo-q2', 'vo-q3', 'vo-q4', 'vo-q5'].forEach(function (n) { loadBuf('assets/' + n + '.mp3', function () {}); });
    ['sfx-chime.wav', 'sfx-splat.wav'].forEach(function (n) { loadBuf('assets/' + n, function () {}); });
  }
  /* ---------- Santa over the rooftops: every 2-3 minutes he swoops in, lands on a roof, hops off and away ---------- */
  var SANTA_PATH = [[-420, 180, 0, 0, ''], [640, 110, -4, 3200, 'cubic-bezier(0.25, 0.1, 0.4, 1)'], [1060, 215, 7, 1600, 'cubic-bezier(0.5, 0, 0.75, 0.6)'],
                    [1068, 215, 0, 800, 'linear'], [1460, 40, -9, 1400, 'cubic-bezier(0.2, 0.8, 0.4, 1)'], [2120, -200, -5, 2200, 'cubic-bezier(0.55, 0, 0.9, 0.5)']];
  var santaBusy = false;
  function santaFly() {
    if (santaBusy || mode !== 'home' || !splashOver) return; santaBusy = true;
    var el = $('santa'), f = 0, k = 0, jitter = Math.round(Math.random() * 40 - 20);
    el.style.transition = 'none'; el.style.transform = 'translate3d(' + SANTA_PATH[0][0] + 'px,' + (SANTA_PATH[0][1] + jitter) + 'px,0)'; el.style.display = 'block';
    var spr = setInterval(function () { f = (f + 1) % 16; el.style.backgroundPosition = (-(f % 4) * 304) + 'px ' + (-Math.floor(f / 4) * 112) + 'px'; }, 83);
    playSound('assets/sfx-sleighbells.mp3', 0.22, false);
    (function step() {
      k++; if (k >= SANTA_PATH.length) { clearInterval(spr); el.style.display = 'none'; santaBusy = false; return; }
      var p = SANTA_PATH[k]; el.offsetWidth;
      el.style.transition = 'transform ' + p[3] + 'ms ' + p[4];
      el.style.transform = 'translate3d(' + p[0] + 'px,' + (p[1] + jitter) + 'px,0) rotate(' + p[2] + 'deg)';
      if (k === 3) playSound('assets/sfx-sleighbells.mp3', 0.16, false);          // jingle on the roof
      setTimeout(step, p[3]);
    })();
  }
  setTimeout(function santaLoop() { santaFly(); setTimeout(santaLoop, 120000 + Math.random() * 60000); }, 35000);

  /* ---------- opening splash: 33-frame sprite (frost wiped away, Pip waves) at 12 fps, title, dissolve ---------- */
  var splashWait = [], splashOver = false;
  function afterSplash(fn) { if (splashOver) fn(); else splashWait.push(fn); }
  function endSplash() {
    if (splashOver) return; splashOver = true; var sp = $('splash'); sp.className = 'gone';
    setTimeout(function () { sp.style.display = 'none'; }, 850);
    setTimeout(function () { var w = splashWait; splashWait = []; for (var i = 0; i < w.length; i++) w[i](); }, 500);
  }
  (function () {
    var sp = $('splash'), tile = $('splashTile');
    if (HASH.from) { sp.style.display = 'none'; splashOver = true; return; }
    var img = new Image(), started = false;
    img.onload = function () {
      started = true; var f = 0;
      var iv = setInterval(function () {
        f++; if (f > 32) { clearInterval(iv); return; }
        tile.style.backgroundPosition = (-(f % 6) * 420) + 'px ' + (-Math.floor(f / 6) * 420) + 'px';
        if (f === 20) $('splashTitle').className = 'on';
      }, 83);
      setTimeout(endSplash, 4200);
    };
    img.onerror = endSplash; img.src = 'assets/splash.jpg';
    setTimeout(function () { if (!started) endSplash(); }, 2500);      // never hold the street hostage
    document.addEventListener('keydown', function sk() { document.removeEventListener('keydown', sk, true); endSplash(); }, true);
  })();
  loadBuf('assets/vo-hello.mp3', function () {});              // tiny: decoded while the video is still opening
  window.onVillage = function () { setTimeout(preloadAudio, 12000); if (HASH.from) { pip.sitDown(); armDwell(); } else { var went = false, enter = function () { if (went) return; went = true; afterSplash(function () { pip.welcome(function () { say('hello'); }); }); };
    loadBuf('assets/vo-hello.mp3', enter); setTimeout(enter, 2500); } };   // hello is decoded before Pip runs in, so it lands exactly on his wave   // Pip enters once the street is on screen; "hello" lands on his wave
  setTimeout(function () { if (window.onVillage) { var go = window.onVillage; window.onVillage = null; go(); } }, 9000);   // never wait forever
  if (HASH.from) pip.sitDown();                                  // after a pan Pip is already standing there as the street slides in
  setTimeout(choirOn, HASH.from ? 3500 : 9000);                  // after the opening settles (the choir decode is heavy)
  status('ready');
})();
