<p align="center"><img src="store/product-hunt/icon-3d-512.png" width="140" alt="YuleOS icon"></p>

<h1 align="center">YuleOS</h1>

<p align="center"><i>Open-source TV home screen kit</i></p>

<p align="center"><b>No AI. Just snow on your TV, and the code to build yours.</b><br>
Open-source 3D Christmas village for Samsung TVs · MIT<br>
Created by <a href="https://nervurepartners.com">Nervure Partners</a> · <a href="https://www.producthunt.com/products/yuleos-open-source-tv-home-screen-kit">On Product Hunt</a></p>

*On the Samsung TV store (in review) the app is called **Christmas Village: North Pole Express**.*

A cosy, living Christmas village for Samsung Smart TVs (Tizen). Snow falls over four lit-up streets where every shop is one of your streaming apps. Villagers wander about, an elf hands out an advent ticket each day, and a little cinema suggests a Christmas film for tonight. Point at a shop, press OK, and the app opens.

This repository holds the full project: the TV app, the Blender scripts that render its art, the build and deploy tools, and the Samsung store files. It is shared so that anyone can learn how to build a TV app like this one and adapt it to their own theme.

![The village, live](docs/media/village.gif)

> **Open source (MIT), made to be forked.** Use it as a template for your own TV theme: a Halloween town, a lunar base, a seaside promenade. Start with [Make it your own theme](#make-it-your-own-theme). If it helps you, a ⭐ star or a fork helps others find it.

![Main Street](docs/screenshots/street-1.jpg)

---

## Contents

- [Features](#features)
- [Screenshots](#screenshots)
- [Repository layout](#repository-layout)
- [Architecture](#architecture)
- [Build, run and deploy on a Samsung TV](#build-run-and-deploy-on-a-samsung-tv)
- [The art pipeline](#the-art-pipeline)
- [Make it your own theme](#make-it-your-own-theme)
- [Licences and credits](#licences-and-credits)

---

## Features

- **Four village streets.** Main Street (tree, nativity and countdown), the far side of the plaza with its carousel, Hollywood Lane and the High Street. The left and right arrows pan from one street to the next.
- **App shops.** Each shop is a real streaming or music app (Netflix, Prime Video, YouTube, Disney+, Apple TV, Spotify and more). OK launches the app. Shops for apps that aren't installed on the TV are skipped (`installed.js`).
- **Living scene.** Snow, twinkling lights, walking villagers, Pip the lantern elf, the pets (a cat and a dog, named during setup), and Santa's sleigh flying over the rooftops every few minutes.
- **Advent ticket.** Each day Holly, the ticket master, punches one hole in a golden North Pole Express ticket that counts down to Christmas.
- **The North Pole Picture House.** A small cinema with curtains, a marquee and lobby cards. It suggests tonight's family film and opens the streaming app that carries it. It only recommends: it never plays films itself.
- **Weather and air quality.** Local weather and tonight's air-quality index from [Open-Meteo](https://open-meteo.com), shown on frosted-glass cards.
- **Carols and ambience.** Public-domain carol recordings and gentle village sounds.
- **First-run setup.** A short, remote-friendly onboarding: city, pet names, Celsius/Fahrenheit and 12/24-hour clock. You can change any of it later from *About*.
- **No account, no tracking.** Settings stay on the TV in `localStorage`. The only network calls go to Open-Meteo (see `store/privacy-policy.html`).

## Screenshots

### First-run setup

| | |
|---|---|
| ![Welcome](docs/screenshots/setup-1-welcome.jpg) | ![Choose your city](docs/screenshots/setup-2-city.jpg) |
| **1. Welcome** | **2. Your city** |
| ![Name the pets](docs/screenshots/setup-3-pets.jpg) | ![Temperature units](docs/screenshots/setup-4-units.jpg) |
| **3. Pets** | **4. Temperature** |
| ![Clock](docs/screenshots/setup-5-clock.jpg) | |
| **5. Clock** | |

### The advent ticket

![Advent ticket](docs/screenshots/advent-ticket.jpg)

### The village streets

| | |
|---|---|
| ![Main Street](docs/screenshots/street-1.jpg) | ![The plaza, far side](docs/screenshots/street-2.jpg) |
| **Main Street** | **The plaza, far side** |
| ![Hollywood Lane](docs/screenshots/street-3.jpg) | ![High Street](docs/screenshots/street-4.jpg) |
| **Hollywood Lane** | **High Street** |

### The North Pole Picture House

![Cinema](docs/screenshots/cinema.jpg)

Screenshots are captured from the real app in headless Chrome at 1920×1080 (see `store/capture.sh` and `store/src/capture.mjs`).

---

## Repository layout

| Folder | What's in it |
|---|---|
| `tv-test/` | **The TV app.** A Tizen web app (HTML, CSS, plain ES5 JavaScript) with its `config.xml`, icons and assets. This is the folder that gets packaged. |
| `tv-test/assets/` | Everything the app shows or plays: the street video, still frames, sprite sheets, cinema layers, carols and sound effects. |
| `tools/` | Build, render and deploy scripts. `tools/deploy.sh` packages and installs the app; `tools/blender/` renders the art. |
| `assets-src/` | Source art: character rigs and textures used by the Blender scripts. |
| `design/` | Working files: look-development scenes, Blender outputs, render logs and earlier versions of app files (`*.before_*`, `*.pre-*`). Rendered PNG frames and videos are not in git (see below). |
| `store/` | Samsung Seller Office material: listing text, privacy policy, store images, screenshot capture script and UI description deck. |
| `docs/screenshots/` | The images in this README. |

Not in git (see `.gitignore`): rendered PNG sequences, mp4 and wav files under `design/` (about 3.4 GB, all regenerated by the Blender scripts), the zipped rigs, the Python TTS environment, `build/` output, signing certificates and tokens, and the private seller details.

---

## Architecture

### A Tizen web app with no build step

The app is a [Tizen web application](https://developer.samsung.com/smarttv/develop/getting-started/creating-tv-applications.html): `index.html` + `style.css` + a handful of plain ES5 scripts. There's no bundler, framework or transpiler. Samsung TVs from around 2020 (Tizen 5.5) run an old Chromium (about version 69), so the code avoids modern syntax such as arrow functions, `let`/`const` and optional chaining.

`config.xml` declares the app id, the TV profile, the privileges (`application.launch`, `application.info`, `tv.inputdevice`, `internet`) and the only remote hosts the app may reach (the three Open-Meteo APIs).

| File | Role |
|---|---|
| `index.html` | Page structure: the background `<video>`, overlay layers, the shop shelf, panels, cinema and ticket. |
| `main.js` | The app: plays the village, handles the remote's keys, pans between streets, opens apps, runs the ticket, the cinema, Santa, carols, weather and the splash. |
| `setup.js` | First-run onboarding (city search via Open-Meteo geocoding, pet names, units, clock). Saves to `localStorage` under `xe.settings`. |
| `installed.js` | Asks the TV which apps are installed (`tizen.application.getAppsInfo()`) and matches them by known package ids, then by app name, because ids differ by model, year and region. |
| `apps.js` | The app catalogue: each shop's name, package ids and its street (`SHELF`, `SHELF2`…). It also holds the cinema's film list. |
| `street1.js` … `street4.js` | Screen positions of each shop, projected from the Blender camera, so the focus ring lands exactly on the rendered shop front. |
| `cinema_layout.js`, `cinema_letters.js`, `ticket_layout.js` | Layout data for the cinema layers, the marquee's letter sprites and the ticket. |
| `pip.js` | Pip the elf's sprite animations. |
| `service/` | A development-only background service (`return-watch.js`) that notices when you come back from another app. It isn't included in store builds. |

### Pre-rendered 3D instead of live 3D

TV browsers have weak GPUs and no reliable WebGL path for video, so nothing is rendered live. All the 3D is rendered offline in Blender and delivered as:

1. **One background video** (`assets/street.mp4`). All four streets are joined into a single 146 s H.264 file: four 36 s loops, each followed by a 0.5 s copy of its first frames so a late loop check is never visible. Changing street is a **seek** (`(view − 1) × 36.5 s`), not a new video, because this TV can't swap one video for another reliably.
2. **Still frames** (`street1.jpg` …) that are shown instantly while the video loads, or used if it fails.
3. **Sprite sheets** (PNG) for anything that moves on top: Pip, Holly, the pets, Santa, snowbursts, the ticket and the cinema layers. They're rendered from the same camera so they sit in the picture.

### The one-media-element rule

On these Samsung TVs **only one media element may play at a time, and that includes `<audio>`**. A second element stops or freezes the first. So:

- the village video is the only `<video>` or `<audio>` element;
- carols, ambience and sound effects are decoded and played through the **Web Audio API** (`AudioContext` buffers), not `<audio>` tags;
- cutscenes reuse the same `<video>` element and then return to the village.

Other limits the code works around: no video-to-WebGL, and no live CSS `filter` or scaling animations (they drop frames). Animations use only `opacity` and `translate`.

### Deploying: `tools/deploy.sh`

`deploy.sh` copies `tv-test/` into `build/src/` (leaving out design history, OS litter and the dev-only service), signs and packages it with the Tizen CLI into `build/app.wgt`, finds the TV on the local network (Developer Mode listens on port 26101), installs it with `sdb`/`tizen install`, and launches it.

```bash
tools/deploy.sh                  # package, install and launch on the TV
tools/deploy.sh --package-only   # just build build/app.wgt (the file you upload to Seller Office)
TV_IP=192.168.1.50 tools/deploy.sh
```

The script assumes a `192.168.0.x` network and a certificate profile named `ChristmasExpress`; change `find_tv()` and the `-s` profile name for your setup.

---

## Build, run and deploy on a Samsung TV

### 1. Try it in a desktop browser

The app runs in Chrome without a TV (TV-only APIs are wrapped in `try`/`catch`). The arrow keys, Enter and Backspace act as the remote.

```bash
cd tv-test && python3 -m http.server 8000
```

Then open <http://localhost:8000> at 1920×1080. Handy URL options: `#view=2` (start on another street), `#cine=1` (open the cinema straight away).

### 2. Install the tools

1. Install **[Tizen Studio](https://developer.samsung.com/smarttv/develop/getting-started/setting-up-sdk/installing-tv-sdk.html)** with the *TV Extensions* and the **Samsung Certificate Extension** (Package Manager → Extension SDK). The scripts expect it at `~/tizen-studio`.
2. In Tizen Studio's **Certificate Manager**, create a **Samsung** certificate profile (author + distributor). Sign in with your Samsung account and add your TV's **DUID** so the build can be installed on it. Name the profile to match `deploy.sh` (or change the script).

Certificates (`*.p12`) and `author.xml`/`signature*.xml` are personal. They're git-ignored and must never be committed.

### 3. Put the TV in Developer Mode

1. On the TV, open **Apps**, then type **1 2 3 4 5** on the remote's number pad (or the on-screen keypad).
2. Turn **Developer mode** on and enter your computer's **IP address**, then restart the TV.
3. Make sure the computer and the TV are on the same network. The TV listens on port **26101**, and its IP can change after a restart (`deploy.sh` scans for it).

### 4. Deploy

```bash
tools/deploy.sh
```

To refresh the app icon on the TV, uninstall the app first; the TV caches icons.

### 5. Publish (optional)

`tools/deploy.sh --package-only` builds `build/app.wgt`. Upload it in [Samsung Apps TV Seller Office](https://seller.samsungapps.com/tv) together with the material in `store/`: `listing.md`, the privacy policy, store images and the UI description deck. `store/seller-office-guide.md` walks through the steps. Seller details (phone, address, registration number) are kept in a git-ignored `store/private.md` and are marked "kept private" in the tracked files.

---

## The art pipeline

Everything you see is rendered by Python scripts that drive **Blender** in background mode. Nothing is painted by hand, so the whole look can be changed and re-rendered.

```bash
blender -b -P tools/blender/village_tiles.py -- <args>
```

| Scripts | What they make |
|---|---|
| `village_bg.py`, `village_tiles.py`, `ginger_lib.py`, `ginger_tiles.py`, `ginger_shops_more.py`, `gift_tiles.py` | The village: sky, houses, snow, lights and the app shop fronts (one shop per app). Textures are CC0 from Poly Haven, box-projected so no UV unwrapping is needed. |
| `pip_model.py`, `pip_snow.py`, `pip_v2.py`, `holly.py` | Pip the lantern elf and Holly the ticket master, built on the Blender Studio *Snow* rig. |
| `mixamo_retarget.py`, `mixamo_bake.py`, `villagers.sh` | Walk, talk and wave cycles for the villagers, retargeted to the rig and baked into sprite frames. |
| `yuki_cat.py`, `dog.py`, `fur_portrait.py` | The pets and their portraits. |
| `santa.py`, `snowburst.py`, `frost.py` | Santa's sleigh, snowball bursts, the frost on the splash screen. |
| `nativity.py`, `hall_scene.py`, `arrival_scene.py` | The nativity, the hall and the arrival cutscene. |
| `ticket.py`, `ticket_stand.py` | The advent ticket and its stand. |
| `cinema.py`, `cinema2.py`, `cinema_curtain.py`, `cinema_letters.py`, `lobby_card.py` | The Picture House as layers in true depth: theatre, picture lights, plaques, curtains, arch, marquee letters and lobby cards. |
| `weather3d.py` | The 3D weather icons. |
| `icon.py`, `icon_square.py`, `icons3d.py` | App and store icons. |

Assembly scripts in `tools/`:

- `tools/composite_street.py` composites snow, villagers and their contact shadows over each street's still render.
- `tools/rebuild_streets.sh` composites all four streets, joins them into `tv-test/assets/street.mp4` with ffmpeg (keyframes forced at the 36.5 s seams, about 46 MB), refreshes the still frames and the `streetN.js` anchor files, then deploys.
- `tools/glass_bake.sh` and `glass_fluent.py` bake the frosted-glass weather cards, because a live CSS `backdrop-filter` is too slow on a TV.
- `tools/icon_build.sh` and `tools/icon_frost.sh` build the icons.

Requirements: Blender, ffmpeg, Python 3. Rendered frames go to `design/` (git-ignored).

---

## Make it your own theme

The app is a general pattern: **a pre-rendered 3D scene where each building is an app launcher.** To make your own (a haunted Halloween town, a lunar base, a seaside promenade):

1. **Model your scene** by copying the village scripts in `tools/blender/` and swapping houses, textures and lighting. Keep one fixed camera per "street".
2. **Render each street** as a short seamless loop (36 s works well) plus a still frame. Export each shop's screen rectangle from the camera (see how `street*.js` is generated in `rebuild_streets.sh`).
3. **Join the loops** into one video with `rebuild_streets.sh`, keeping the half-second head copy and the forced keyframes at each seam.
4. **List your apps** in `apps.js` (shop key, display name, package ids) and in `installed.js` (name aliases and ids). Find an app's id on your TV with `tizen.application.getAppsInfo()`.
5. **Swap the overlays**: characters (`pip.js` and its sprite sheets), the ticket and the cinema are optional modules in `main.js`, so remove the ones you don't need.
6. **Change the identity**: the app id and name in `config.xml`, the icons, the splash, and the text in `setup.js`.
7. **Keep to the TV rules**: one media element, ES5 only, animate only `opacity` and `translate`, and test on a real TV early.

---

## Licences and credits

**Code and scripts**: [MIT](LICENSE), © 2026 Nervure Partners Private Limited. The third-party material below keeps its own licence.

- **Snow character rig** by the Blender Studio / Blender Foundation, used under **CC-BY**. Pip and Holly are built on it.
- **Textures** from **[Poly Haven](https://polyhaven.com)**, **CC0**.
- **Carols**: public-domain recordings from Wikimedia Commons (US Army and US Air Force band works). Sources are listed in `design/carols_pd/SOURCES.txt`. The melodies are traditional and in the public domain.
- **Weather and air-quality data**: **[Open-Meteo.com](https://open-meteo.com)**, **CC BY 4.0**.
- **Voice**: Kokoro text-to-speech (Apache 2.0).
- **Character animation**: Adobe Mixamo motions, retargeted and baked. Mixamo's terms allow use in your own projects but not redistribution of the raw animation files, so download your own from [mixamo.com](https://www.mixamo.com) if you reuse them.

**Trademarks.** Third-party app names and logos shown on the shop fronts (Netflix, Prime Video, YouTube, Disney+, Apple TV, Spotify, Hulu, BBC iPlayer and others) are trademarks of their respective owners. They appear only to label the launcher for each app and imply no endorsement or partnership. Film titles suggested by the cinema belong to their studios. Samsung, Smart TV and Tizen are trademarks of Samsung Electronics and the Linux Foundation respectively.

*Christmas Village: North Pole Express* is an independent app. It is not affiliated with Samsung or with any of the apps it launches.
