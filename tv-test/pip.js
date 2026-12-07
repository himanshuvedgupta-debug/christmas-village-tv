/* Pip choreography for the TV: plays pre-rendered 3D sprite sheets and moves Pip between shelf tiles.
   Plain ES5 for Tizen 5.5. Sheets are 8 columns of 300x450 frames. */
(function () {
  'use strict';

  var COLS = 8, FW = 204, FH = 306, FPS = 24, FEET = 278;   // FEET: sole line inside a frame   // sheets pre-scaled to 68% (no live scaling on the TV)
  var SHEETS = {
    idle:     { src: 'assets/pip-idle.png',     frames: 48 },
    wave:     { src: 'assets/pip-wave.png',     frames: 48 },
    run:      { src: 'assets/pip-run.png',      frames: 24 },
    sit:      { src: 'assets/pip-sit.png',      frames: 24 },
    sitloop:  { src: 'assets/pip-sitloop.png',  frames: 48 },
    present:  { src: 'assets/pip-present.png',  frames: 48 },
    doze:     { src: 'assets/pip-doze.png',     frames: 48 },
    snowball: { src: 'assets/pip-snowball.png', frames: 48 },
    skid:     { src: 'assets/pip-skid.png',     frames: 18, optional: true },
    ask:      { src: 'assets/pip-ask.png',      frames: 48, optional: true },
    ticket:   { src: 'assets/pip-ticket.png',   frames: 48, optional: true }
  };
  /* Preload in two waves so the TV doesn't decode every sheet at once on startup. */
  /* pre-decode the moves Aeris uses in the first minutes (during the splash) so switching anims never stalls the TV; keep refs so they stay decoded */
  window._pipKeep = [];
  ['run', 'skid', 'wave', 'idle', 'ask'].forEach(function (k, i) { setTimeout(function () { var im = new Image(); im.src = SHEETS[k].src; window._pipKeep.push(im); SHEETS[k].img = im;
    if (im.decode) im.decode().catch(function () {}); }, 200 + i * 450); });
  setTimeout(function () { ['sit', 'sitloop'].forEach(function (k) { var im = sheetImg(SHEETS[k]); window._pipKeep.push(im); if (im.decode) im.decode().catch(function () {}); }); }, 20000);
  setTimeout(function () { ['present', 'doze', 'snowball'].forEach(function (k) { sheetImg(SHEETS[k]); }); }, 4000);
  ['skid', 'ask'].forEach(function (k) { var im = new Image(); im.onload = function () { SHEETS[k].ok = true; }; im.src = SHEETS[k].src; });   // R4 moves: used only once their sheets exist

  function Pip(el, tileX, baseY, log) {
    this.el = el; this.tileX = tileX; this.baseY = baseY; this.log = log || function () {};
    this.anim = null; this.frame = 0; this.dir = 1; this.loop = false; this.reverse = false; this.done = null;
    this.events = {}; this.last = 0; this.draws = 0; this.tile = 0; this.state = 'idle'; this.lastInput = Date.now();
    this.flip = false; this.x = tileX(0); this.sh = document.getElementById('pipsh');
    this.place(this.x, false);
  }

  Pip.prototype.has = function (name) { return !SHEETS[name].optional || SHEETS[name].ok; };
  /* Switching sheets: the TV can drop a decoded sheet from memory, and showing it again then paints an empty frame (the flicker).
     So the new sheet is decoded first; the current move keeps playing until it is ready (never longer than 400 ms). */
  function sheetImg(s) { if (!s.img) { s.img = new Image(); s.img.src = s.src; } return s.img; }
  Pip.prototype.play = function (name, opts) {
    var self = this, s = SHEETS[name], tok = this.playTok = (this.playTok || 0) + 1, img = sheetImg(s), fired = false;
    this.next = name;
    var commit = function () {
      if (fired || tok !== self.playTok) return; fired = true; clearTimeout(guard);
      opts = opts || {};
      self.anim = name; self.next = null; self.loop = !!opts.loop; self.reverse = !!opts.reverse; self.done = opts.done || null; self.fps = opts.fps || FPS;
      self.events = opts.events || {};
      self.frame = self.reverse ? s.frames - 1 : 0; self.last = 0;
      if (self.sheet !== s.src) { self.el.style.backgroundImage = 'url(' + s.src + ')'; self.sheet = s.src; }
      self.draw();
    };
    var guard = setTimeout(commit, 400);
    if (this.sheet === s.src || !img.decode) { commit(); return; }
    img.decode().then(commit, commit);
  };

  Pip.prototype.draw = function () {
    var f = this.frame;
    this.el.style.backgroundPosition = (-(f % COLS) * FW) + 'px ' + (-Math.floor(f / COLS) * FH) + 'px';
  };

  Pip.prototype.place = function (x, animate, ms, ease) {
    if (animate && this.shownFlip !== undefined && this.shownFlip !== !!this.flip) {   // turn round instantly: a mirror must never be animated (it squeezes him flat)
      var mt = /matrix\(([^)]+)\)/.exec(getComputedStyle(this.el).transform), cx = mt ? parseFloat(mt[1].split(',')[4]) : this.x;
      this.el.style.transition = 'none'; this.el.style.transform = 'translate3d(' + cx + 'px,' + this.baseY + 'px,0)' + (this.flip ? ' scaleX(-1)' : ''); void this.el.offsetWidth;
    }
    this.shownFlip = !!this.flip;
    this.el.style.transition = animate ? 'transform ' + (ms || 600) + 'ms ' + (ease || 'linear') : 'none';
    this.el.style.transform = 'translate3d(' + x + 'px,' + this.baseY + 'px,0)' + (this.flip ? ' scaleX(-1)' : '');
    if (this.sh) { this.sh.style.transition = this.el.style.transition; this.sh.style.transform = 'translate3d(' + (x + 32) + "px," + (this.baseY + FEET - 13) + 'px,0)'; }
    this.x = x;
  };

  Pip.prototype.tick = function (now) {
    var step = 1000 / (this.fps || FPS);
    if (!this.anim || this.next || now - this.last < step) return;      // hold the current frame while the next sheet decodes
    this.last = (now - this.last > 250) ? now : this.last + step;
    var n = SHEETS[this.anim].frames;
    this.frame += this.reverse ? -1 : 1;
    if (this.events[this.frame]) { var ev = this.events[this.frame]; delete this.events[this.frame]; ev(); }
    if (this.frame >= n || this.frame < 0) {
      if (this.loop) { this.frame = this.reverse ? n - 1 : 0; }
      else { this.frame = this.reverse ? 0 : n - 1; var cb = this.done; this.done = null; if (cb) { cb(); return; } }
    }
    this.draw(); this.draws++;
  };

  /* Drop whatever Pip was in the middle of (street change, return from a scene): no late skid, no mirrored stand. */
  Pip.prototype.reset = function () {
    this.gen = (this.gen || 0) + 1; clearTimeout(this.arriveTimer); clearTimeout(this.greetTimer);
    this.flip = false; this.state = 'busy'; this.play('idle', { loop: true }); this.place(this.x, false);
  };

  /* --- choreography --- */
  Pip.prototype.sitDown = function () {
    // Pip stands in the snow at the shop door (no sitting on blocks in the open street)
    var self = this; this.state = 'seated'; this.play('idle', { loop: true });
    if (this.shownFlip !== !!this.flip) this.place(this.x, false);                     // face the viewer again without any in-between frames
    clearTimeout(this.greetTimer);
    this.greetTimer = setTimeout(function () {
      if (self.state === 'seated' && Date.now() - self.lastInput > 8000) { self.state = 'busy'; self.play('wave', { done: function () { self.sitDown(); } }); }
      else self.sitDown();
    }, 16000 + Math.random() * 12000);
  };
  Pip.prototype.standUp = function (then, fast) {
    var self = this; this.state = 'busy';
    if (this.anim === 'sitloop' || this.anim === 'doze' || this.anim === 'sit') this.play('sit', { reverse: true, done: then, fps: fast ? 60 : FPS });
    else then();
  };
  Pip.prototype.welcome = function (onWave) {
    var self = this, target = this.x, gen = this.gen;
    var wave = function () { self.flip = false; self.play('wave', { done: function () { self.sitDown(); } }); if (onWave) onWave(); };
    if (!this.has('skid')) { wave(); return; }
    this.state = 'busy'; this.place(-230, false); this.flip = false; this.play('run', { loop: true });   // runs in from the left edge, carried into a skid
    var runMs = Math.max(600, (target - 70 + 230) * 3.0);
    setTimeout(function () { if (self.gen === gen) self.place(target - 70, true, runMs, 'cubic-bezier(0.3, 0, 0.8, 0.7)'); }, 50);
    setTimeout(function () { if (self.gen !== gen) return; self.play('skid', { fps: 40, done: wave }); self.place(target, true, 420, 'cubic-bezier(0.1, 0.7, 0.3, 1)'); }, 50 + runMs);
  };
  Pip.prototype.ask = function () {            // turns to camera, hand to chin, one brow up
    var self = this;
    if (!this.has('ask') || this.state !== 'seated') return;
    this.state = 'busy'; this.play('ask', { done: function () { self.sitDown(); } });
  };
  /* Move to tile i. dir = -1/1 is the key pressed; scrolled = the shelf slid under Pip this time. */
  Pip.prototype.goTo = function (i, dir, scrolled) {
    var self = this, gen = this.gen; this.lastInput = Date.now();
    var target = this.tileX(i); this.tile = i;
    var dist = Math.abs(target - this.x);
    if (dist < 2 && !scrolled) return;
    clearTimeout(self.arriveTimer);
    var go = function () {
      self.state = 'busy';
      var dirx = dist >= 2 ? (target > self.x ? 1 : -1) : dir;
      self.flip = dirx < 0;                                  // run frames face right; mirror when heading left
      self.play('run', { loop: true });
      if (dist < 2) { self.arriveTimer = setTimeout(function () { if (self.tile === i) { self.play('skid', { fps: 40, done: function () { self.flip = false; self.sitDown(); } }); } }, 300); return; }
      // feet grip the snow: travel speed matches the run stride (~0.33 px/ms). Ease in from standing, then the last
      // SKID px are covered while he plants his front foot and slows (skid + ease-out), so momentum carries him in.
      var SKID = Math.min(70, dist * 0.3), runPx = dist - SKID;
      var ms = Math.max(420, Math.min(2200, runPx * 3.0));
      self.place(target - dirx * SKID, true, ms, 'cubic-bezier(0.45, 0, 0.85, 0.6)');
      self.arriveTimer = setTimeout(function () {
        if (self.tile !== i) return;                         // a newer move took over
        if (self.has('skid')) self.play('skid', { fps: 40, done: function () { self.flip = false; self.sitDown(); } });
        self.place(target, true, 420, 'cubic-bezier(0.1, 0.7, 0.3, 1)');
        if (!self.has('skid')) setTimeout(function () { if (self.gen === gen) { self.flip = false; self.sitDown(); } }, 420);
      }, ms);
    };
    if (this.anim === 'run' || this.next === 'run') go(); else this.standUp(go, true);
  };
  Pip.prototype.present = function (then) {
    var self = this; this.lastInput = Date.now();
    this.standUp(function () { self.play('present', { done: function () { if (then) then(); self.sitDown(); } }); });
  };
  /* North Pole Express: Aeris (in his conductor's cap) holds out the golden ticket; onHold fires when it's up. He keeps holding it until sitDown(). */
  Pip.prototype.ticket = function (onHold) {
    var self = this; this.lastInput = Date.now(); clearTimeout(this.greetTimer); clearTimeout(this.arriveTimer);
    this.standUp(function () { self.state = 'busy'; self.flip = false; self.place(self.x, false); self.play('ticket', { events: { 26: onHold } }); });
  };
  Pip.prototype.loadTicket = function (cb) { var s = SHEETS.ticket, im = sheetImg(s); var ok = function () { s.ok = true; cb(true); };
    if (im.complete && im.naturalWidth) ok(); else { im.onload = ok; im.onerror = function () { cb(false); }; } };
  Pip.prototype.snowball = function (onSplat) {
    var self = this; this.lastInput = Date.now();
    this.standUp(function () { self.play('snowball', { events: { 30: onSplat }, done: function () { self.sitDown(); } }); });
  };
  Pip.prototype.poke = function () {
    this.lastInput = Date.now();

  };

  window.Pip = Pip;
})();
