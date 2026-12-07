/* Which partner apps are installed on this TV? Plain ES5 for Tizen 5.5.
   App IDs differ by model, year and region, so the TV's own list is the source of truth:
   tizen.application.getAppsInfo() (privilege http://tizen.org/privilege/application.info, PUBLIC level - no partner contract needed).
   An app counts as installed when one of its known ids is in that list, or, failing that, when an installed app's NAME matches.
   Known ids are only a fallback and never make a shop appear on their own: a wrong id simply never matches.
   States: XE_appState(key) -> the id to launch (installed) | null (missing) | undefined (can't tell yet / not a TV: treat as shown). */
(function () {
  'use strict';
  /* names are compared after norm(): lower case, '+' kept, everything else that isn't a letter or digit removed */
  var APPS = {
    netflix:       { names: ['netflix'],                                 ids: ['org.tizen.netflix-app', '3201907018807'] },
    primevideo:    { names: ['primevideo', 'amazonprimevideo'],          ids: ['org.tizen.primevideo', '3201910019365'] },
    youtube:       { names: ['youtube'],                                 ids: ['111299001912', '9Ur5IzDKqV.TizenYouTube', 'com.samsung.tv.cobalt-yt'] },
    jiohotstar:    { names: ['jiohotstar', 'hotstar', 'disney+hotstar'], ids: ['fiZNCxMH9Y.Hotstar'] },
    appletv:       { names: ['appletv'],                                 ids: ['com.samsung.tv.aria-video', '3201807016597'] },
    spotify:       { names: ['spotify'],                                 ids: ['rJeHak5zRg.Spotify', '3201606009684'] },
    applemusic:    { names: ['applemusic'],                              ids: ['org.tizen.apple.apple-music', '3201908019041'] },
    /* streets 3-4: getAppsInfo lists Tizen package ids only (never the 3201... store numbers), so the package id or the name must match.
       Package ids from public lists, not read from a TV that has them (see apps.js). */
    disneyplus:    { names: ['disney+', 'disneyplus'],                   ids: ['MCmYXNxgcu.DisneyPlus', '3202204027038', '3202009021709', '3201901017640'] },
    hbomax:        { names: ['hbomax', 'max'],                           ids: ['cj37Ni3qXM.HBONow', '3202301029760', '3201601007230'] },
    hulu:          { names: ['hulu'],                                    ids: ['LBUAQX1exg.Hulu', '3201601007625'] },
    peacock:       { names: ['peacock', 'peacocktv'],                    ids: ['gzcc4LRFBF.Peacock', '3202006020991'] },
    paramountplus: { names: ['paramount+', 'paramountplus'],             ids: ['rJyOSqC6Up.CBSAllAccess', '3202110025305', '3201710014981'] },
    tubi:          { names: ['tubi', 'tubitv', 'tubifreemoviestv'],      ids: ['3KA0pm7a7V.TubiTV', '3201504001965'] },
    plutotv:       { names: ['plutotv'],                                 ids: ['X1pKpFCiUu.PlutoTV', '3201808016802'] },
    bbciplayer:    { names: ['bbciplayer'],                              ids: ['DqEoaplKlw.bbchybrid', '3201601007670'] }
  };
  var ALIAS = { prime: 'primevideo', hotstar: 'jiohotstar' };          // FILM_APPS keys in apps.js
  function norm(s) { return String(s || '').toLowerCase().replace(/[^a-z0-9+]/g, ''); }

  var state = null, waiting = [];                                     // state: key -> id | null, once the TV has answered
  function resolve(list) {
    var byId = {}, byName = {};
    for (var i = 0; i < list.length; i++) { byId[list[i].id] = list[i].id; if (list[i].name) byName[norm(list[i].name)] = list[i].id; }
    state = {};
    for (var k in APPS) {
      var a = APPS[k], hit = null, j;
      for (j = 0; j < a.ids.length && !hit; j++) if (byId[a.ids[j]]) hit = a.ids[j];
      for (j = 0; j < a.names.length && !hit; j++) if (byName[a.names[j]]) hit = byName[a.names[j]];
      state[k] = hit;
    }
    var w = waiting; waiting = []; for (i = 0; i < w.length; i++) try { w[i](state); } catch (e) {}
  }
  try {
    if (window.tizen && tizen.application && tizen.application.getAppsInfo)
      tizen.application.getAppsInfo(resolve, function () { state = undefined; });
    else state = undefined;                                           // a browser: no list
  } catch (e) { state = undefined; }                                  // privilege missing or API absent: unknown, show everything

  /* key: a registry key, a FILM_APPS key, or an item { key } / { ids } from apps.js */
  window.XE_appState = function (item) {
    if (!state) return undefined;
    var k = typeof item === 'string' ? item : (item && item.key);
    k = ALIAS[k] || k;
    if (k && k in state) return state[k];
    if (item && item.ids) for (var n in APPS) if (APPS[n].ids.indexOf(item.ids[0]) >= 0) return state[n];   // FILM_APPS entries without a key
    return undefined;                                                 // not a partner app (internal tile)
  };
  window.XE_onApps = function (cb) { if (state) cb(state); else if (state !== undefined) waiting.push(cb); };
  window.XE_APP_REGISTRY = APPS;
})();
