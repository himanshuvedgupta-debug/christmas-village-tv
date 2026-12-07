/* Christmas Express — Samsung Tizen 5.5 TV app. Plain ES5 (Chromium ~69), no build step. */
(function () {
  'use strict';
  var $ = function (id) { return document.getElementById(id); };
  var status = function (m) { LOG('status: ' + m); };
  /* a short message at the bottom of the screen (app not installed, no internet...) */
  function toast(msg, ms) { var t = $('toast'); t.textContent = msg; t.className = 'on'; clearTimeout(t.h); t.h = setTimeout(function () { t.className = ''; }, ms || 6000); }

  /* ---------- background video: only ONE <video> may play at a time on this TV ---------- */
  var HASH = {}; location.hash.replace(/^#/, '').split('&').forEach(function (kv) { var p = kv.split('='); if (p[0]) HASH[p[0]] = p[1] || ''; });
  /* four sides of Main Street, all baked into ONE video (snow, twinkle and villagers composited over each street's still) */
  var STREETS = [null, window.STREET1, window.STREET2, window.STREET3, window.STREET4], SHELVES = [null, window.SHELF, window.SHELF2, window.SHELF3, window.SHELF4];
  var VIEW = +HASH.view >= 2 && +HASH.view <= 4 && STREETS[+HASH.view] && SHELVES[+HASH.view] ? +HASH.view : 1;
  function vid() { return true; }                                           // every side is in the baked video now (kept as a switch: false = still picture)
  var VIDEOS = { homeImage: null, homeFallbackImage: 'assets/street' + VIEW + '.jpg', home: 'assets/street.mp4', arrival: 'assets/scene-arrival.mp4' };
  var bg = $('bg'), mode = 'home', onSceneEnd = null;
  /* all four sides live in ONE 146 s video (view v = (v-1) x 36.5 s onwards): changing street is a seek, not a reload */
  var SEG = 36, BLOCK = 36.5;            // each side = 36 s loop + a 0.5 s copy of its first frames (so a late loop check is invisible)
  function segStart() { return (VIEW - 1) * BLOCK; }
  function playHome() {
    mode = 'home';
    if (VIDEOS.homeImage) { bg.pause(); bg.removeAttribute('src'); bg.style.display = 'none'; document.body.style.background = '#05080f url(' + VIDEOS.homeImage + ') center/cover no-repeat'; return; }
    bg.style.display = ''; bg.loop = false; bg.removeAttribute('loop');
    var ui = [$('top'), $('shelfwrap'), $('pip'), $('vignette')];
    if (!HASH.from) ui.forEach(function (el) { el.style.visibility = 'hidden'; });   // first launch: nothing over the player; after a pan the shelf stays up over the still (no dead moment)
    var showUI = function () { ui.forEach(function (el) { if (el === $('pip') && mode === 'pan') return; el.style.visibility = ''; }); };   // never pop Pip back mid street change
    bg.addEventListener('loadedmetadata', function lm() { bg.removeEventListener('loadedmetadata', lm); if (segStart()) bg.currentTime = segStart(); });
    bg.addEventListener('playing', function once() { bg.removeEventListener('playing', once); LOG('village playing'); if (!vid()) bg.pause(); window.villageUp = true; if (window.splashTry) window.splashTry(); setTimeout(showUI, 200); setTimeout(ambientSync, 3000); if (window.onVillage) { var go = window.onVillage; window.onVillage = null; setTimeout(go, 500); } });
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
  bg.addEventListener('ended', function () { if (mode === 'scene') endScene(); else if ((mode === 'home' || mode === 'nativity') && vid()) { bg.currentTime = segStart(); try { bg.play(); } catch (e) {} if (mode === 'home') setTimeout(ambientSync, 120); } });   // manual loop; ambience re-locks to the picture
  ['canplay', 'loadeddata', 'canplaythrough'].forEach(function (ev) {          // the TV ignores play() before loading finishes
    bg.addEventListener(ev, function () { if (bg.paused && (mode === 'scene' || ((mode === 'home' || mode === 'nativity') && vid()))) { try { bg.play(); } catch (e) {} } });
  });
  setInterval(function () {                // loop inside this street's half; checked 10x a second (reading the clock every frame is costly on this TV)
    if (mode !== 'home' && mode !== 'nativity') return;
    var t = bg.currentTime, s0 = segStart();
    if (t >= s0 + SEG) { bg.currentTime = s0 + (t - s0 - SEG); if (mode === 'home') setTimeout(ambientSync, 120); }
  }, 100);
  setInterval(function () { if ((mode === 'home' || mode === 'nativity') && panelOpen !== 'cinema' && vid() && !VIDEOS.homeImage && bg.paused && bg.readyState >= 2) { try { bg.play(); } catch (e) {} } }, 2000);   // (the street video rests while the Picture House covers it)
  function playScene(src, done) {
    fade(true, function () {
      mode = 'scene'; choirOff(); ambientOff(); onSceneEnd = done || null; bg.style.display = ''; bg.loop = false; bg.src = src; try { bg.play(); } catch (e) {}
      document.body.className = 'scene'; $('top').style.display = $('shelfwrap').style.display = $('pip').style.display = 'none';
      fade(false);
    });
  }
  function endScene() {
    if (mode !== 'scene') return;
    location.replace('#view=' + VIEW + '&from=scene&f=' + focus); location.reload(); return;      // back to the same shop, no splash or entrance run; this TV can't swap one video for another reliably: restart cleanly into the village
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
    SHELF = SHELVES[VIEW]; ST = STREETS[VIEW];
    tiles.forEach(function (t) { shelf.removeChild(t); }); tiles = [];
    SHELF.forEach(function (it, i) {
      var a = anchor(i), x0 = Math.max(0, a.rect[0]), x1 = Math.min(1920, a.rect[2]), cx = (x0 + x1) / 2, w = (x1 - x0) * 1.15;
      var t = document.createElement('div'); t.className = 'shop';
      t.style.left = Math.round(cx - w / 2) + 'px'; t.style.top = Math.round(a.rect[1] - 30) + 'px';
      t.style.width = Math.round(w) + 'px'; t.style.height = Math.round(a.rect[3] - a.rect[1] + 60) + 'px';
      var pad = VIEW === 1 && i === 0 ? ';padding-left:230px' : '';      // clear of Aeris's ticket stand
      var ty = Math.round(a.base[1] - a.rect[1] + 64);
      t.innerHTML = '<b style="top:' + ty + 'px' + pad + '">' + it.name + '</b>' +
        (VIEW === 1 && it.key === 'netflix' ? '<small style="top:' + (ty + 46) + 'px"><i></i>Picture House</small>' : '');   // Up opens the Picture House
      shelf.appendChild(t); tiles.push(t);
    });
    paintSide();
    var adv1 = VIEW === 1 ? '' : 'none'; $('advent').style.display = adv1; $('doors').style.display = adv1;
    if (tkImg) tkBoard();
    if (window.cineSignTick) cineSignTick();                                                  // (undefined during the very first build; set up below)
  }
  /* side streets: the empty street still, with one sprite per installed app (rendered from the same camera, so it sits in the picture) */
  function paintSide() {                  // side streets are still pictures with every shop baked in
    var on = VIEW >= 3 && !vid(); $('sideSt').style.display = on ? 'block' : 'none'; if (on) $('sideBg').src = 'assets/street' + VIEW + '.jpg';
  }
  function viewHas(v) { return !!(STREETS[v] && SHELVES[v]); }
  function nextView(d) { for (var v = VIEW + d; v >= 1 && v <= 4; v += d) if (viewHas(v)) return v; return 0; }
  buildShelf();
  setTimeout(function () { ['assets/street1.jpg', 'assets/street2.jpg'].concat(viewHas(3) ? ['assets/street3.jpg'] : [], viewHas(4) ? ['assets/street4.jpg'] : []).forEach(function (u) { var im = new Image(); im.src = u; }); }, 8000);   // pan stills ready in memory (after startup)
  function tileScreenX(i) { return Math.max(10, Math.min(1716, anchor(i).base[0] + (SHELF[i].key === 'nativity' ? 175 : 70))); }   // beside the door, never covering the crib
  /* Shops for apps that aren't on this TV are skipped (installed.js asks the TV). The baked shop stays in the picture;
     Netflix stays reachable because it is also the door to the Picture House. HIDE_MISSING_SHOPS (apps.js) switches this on. */
  function missing(i) {
    var it = SHELF[i]; if (!it || !it.ids || !window.XE_appState) return false;
    return !!(window.HIDE_MISSING_SHOPS && it.key !== 'netflix' && XE_appState(it) === null);
  }
  function step(from, d) { for (var i = from + d; i >= 0 && i < SHELF.length; i += d) if (!missing(i)) return i; return -1; }
  function nearest(i, d) { if (!missing(i)) return i; var j = step(i, d); return j >= 0 ? j : Math.max(0, step(i, -d)); }
  if (window.XE_onApps) XE_onApps(function () {
    if (mode !== 'home') return;
    if (missing(focus)) setFocus(nearest(focus, 1));
  });
  function setFocus(i) {
    var dir = i < focus ? -1 : 1;
    focus = Math.max(0, Math.min(SHELF.length - 1, i));
    tiles.forEach(function (t, j) { t.className = 'shop' + (j === focus ? ' focus' : ''); });
    pip.goTo(focus, dir, false);
  }

  /* ---------- launching other apps ---------- */
  /* Opening an app: Christmas Express waits quietly in the background (video released so the app gets the decoder) and comes back when that app exits. */
  var wasHidden = false, WATCH_ID = 'XmasExp001.ReturnWatch';
  function watchApp(id) {                                                   // a small background service watches the app, because this page is frozen while hidden
    try {
      tizen.application.launchAppControl(new tizen.ApplicationControl('http://tizen.org/appcontrol/operation/service', null, null, null, [new tizen.ApplicationControlData('app', [id])]),
        WATCH_ID, function () { LOG('return watch on for ' + id); }, function (e) { LOG('return watch failed ' + e.name); });
    } catch (e) { LOG('return watch error ' + e.message); }
  }
  /* Which apps are on this TV: installed.js (getAppsInfo, matched by id then by app name). id | null = missing | undefined = can't tell */
  function installedId(item) { return window.XE_appState ? XE_appState(item) : undefined; }
  function notInstalled(item) { toast(item.name + ' isn’t on this TV yet – get it free from Samsung Apps (Apps on the Home screen).', 7000); }
  function launch(item) {
    var ids = (item.ids || []).slice(), have = installedId(item), at = have ? ids.indexOf(have) : -1;
    if (have) { if (at >= 0) ids.splice(at, 1); ids.unshift(have); }   // the id the TV reported goes first (it may be one found by name)
    if (!(window.tizen && tizen.application)) { status('Not on a TV'); notInstalled(item); return; }
    (function next() {
      var id = ids.shift();
      if (!id) { status(item.name + ': could not open'); notInstalled(item); return; }
      var ok = function () { status(item.name + ' opened (' + id + ')'); LOG('opened ' + id); watchApp(item.watch || id); }, plain = function () {
        tizen.application.launch(id, ok, function (err) { LOG(item.name + ' ' + id + ' failed ' + err.name); next(); }); };
      plain();
    })();
  }
  function onHidden() {                                                     // free the video decoder and go silent while another app is on screen
    if (wasHidden) return; wasHidden = true; LOG('hidden, mode ' + mode); clearTimeout(bg.watch);
    try { stopSound(music); music = null; playingSong = -1; stopSound(hush); hush = null; choirOff(); ambientOff(); if (AC && AC.suspend) AC.suspend(); } catch (e) {}
    if (panelOpen) closePanel(); mode = 'away'; try { bg.pause(); bg.removeAttribute('src'); bg.load(); } catch (e) {}
  }
  function resumeVillage() {                                                // back from another app: the matching still is on screen at once, the video fades in over it
    mode = 'home'; var still = 'assets/street' + VIEW + '.jpg';
    document.documentElement.style.backgroundImage = 'url(' + still + ')'; bg.poster = still;
    bg.style.transition = 'none'; bg.style.opacity = '0'; bg.style.display = ''; bg.loop = false;
    bg.addEventListener('loadedmetadata', function lm() { bg.removeEventListener('loadedmetadata', lm); if (segStart()) bg.currentTime = segStart(); });
    bg.addEventListener('playing', function once() {
      bg.removeEventListener('playing', once); LOG('village back'); if (!vid()) bg.pause();
      setTimeout(function () { bg.style.transition = 'opacity 600ms ease-out'; bg.style.opacity = '1'; }, 120); setTimeout(ambientSync, 1500);
    });
    bg.src = VIDEOS.home; try { bg.play(); } catch (e) {}
    clearTimeout(bg.watch);
    bg.watch = setTimeout(function () { if (mode === 'home' && bg.readyState < 2) { LOG('village loop not loading - using still'); VIDEOS.homeImage = VIDEOS.homeFallbackImage; playHome(); } }, 15000);
  }
  function choirFadeIn() {                                                  // the carollers come back softly instead of starting mid-phrase at full volume
    choirOn(); var c = choir, t0 = Date.now();
    (function ramp() { if (!c || c !== choir) return; if (!c.gain) { if (Date.now() - t0 < 8000) setTimeout(ramp, 100); return; }
      var g = c.gain.gain, now = ac().currentTime; g.cancelScheduledValues(now); g.setValueAtTime(0.0001, now); g.linearRampToValueAtTime(CHOIR_VOL, now + 2.5); })();
  }
  function onVisible() {
    if (!wasHidden) return; wasHidden = false; LOG('visible again'); document.body.className = ''; fade(false);
    try { tizen.application.launchAppControl(new tizen.ApplicationControl('http://tizen.org/appcontrol/operation/service'), WATCH_ID, null, null); } catch (e) {}   // we're back: stand the return watcher down
    try { if (AC && AC.resume) AC.resume(); } catch (e) {}
    $('top').style.display = $('shelfwrap').style.display = $('pip').style.display = ''; $('pip').style.visibility = '';
    resumeVillage(); pip.sitDown(); setTimeout(choirFadeIn, 900);
  }
  document.addEventListener('visibilitychange', function () { if (document.hidden) onHidden(); else onVisible(); });
  function act(it) {
    it = it || SHELF[focus];
    sfx('assets/sfx-chime.wav');
    if (it.internal === 'nativity') { nativity(); return; }
    if (it.ids && installedId(it) === null) { pip.present(function () { notInstalled(it); }); return; }   // known missing: Aeris still presents it, then where to get the app
    if (it.ids) { pip.present(function () { fade(true, function () { launch(it); fade(false); }, true); }); return; }
    if (it.internal === 'ride') { pip.present(function () { playScene(VIDEOS.arrival); }); return; }
    if (it.internal === 'carols') { openCarols(); return; }
    if (it.internal === 'about') { openAbout(); return; }
  }

  /* ---------- sound through Web Audio: this TV allows only ONE media element (the background video) ---------- */
  var AC = null, BUF = {}, music = null;
  function ac() { if (!AC) { var C = window.AudioContext || window.webkitAudioContext; AC = C ? new C() : null; } return AC; }
  function loadBuf(url, cb, nokeep) {               // nokeep: long carols are decoded when picked and freed after (~60 MB each)
    if (BUF[url]) return cb(BUF[url]);
    var x = new XMLHttpRequest(); x.open('GET', url, true); x.responseType = 'arraybuffer';
    x.onload = function () { if (!ac()) return; if (/intro/.test(url)) LOG('intro fetched'); ac().decodeAudioData(x.response, function (b) { if (!nokeep) BUF[url] = b; cb(b); }, function () { LOG('decode failed ' + url); }); };
    x.onerror = function () { LOG('audio load failed ' + url); };
    x.send();
  }
  function playSound(url, vol, loop, onstart, nokeep) {
    if (!ac()) return null; var node = { src: null };
    loadBuf(url, function (b) {
      if (node.stopped) return;
      node.dur = b.duration;
      var src = ac().createBufferSource(), g = ac().createGain(); g.gain.value = vol; src.buffer = b; src.loop = !!loop;
      src.connect(g); g.connect(ac().destination); src.start(0); node.src = src; node.gain = g;
      if (onstart) onstart(b.duration);
    }, nokeep);
    return node;
  }
  /* the carollers' choir: clearly audible on the carollers' side of the street, distant on the other; hushes for Pip and for music */
  var choir = null, CHOIR_VOL = VIEW === 1 ? 0.9 : VIEW === 2 ? 0.35 : 0.22;
  function choirOn() { choirStart(); }
  function choirOff() { stopSound(choir); choir = null; }
  /* the choir is 8 back-to-back 20 s WAV pieces (no MP3 decode: decoding the 150 s MP3 stalled this TV for ~25 s), each scheduled sample-exact after the last */
  var CH_N = 8;
  function choirStart() {
    if (choir || music || hush || mode !== 'home' || !ac()) return;
    var c = ac(), node = { stopped: false }, g = c.createGain(), srcs = [];
    g.gain.value = 0.0001; g.connect(c.destination); node.gain = g; choir = node;
    node.src = { stop: function () { srcs.forEach(function (x) { try { x.stop(); } catch (e) {} }); try { g.disconnect(); } catch (e) {} } };
    (function play(i, at) {
      loadBuf('assets/choir/c' + i + '.wav', function (b) {
        if (node.stopped) return; var now = c.currentTime;
        if (at === null) { at = now + 0.05; g.gain.setValueAtTime(0.0001, at); g.gain.linearRampToValueAtTime(CHOIR_VOL, at + 1.5); LOG('choir on'); }
        if (at < now) at = now + 0.02;
        var x = c.createBufferSource(); x.buffer = b; x.connect(g); x.start(at); srcs.push(x); if (srcs.length > 3) srcs.shift();
        var nextAt = at + b.duration;
        setTimeout(function () { if (!node.stopped) play((i + 1) % CH_N, nextAt); }, Math.max(0, (nextAt - now - 6) * 1000));
      });
    })(0, null);
  }
  function duck(secs) {                    // smooth fade under Pip's line for exactly its length, then back up
    if (!choir || !choir.gain) return; var g = choir.gain.gain, t = ac().currentTime;
    try { g.cancelScheduledValues(t); g.setValueAtTime(g.value, t); g.linearRampToValueAtTime(CHOIR_VOL * 0.22, t + 0.25);
          g.setValueAtTime(CHOIR_VOL * 0.22, t + secs); g.linearRampToValueAtTime(CHOIR_VOL, t + secs + 0.8); } catch (e) { g.value = CHOIR_VOL; }
  }
  /* street ambience (footsteps, dog, wind) is built on the video's 36 s timeline: started at the video's own clock, re-synced every loop */
  var amb = null;
  function ambientSync() {
    if (mode !== 'home' || !ac()) return;
    loadBuf('assets/ambient' + Math.min(VIEW, 2) + '.mp3', function (b) {
      ambientOff(); if (mode !== 'home') return;
      var s = ac().createBufferSource(), g = ac().createGain(); g.gain.value = 0.15; s.buffer = b; s.loop = true;
      s.connect(g); g.connect(ac().destination); s.start(0, (vid() ? Math.max(0, (bg.currentTime || 0) - segStart()) : 0) % b.duration); amb = s;
    });
  }
  function ambientOff() { try { if (amb) amb.stop(); } catch (e) {} amb = null; }
  function stopSound(node) { if (node) node.stopped = true; try { if (node && node.src) node.src.stop(); } catch (e) {} }

  /* ---------- panels ---------- */
  var panelOpen = null, songFocus = 0;
  function openPanel(kind, title, html) {
    panelOpen = kind; $('panelTitle').textContent = title; $('panelBody').innerHTML = html; $('panel').className = '';
  }
  function closePanel() { if (panelOpen === 'cinema') { closeCinema(true); return; } panelOpen = null; $('panel').className = 'hidden'; }
  function openAbout() {
    openPanel('about', 'About Christmas Village: North Pole Express',
      'A Christmas journey for your TV, guided by Aeris the lantern elf.<br><br>' +
      '<b>Remote:</b> ← → move · Enter open · Red · Aeris throws a snowball · Back close/exit<br><br>' +
      '<small>Aeris is based on the Snow Rig (CC) Blender Foundation | studio.blender.org, modified (CC BY 4.0).<br>' +
      'Textures: Poly Haven (CC0). Aeris\u2019s voice: Kokoro text-to-speech, \u201CFable\u201D (Apache 2.0). Holly: original character. Carols: traditional public-domain melodies, newly arranged.<br>' +
      'Weather and air-quality data: Open-Meteo.com (CC BY 4.0). Your city and pet names stay on this TV.<br>' +
      'Made with Blender, ffmpeg and Samsung Tizen Studio.</small><br><br><b>Press OK to change your city or your pets’ names.</b>');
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
    var im = $('panimg'), dir = v > VIEW ? 1 : -1, from = dir * 1920, ui = $('shelfwrap');
    im.style.transition = 'none'; im.style.opacity = 1; im.src = 'assets/street' + v + '.jpg';
    im.style.transform = 'translate3d(' + from + 'px,0,0)'; im.style.display = 'block'; void im.offsetWidth;
    im.style.transition = 'transform 900ms cubic-bezier(0.55, 0, 0.25, 1)'; im.style.transform = 'translate3d(0,0,0)';   // the next side of the street sweeps in (ease in-out camera move)
    ui.style.transition = 'opacity 300ms'; ui.style.opacity = 0; pip.reset(); pip.el.style.visibility = 'hidden'; pip.sh.style.visibility = 'hidden';
    ambientOff();
    setTimeout(function () {
      VIEW = v; buildShelf(); f = nearest(f, dir); if (window.setGlass) window.setGlass(); CHOIR_VOL = VIEW === 1 ? 0.9 : VIEW === 2 ? 0.35 : 0.22; if (choir && choir.gain) choir.gain.gain.value = CHOIR_VOL;
      VIDEOS.homeFallbackImage = 'assets/street' + v + '.jpg';
      pip.tile = f; pip.place(tileScreenX(f), false); pip.sitDown(); pip.el.style.visibility = ''; pip.sh.style.visibility = '';   // standing there as soon as the new side lands, without waiting for the video
      var shown = false, reveal = function () {
        if (shown) return; shown = true; mode = 'home';
        focus = f; tiles.forEach(function (t, j) { t.className = 'shop' + (j === focus ? ' focus' : ''); });
        ui.style.opacity = 1; ambientSync(); armDwell();
        im.style.transition = 'opacity 450ms'; im.style.opacity = 0; setTimeout(function () { im.style.display = 'none'; }, 480);
      };
      if (!vid()) { try { bg.pause(); } catch (e) {} setTimeout(reveal, 120); }   // a still side street: the picture is already there
      else {
        bg.addEventListener('seeked', function sk() { bg.removeEventListener('seeked', sk); setTimeout(reveal, 200); });
        bg.currentTime = segStart(); try { bg.play(); } catch (e) {}
      }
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
    hush = playSound('assets/carol-silent.mp3', 0.7, true, null, true);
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
    else { choirOff(); music = playSound(SONGS[songFocus].src, 0.6, true, null, true); playingSong = songFocus; }
    if (!music) setTimeout(choirOn, 400);
    renderSongs();
  }

  /* ---------- The North Pole Picture House: Up on the Cinema. A layered Blender set (tools/blender/cinema2.py), stacked in true depth:
     lobby cards -> the theatre (frame openings see-through) -> each frame's picture light -> brass plaques -> traveller curtains
     -> the arch, garland, marquee and ropes -> marquee letters (cinema_letters.py) and bulb glows. Only opacity and translate animate. ---------- */
  var FILMS = window.FILMS || [], FAPPS = window.FILM_APPS || {}, CN = FILMS.length, CL = window.CINE, LT = window.CINE_LETTERS;
  var cineBusy = false, cineClosing = false, cineTimers = [], cineW = 0, cineS = 1, cineOrder = [], cineBuilt = false, bulbIv = null, letterImg = null;
  function cineDay() { var d = new Date(); d.setHours(0, 0, 0, 0); return Math.floor((d.getTime() - new Date(2026, 10, 19).getTime()) / 864e5 + 0.5); }
  function cineTonight() { return ((cineDay() % CN) + CN) % CN; }   // 19 Nov 2026 = The Polar Express, then one film along each day
  function cineFilm(k) { return cineOrder[((k % CN) + CN) % CN]; }   // k = position from tonight (0 tonight, 1 family pick)
  function cineRole(k) { k = ((k % CN) + CN) % CN; return k === 0 ? 'Tonight' : (k === 1 ? 'Family pick' : 'Also showing'); }
  function cineLater(fn, ms) { cineTimers.push(setTimeout(fn, ms)); }
  function box(el, r) { el.style.left = r[0] + 'px'; el.style.top = r[1] + 'px'; el.style.width = (r[2] - r[0]) + 'px'; el.style.height = (r[3] - r[1]) + 'px'; }
  function cineBuild() {                           // place every layer on the boxes Blender measured, once
    if (cineBuilt) return; cineBuilt = true;
    var A = 'assets/cinema/';
    $('cineBack').src = A + 'back.png'; $('cineFront').src = A + 'front.png'; $('travL').src = A + 'travl.png'; $('travR').src = A + 'travr.png';
    for (var j = 0; j < 3; j++) { box($('cc' + j), CL.cards[j]); box($('cd' + j), CL.openings[j]); box($('cl' + j), CL.lit[j]); $('cl' + j).src = A + 'lit' + j + '.png'; box($('cp' + j), CL.plaques[j]); }
    var c = CL.clip, tl = CL.trav.travL, tr = CL.trav.travR; box($('cineClip'), c);
    box($('travL'), [tl[0] - c[0], tl[1] - c[1], tl[2] - c[0], tl[3] - c[1]]); box($('travR'), [tr[0] - c[0], tr[1] - c[1], tr[2] - c[0], tr[3] - c[1]]);
    var b = CL.board, gb = [b[0] - 40, b[1] - 40, b[2] + 40, b[3] + 40];     // the letter canvas and the bulb glows share the marquee's box
    ['cineBoard', 'cineBulbA', 'cineBulbB'].forEach(function (id) { var cv = $(id); box(cv, gb); cv.width = gb[2] - gb[0]; cv.height = gb[3] - gb[1]; });
    ['cineBulbA', 'cineBulbB'].forEach(function (id, k) {          // soft halos on alternate bulbs: the marquee chases gently
      var g = $(id).getContext('2d');
      CL.bulbs.forEach(function (p, i) {
        if (i % 2 !== k) return; var x = p[0] - gb[0], y = p[1] - gb[1], rg = g.createRadialGradient(x, y, 0, x, y, 22);
        rg.addColorStop(0, 'rgba(255,244,214,0.9)'); rg.addColorStop(0.25, 'rgba(255,214,140,0.45)'); rg.addColorStop(1, 'rgba(255,190,110,0)');
        g.fillStyle = rg; g.fillRect(x - 22, y - 22, 44, 44);
      });
    });
    letterImg = new Image(); letterImg.onload = function () { if (panelOpen === 'cinema' && cineOrder.length) cineBoard(true); }; letterImg.src = A + 'letters.png';
  }
  function setLine(g, text, size, row, cx) {       // white acrylic letters slotted onto the rail, centred
    var S = LT.sizes[size], track = S.cap * (size === 0 ? 0.2 : 0.13), sp = S.cap * 0.42, w = 0, i, ch, q;
    for (i = 0; i < text.length; i++) { ch = text.charAt(i); q = S.g[ch]; w += ch === ' ' || !q ? sp : q[6] + track; }
    w -= track; var x = Math.round(cx - w / 2), base = Math.round(CL.rows[row].base - (CL.board[1] - 40)) - 2;   // standing on the rail
    for (i = 0; i < text.length; i++) {
      ch = text.charAt(i); q = S.g[ch]; if (ch === ' ' || !q) { x += sp; continue; }
      g.drawImage(letterImg, q[0], q[1], q[2], q[3], Math.round(x - q[4]), Math.round(base - q[5]), q[2], q[3]); x += q[6] + track;
    }
    return w;
  }
  function lineW(text, size) { var S = LT.sizes[size], track = S.cap * (size === 0 ? 0.2 : 0.13), w = -track; for (var i = 0; i < text.length; i++) { var q = S.g[text.charAt(i)]; w += !q ? S.cap * 0.42 : q[6] + track; } return w; }
  function cineBoard(instant) {
    var k = cineW + cineS, f = cineFilm(k), app = FAPPS[f.svc] || {}, cv = $('cineBoard');
    var fill = function () {
      if (!letterImg || !letterImg.complete || !LT) return;
      var g = cv.getContext('2d'), cx = cv.width / 2, t = f.title.toUpperCase(), maxw = CL.board[2] - CL.board[0] - 60;
      g.clearRect(0, 0, cv.width, cv.height);
      setLine(g, k % CN === 0 ? 'TONIGHT · 8 PM' : cineRole(k).toUpperCase(), 0, 0, cx);
      setLine(g, t, lineW(t, 1) <= maxw ? 1 : 2, 1, cx);                 // a long title takes the middle-size letters
      setLine(g, 'ON ' + (app.name || '').toUpperCase(), 0, 2, cx);
      cv.style.opacity = 1;
    };
    if (instant) { fill(); return; }
    cv.style.opacity = 0; clearTimeout(cv.t); cv.t = setTimeout(fill, 200);   // the usher swaps the letters
  }
  function cineFocus() { for (var j = 0; j < 3; j++) { var on = j === cineS; $('cl' + j).style.opacity = on ? 1 : 0; $('cd' + j).style.opacity = on ? 0 : 0.36; } }
  function cineCards(swap) {                       // the three frames show cineW .. cineW+2
    for (var j = 0; j < 3; j++) (function (j) {
      var c = $('cc' + j), f = cineFilm(cineW + j), src = 'assets/cinema/' + f.id + '.png', pl = $('cp' + j);
      var word = ['tonight', 'family', 'also'][['Tonight', 'Family pick', 'Also showing'].indexOf(cineRole(cineW + j))];
      var plq = 'assets/cinema/plq_' + word + '_' + j + '.png';
      if (c.getAttribute('src') !== src) {
        if (swap) { c.style.opacity = 0; pl.style.opacity = 0; clearTimeout(c.t); c.t = setTimeout(function () { c.src = src; pl.src = plq; c.style.opacity = 1; pl.style.opacity = 1; }, 260); }
        else { c.src = src; pl.src = plq; c.style.opacity = 1; pl.style.opacity = 1; }
      }
    })(j);
    cineFocus();
  }
  function cinePreload() { [cineW - 1, cineW + 3].forEach(function (k) { var im = new Image(); im.src = 'assets/cinema/' + cineFilm(k).id + '.png'; }); }
  function bulbs(on) {
    clearInterval(bulbIv); bulbIv = null; var a = $('cineBulbA'), b = $('cineBulbB'), ph = 0;
    if (!on) { a.style.opacity = b.style.opacity = 0; return; }
    bulbIv = setInterval(function () { ph = 1 - ph; a.style.opacity = ph; b.style.opacity = 1 - ph; }, 900);
  }
  function curtains(open, ms) {
    var L = $('travL'), R = $('travR'), wl = CL.trav.travL[2] - CL.trav.travL[0], wr = CL.trav.travR[2] - CL.trav.travR[0];
    var e = ms ? 'transform ' + ms + 'ms cubic-bezier(0.45, 0, 0.25, 1)' : 'none'; L.style.transition = R.style.transition = e;
    L.style.transform = 'translate3d(' + (open ? -wl : 0) + 'px,0,0)'; R.style.transform = 'translate3d(' + (open ? wr : 0) + 'px,0,0)';
  }
  function cineReady(cb) {                         // the big layers are decoded before the theatre fades in (no stall mid-fade); never wait long
    var done = false, go = function () { if (!done) { done = true; cb(); } };
    setTimeout(go, 2500);
    try { Promise.all(['cineBack', 'cineFront', 'travL', 'travR'].map(function (id) { var im = $(id); return im.decode ? im.decode().catch(function () {}) : null; })).then(go); } catch (e) { go(); }
  }
  function openCinema() {
    if (cineBusy || panelOpen || mode !== 'home' || !CN || !CL || !LT) return;
    cineBusy = true; panelOpen = 'cinema'; clearTimeout(dwellTimer); cineBuild(); LOG('cinema open, tonight ' + FILMS[cineTonight()].id);
    var t0 = Date.now(); cineReady(function () { LOG('cinema layers ready +' + (Date.now() - t0) + 'ms'); if (panelOpen === 'cinema') cineEnter(); });
  }
  function cineEnter() {
    var t = cineTonight(); cineOrder = []; for (var i = 0; i < CN; i++) cineOrder.push(FILMS[(t + i) % CN]);
    cineW = -1; cineS = 1;                                                 // Also showing · Tonight · Family pick, the light on tonight's
    $('cineFront').style.display = '';
    for (var j = 0; j < 3; j++) { $('cc' + j).removeAttribute('src'); $('cl' + j).style.opacity = 0; $('cd' + j).style.opacity = 0.36; }
    cineCards(false); for (j = 0; j < 3; j++) $('cl' + j).style.opacity = 0;   // the picture light comes on once the curtains are open
    $('cineClip').style.display = 'block'; curtains(false, 0); cineBoard(true);
    var el = $('cine'); el.style.display = 'block'; void el.offsetWidth; el.style.opacity = 1;   // the closed theatre fades up over the street
    choirOff(); ambientOff(); sfx('assets/sfx-chime.wav'); bulbs(true);
    cineLater(function () { curtains(true, 1800); playSound('assets/sfx-sleighbells.mp3', 0.1, false); }, 700);   // ...the travellers draw into the wings
    cineLater(function () { cineFocus(); cinePreload(); }, 2300);
    cineLater(function () { cineBusy = false; }, 2000);
    cineLater(function () {                                                // off stage: drop the curtain layers and the front layer (the back image
      $('cineClip').style.display = 'none'; $('cineFront').style.display = 'none';   // already holds the same arch and ropes), and rest the street video
      try { bg.pause(); } catch (e) {} LOG('cinema open fps check');
    }, 2600);
  }
  function closeCinema(now) {
    cineTimers.forEach(clearTimeout); cineTimers = []; bulbs(false);
    var el = $('cine');
    var gone = function () { el.style.display = 'none'; panelOpen = null; cineBusy = false; cineClosing = false; };
    if (now) { el.style.transition = 'none'; el.style.opacity = 0; gone(); void el.offsetWidth; el.style.transition = ''; $('cineFront').style.display = ''; return; }
    cineBusy = cineClosing = true; LOG('cinema close');
    for (var j = 0; j < 3; j++) $('cl' + j).style.opacity = 0;
    $('cineFront').style.display = ''; $('cineClip').style.display = 'block'; void el.offsetWidth; curtains(false, 1000);   // the travellers close...
    try { if (mode === 'home' && !VIDEOS.homeImage) bg.play(); } catch (e) {}   // the street is moving again before it shows
    cineLater(function () { el.style.opacity = 0; }, 1050);                // ...and the street comes back
    cineLater(function () { gone(); if (mode === 'home') { setTimeout(choirFadeIn, 200); ambientSync(); armDwell(); } }, 1450);
  }
  function cineKey(k) {
    if (k === KEY.BACK || k === KEY.DOWN) { if (!cineClosing) closeCinema(false); return; }   // Back works even while the curtains are still parting
    if (cineBusy) return;
    if (k === KEY.LEFT || k === KEY.RIGHT) {
      var d = k === KEY.RIGHT ? 1 : -1, s = cineS + d;
      if (s < 0 || s > 2) cineW += d; else cineS = s;                    // past the end frame: the cards move along one
      cineCards(true); cineBoard(false); cinePreload();
    }
    if (k === KEY.ENTER) {
      var f = cineFilm(cineW + cineS), app = FAPPS[f.svc]; if (!app) return;
      if (installedId(app) === null) { notInstalled(app); return; }
      cineBusy = true; LOG('cinema: ' + f.id + ' on ' + f.svc); sfx('assets/sfx-chime.wav');
      cineSay('SEARCH FOR', f.title, 'ON ' + app.name.toUpperCase());   // recommendations only: the app opens, the marquee says what to look for
      cineLater(function () { fade(true, function () { launch(app); fade(false); cineBusy = false; }, true); }, 2000);
      cineLater(function () { if (panelOpen === 'cinema') cineBoard(false); }, 6000);   // still here (the app didn't open): back to the bill
    }
  }
  function cineSay(l1, title, l3) {               // the usher re-letters the marquee
    var cv = $('cineBoard'); if (!letterImg || !letterImg.complete) return;
    var g = cv.getContext('2d'), cx = cv.width / 2, t = title.toUpperCase(), maxw = CL.board[2] - CL.board[0] - 60;
    cv.style.opacity = 0; clearTimeout(cv.t);
    cv.t = setTimeout(function () { g.clearRect(0, 0, cv.width, cv.height); setLine(g, l1, 0, 0, cx); setLine(g, t, lineW(t, 1) <= maxw ? 1 : 2, 1, cx); setLine(g, l3, 0, 2, cx); cv.style.opacity = 1; }, 200);
  }
  /* from 6 pm the street's own CINEMA sign takes turns with tonight's film */
  var signStep = 0, signTimer = null;
  function cineSignTick() {
    var el = $('cineSign'), on = VIEW === 1 && CN && (new Date().getHours() >= 18 || HASH.sign);   // (#sign=1: dev, any hour)
    el.style.display = on ? 'block' : 'none';
    if (!on) { el.style.opacity = 0; clearInterval(signTimer); signTimer = null; return; }
    if (signTimer) return;
    signTimer = setInterval(function () {
      if (mode !== 'home' || panelOpen === 'cinema') return;
      signStep = (signStep + 1) % 3;
      if (signStep === 0) { el.style.opacity = 0; return; }              // the painted CINEMA shows through
      var f = FILMS[cineTonight()], txt = signStep === 1 ? 'TONIGHT · 8 PM' : (f.short || f.title).toUpperCase();
      var show = function () { el.textContent = txt; var px = 16; el.style.fontSize = px + 'px'; while (el.scrollWidth > 196 && px > 11) { px--; el.style.fontSize = px + 'px'; } el.style.opacity = 1; };
      if (el.style.opacity === '1') { el.style.opacity = 0; setTimeout(show, 720); } else show();
    }, 4500);
  }
  window.cineSignTick = cineSignTick; cineSignTick();
  setInterval(cineSignTick, 60000);
  if (HASH.cine) setTimeout(openCinema, 2500);                           // dev: open the Picture House straight away (#cine=1)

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
    pip.poke(); touched = true;
    if (exitOpen) { e.preventDefault(); exitKey(e.keyCode); return; }
    if (tkBusy) { e.preventDefault(); return; }                          // the ticket punch takes four seconds
    if (mode === 'scene') { e.preventDefault(); endScene(); return; }
    if (mode === 'nativity') { e.preventDefault(); endNativity(); return; }
    if (mode === 'pan' && e.keyCode !== KEY.BACK) { e.preventDefault(); return; }   // no steering while the street changes
    if (panelOpen === 'cinema') { e.preventDefault(); cineKey(e.keyCode); return; }
    if (panelOpen) {
      if (e.keyCode === KEY.BACK) { e.preventDefault(); closePanel(); }
      if (panelOpen === 'about' && e.keyCode === KEY.ENTER) { e.preventDefault(); closePanel(); window.XE_openSetup(); return; }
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
      case KEY.RIGHT: var nx = step(focus, 1); if (nx < 0) { var nv = nextView(1); if (nv) goView(nv, 0); } else { setFocus(nx); armDwell(); } break;
      case KEY.LEFT: var pv = step(focus, -1); if (pv < 0) { var lv = nextView(-1); if (lv) goView(lv, SHELVES[lv].length - 1); break; } setFocus(pv); armDwell(); break;
      case KEY.ENTER: act(); break;
      case KEY.UP: if (VIEW === 1 && SHELF[focus].key === 'netflix') { e.preventDefault(); openCinema(); } break;
      case KEY.RED: pip.snowball(splat); break;
      case KEY.BACK: e.preventDefault(); askExit(); break;   // Samsung's Return-key policy: home screen asks before leaving
    }
  });

  /* ---------- exit confirmation (required on the home screen; long-press Return still force-quits via the TV) ---------- */
  var exitOpen = false, exitYes = false;
  function exitRender() { $('exitYes').className = exitYes ? 'focus' : ''; $('exitNo').className = exitYes ? '' : 'focus'; }
  function askExit() { exitOpen = true; exitYes = false; exitRender(); $('exitAsk').className = ''; }
  function closeExit() { exitOpen = false; $('exitAsk').className = 'hidden'; }
  function exitKey(k) {
    if (k === KEY.LEFT || k === KEY.RIGHT) { exitYes = !exitYes; exitRender(); }
    else if (k === KEY.BACK) closeExit();
    else if (k === KEY.ENTER) { if (!exitYes) { closeExit(); return; } try { tizen.application.getCurrentApplication().exit(); } catch (err) { closeExit(); } }
  }

  /* ---------- widgets ---------- */
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  var DAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
  var MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  function tickWidgets() {
    var d = new Date(), h = window.XE_12 === false ? pad(d.getHours()) : (d.getHours() % 12 || 12);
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
  function setGlass() { $('wx').style.backgroundImage = 'url(assets/glass_v' + Math.min(VIEW, 2) + '_wx.png)';
    $('aq').style.backgroundImage = 'url(assets/glass_v' + Math.min(VIEW, 2) + '_aq.png)'; }
  window.setGlass = setGlass;
  var WMO = { 0: 'Clear', 1: 'Mostly clear', 2: 'Partly cloudy', 3: 'Cloudy', 45: 'Fog', 48: 'Freezing fog', 51: 'Light drizzle', 53: 'Drizzle', 55: 'Heavy drizzle',
    61: 'Light rain', 63: 'Rain', 65: 'Heavy rain', 71: 'Light snow', 73: 'Snow', 75: 'Heavy snow', 80: 'Showers', 81: 'Showers', 82: 'Heavy showers', 95: 'Thunderstorm', 96: 'Thunderstorm', 99: 'Thunderstorm' };
  var wxFrame = 0; setInterval(function () { if (mode !== 'home' || !WEATHER) return; wxFrame = (wxFrame + 1) % 48;
    $('wxIco').style.backgroundPosition = (-(wxFrame % 8) * 184) + 'px ' + (-Math.floor(wxFrame / 8) * 184) + 'px'; }, 83);
  function getJSON(url, cb) {                      // any failure (no network, server down, bad reply) just leaves the glass widgets hidden
    var x = new XMLHttpRequest(), fail = function () { netDown(false); };
    x.open('GET', url); x.timeout = 15000; x.onerror = x.ontimeout = fail;
    x.onload = function () { if (x.status !== 200) return fail(); try { cb(JSON.parse(x.responseText)); } catch (e) { fail(); } }; x.send(); }
  /* No internet: weather and air hide, everything else (street, carols, Aeris) runs from the package. Samsung asks for a notice. */
  var netWarned = false;
  function netDown(notice) { $('wx').style.display = $('aq').style.display = 'none';
    if (notice && !netWarned) { netWarned = true; toast('No internet connection – weather and air quality will return when the TV is back online.', 8000); } }
  function netUp() { if (!netWarned) return; netWarned = false; toast('Back online.', 3000); if (WEATHER) loadWeather(); }
  window.addEventListener('offline', function () { netDown(true); });
  window.addEventListener('online', netUp);
  document.addEventListener('visibilitychange', function () { if (!document.hidden && navigator.onLine === false) netDown(true); });
  function fmtTime(iso) { var t = iso.split('T')[1].split(':'), h = +t[0]; return window.XE_12 === false ? t[0] + ':' + t[1] : (h % 12 || 12) + ':' + t[1] + (h < 12 ? ' am' : ' pm'); }
  /* how tonight's air feels for each of them: [ring, Pip, Yuki, Pearl] per US-AQI band */
  var AIR = [[50, 'Good', '#5ee08a', ['#5ee08a', 'Perfect air'], ['#5ee08a', 'Window open'], ['#5ee08a', 'Long walk']],
             [100, 'Moderate', '#ffd36b', ['#5ee08a', 'Fine outside'], ['#ffd36b', 'Window shut'], ['#5ee08a', 'Normal walk']],
             [150, 'Sensitive', '#ff9f43', ['#ffd36b', 'Take it easy'], ['#ff9f43', 'Stay indoors'], ['#ffd36b', 'Short walk']],
             [200, 'Unhealthy', '#ff6b4a', ['#ff9f43', 'Limit outside'], ['#ff6b4a', 'Purifier on'], ['#ff9f43', 'Quick break']],
             [9999, 'Hazardous', '#d65cff', ['#ff6b4a', 'Stay indoors'], ['#d65cff', 'Purifier on'], ['#ff6b4a', 'Indoor play']]];
  function setPal(id, r) { var el = $(id); el.style.setProperty('--ring', r[0]); el.querySelector('.st').textContent = r[1]; }
  function loadWeather() {
    var q = 'latitude=' + WEATHER.lat + '&longitude=' + WEATHER.lon + '&timezone=auto';
    getJSON('https://api.open-meteo.com/v1/forecast?' + q + (window.XE_F ? '&temperature_unit=fahrenheit' : '') + '&current=temperature_2m,weather_code&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max,sunset&forecast_days=1', function (j) {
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
  if (WEATHER) { setGlass(); if (navigator.onLine === false) setTimeout(function () { netDown(true); }, 6000); else loadWeather();
    setInterval(function () { if (navigator.onLine !== false) loadWeather(); }, 30 * 60000); }

  /* ---------- main loop (keeps a running frame rate: the ticket moment waits for a calm street) ---------- */
  var frames = 0, t0 = Date.now(), FPS = 60;
  function loop() {
    frames++; var now = Date.now(); pip.tick(now);
    if (now - t0 >= 1000) { FPS = Math.round(frames * 1000 / (now - t0)); pip.draws = 0; frames = 0; t0 = now; }
    requestAnimationFrame(loop);
  }

  /* ---------- start: opening scene, then home ---------- */
  setFocus(nearest(HASH.f ? parseInt(HASH.f, 10) || 0 : 0, 1));
  if (HASH.from) { pip.reset(); pip.tile = focus; pip.place(tileScreenX(focus), false); }   // already standing at this shop: no run across the street
  if (HASH.from) { document.body.className = HASH.from === '1' ? 'panInR' : 'panInL'; setTimeout(function () { document.body.className = ''; }, 60); }
  requestAnimationFrame(loop);
  /* start straight in the village (the TV's player needs a moment after launch before it accepts a video) */
  setTimeout(playHome, 800);
  /* decode every voice line and effect up front (no first-play lag), the long choir last */
  function preloadAudio() {
  ['vo-hello', 'vo-q1', 'vo-q2', 'vo-q3', 'vo-q4', 'vo-q5'].forEach(function (n) { loadBuf('assets/' + n + '.mp3', function () {}); });
    ['sfx-chime.wav', 'sfx-splat.wav'].forEach(function (n) { loadBuf('assets/' + n, function () {}); });
    setTimeout(function () { if (!panelOpen) cineBuild(); }, 20000);   // the Picture House's layers decode quietly, long after start-up
  }
  /* ---------- The North Pole Express ticket: one star punched a day from 19 Nov to Christmas Eve, BELIEVE lights up letter by letter ---------- */
  var TK = window.TK_LAYOUT, tkBusy = false, tkImg = {};
  var TK_START = new Date(2026, 10, 19).getTime(), TK_DAYS = 36;
  function tkToday() { var d = new Date(); d.setHours(0, 0, 0, 0); return Math.max(0, Math.min(TK_DAYS, Math.floor((d.getTime() - TK_START) / 864e5 + 0.5) + 1)); }
  function tkGet() { try { return Math.min(TK_DAYS, parseInt(localStorage.getItem('tkPunched') || '0', 10) || 0); } catch (e) { return 0; } }
  function tkSet(n) { try { localStorage.setItem('tkPunched', String(n)); } catch (e) {} }
  function tkSeason() { var d = new Date(); return d.getTime() >= TK_START && d < new Date(2027, 0, 7); }
  function tkLoad(cb) {
    var names = ['ticket', 'lit', 'holes'], left = names.length;
    names.forEach(function (n) { if (tkImg[n]) { if (--left === 0) cb(); return; } var im = new Image(); im.onload = im.onerror = function () { if (--left === 0) cb(); }; im.src = 'assets/tk/' + n + (n === 'ticket' ? '.png' : '.jpg'); tkImg[n] = im; });
  }
  function tkLetterBox(i) {                       // each lit letter is copied up to half-way to its neighbours, so its glow comes with it
    var c = TK.letters[i], l = i ? (c[0] - TK.letters[i - 1][0]) / 2 : 56, r = i < 6 ? (TK.letters[i + 1][0] - c[0]) / 2 : 56;
    return [c[0] - l, c[1] - 80, l + r, 160];
  }
  function tkDraw(cv, n, s, ox, oy) {             // n stars punched, drawn at scale s
    var c = cv.getContext('2d'); c.setTransform(1, 0, 0, 1, 0, 0); c.clearRect(0, 0, cv.width, cv.height); c.setTransform(s, 0, 0, s, ox, oy);
    try { c.imageSmoothingQuality = 'high'; } catch (e) {}
    c.drawImage(tkImg.ticket, 0, 0);
    for (var i = 0; i < 7; i++) if (TK.days[i] <= n) { var b = tkLetterBox(i); c.drawImage(tkImg.lit, b[0], b[1], b[2], b[3], b[0], b[1], b[2], b[3]); }
    for (var k = 0; k < n; k++) { var h = TK.holes[k]; c.drawImage(tkImg.holes, h[0] - 22, h[1] - 22, 44, 44, h[0] - 22, h[1] - 22, 44, 44); }
  }
  function tkBoard(load) {                          // the ticket pinned on Aeris's stand (street 1 only)
    if (HOLLY) hollyShow();                          // (HOLLY is set up further down; the first shelf build runs before it)
    var on = VIEW === 1 && tkSeason(); $('tkStand').style.display = $('tkBoard').style.display = on ? 'block' : 'none';
    if (on && (load || tkImg.ticket)) tkLoad(function () { tkDraw($('tkBoard'), tkGet(), 0.25, -32 * 0.25, -30 * 0.25); });
  }
  function tkClack() {                            // brass punch: click-clack and a little ring
    var a = ac(); if (!a) return; var t = a.currentTime;
    [[0, 1700, 0.9], [0.085, 2700, 0.55]].forEach(function (k) {
      var len = Math.floor(a.sampleRate * 0.05), buf = a.createBuffer(1, len, a.sampleRate), d = buf.getChannelData(0);
      for (var i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / len, 6);
      var src = a.createBufferSource(), f = a.createBiquadFilter(), g = a.createGain(); src.buffer = buf; f.type = 'bandpass'; f.frequency.value = k[1]; f.Q.value = 1.4; g.gain.value = k[2];
      src.connect(f); f.connect(g); g.connect(a.destination); src.start(t + k[0]);
    });
    var o = a.createOscillator(), og = a.createGain(); o.frequency.value = 3150; og.gain.setValueAtTime(0.0001, t); og.gain.setValueAtTime(0.05, t + 0.09); og.gain.exponentialRampToValueAtTime(0.0001, t + 0.6);
    o.connect(og); og.connect(a.destination); o.start(t + 0.09); o.stop(t + 0.65);
  }
  function tkSpark() {                            // a puff of elf magic over Aeris's head: the cap changes underneath it
    var sp = $('tkSpark'); sp.style.transition = 'none'; sp.style.display = 'block'; sp.style.opacity = 1;
    sp.style.transform = 'translate3d(' + (pip.x + 104) + 'px,' + (pip.baseY + 30) + 'px,0) scale(0.3)'; void sp.offsetWidth;
    sp.style.transition = 'transform 650ms ease-out, opacity 650ms ease-in'; sp.style.opacity = 0; sp.style.transform = 'translate3d(' + (pip.x + 104) + 'px,' + (pip.baseY + 30) + 'px,0) scale(1.6)';
    playSound('assets/sfx-sleighbells.mp3', 0.15, false); setTimeout(function () { sp.style.display = 'none'; }, 700);
  }
  function tkMoment() {
    var n0 = tkGet(), n1 = tkToday(); if (tkBusy || n1 <= n0) return; tkBusy = true; mode = 'ticket'; LOG('ticket: punching day ' + n1);
    var cv = $('tkBig'), cl = $('tkClose'), pu = $('tkPunch'), ch = $('tkChad'), h = TK.holes[n1 - 1], BX = 400, BY = 270;
    var px = BX + h[0] - TK.die[0], py = BY + h[1] - TK.die[1], letter = TK.days.indexOf(n1);
    var finish = function () {
      cl.className = ''; cl.style.opacity = 0; if (!document.hidden) tkSet(n1); tkBoard();   // not seen (app sent to the background mid-punch): it plays again next launch
      setTimeout(function () { cl.style.display = 'none'; mode = 'home'; tkBusy = false; hollyRun('assets/holly-ticket.png', 27, 47, false, null, hollyIdle); LOG('ticket: done'); }, 460);   // Holly lowers the ticket and goes back to her idle
    };
    var closeUp = function () {
      tkDraw(cv, n1 - 1, 1, 0, 0); $('tkDayN').textContent = n1;
      pu.src = 'assets/tk/punch_open.png'; pu.style.transition = 'none'; pu.style.transform = 'translate3d(' + px + 'px,' + (py + 640) + 'px,0)';
      cl.style.display = 'block'; void cl.offsetWidth; cl.style.opacity = 1; cl.className = 'on';
      setTimeout(function () { pu.style.transition = 'transform 520ms cubic-bezier(0.2, 0.8, 0.3, 1)'; pu.style.transform = 'translate3d(' + px + 'px,' + py + 'px,0)'; }, 750);
      setTimeout(function () {                                              // squeeze: the star is cut
        pu.src = 'assets/tk/punch_shut.png'; pu.style.transition = 'transform 90ms ease-in'; pu.style.transform = 'translate3d(' + px + 'px,' + py + 'px,0) scale(0.975)'; tkClack();
        tkDraw(cv, n1, 1, 0, 0);
        var dx = 40 + Math.random() * 60; ch.style.transition = 'none'; ch.style.opacity = 1; ch.style.transform = 'translate3d(' + (BX + h[0]) + 'px,' + (BY + h[1]) + 'px,0) rotate(0deg)'; void ch.offsetWidth;
        ch.style.transition = 'transform 1300ms cubic-bezier(0.4, 0, 0.9, 0.6), opacity 1300ms ease-in'; ch.style.opacity = 0;
        ch.style.transform = 'translate3d(' + (BX + h[0] + dx) + 'px,' + (BY + h[1] + 330) + 'px,0) rotate(400deg)';
      }, 1450);
      setTimeout(function () { pu.src = 'assets/tk/punch_open.png'; pu.style.transition = 'transform 160ms ease-out'; pu.style.transform = 'translate3d(' + px + 'px,' + py + 'px,0)'; }, 1650);
      setTimeout(function () { pu.style.transition = 'transform 520ms cubic-bezier(0.6, 0, 0.8, 0.4)'; pu.style.transform = 'translate3d(' + px + 'px,' + (py + 640) + 'px,0)'; }, 2200);
      if (letter >= 0) setTimeout(function () { sfx('assets/sfx-chime.wav'); LOG('ticket: letter ' + 'BELIEVE'[letter] + ' lit'); }, 2300);
      setTimeout(finish, letter >= 0 ? 4300 : 3600);
    };
    ['punch_open', 'punch_shut', 'star_chad'].forEach(function (n) { var im = new Image(); im.src = 'assets/tk/' + n + '.png'; if (im.decode) im.decode().catch(function () {}); tkImg[n] = im; });   // decoded before they're needed
    tkLoad(function () {
      hollyLoad('assets/holly-ticket.png', function () {
        if (mode !== 'ticket') return; var fired = false, go = function () { if (!fired) { fired = true; closeUp(); } };
        hollyRun('assets/holly-ticket.png', 0, 26, false, null, go); setTimeout(go, 2600);   // she raises the ticket and holds it at frame 26 while the punch runs
      });
    });
  }
  /* ---------- Holly, the elf ticket master: stands by the stand, breathing; does the daily punch herself ---------- */
  var HOLLY = { iv: null, lastKey: Date.now() };
  document.addEventListener('keydown', function () { HOLLY.lastKey = Date.now(); }, true);   // the punch waits until the remote has been still for 5 s
  function hollyStop() { clearInterval(HOLLY.iv); HOLLY.iv = null; clearTimeout(HOLLY.rest); }
  function hollyRun(src, from, to, loop, onFrame, done, every) {        // frames from..to of an 8x6 sheet of 204x306; every=2: 12 fps (her idle)
    var el = $('holly'), f = from, st = every || 1; hollyStop(); el.style.backgroundImage = 'url(' + src + ')';
    var step = function () {
      if (document.hidden || (mode !== 'home' && mode !== 'ticket')) return;      // no painting under the cinema, scenes or another app
      el.style.backgroundPosition = (-(f % 8) * 204) + 'px ' + (-Math.floor(f / 8) * 306) + 'px'; if (onFrame) onFrame(f);
      if (f + st > to) { if (loop) f = from; else { hollyStop(); if (done) done(); } } else f += st;
    };
    HOLLY.iv = setInterval(step, 42 * st); step();
  }
  function hollyIdle() {                                                 // one breath-and-blink (2 s), then a still pause: far less painting for the TV
    clearTimeout(HOLLY.rest); if (VIEW === 1) hollyRun('assets/holly-idle.png', 0, 47, false, null, function () { HOLLY.rest = setTimeout(function () { if (!HOLLY.iv && !tkBusy) hollyIdle(); }, 5000 + Math.random() * 4000); }, 2);
  }
  function hollyShow() {                                                 // street 1 only; called whenever the street side changes
    var on = VIEW === 1; $('holly').style.display = $('hollysh').style.display = on ? 'block' : 'none';
    if (!on) hollyStop(); else if (!HOLLY.iv && !tkBusy && HOLLY['assets/holly-idle.png'] && HOLLY.idleOk) hollyIdle();
  }
  function hollyLoad(src, cb) { var im = new Image(); im.onload = function () { if (im.decode) im.decode().then(cb, cb); else cb(); }; im.onerror = function () { LOG('holly sheet missing ' + src); }; im.src = src; HOLLY[src] = im; }
  hollyShow(); setTimeout(function () { hollyLoad('assets/holly-idle.png', function () { HOLLY.idleOk = true; hollyShow(); }); }, HASH.from ? 4000 : 22000);   // a still of her at once, the breathing loop after start-up
  function fpsNow() { return FPS || 60; }   // the main loop's running frame rate
  var tkCalm = 0, TK_TRIES = 240;                 // 1.5 s apart: keeps looking for a quiet moment for 6 min
  function tkWatch(tries) {                       // once a day, when the street is calm and Aeris is at his stand
    if (!tkSeason() || tkGet() >= tkToday() || tries <= 0) return;
    // the TV's frame rate swings 7-54 fps even on a quiet street, so "calm" is two readings over 30 in a row, and after ~20 s of trying it no longer waits for one
    tkCalm = fpsNow() > 30 ? tkCalm + 1 : 0;
    if (mode === 'home' && VIEW === 1 && !panelOpen && !music && Date.now() - HOLLY.lastKey > 5000 && !window.onVillage && !document.hidden && (tkCalm >= 2 || tries <= TK_TRIES - 14)) { tkMoment(); return; }   // after the street's own start-up moves
    setTimeout(function () { tkWatch(tries - 1); }, 1500);
  }
  if (HASH.tk === 'reset') tkSet(Math.max(0, tkToday() - 1));
  $('tkStand').style.display = VIEW === 1 && tkSeason() ? 'block' : 'none'; setTimeout(function () { tkBoard(true); }, HASH.from ? 6000 : 22000);   // the stand at once, the ticket images after start-up
  if (window.TK_TEST) tkSet(Math.max(0, tkToday() - 1));                // development: replay today's punch on every launch
  setTimeout(function () { afterSplash(function () { setTimeout(function () { tkWatch(TK_TRIES); }, HASH.from ? 8000 : 24000); }); }, 0);   // once the street has settled (the TV is busy for ~20 s after launch)

  /* ---------- Santa's rooftop journey: about every 4-5 minutes, slow and cinematic, behind the app houses ---------- */
  var SANTA_ROOFS = { 1: [[672, 458], [1272, 500]], 2: [[672, 456], [1472, 472]] };   // visible back-row rooftops, clear of the widgets
  var santaBusy = false;
  /* Paint the near scenery (houses, lamps, garlands) into one still layer, but only inside the boxes Santa's flight sweeps
     through, so the rest of the street keeps its twinkle and falling snow. (A clipped window sliding with him painted black on the TV.) */
  function occlude(cv, img, roofs) {
    var c = cv.getContext('2d'), a = roofs[0], b = roofs[1], M = 45, T = 130, top = function (y) { return y - 13 - T; };
    var apex = Math.min(a[1], b[1]) - 72 - 80 - Math.abs(b[0] - a[0]) * 0.05;
    var boxes = [[-300, top(a[1] - 225), a[0] - 45 + 242, top(a[1] - 68) + 89],            // run-in to the first roof
                 [a[0] - 45, top(apex), b[0] - 45 + 242, top(Math.max(a[1], b[1]) - 68) + 89],   // the hop
                 [b[0] - 45, top(-170), 1920, top(b[1] - 68) + 89]];                       // take-off
    c.clearRect(0, 0, 1920, 550); c.globalCompositeOperation = 'source-over'; c.drawImage(img, 0, 0);
    c.globalCompositeOperation = 'destination-in'; c.beginPath();
    boxes.forEach(function (r) { c.rect(r[0] - M, r[1] - M, r[2] - r[0] + 2 * M, r[3] - r[1] + 2 * M); });
    c.fillStyle = '#000'; c.fill(); c.globalCompositeOperation = 'source-over';
  }
  function santaFly() {
    if (!window.SANTA_ON || santaBusy || mode !== 'home' || !splashOver || music || panelOpen === 'cinema') return; santaBusy = true;
    var v = VIEW, X = $('santaX'), Y = $('santaY'), S = $('santa'), O = $('occC'), P = $('santaPuff'), f = 0, gait = 90, roofs = SANTA_ROOFS[v], timers = [], spr, img = new Image();
    if (!roofs) { santaBusy = false; return; }                             // no sleigh over the side streets
    function later(fn, ms) { timers.push(setTimeout(fn, ms)); }
    function setX(x, ms, e) { var t = ms ? 'transform ' + ms + 'ms ' + e : 'none'; X.style.transition = t;
      X.style.transform = 'translate3d(' + x + 'px,0,0)'; }
    function setY(y, ms, e) { Y.style.transition = ms ? 'transform ' + ms + 'ms ' + e : 'none'; Y.style.transform = 'translate3d(0,' + y + 'px,0)'; }
    function tilt(d) { S.style.transform = 'rotate(' + d + 'deg)'; }
    function gallop() { clearTimeout(spr); if (gait) { f = (f + 1) % 16; S.style.backgroundPosition = (-(f % 4) * 242) + 'px ' + (-Math.floor(f / 4) * 89) + 'px'; } spr = setTimeout(gallop, gait || 200); }
    function end() { timers.forEach(clearTimeout); clearTimeout(spr); clearInterval(guard); X.style.display = Y.style.display = P.style.display = 'none'; O.style.opacity = 0; setTimeout(function () { if (!santaBusy) O.style.display = 'none'; }, 550); santaBusy = false; }
    var guard = setInterval(function () { if (mode !== 'home' || VIEW !== v || music || panelOpen === 'cinema') end(); }, 300);
    function puff(x, y) { P.style.transition = 'none'; P.style.opacity = 0.9; P.style.transform = 'translate3d(' + (x - 5) + 'px,' + (y - 10) + 'px,0) scale(0.5)'; P.style.display = 'block'; void P.offsetWidth;
      P.style.transition = 'transform 900ms ease-out, opacity 900ms ease-out'; P.style.opacity = 0; P.style.transform = 'translate3d(' + (x - 5) + 'px,' + (y - 26) + 'px,0) scale(1.7)'; }
    function land(i) {                                                     // settle on the roof: gallop slows, a puff of snow, bells swell
      var r = roofs[i]; gait = 190; tilt(0); puff(r[0] - 45, r[1]); playSound('assets/sfx-sleighbells.mp3', 0.2, false);
      later(function () { gait = 0; }, 350);
      later(function () { if (i + 1 < roofs.length) hop(i); else leave(i); }, 1000);
    }
    function hop(i) {                                                      // one long graceful arc to the next roof
      var a = roofs[i], b = roofs[i + 1], ms = 3000 + Math.abs(b[0] - a[0]) * 3.2, apex = Math.min(a[1], b[1]) - 72 - 80 - Math.abs(b[0] - a[0]) * 0.05; gait = 110; tilt(-9);
      setX(b[0] - 45, ms, 'cubic-bezier(0.42, 0.05, 0.58, 0.95)'); setY(apex, ms * 0.46, 'cubic-bezier(0.2, 0.75, 0.4, 1)');
      later(function () { tilt(7); setY(b[1] - 68, ms * 0.54, 'cubic-bezier(0.55, 0, 0.8, 0.45)'); }, ms * 0.46); later(function () { land(i + 1); }, ms);
    }
    function leave(i) { gait = 90; tilt(-12); setX(2160, 6000, 'cubic-bezier(0.5, 0, 0.9, 0.55)'); setY(-170, 6000, 'cubic-bezier(0.3, 0.1, 0.75, 0.75)'); later(end, 6050); }
    img.onerror = end;
    img.onload = function () {
      if (mode !== 'home' || VIEW !== v) return end();
      occlude(O, img, roofs); var a = roofs[0]; setX(-280, 0); setY(a[1] - 225, 0); tilt(-2); X.style.display = Y.style.display = O.style.display = 'block'; void X.offsetWidth; O.style.opacity = 1;
      gallop(); playSound('assets/sfx-sleighbells.mp3', 0.1, false);
      setX(a[0] - 45, 7000, 'cubic-bezier(0.22, 0.55, 0.35, 1)'); setY(a[1] - 68, 7000, 'cubic-bezier(0.5, 0, 0.45, 1)'); later(function () { tilt(4); }, 5000); later(function () { land(0); }, 7000);
    };
    img.src = 'assets/occ_v' + v + '.png';
  }
  setTimeout(function santaLoop() { santaFly(); setTimeout(santaLoop, 240000 + Math.random() * 60000); }, 45000);

  /* ---------- opening splash: 33-frame sprite (frost wiped away, Pip waves) at 12 fps, title, dissolve ---------- */
  var splashWait = [], splashOver = false;
  function afterSplash(fn) { if (splashOver) fn(); else splashWait.push(fn); }
  function endSplash() {
    if (splashOver) return; splashOver = true; var sp = $('splash'); sp.className = 'gone'; LOG('splash end');
    document.documentElement.style.background = '#05080f url(' + window.STILL + ') 0 0/1920px 1080px no-repeat';
    setTimeout(function () { sp.style.display = 'none'; }, 850);
    setTimeout(function () { var w = splashWait; splashWait = []; for (var i = 0; i < w.length; i++) w[i](); }, 500);
  }
  (function () {
    var sp = $('splash'), tile = $('splashTile');
    if (HASH.from) { sp.style.display = 'none'; splashOver = true; return; }
    var img = new Image(), started = false, shown = false;
    window.splashTry = function () { if (shown && window.villageUp) setTimeout(endSplash, 250); };   // the splash lifts straight onto the moving street, never onto a still
    setTimeout(endSplash, 9500);                                        // but never longer than this
    img.onload = function () {
      started = true; LOG('splash img loaded'); var f = 0;
      var iv = setInterval(function () {
        f++; if (f > 32) { clearInterval(iv); return; }
        tile.style.backgroundPosition = (-(f % 6) * 420) + 'px ' + (-Math.floor(f / 6) * 420) + 'px';
        if (f === 20) $('splashTitle').className = 'on';
      }, 83);
      setTimeout(function () { shown = true; window.splashTry(); }, 4200);
    };
    img.onerror = endSplash; img.src = 'assets/splash.jpg';
    setTimeout(function () { if (!started) endSplash(); }, 6000);      // never hold the street hostage
    LOG('splash img requested');
    document.addEventListener('keydown', function sk() { document.removeEventListener('keydown', sk, true); endSplash(); }, true);
  })();
  loadBuf('assets/vo-hello.mp3', function () {});              // tiny: decoded while the video is still opening
  window.onVillage = function () { setTimeout(preloadAudio, 12000); if (HASH.from) { pip.sitDown(); armDwell(); } else { var went = false, enter = function () { if (went) return; went = true; afterSplash(function () { pip.welcome(function () { say('hello'); }); }); };
    loadBuf('assets/vo-hello.mp3', enter); setTimeout(enter, 2500); } };   // hello is decoded before Pip runs in, so it lands exactly on his wave   // Pip enters once the street is on screen; "hello" lands on his wave
  setTimeout(function () { if (window.onVillage) { var go = window.onVillage; window.onVillage = null; go(); } }, 9000);   // never wait forever
  if (HASH.from) pip.sitDown();                                  // after a pan Pip is already standing there as the street slides in
  setTimeout(choirStart, HASH.from ? 300 : 600);                 // a 20 s opening of the choir (plain WAV, no decode wait) starts with the splash
  status('ready');
})();
