/* Runs in the background while another app is open. The TV's own local app-status API says whether that app is on screen;
   when it leaves the screen, Christmas Express is brought back and this service ends. It talks only to the TV itself
   (plus the developer log while we are still refining). */
var http = require('http');
var HOME = 'XmasExp001.ChristmasExpress', LOG_URL = '';
var POLL_MS = 1000, START_GRACE_MS = 45000, OFF_POLLS = 2;
var target = null, seen = false, off = 0, started = 0, timer = 0, busy = false;

function log(m) { if (!LOG_URL) return; try { http.get(LOG_URL + encodeURIComponent('watch: ' + m)).on('error', function () {}); } catch (e) {} }
function getJson(path, done) {
  var fin = false, end = function (code, body) { if (!fin) { fin = true; done(code, body); } };
  var r = http.get({ host: '127.0.0.1', port: 8001, path: path, timeout: 1500 }, function (res) {
    var b = ''; res.on('data', function (d) { b += d; });
    res.on('end', function () { var j = null; try { j = JSON.parse(b); } catch (e) {} end(res.statusCode, j); });
  });
  r.on('error', function () { end(0, null); }); r.on('timeout', function () { r.abort(); end(0, null); });
}
function quit() { clearInterval(timer); timer = 0; target = null; try { tizen.application.getCurrentApplication().exit(); } catch (e) {} }
function bringBack() {
  getJson('/api/v2/', function (c, j) {                                // never wake the screen: only return while the TV is really on
    var power = j && j.device && j.device.PowerState;
    if (power && power !== 'on') { log('tv is ' + power + ', staying quiet'); return quit(); }
    log('returning from ' + target);
    tizen.application.launch(HOME, function () { quit(); }, function (e) { log('return failed ' + e.name); quit(); });
  });
}
function poll() {
  if (!target || busy) return; busy = true;
  getJson('/api/v2/applications/' + encodeURIComponent(target), function (code, j) {
    busy = false; if (!target) return;
    if (code === 200 && j && j.visible === true) { if (!seen) log('on screen: ' + target); seen = true; off = 0; return; }
    if (code === 0) return;                                            // a missed reply says nothing about the app
    if (seen) { if (++off >= OFF_POLLS) { var t = timer; clearInterval(t); timer = 0; bringBack(); } return; }
    if (Date.now() - started > START_GRACE_MS) { log('never saw ' + target + ' (' + code + ')'); quit(); }
  });
}
function watch(id) { target = id; seen = false; off = 0; started = Date.now(); clearInterval(timer); timer = setInterval(poll, POLL_MS); log('watching ' + id); }
function requested() {
  try {
    var d = tizen.application.getCurrentApplication().getRequestedAppControl().appControl.data || [];
    for (var i = 0; i < d.length; i++) if (d[i].key === 'app' && d[i].value[0]) return d[i].value[0];
  } catch (e) { log('no request data: ' + e.message); }
  return null;
}
module.exports.onStart = function () {};
module.exports.onRequest = function () { var id = requested(); if (id) watch(id); else { log('Christmas Express is back, standing down'); quit(); } };
module.exports.onExit = function () { clearInterval(timer); };
