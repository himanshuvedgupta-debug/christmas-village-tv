# Store listing — Christmas Village: North Pole Express

Language: **English** (default language, the only one). Seller: **Nervure Partners Private Limited**.
Specs checked on developer.samsung.com/tv-seller-office on 7 Dec 2026 (see `seller-office-guide.md`, "Where each asset goes").

---

## App title

```
Christmas Village: North Pole Express
```

> Samsung's pre-test fails if this title does not match the `<name>` in the package's `config.xml`. It matches (checked 7 Dec 2026).

## Short description

There is no separate short-description field in TV Seller Office; the first lines of the description are what shoppers see first. Use this as the opening line (it is already the first paragraph below), and anywhere a one-liner is asked for:

```
A cosy North Pole Christmas village for your TV: falling snow, carols, a Christmas countdown, a daily advent ticket and live weather for your city.
```

## Description (≤ 4000 characters; this one is about 2,200)

```
A cosy North Pole Christmas village for your TV: falling snow, carols, a Christmas countdown, a daily advent ticket and live weather for your city.

Step off the North Pole Express and into a snowy gingerbread village lit with fairy lights. Aeris, a cheerful lantern elf, walks with you along Main Street, past the bakery, the carousel, the nativity scene and the great Christmas tree, while villagers stroll and snow falls all evening long.

WHAT'S IN THE VILLAGE
• Christmas countdown – the advent tower's brass split-flap display counts the days, hours, minutes and seconds to Christmas.
• Daily advent ticket – Holly the conductor punches your golden North Pole Express ticket each day of the season and a new letter lights up. Can you spell the whole word by Christmas Eve?
• Carols – six classic Christmas carols to play while the village glows: Silent Night, Jingle Bells, Hark! The Herald Angels Sing, Joy to the World, Deck the Halls and We Wish You a Merry Christmas.
• Live weather and air quality – choose your city once and see tonight's temperature, conditions, rain chance, sunset time and air quality in frosted-glass panels.
• Your own pets in the village – a cat and a dog live on Main Street. Give them your own pets' names during setup.
• The Picture House – the village cinema suggests a classic Christmas film for tonight and opens your streaming app ready to search for it.
• Santa's sleigh flies over the rooftops, and Aeris has a snowball ready if you press the red button.
• The Nativity – a quiet moment at the village crib, with a choir.

MADE FOR A RELAXED EVENING
Leave it running as a festive Christmas screen, a winter fireplace alternative or a holiday party background: the village is alive with gentle movement, soft lighting and seasonal ambience. Everything works with the arrow keys, OK and Back on your remote.

SIMPLE AND PRIVATE
• Free, with no account, no ads and no purchases.
• Your city and pet names are stored only on your TV.
• Works without internet; only the weather and air panels need a connection.

Weather and air-quality data by Open-Meteo.com (CC BY 4.0). Carols are public-domain recordings.

Merry Christmas from the North Pole!
```

## Search tags (comma-separated; at least 3)

```
Christmas, Santa, North Pole, Christmas village, Christmas countdown, advent calendar, carols, snow, cosy, winter, holiday, live weather
```

## Category

**Lifestyle** (Seller Office categories: Videos, Game, Sports, Lifestyle, Information, Education, etc.). It is a seasonal ambience app with weather and a countdown, not a game or a video service. Alternative if Lifestyle is rejected: *Information*.

## Age rating: **All**

Self-rating answers for each content descriptor:

| Descriptor | Answer | Note |
|---|---|---|
| Sex / nudity | None | |
| Violence | None | Aeris playfully throws a snowball that splashes on the screen: no harm, no injury. |
| Horror and fear | None | Night-time village, warm lighting, no scary content. |
| Bad language | None | |
| Tobacco, alcohol, drugs | None | |
| Gambling | None | No betting, no prizes. The advent ticket is a free daily animation. |
| User interaction / sharing | None | No chat, no user-generated content shared, no accounts. |
| Location | City-level weather only | The user picks a city; only its coordinates go to Open-Meteo. No GPS. |
| Purchases / ads | None | |

> ⚠ The Picture House currently suggests real film titles, and some are rated PG-13 by their studios (for example *Batman Returns*). The app does not play them, and only offers to open the user's own streaming app. Before the build, confirm the final film list (the cinema session owns it) and drop any title above PG, so the "All" rating holds.

## Seller info / VOC (customer support)

These go in **Service Info** for the app (or in the seller group's info):

| Field | Value |
|---|---|
| Seller name | Nervure Partners Private Limited |
| Customer support email (VOC) | himanshu@nervurepartners.com (use a mailbox that someone checks; Samsung forwards customer questions there) |
| Home page URL | https://nervurepartners.com |
| Representative name | Himanshu Gupta (Director) |
| Phone | (kept private, see your local `store/private.md`) |
| Mailing address | (kept private, see your local `store/private.md`) |
| Registration number | (kept private): needed for Korea and EU distribution; a D-U-N-S number or the Indian company number (CIN) both work. |
| Privacy policy URL | https://himanshuvedgupta-debug.github.io/christmas-village-privacy/ |

## App UI Description

Seller Office takes this as a **PPTX file**: `store/app-ui-description.pptx` (same content as below).

### Screens

1. **Splash and first-run setup** (first launch only, 3 steps): (1) *Where do you live?* Pick a city from 16 quick picks or search by name; this is used for weather and air quality. (2) *Your pets*: keep or rename the cat (Yuki) and the dog (Pearl). (3) Units and clock: °C or °F, and a 12- or 24-hour clock. Settings are saved on the TV. They can be changed later from *About*.
2. **Main Street (home)**: the 3D village with a row of shops. Aeris walks to the focused shop and its name is shown at the bottom. Top-left: date, clock, weather panel, and an air-quality panel with the pets' status. Top-right: the Christmas countdown. Bottom-left: Holly's ticket stand.
3. **Four streets**: press → at the last shop to pan to the next street (2: carousel, bakery, Carols, About; 3 and 4: more shops). Press ← at the first shop to go back. There are 20 shops in all.
4. **Shops that open other apps**: the app reads the TV's installed-app list (Tizen `getAppsInfo`, locally only) and shows shops only for apps the viewer has. OK opens that app. When the user leaves that app, the village comes back.
5. **Picture House (cinema)**: ↑ while the cinema is focused. Curtains open on three suggested Christmas films. ← → browse, OK opens the streaming app and shows the title to search for, Back or ↓ closes it.
6. **The Nativity**: OK on the crib plays a short choir scene. Any key returns to the street.
7. **Carols panel**: a list of six carols. ↑ ↓ choose, OK plays or stops, Back closes.
8. **Advent ticket**: once a day, after the remote has been still for a few seconds, Holly raises the golden ticket and punches today's star. The scene closes by itself.
9. **About panel**: credits and data sources. OK reruns setup, Back closes.
10. **Exit confirmation**: Back on Main Street shows "Leave Christmas Village?".
11. **Offline**: without internet the weather and air panels hide, and the rest works from the package.

### Remote control keys

| Key | Action |
|---|---|
| ← / → | Move between shops (at the end of the street, pan to the other side) |
| ↑ | On the cinema: open the Picture House |
| ↓ | In the Picture House: close it |
| OK (Enter) | Open the focused shop, panel or item. In lists: select. |
| Back (Return) | Close a panel or scene. On Main Street: "Leave Christmas Village?" exit confirmation (Samsung Return-key policy). In setup: previous step. |
| Red (A) | Aeris throws a snowball |
| Number / colour keys other than Red, media keys | Not used |

## Images (files in `store/images/`)

| Asset | File | Spec |
|---|---|---|
| Screenshot 1: Main Street with live weather and countdown | `screenshot-1.jpg` | 1920×1080 JPG, < 500 KB |
| Screenshot 2: daily advent ticket | `screenshot-2.jpg` | 1920×1080 JPG, < 500 KB |
| Screenshot 3: third street with more shops | `screenshot-3.jpg` | 1920×1080 JPG, < 500 KB |
| Screenshot 4: first-run setup, choose your city | `screenshot-4.jpg` | 1920×1080 JPG, < 500 KB |
| Icon 512×423 | `icon-512x423.png` | 24-bit PNG, < 300 KB |
| Icon 1920×1080: logo layer | `logo-1920x1080.png` | 32-bit PNG with transparency, < 300 KB |
| Icon 1920×1080: background layer | `background-1920x1080.jpg` | 1920×1080 JPG, < 300 KB (also fits the 2 MB detail-page background) |

> ⚠ The shops show third-party streaming-service logos (e.g. Hulu, HBO Max, BBC iPlayer, Pluto TV, YouTube, Spotify). Samsung may reject screenshots or apps that show other companies' trademarks without permission. Confirm this with the Content Manager, or switch to unbranded shop signs before submitting.
