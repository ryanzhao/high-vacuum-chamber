"""Dark film v2, main part (preview 3, After Hours cut): 2D layers over the dark 3D frames (presentation only).
  .venv python -B compose_dark.py [a-b]   -> work/chamber_dark2/comp_v4/f####.png (film frame = 396 intro frames + m)
3D frames work/chamber_dark2/r3d_v4/m####.png and build anchors anchors_v4/m####.json (dark_scene.py --out r3d_v4 --anchors anchors_v4);
Preview 2 version: compose_dark_v2.py.
stepped previews are held (nearest earlier rendered frame of the same shot). Timeline: docs/timeline.json; all overlay times are relative
to the start of their shot. Numbers on screen: outputs/chamber_process_film/docs (parts_stats.json, budget.json), build_steps.json, the
process-film fact table (R2, S2, D4). Preview 3: no status or "illustrative" tags on screen (user 2026-11-16).
"""
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'outputs/chamber_showcase_dark2'
R3D, ANCH, DST = (ROOT / 'work/chamber_dark2' / p for p in ('r3d_v4', 'anchors_v4', 'comp_v4'))
PDOCS = ROOT / 'outputs/chamber_process_film/docs'
TL = json.loads((OUT / 'docs/timeline_v3.json').read_text(encoding='utf-8'))
PARTS = json.loads((PDOCS / 'parts_stats.json').read_text(encoding='utf-8-sig'))
BUDGET = json.loads((PDOCS / 'budget.json').read_text(encoding='utf-8-sig'))
STEPS = json.loads((ROOT / 'work/chamber_process/build_steps.json').read_text(encoding='utf-8-sig'))
APPEAR = np.sort(np.array(list(STEPS['appear_s'].values()), float))
W, H, FPS, INTRO = 1920, 1080, 24, 396
WHITE, GREY, ACC = (238, 242, 246), (150, 164, 180), (77, 184, 255)
SHOT = {s['id']: s for s in TL['shots']}
END = TL['shots'][-1]['t1']
SECTION = {'build': '01  BUILD', 'sims': '06  CHECKS', 'numbers': '07  BY THE NUMBERS'}
P5_T = 31.696 - 24.55                                              # tour: bar 13, the move into the chamber starts (dark_scene.py)


def tour_section(u):
    return ('02  PUMP-DOWN' if u < P5_T + .6 else '03  CRYOSORPTION' if u < P5_T + 7.6 else
            '04  COOLING' if u < P5_T + 15.0 else '05  DIAGNOSTIC ACCESS')
# build callouts per step: (anchor group from dark_scene.ANCHOR_GROUPS, title, one-line explanation); text follows build_steps.json
CALLOUTS = {1: [('shell', 'VACUUM VESSEL', '304 stainless steel, 600 mm bore, 6 mm wall')],
            2: [('ports', 'TEN SHELL PORTS', 'ISO-K, ISO-F and KF bases, P1-P10')],
            3: [('saddles', 'SADDLES', 'Two welded saddles carry the vessel')],
            4: [('pads', 'WELDED PADS AND STUDS', 'Laser-cut 304, 30 mounting points')],
            5: [('extrusions', 'ALUMINIUM EXTRUSIONS', '2020 and 4040 beams on the pads')],
            6: [('fasteners', 'FASTENERS', 'Nuts, washers, screws and brackets')],
            7: [('deck', 'EXTRUSION DECK', 'Cross members and graphite cover')],
            8: [('liner', 'GRAPHITE LINER', 'Flat 6 mm facets, cut at the ports')],
            9: [('panels', 'CARBON ADSORBER PANELS', 'Activated carbon on LN2-cooled copper panels')],
            10: [('ln2', 'LN2 NETWORK', 'Headers, branches and feed legs')],
            11: [('thruster', 'ELECTRIC THRUSTER', 'Argon propellant'),
                 ('coil', 'YBCO SUPERCONDUCTING COIL', "Provides the thruster's applied magnetic field")],
            12: [('cryo', 'CRYOCOOLER', 'STI Hybrid 98 on port P1, cools the coil')],
            13: [('p3p2', 'WINDOW P3 AND PROBE PLATE P2', 'DN200 ISO-F modules')],
            14: [('rear', 'REAR CLOSURE', '20 mm plate, four service plates')],
            15: [('target', 'PLUME TARGET', '0.50 m, water-cooled graphite tiles')],
            16: [('door', 'FRONT DOOR', '18 mm door and door window D-W')],
            17: [('pump', 'TURBOMOLECULAR PUMP', 'Edwards EXT255H on port P5')]}


def ease(v):
    v = max(0., min(1., v)); return v * v * (3 - 2 * v)


def env(u, a, b, fi=.4, fo=.4):
    return ease((u - a) / fi) * ease((b - u) / fo)


FONTS = {}


def font(size, var='Light'):
    k = (size, var)
    if k not in FONTS:
        f = ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf', size); f.set_variation_by_name(var.encode()); FONTS[k] = f
    return FONTS[k]


def txt(d, s, x, y, size, col=WHITE, a=1., var='Light', track=0., anchor='ls'):
    f = font(size, var)
    if track == 0 or anchor != 'ls':
        d.text((x, y), s, font=f, fill=(*col, round(255 * a)), anchor=anchor); return f.getlength(s)
    x0 = x
    for ch in s:
        d.text((x, y), ch, font=f, fill=(*col, round(255 * a)), anchor='ls'); x += f.getlength(ch) + size * track
    return x - x0


def tlen(s, size, var='Light', track=0.):
    f = font(size, var); return sum(f.getlength(c) + size * track for c in s) if track else f.getlength(s)


def layer():
    return Image.new('RGBA', (W, H))


def over(img, lay):
    return Image.alpha_composite(img, lay)


def card(d, box, a):
    d.rounded_rectangle(box, 14, fill=(9, 13, 20, round(170 * a)), outline=(255, 255, 255, round(34 * a)))


def bg_dark():
    yy = np.linspace(0, 1, H)[:, None, None]
    g = np.exp(-((yy - .62) / .22) ** 2)
    a = np.array([3, 4, 8], np.float32) * (1 - g) + np.array([12, 20, 34], np.float32) * g
    return Image.fromarray(np.uint8(np.broadcast_to(a, (H, W, 3)))).convert('RGBA')


BG = None


def held(m, sh, folder, ext):
    lo = 1 + round(sh['t0'] * FPS)
    k = m
    while k >= lo and not (folder / f'm{k:04d}{ext}').exists():
        k -= 1
    if k < lo:
        k = m
        while not (folder / f'm{k:04d}{ext}').exists():
            k += 1
    return folder / f'm{k:04d}{ext}'


def frame3d(m, sh):
    im = Image.open(held(m, sh, R3D, '.png')).convert('RGBA')
    return im if im.size == (W, H) else im.resize((W, H), Image.Resampling.BICUBIC)


# ---------------------------------------------------------------- common overlays
def hud(img, t, sid, u=0.):
    a = env(t, .3, SHOT['hero']['t0'] + 2.2, .6, .6) * .6
    label = tour_section(u) if sid == 'tour' else SECTION.get(sid)
    if a <= 0 or label is None:
        return img
    lay = layer(); d = ImageDraw.Draw(lay)
    txt(d, 'ION-I HIGH VACUUM CHAMBER  /  DESIGN STUDY - CAD VISUALIZATION', 96, 62, 15, WHITE, a, 'Regular', .14)
    txt(d, label, 96, 90, 15, ACC, a, 'Regular', .14)
    return over(img, lay)


def caption(img, u, title, sub, a0, a1, tag=None, y=968):
    a = env(u, a0, a1, .45, .35)
    if a <= 0:
        return img
    lay = layer(); d = ImageDraw.Draw(lay)
    w = max(tlen(title, 36, 'SemiBold'), tlen(sub, 22)) + 70
    dy = 14 * (1 - ease((u - a0) / .5))
    card(d, (80, y - 98 + dy, 80 + w, y + 22 + dy), a)
    d.rectangle((96, y - 78 + dy, 99, y + 4 + dy), fill=(*ACC, round(255 * a)))
    txt(d, title, 116, y - 38 + dy, 36, WHITE, a, 'SemiBold')
    txt(d, sub, 116, y - 2 + dy, 22, GREY, a)
    if tag:
        tw = tlen(tag, 15, 'Regular', .12)
        d.rounded_rectangle((80, y - 140 + dy, 80 + tw + 34, y - 110 + dy), 6, outline=(*ACC, round(200 * a)), width=1)
        txt(d, tag, 97, y - 119 + dy, 15, ACC, a, 'Regular', .12)
    return over(img, lay)


def callout(d, anchor, title, sub, u):
    """Leader-line callout (first-showcase style): ring on the part, elbow leader, uppercase title and one plain line."""
    ax, ay = anchor
    g = ease(u / .35); a = ease((u - .15) / .35)
    w = max(tlen(title, 30, 'SemiBold', .06), tlen(sub, 21)) + 20
    right = ax <= 1100
    lx = ax + 260 if right else ax - 360 - w
    lx = min(max(lx, 96), 1824 - w); ly = min(max(ay - 150, 140), 820)
    cx = lx - 14 if right else lx + w + 14
    cy = ly + 30
    ex = cx - 40 if right else cx + 40
    r = 10
    d.ellipse((ax - r, ay - r, ax + r, ay + r), outline=(*WHITE, round(230 * g)), width=2)
    d.ellipse((ax - 4, ay - 4, ax + 4, ay + 4), fill=(*ACC, round(255 * g)))
    pts = [(ax, ay), (ex, cy), (cx, cy)]
    seg1 = math.dist(pts[0], pts[1]); seg2 = math.dist(pts[1], pts[2]); L = (seg1 + seg2) * g
    if L <= seg1:
        q = L / max(seg1, 1e-6); d.line((ax, ay, ax + (ex - ax) * q, ay + (cy - ay) * q), fill=(*WHITE, 200), width=2)
    else:
        q = (L - seg1) / max(seg2, 1e-6); d.line((ax, ay, ex, cy), fill=(*WHITE, 200), width=2)
        d.line((ex, cy, ex + (cx - ex) * q, cy), fill=(*WHITE, 200), width=2)
    if a > 0:
        d.rounded_rectangle((lx - 16, ly - 2, lx + w + 10, ly + 82), 10, fill=(6, 9, 14, round(170 * a)))   # backing over bright metal
        d.rectangle((lx - 4, ly + 4, lx - 1, ly + 66), fill=(*ACC, round(255 * a)))
        txt(d, title, lx + 12, ly + 36, 30, WHITE, a, 'SemiBold', .06)
        txt(d, sub, lx + 12, ly + 66, 21, GREY, a)




# ---------------------------------------------------------------- segments (u = time since the start of the shot)
def inv_map(sh, s):
    """Main-part time at which the build reaches process-scene time s (inverse of the piecewise 'map')."""
    mp = sh['map']
    for (ta, sa), (tb, sb) in zip(mp, mp[1:]):
        if s <= sb:
            return ta + (s - sa) * (tb - ta) / (sb - sa)
    return mp[-1][0]


def scene_s(sh, t):
    mp = sh['map']
    for (ta, sa), (tb, sb) in zip(mp, mp[1:]):
        if t <= tb:
            return sa + (t - ta) * (sb - sa) / (tb - ta)
    return mp[-1][1]


def build(img, u, m):
    sh = SHOT['build']
    s = scene_s(sh, u)
    rows = STEPS['steps']
    anchors = json.loads(held(m, sh, ANCH, '.json').read_text(encoding='utf-8'))
    lay = layer(); d = ImageDraw.Draw(lay)
    for i, row in enumerate(rows):
        nxt = inv_map(sh, rows[i + 1]['t0']) if i + 1 < len(rows) else sh['t1'] - sh['t0'] + .3
        for k, (gid, title, sub) in enumerate(CALLOUTS[row['step']]):
            t0 = inv_map(sh, row['t0']) - .1 + .4 * k
            end = max(nxt + .15, t0 + 1.0)                          # every callout stays at least 1 s
            a = ease((end - u) / .3)
            if u < t0 or a <= 0 or gid not in anchors or not anchors[gid][2]:
                continue
            sub_l = layer(); callout(ImageDraw.Draw(sub_l), anchors[gid][:2], title, sub, u - t0)
            sub_l.putalpha(sub_l.getchannel('A').point(lambda v: round(v * a)))
            lay.alpha_composite(sub_l)
    cur = max((r for r in rows if r['t0'] - .2 <= s), key=lambda r: r['t0'], default=None)
    a = env(u, .4, sh['t1'] - sh['t0'] + 1, .5, .4)
    if cur:
        txt(d, f"STEP {cur['step']:02d} / {len(rows)}", 1824, 900, 18, ACC, a, 'Regular', .12, anchor='rs')
        txt(d, f"{int(np.searchsorted(APPEAR, s, side='right'))}", 1824, 980, 64, WHITE, a, 'SemiBold', anchor='rs')
        txt(d, f"/ {STEPS['total']} CAD ITEMS", 1824, 1012, 16, GREY, a, 'Regular', .1, anchor='rs')
    ab = env(u, .3, 5.0, .5, .5)                                    # design brief (replaces the requirement card)
    if ab > 0:
        d.rectangle((96, 930, 99, 1010), fill=(*ACC, round(255 * ab)))
        txt(d, 'DESIGN BRIEF', 116, 950, 16, ACC, ab, 'SemiBold', .14)
        txt(d, 'A high-vacuum chamber for electric propulsion research', 116, 982, 24, WHITE, ab, 'Regular')
        txt(d, '600 mm bore \u00d7 1000 mm  \u00b7  304 stainless steel  \u00b7  0.03 Pa at about 1 mg/s argon', 116, 1010, 19, GREY, ab)
    return over(img, lay)


def tour(img, u):
    img = caption(img, u, 'Pumping the gas out', 'Molecules leave through port P5 to the EXT255H turbopump', .4, P5_T - .1)
    a = env(u, .6, P5_T - .1, .5, .35)
    if a > 0:
        frac = 1.0 if u < .9 else math.exp(-(u - .9) / 1.7)
        lay = layer(); d = ImageDraw.Draw(lay)
        card(d, (1500, 130, 1840, 230), a)
        txt(d, 'GAS IN THE CHAMBER', 1530, 172, 16, GREY, a, 'Regular', .12)
        d.rounded_rectangle((1530, 196, 1810, 212), 8, fill=(255, 255, 255, round(30 * a)))
        d.rounded_rectangle((1530, 196, 1530 + max(16, 280 * frac), 212), 8, fill=(*ACC, round(255 * a)))
        img = over(img, lay)
    c0, c1 = P5_T + 1.3, P5_T + 7.2
    img = caption(img, u, 'Activated-carbon cryosorption panels', 'Cooled to 77 K, the carbon traps argon molecules on its surface', c0, c1)
    a = env(u, c0 + .3, c1, .5, .35)
    if a > 0:                                                      # why the panels are needed (process-film calc book, D4)
        lay = layer(); d = ImageDraw.Draw(lay)
        card(d, (1180, 610, 1840, 900), a)
        txt(d, 'WHY IT IS NEEDED', 1216, 664, 18, ACC, a, 'SemiBold', .14)
        rows = [('Turbopump alone: about 0.54 Pa at 1 mg/s argon', WHITE), ('Design target: 0.03 Pa', ACC),
                ('The cold panels add argon pumping speed inside the chamber.', GREY)]
        for k, (s, col) in enumerate(rows):
            ak = a * ease((u - c0 - .5 - 1.3 * k) / .5)
            txt(d, s, 1216, 724 + 52 * k, 24 if k < 2 else 21, col, ak, 'SemiBold' if k < 2 else 'Light')
        img = over(img, lay)
    img = caption(img, u, 'LN2 cooling network', 'Liquid nitrogen feeds the panels from the rear plate', P5_T + 8.5, P5_T + 10.8)
    img = caption(img, u, 'Water-cooled plume target', 'Water carries the plume heat out through the door', P5_T + 12.1, P5_T + 14.0)
    w0 = P5_T + 15.3
    a = env(u, w0, SHOT['tour']['t1'] - SHOT['tour']['t0'] - .2, .5, .35)
    if a > 0:
        lay = layer(); d = ImageDraw.Draw(lay)
        txt(d, 'SEE WHILE YOU MEASURE', 96, 190, 44, WHITE, a, 'SemiBold', .06)
        txt(d, 'Windows P3 and D-W see the thruster exit', 96, 232, 22, GREY, a)
        txt(d, 'while the P2 probe moves in', 96, 264, 22, GREY, a)
        img = over(img, lay)
    return caption(img, u, 'Two camera views and a probe', 'P3 side window  |  D-W door window  |  P2 probe port', w0 + .4,
                   SHOT['tour']['t1'] - SHOT['tour']['t0'] - .2)


SIMS = [('S_ports_h0.0125_mesh.png', (150, 120, 900, 700), 'Shell model with ports', 'Ansys MAPDL, 12.5 mm shell elements'),
        ('S_ports_h0.0125_mode1.png', (60, 140, 800, 700), 'First buckling mode', 'Linear eigenvalue factor 31.56  |  screening requirement 3')]
SIM_IMG = {}


def sims(img, u):
    dur = SHOT['sims']['t1'] - SHOT['sims']['t0']
    lay = layer(); d = ImageDraw.Draw(lay)
    a = env(u, .2, dur - .2, .5, .35)
    txt(d, 'CHECKS BY SIMULATION', 96, 160, 20, ACC, a, 'SemiBold', .14)
    txt(d, 'Screening results on the design model; not a test or a certification', 96, 196, 20, GREY, a)
    img = over(img, lay)
    for k, (f, box, title, sub) in enumerate(SIMS):
        ak = a * ease((u - .4 - .4 * k) / .5)
        if ak <= 0:
            continue
        if f not in SIM_IMG:
            im = Image.open(ROOT / 'outputs/chamber_process_film/assets/sim' / f).convert('RGB').crop(box)
            s = min(780 / im.width, 560 / im.height); SIM_IMG[f] = im.resize((round(im.width * s), round(im.height * s)), Image.Resampling.LANCZOS)
        im = SIM_IMG[f]
        cx, top = 520 + 880 * k, 250
        tile = Image.new('RGBA', (im.width + 16, im.height + 16), (255, 255, 255, 30)); tile.paste(im, (8, 8)); tile.putalpha(round(255 * ak))
        lay = layer(); lay.alpha_composite(tile, (round(cx - tile.width / 2), round(top + 20 * (1 - ak))))
        d = ImageDraw.Draw(lay); yb = top + tile.height + 70
        txt(d, title, cx - tile.width / 2, yb, 28, WHITE, ak, 'SemiBold')
        txt(d, sub, cx - tile.width / 2, yb + 36, 19, GREY, ak)
        img = over(img, lay)
    return img


DONUT = ['#4db8ff', '#2f7fc1', '#7fd1ff', '#ffb454', '#9ad0c2', '#c79bff', '#6f8aa6']
HL_T0, HL_STEP = 56.707 - 55.516, 1.191                            # same schedule as dark_scene.py (half-bar steps on the beat)
NUM_OUT = SHOT['numbers']['t1'] - SHOT['numbers']['t0'] - 1.5


def numbers(img, u):
    a = env(u, .3, NUM_OUT, .5, .4)
    if a <= 0:
        return img
    k_on = int((u - HL_T0) // HL_STEP) if u >= HL_T0 else -1
    lev = 0.
    if 0 <= k_on < 7:
        h0 = HL_T0 + k_on * HL_STEP
        lev = ease((u - h0) / .15) * (1 - ease((u - (h0 + HL_STEP - .25)) / .25))
    lay = layer(); d = ImageDraw.Draw(lay)
    card(d, (80, 150, 800, 930), a)
    txt(d, 'BY THE NUMBERS', 120, 214, 20, ACC, a, 'SemiBold', .14)
    txt(d, f"{int(PARTS['parts_total'] * ease((u - .4) / 1.2))}", 120, 310, 72, WHITE, a, 'SemiBold')
    txt(d, 'CAD ITEMS', 124, 342, 16, GREY, a, 'Regular', .12)
    txt(d, f"{int(PARTS['line_items'] * ease((u - .5) / 1.2))}", 340, 310, 72, WHITE, a, 'SemiBold')
    txt(d, 'BOM LINES', 344, 342, 16, GREY, a, 'Regular', .12)
    txt(d, f"${BUDGET['total'] * ease((u - .6) / 1.4):,.0f}", 120, 440, 72, WHITE, a, 'SemiBold')
    txt(d, 'BUDGET', 124, 472, 16, GREY, a, 'Regular', .12)
    cats = [(c['name'].split(' (')[0], c['usd']) for c in BUDGET['categories']]
    p = ease((u - .7) / 1.2)
    cx, cy, R = 670, 360, 86
    ang = -90.
    for k, (lab, usd) in enumerate(cats):
        col = tuple(int(DONUT[k][i:i + 2], 16) for i in (1, 3, 5))
        sw = 360 * usd / BUDGET['total'] * p
        pop = 12 * lev if k == k_on else 0
        mid = math.radians(ang + sw / 2); ox, oy = pop * math.cos(mid), pop * math.sin(mid)
        dim = 1 if k_on < 0 or k == k_on else .45
        d.pieslice((cx - R + ox, cy - R + oy, cx + R + ox, cy + R + oy), ang, ang + sw, fill=(*col, round(235 * a * dim)))
        ang += sw
    d.ellipse((cx - R * .58, cy - R * .58, cx + R * .58, cy + R * .58), fill=(9, 13, 20, round(255 * a)))
    for k, (lab, usd) in enumerate(cats):
        ak = a * ease((u - .9 - .1 * k) / .4)
        y = 560 + 52 * k
        col = tuple(int(DONUT[k][i:i + 2], 16) for i in (1, 3, 5))
        on = lev if k == k_on else 0.
        d.rounded_rectangle((120, y - 16, 134, y - 2), 3, fill=(*col, round(255 * ak)))
        tc = tuple(round(WHITE[i] + (ACC[i] - WHITE[i]) * on) for i in range(3))
        txt(d, lab if tlen(lab, 19) < 560 else lab[:56] + '...', 148, y, 19, tc, ak * (1 if k_on < 0 or k == k_on else .6), 'SemiBold' if on > .5 else 'Light')
        txt(d, f'${usd:,}', 770, y, 19, tc, ak * (1 if k_on < 0 or k == k_on else .6), 'Regular', anchor='rs')
    return over(img, lay)


TITLE_U = 69.808 - 67.426                                          # bar 29: title (make_dark_audio.py keeps the music untouched)


def hero(img, u):
    a = env(u, TITLE_U, 10.9, .9, .6)
    arr = np.asarray(img, np.float32); arr[..., :3] *= 1 - .55 * a; img = Image.fromarray(np.uint8(arr))   # end-card dim
    lay = layer(); d = ImageDraw.Draw(lay)
    for k, s in enumerate(('ENGINEERING THE VACUUM FACILITY', 'FOR ELECTRIC PROPULSION RESEARCH')):
        ak = a * ease((u - TITLE_U - .3 * k) / .8)
        txt(d, s, 960 - tlen(s, 50, 'SemiBold', .08) / 2, 500 + 64 * k, 50, WHITE, ak, 'SemiBold', .08)
    a2 = a * ease((u - TITLE_U - 1.0) / .8)
    txt(d, 'Ion-i High Vacuum Chamber', 960, 650, 28, ACC, a2, 'Regular', anchor='ms')
    txt(d, 'Design study  |  CAD visualization  |  November 2026', 960, 692, 19, GREY, a2 * .9, 'Light', anchor='ms')
    return over(img, lay)


SEG = {'tour': tour, 'sims': sims, 'numbers': numbers, 'hero': hero}
CUTS = [SHOT['sims']['t0'], SHOT['numbers']['t0']]                # chapter dips only; build-tour and numbers-hero are continuous


def frame(m):
    global BG
    t = (m - 1) / FPS
    sh = next(s for s in TL['shots'] if s['t0'] <= t < s['t1'] + 1e-9)
    u = t - sh['t0']
    if sh['kind'] == '2d':
        BG = BG or bg_dark(); img = BG.copy()
    else:
        img = frame3d(m, sh)
    if sh['id'] == 'numbers':                                      # soft vignette on the card side
        v = np.clip(1 - np.linspace(0, 1, W) / .6, 0, 1)[None, :, None] ** 1.5
        arr = np.asarray(img, np.float32); arr[..., :3] *= 1 - .45 * v * env(u, 0, NUM_OUT + .4, .5, .6); img = Image.fromarray(np.uint8(arr))
    img = build(img, u, m) if sh['id'] == 'build' else SEG[sh['id']](img, u)
    img = hud(img, t, sh['id'], u)
    dip = max([0.] + [1 - abs(t - c) / .25 for c in CUTS])
    fade = max(dip, 1 - ease(t / .5), ease((t - (END - 1.2)) / 1.2))
    out = img.convert('RGB')
    if fade > 0:
        out = Image.blend(out, Image.new('RGB', (W, H)), min(1., fade))
    out.save(DST / f'f{INTRO + m:04d}.png', compress_level=3)
    return m


if __name__ == '__main__':
    DST.mkdir(parents=True, exist_ok=True)
    lo, hi = (int(x) for x in sys.argv[1].split('-')) if len(sys.argv) > 1 else (1, round(END * FPS))
    with ProcessPoolExecutor(max_workers=8) as pool:
        n = len(list(pool.map(frame, range(lo, hi + 1), chunksize=6)))
    print('DARK COMP', n, 'frames ->', DST)
