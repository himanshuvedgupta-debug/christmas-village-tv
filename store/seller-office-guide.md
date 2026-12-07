# Samsung TV Seller Office: step-by-step guide

App: **Christmas Village: North Pole Express** (free, English only)
Seller: **Nervure Partners Private Limited**
Plan: launch in the **US** as a Public Seller first. Then become a **Partner Seller** to add the **UK, Europe, Australia, India and Türkiye**.

Rules checked on 7 Dec 2026 at developer.samsung.com/tv-seller-office (pages: *Becoming a Seller Office Member*, *Becoming a Partner*, *Entering Application Information*, *Application Publication Process*, *Age Rating*, and *App Icons and Screenshots* under smarttv/design). Seller Office screens change from time to time, so if a label below differs, look for the nearest match.

---

## Before you start: things only you can provide

| Item | Used for |
|---|---|
| A Samsung Account (company email, e.g. apps@your-domain) | Logging in to Seller Office; it becomes the seller group manager |
| Support email that someone reads | VOC / customer support field, privacy policy contact |
| Company details: registered address, phone, director's name | Seller info (Service Info) |
| Company registration number: CIN, GSTIN or a D-U-N-S number | Required for Korea and EU distribution (not needed for the US-only launch, but fill it in now) |
| Public URL for the privacy policy | Service Info → Privacy Policy URL (see step 3) |
| Fill the `[PLACEHOLDERS]` in `store/privacy-policy.html` and `store/listing.md` | Contact email, postal address |

## Step 1: Create the Seller Office account (Public Seller)

1. Go to **seller.samsungapps.com/tv** and sign in with the company's Samsung Account. If you don't have one, create it from the sign-in page first.
2. On the sign-up page, Name and ID come from the Samsung Account and cannot be edited. Fill in:
   - **Email**: where Samsung sends notifications (use the support or apps mailbox).
   - **Country or Region**: India. This decides which Samsung Content Manager is assigned to you.
   - **Time Zone**: GMT+5:30.
3. Accept the Terms and the Privacy Policy, then press **Confirm**.
4. Your account is now a **Public Seller**. A Public Seller can publish **only in the United States**, which matches the first launch.
5. Create a **Seller Group** for *Nervure Partners Private Limited* (Membership → Seller Group) and enter the company information. Partner status is granted to a seller group, so do this now. Group type: company, not individual.

## Step 2: Register the app (US launch)

1. **Applications → Register New Application** (create the app). Enter the title exactly: `Christmas Village: North Pole Express`.
   - ⚠ The title must match `<name>` in the package's `config.xml`, or pre-test fails. It already matches.
2. **Upload the package** (`.wgt`). It must be signed with a **distributor certificate for Public/Partner distribution** created in Tizen Studio's Certificate Manager (Samsung certificate), not the development one used on your TV.
3. **App information** (default language: English). Copy everything from `store/listing.md`:
   - Description, search tags, category (*Lifestyle*).
   - **Images**: see the table below.
   - **App UI Description**: upload `store/app-ui-description.pptx`.
4. **Service Info / Seller info**: seller name, VOC support email, home page, representative, phone, address, registration number, and the **Privacy Policy URL**.
5. **Age rating**: self-rate every descriptor as *None* (answers in `listing.md`), giving **All**.
6. **Service Country**: tick **United States** only (the only option for a Public Seller). Price: **Free**.
7. **Request launch / Submit for verification.** Samsung runs pre-test, then a functional, content and policy test. Expect questions or a fail report by email. Fix the issue, upload a new package version, and resubmit.
8. When it passes, choose the release date (or release immediately). The app appears in the US Apps store.

## Step 3: Publish the privacy policy (needs a public URL)

Samsung needs a privacy policy URL, which is shown on the TV. The file is ready at `store/privacy-policy.html`. Suggested free hosting:

- **GitHub Pages** (recommended): a public repository, e.g. `nervure-partners/christmas-village-privacy`, with the file as `index.html`. Settings → Pages → deploy from the main branch. The URL looks like `https://<account>.github.io/christmas-village-privacy/`. It's free and stable, and later versions are a simple commit.
- Alternatives: Cloudflare Pages or Netlify (free tiers), or a page on the company website if Nervure Partners has one. That's best for credibility.

**Published 7 Dec 2026:** https://himanshuvedgupta-debug.github.io/christmas-village-privacy/ (public repo github.com/himanshuvedgupta-debug/christmas-village-privacy, file `index.html`). It still shows the `[CONTACT EMAIL]` and `[POSTAL ADDRESS]` placeholders. After filling them in `store/privacy-policy.html`, copy the file over `index.html` in that repo and push.

## Step 4: Become a Partner Seller (UK, Europe, Australia, India, Türkiye)

A Public Seller can't add other countries. Partner status needs **two things, in this order**:

1. **An offline contract with Samsung.** Contact Samsung Electronics HQ (Visual Display business, Smart TV content partnerships) or the local Samsung subsidiary, e.g. Samsung India Electronics. Ways in:
   - In Seller Office, **Support → 1:1 Q&A**. Ask for a TV content partnership for an existing US app and for the Content Manager responsible for India-based sellers. This is the official route and also gets you the Content Manager's email.
   - The Samsung Developers partner pages, or a business contact at Samsung India.
   - Have ready: company profile, the live US app (link and screenshots), target countries, and the fact that the app is free with no data collection.
2. **The partnership request in Seller Office.** Only the seller group manager can see this.
   - **Membership → Partnership → Request.** Enter the **Content Manager's email address** (from the contract or 1:1 Q&A). If the group has no company info yet, you'll be asked for it here.
   - The Content Manager approves the request. Your group becomes **Partner Seller** and gets Samsung engineering support.
3. **Add the countries.** Open the app → **Service Country**, tick United Kingdom, the EU countries you want, Australia, India and Türkiye, then submit an update for verification.
   - **EU**: under the European Accessibility Act, an **EU Declaration of Conformity (DoC)** must be uploaded for EU countries (all except Bulgaria). Ask the Content Manager for Samsung's template.
   - Seller info must include a **registration number** for EU distribution (CIN, VAT or D-U-N-S).
   - The listing is English-only. That's allowed: English is the default language and covers all countries.
   - The privacy policy already covers GDPR and UK GDPR, KVKK (Türkiye), DPDP (India), the Australian Privacy Act and US laws.

## Where each asset goes

| Seller Office field | File | Official spec (7 Dec 2026) |
|---|---|---|
| App title | `listing.md` → App title | Must match `config.xml` `<name>` |
| Description (English) | `listing.md` → Description | ≤ 4000 characters |
| Search tags | `listing.md` → Search tags | ≥ 3, comma-separated |
| Category | `listing.md` → Lifestyle | Videos / Game / Sports / Lifestyle / Information / Education / etc. |
| Icon 512×423 | `images/icon-512x423.png` | 512×423, 24-bit PNG (RGB), < 300 KB |
| Icon 1920×1080: logo | `images/logo-1920x1080.png` | 1920×1080, 32-bit PNG (RGBA, transparent), < 300 KB |
| Icon 1920×1080: background | `images/background-1920x1080.jpg` | 1920×1080, 24-bit PNG or JPG, < 300 KB |
| Detail-page background (if asked separately) | `images/background-1920x1080.jpg` | 1920×1080 JPG, ≤ 2 MB (the docs disagree, 300 KB vs 2 MB; this file is 60 KB, so it fits both) |
| Screenshots 1–4 (in order) | `images/screenshot-1.jpg` … `screenshot-4.jpg` | At least 4, 1920×1080 JPG, < 500 KB each |
| App UI Description | `app-ui-description.pptx` | PPTX |
| Age rating | `listing.md` → Age rating table | All / 4+ / 12+ / 16+ / 18+ |
| Seller info / VOC | `listing.md` → Seller info | Support email, address, phone, registration number |
| Privacy Policy URL | hosted `privacy-policy.html` | Public URL |

Icon note: Samsung may round the corners of icons (a squircle mask), so the artwork keeps the snow globe and the title away from the edges.

## Refreshing the images later

The app's art is still changing (other sessions are removing third-party logos from the shops and finishing the art). When they're done:

```bash
store/capture.sh
```

That regenerates the four screenshots: it serves `tv-test/` locally and drives headless Chrome with saved settings for London, Yuki and Pearl. Then rebuild the UI deck:

```bash
python3 -m venv /tmp/pptx && /tmp/pptx/bin/pip install python-pptx && /tmp/pptx/bin/python store/src/make_ui_pptx.py
```

Check the four screenshots for any other company's logo before uploading. The logo and background icons come from `store/src/logo.html` and `store/src/background.html`; the 512×423 icon is a crop of the current train app icon (`design/icon/engine_1024.png`). If the app icon changes, redo it the same way.
