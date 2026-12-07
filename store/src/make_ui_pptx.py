"""Builds store/app-ui-description.pptx (Seller Office 'App UI Description'). Rerun after capture.sh.
Needs python-pptx:  python3 -m venv v && v/bin/pip install python-pptx && v/bin/python src/make_ui_pptx.py"""
import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
HERE = os.path.dirname(os.path.abspath(__file__)); ST = os.path.dirname(HERE); IMG = os.path.join(ST, 'images')
p = Presentation(); p.slide_width, p.slide_height = Inches(13.333), Inches(7.5)
NAVY, CREAM, GOLD = RGBColor(0x0b, 0x10, 0x30), RGBColor(0xfb, 0xf1, 0xd8), RGBColor(0xe7, 0xc2, 0x7a)
def slide(title, bullets, img=None):
    s = p.slides.add_slide(p.slide_layouts[6])
    s.background.fill.solid(); s.background.fill.fore_color.rgb = NAVY
    tb = s.shapes.add_textbox(Inches(.5), Inches(.3), Inches(12.3), Inches(.8)).text_frame
    tb.text = title; r = tb.paragraphs[0].runs[0]; r.font.size = Pt(30); r.font.color.rgb = GOLD; r.font.name = 'Georgia'
    left = Inches(.5)
    if img:
        s.shapes.add_picture(os.path.join(IMG, img), Inches(.5), Inches(1.3), width=Inches(7.6)); left = Inches(8.4)
    tf = s.shapes.add_textbox(left, Inches(1.3), Inches(13.333) - left - Inches(.4), Inches(5.8)).text_frame; tf.word_wrap = True
    for i, b in enumerate(bullets):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); para.text = b; para.space_after = Pt(8)
        for r in para.runs: r.font.size = Pt(16 if img else 18); r.font.color.rgb = CREAM
slide('Christmas Village: North Pole Express: App UI Description', [
    'A 3D North Pole village with live weather, a Christmas countdown, a daily advent ticket and carols.',
    'Free. No account, no ads, no purchases. English only. Controlled with the standard remote.',
    'Remote keys: ← → move between shops · ↑ on the cinema opens the Picture House · OK open/select · Back close, previous step, or exit confirmation on the home screen · Red: Aeris throws a snowball.',
    'Other keys (numbers, media keys, other colour keys) are not used.'])
slide('1 · First-run setup (first launch only)', [
    'Welcome → 4 short steps with a progress bar. "Where do you live?": 16 quick-pick cities or search by name (Open-Meteo geocoding).',
    'Then keep or rename the cat (Yuki) and dog (Pearl).', 'Then °C/°F and a 12- or 24-hour clock.',
    'Keys: arrows move, OK selects, Back goes to the previous step (on Welcome: exit).',
    'Saved on the TV only. Can be rerun from About → OK.'], 'screenshot-4.jpg')
slide('2 · Main Street (home screen)', [
    'Aeris walks to the focused shop, and its name appears at the bottom.',
    'Top-left: date, clock, live weather, air quality and the pets\' status. Top-right: Christmas countdown.',
    '← → move between shops. → on the last shop pans to the plaza side.',
    'Shops appear only for apps installed on this TV (read locally with getAppsInfo). OK opens that app, and the village returns when it is closed.',
    '↑ on the cinema: Picture House (3 film suggestions; ← → browse, OK opens the streaming app with the title to search, Back/↓ closes).',
    'OK on the crib: Nativity choir scene (any key returns).', 'Back: "Leave Christmas Village?" confirmation.'], 'screenshot-1.jpg')
slide('3 · Daily advent ticket', [
    'Once a day, after the remote has been still for a few seconds, Holly raises the golden ticket and punches today\'s star.',
    'A letter of the hidden word lights up. The scene closes by itself, and keys are ignored for the ~4 s punch.'], 'screenshot-2.jpg')
slide('4 · Four streets, 20 shops', [
    '→ on the last shop pans to the next street; ← on the first goes back. Street 2 has the carousel, bakery, Carols and About; streets 3 and 4 have more shops.',
    'Carols: a list of six carols. ↑ ↓ choose, OK plays or stops, Back closes.',
    'About: credits and data sources. OK reruns setup, Back closes.',
    'Offline: the weather and air panels hide, and everything else runs from the package.'], 'screenshot-3.jpg')
out = os.path.join(ST, 'app-ui-description.pptx'); p.save(out); print('saved', out)
