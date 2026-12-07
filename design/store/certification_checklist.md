# Christmas Express — Samsung TV store certification checklist

Updated 7 Dec 2026. App in `tv-test/`, packaged and signed by `tools/deploy.sh --package-only` → `build/app.wgt`.

**Package size: 73 MB signed .wgt (`tv-test/assets` 74 MB), down from ~106 MB.** Samsung publishes no size limit that we could find; see item 6 for the open items to reach ~50 MB.

Status key: **pass** = already met · **fixed** = changed now · **open** = still to do, or needs a decision or a test on the TV.

Sources: Samsung developer pages *Terminating Applications*, *Checking Network Status*, *Multitasking*, *Mandatory Features* and *Launch Checklist* (developer.samsung.com/smarttv, read 7 Dec 2026).

## 1. Identity
| Item | Status | Notes |
|---|---|---|
| App name | fixed | `<name>` = **Christmas Village: North Pole Express**, also the page `<title>`, the splash title and the About heading. The exit popup uses the short form "Leave Christmas Village?". Samsung states **no length limit** that we could find (Seller Office *Entering Application Information*, *Registering an Application*, *Launch Checklist*). The rule it does state: the config.xml name must be **identical** to the default-language App Title in Seller Office, or the pre-test fails. So no short form is used, and the Seller Office title must be typed exactly like this, colon included. Whether the Smart Hub tile truncates the name can only be seen on the TV. `setup.js` (main session) still says "Welcome to Christmas Express". |
| Tizen app id has no "Test" | fixed | `XmasExp001.ChristmasExpressTest` → `XmasExp001.ChristmasExpress`. Package id `XmasExp001` is unchanged (10 letters and digits, as Tizen requires). |
| Widget id | fixed | `http://christmasexpress.local/tvtest` → `http://xmasexp001.tizen/ChristmasExpress`. This is a URI that only has to be unique; Samsung sets no format for it. |
| Version | fixed | `0.1.0` → `1.0.0`. Every later upload must use a higher version (format [0-255].[0-255].[0-65535]). |
| Seller Office ids | note | Seller Office generates its own **App ID** (a number like `3201…`) when the app is registered. It keeps our Tizen id `XmasExp001.ChristmasExpress`. Updates must reuse the same Tizen id and package id, so **don't change them after the first upload**. |
| deploy scripts | fixed | `tools/deploy.sh` uses the new id and uninstalls the old Test build so the TV isn't left with two copies. It finds the TV on 192.168.0.x:26101, has a `--package-only` mode for building the Seller Office file, and explains the "host IP" problem when sdb is refused. `tools/deploy_when_on.sh` also uses the new id. The old config is kept at `design/store/config.pre-store.xml`. |

## 2. Development leftovers
| Item | Status | Notes |
|---|---|---|
| `#preview` hook (main.js) | fixed | Removed. |
| LOG beacon to 192.168.0.101 (index.html, service) | fixed | `window.LOG` is now a no-op and the `window.onerror` beacon is gone. The service's log URL is empty, so nothing is sent off the TV. |
| Dev HUD `#hud` | fixed | Removed the element, its CSS and the stats code. The frame-rate counter that the ticket moment needs is kept as an internal `FPS` variable. |
| Backup files in the package | fixed | `deploy.sh` leaves out `*.pre-*`, `*.before*`, `*.bak*`, `*.orig`, `*~`, `.DS_Store`, the duplicate `icon-512.png`, and `service/` (except with `--return-watch`). There are none in `tv-test/` today. Design history in `design/` is untouched. |
| Unreferenced assets | pass | Every file in `tv-test/assets` is used, some through file names built in code (choir/c0-7, cinema/*, art/*, ambient1-2, occ_v1-2). |

## 3. Shelf apps on other people's TVs
| Item | Status | Notes |
|---|---|---|
| Detection module | fixed | New file `tv-test/installed.js`, loaded after apps.js. It calls `tizen.application.getAppsInfo()` once, then matches each partner app (the 7 current apps plus Disney+, HBO Max, Hulu, Peacock, Paramount+, Tubi, Pluto TV, BBC iPlayer, ITVX and Channel 4) **first by known app id, then by the installed app's name**. Names are lower-cased with punctuation dropped and must match exactly, so "Disney+ Hotstar" doesn't count as Disney+. `XE_appState(key)` returns the id to launch, `null` (missing) or `undefined` (can't tell, e.g. in a browser, in which case everything is shown). `XE_onApps(cb)` fires once the TV has answered. The store ids listed for the 10 new apps are **unverified** and serve only as a fallback: a wrong id never matches, so it can't make a shop appear. Unit-tested in node with a fake app list (ids, name-only matches, the Hotstar trap, and missing apps). |
| Missing shops on Main Street | fixed (navigation) / open (art) | With `HIDE_MISSING_SHOPS = true` (apps.js), Left/Right **skip** shops whose app is missing, and so does arriving on the other side of the street. If the starting shop is missing, the focus moves on. The Netflix shop stays selectable because it's also the door to the Picture House; OK there shows the "not on this TV" message. Tested in Chrome by marking Prime Video, YouTube and Netflix missing. The 12 existing shops are **pixels in street.mp4**, so they can't disappear per TV. Truly hiding them would need cover sprites (an empty plot drawn over each shop), which is art for the brand-cleanup or main session. For the 10 new apps, the brand-cleanup proposal (`new_shops.md`: still-image views 3 and 4, each shop an `<img>` overlay shown only when `XE_appState(key)` is an id, a view skipped when it has none) fits this module directly. Nothing is wired yet, because views 3 and 4 don't exist. |
| Privilege risk of detection | note | `application.info` is public. Samsung's Application API page gives no privilege level for `getAppsInfo()` itself; `getAppMetaData` is listed as public under the same privilege. If a TV refuses the call, the state becomes "can't tell", so every shop shows and launch failures fall back to the message. Nothing breaks. Reading the list of installed apps is a privacy topic: the store listing and privacy policy should say the app checks which streaming apps are installed, only on the TV, to show their shops, and sends nothing anywhere. |
| Installed-app check | fixed | On start, `tizen.application.getAppsInfo()` builds the list of apps on this TV. It needs `http://tizen.org/privilege/application.info`, a **public** privilege, now added to config.xml. If the list says an app is missing, OK shows **"<App> isn't on this TV yet – get it free from Samsung Apps (Apps on the Home screen)."** straight away, with no fade to a blank screen. This works on the street shelf and in the Picture House. |
| Launch failure | fixed | If every id fails (or the TV gave no list), the same message appears instead of failing silently. An installed id is tried first. |
| Privileges needed | pass | `application.launch` (launch, launchAppControl) and `application.info` are public. We use no partner APIs: `appmanager.kill` and `getAppCerts` are partner-only, and we don't call them. |
| Tiles for missing apps | open (design) | The shops are baked into the street video, so they can't be hidden. The message is the fallback. App ids are still those read from the UA43TU8000 (India). US models may use other ids for Prime Video and Apple TV; the message covers that case, but **test on a US-region TV if one is available**. |

## 4. Certification behaviours
| Item | Status | Notes |
|---|---|---|
| Return key on the home screen | fixed | Samsung requires an **exit confirmation popup** on the home page ("The application is only terminated if the user clicks Yes"). Back used to exit straight away. Now it opens *Leave Christmas Express?* with **No, stay** focused. Left and Right switch the choice, OK confirms, and Back closes the popup. Tested in Chrome at 1920x1080. |
| Return key in sub-pages | pass | Carols, About and the Picture House close with Back. The nativity and ticket moments end or ignore it. |
| Return key in first-run setup | **open: setup.js (main session)** | On the setup *welcome* step (first launch only), Back calls `exit()` with no popup. Since this is the first screen the user sees, a tester will probably flag it. Suggested fix: have `back()` call `window.XE_askExit` (a hook I can expose from main.js) and pass Left, Right, OK and Back to the popup while it is open. The setup capture handler currently swallows those keys. Not changed, because setup.js belongs to the main session. |
| Multitasking: pause on hide, resume on show | pass | `visibilitychange` → `onHidden()` stops carols, voices and choir, suspends the WebAudio context, closes panels and frees the video decoder. `onVisible()` resumes the AudioContext, the street video (still first, then fade) and the choir. Checked by code reading only: a headless browser can't fire Tizen hide/show. **Confirm on the TV** (Home key, then back). |
| No network | fixed | Samsung asks for a popup on disconnect. Now: going offline (or any failed or timed-out weather/air request) hides both glass widgets. Going offline also shows a notice: *"No internet connection – weather and air quality will return when the TV is back online."* Coming back online shows "Back online" and reloads the weather. Everything else (street, carols, Aeris) runs from the package. Tested in Chrome with offline/online events. Not used: `webapis.network` listener (it needs `$WEBAPIS` and the network.public privilege), because Chromium's online/offline events cover a cable pull. |
| Setup city search with no network | open (minor, setup.js) | On error it shows the empty city list rather than saying there is no internet. The quick-pick cities still work. |
| Launch shows something within ~1 s | pass | index.html paints the splash's night blue at once, and `#splash` is in the HTML. The sprite (splash.jpg, 0.8 MB) animates once loaded, the street follows, and the splash is capped at 9.5 s. Samsung's limit is 10 s to launch (5 s ideal). |
| Long-press Return | pass | It isn't registered, so the TV can still force-quit. |

## 5. Background service `XmasExp001.ReturnWatch`
| Item | Status | Notes |
|---|---|---|
| Service in the store build | fixed (removed; optional for dev) | The store config.xml has **no `<tizen:service>`** and uses `background-support="disable"`. Reasons: Samsung's current TV docs don't document web service apps for public sellers (the old guide page returns 404). The service also polls the TV's undocumented local REST API (`127.0.0.1:8001`) and relaunches us, which certification would likely question. The block lives in `tools/return-watch.service.xml`, and `tools/deploy.sh --return-watch` adds it back for dev builds. `service/return-watch.js` is kept, and its HOME id is updated. |
| Return path without the service | pass | Multitasking keeps Christmas Express in memory. When the other app closes, the TV shows its Home bar, and the user picks Christmas Express (or presses Back in some apps) to come back. `onVisible()` then restores the street. main.js still *tries* to start the watcher, but without the service that call fails quietly (try/catch and error callback, nothing shown). **Confirm on the TV** that coming back from Netflix or YouTube via the Home bar resumes cleanly. |

## 6. Package size
| Item | Status | Notes |
|---|---|---|
| street.mp4 | fixed | 53 MB → **25 MB**. Re-encoded from the 10 Mbps masters in `design/videos` (not from the 6 Mbps copy) as H.264 High@4.1 1080p30, CRF 26, `-tune film`, max 8 Mbps. Same 2190 frames and 73 s. A keyframe is forced at 36.5 s, the view-2 seek point, so changing street is now an instant seek (before, it had to decode from 36 s). Side-by-side crops look the same; SSIM against the master is 0.982 (the old file was 0.988). The old file is kept at `design/videos/street.pre-store.mp4`, and `tools/rebuild_streets.sh` now uses the same settings. **Check the snow and lights on the TV.** |
| PNG sprites (non-cinema) | fixed | 20.1 → 17.0 MB, lossless: RGB is zeroed where alpha = 0, then recompressed at maximum level. The visible pixels are identical. Originals are in `design/store/png-originals/`. `tk/*.png` was skipped because those files carry ICC profiles. |
| Cinema images (12 MB) | open (other session) | `tv-test/assets/cinema/*` belongs to the cinema session. Most cards are 320 KB PNGs; as JPEG at q≈88 they would be ~80 KB each, saving ~5 MB. |
| Reaching ~50 MB | open (needs a decision) | (a) Lossy PNG quantisation with `pngquant`, ~-10 MB on the sprite sheets. Installing it via Homebrew was blocked here, so this needs your OK to install, or run `brew install pngquant` yourself. (b) Choir WAVs, 9.2 MB: kept as WAV on purpose, because MP3 decode stalled this TV for ~25 s and the pieces are joined sample-exact. (c) Carols MP3s, 9.3 MB at 112 kbps: they could be re-encoded from `design/carols_pd` at 96 kbps for ~-1.5 MB. (d) Street video as HEVC (the TU8000 decodes it in hardware) would be ~15 MB, but the brief said H.264. |

## Testing done
- Chrome at 1920x1080 (`.claude/launch.json` → `tvapp`): the app runs with no console errors and no HUD. The exit popup opens, switches, cancels and closes. The offline notice and widget hiding work, and online restores the weather. The "Prime Video isn't on this TV yet" message appears.
- The signed package builds: `tools/deploy.sh --package-only` → 73 MB, with no service or backup files, and its config.xml has the new id.
- **Not deployed:** the TV answers on 192.168.0.100:26101 but sdb refuses the connection. The Mac is now **192.168.0.102**, while the TV's Developer Mode host IP is 192.168.0.101. Fix on the TV: Apps → 12345, set the host IP to 192.168.0.102, hold Power ~5 s, then run `tools/deploy.sh`. Note that deploying uninstalls the old Test build, so the first-run setup appears once (the settings were stored per app).
