"""Segment seg_numbers_end of compose_dark.py (C, 55.5-79.4 s, frames 1333-1906). Runs inside compose_dark's namespace (exec), so it uses the shared helpers
without imports. Main area of one chat (others may edit too): see docs/PARALLEL_SEGMENTS.md. Do not define names that already exist in compose_dark.py."""

# ---------------------------------------------------------------- BY THE NUMBERS (u from the shot start; same schedule as dark_scene.py)
HL_T0, HL_STEP = 56.707 - 55.516, 1.191


def numbers(img, u):
    dur = SHOT['numbers']['t1'] - SHOT['numbers']['t0']
    img = plate(img, plate_in(SHOT['numbers']['t0'] + u), .70, 0, -150)   # the shrink for the check cards starts in this shot's last frames
    a = env(u, .3, dur, .5, .35)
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
    txt(d, f"{int(v4.PARTS['parts_total'] * ease((u - .4) / 1.2))}", 120, 310, 72, WHITE, a, 'SemiBold')
    txt(d, 'CAD ITEMS', 124, 342, 16, GREY, a, 'Regular', .12)
    txt(d, f"{int(v4.PARTS['line_items'] * ease((u - .5) / 1.2))}", 340, 310, 72, WHITE, a, 'SemiBold')
    txt(d, 'BOM LINES', 344, 342, 16, GREY, a, 'Regular', .12)
    txt(d, f"${v4.BUDGET['total'] * ease((u - .6) / 1.4):,.0f}", 120, 440, 72, WHITE, a, 'SemiBold')
    txt(d, 'BUDGET', 124, 472, 16, GREY, a, 'Regular', .12)
    cats = [(c['name'].split(' (')[0], c['usd']) for c in v4.BUDGET['categories']]
    p = ease((u - .7) / 1.2)
    cx, cy, R = 670, 360, 86
    ang = -90.
    for k, (lab, usd) in enumerate(cats):
        col = tuple(int(v4.DONUT[k][i:i + 2], 16) for i in (1, 3, 5))
        sw = 360 * usd / v4.BUDGET['total'] * p
        pop = 12 * lev if k == k_on else 0
        mid = math.radians(ang + sw / 2); ox, oy = pop * math.cos(mid), pop * math.sin(mid)
        dim = 1 if k_on < 0 or k == k_on else .45
        d.pieslice((cx - R + ox, cy - R + oy, cx + R + ox, cy + R + oy), ang, ang + sw, fill=(*col, round(235 * a * dim)))
        ang += sw
    d.ellipse((cx - R * .58, cy - R * .58, cx + R * .58, cy + R * .58), fill=(9, 13, 20, round(255 * a)))
    for k, (lab, usd) in enumerate(cats):
        ak = a * ease((u - .9 - .1 * k) / .4)
        y = 560 + 52 * k
        col = tuple(int(v4.DONUT[k][i:i + 2], 16) for i in (1, 3, 5))
        on = lev if k == k_on else 0.
        d.rounded_rectangle((120, y - 16, 134, y - 2), 3, fill=(*col, round(255 * ak)))
        tc = tuple(round(WHITE[i] + (ACC[i] - WHITE[i]) * on) for i in range(3))
        dimt = 1 if k_on < 0 or k == k_on else .6
        txt(d, lab if tlen(lab, 19) < 560 else lab[:56] + '...', 148, y, 19, tc, ak * dimt, 'SemiBold' if on > .5 else 'Light')
        txt(d, f'${usd:,}', 770, y, 19, tc, ak * dimt, 'Regular', anchor='rs')
    return over(img, lay)


# ---------------------------------------------------------------- section closes + stacked simulation cards (u from the shot start)
SIM = ROOT / 'outputs/chamber_process_film/assets/sim'
STRUCT = ROOT / 'cases/ch_review/baseline/S_gs1_chf345/cases/ch_chamber/runs/ch-gs1_structure_linear-20261114T170958Z-aeae589-dirty/figures'
CARDS = [('MESH \u2013 SHELL181, 19,817 ELEMENTS', SIM / 'S_ports_h0.0125_mesh.png', (150, 120, 900, 700)),   # hand-check card removed (user)
         ('FIRST BUCKLING MODE \u2013 \u03bb = 31.56', SIM / 'S_ports_h0.0125_mode1.png', (60, 140, 800, 700)),
         ('STATIC STRESS AT 1 ATM \u2013 VON MISES', STRUCT / 'S_ports_h0.0125_static_seqv_top.png', (60, 120, 790, 700)),   # user: replaces the look-alike no-port mode
         ('SIGHT LINES \u2013 P3 CAMERA AND P2 PROBE', SIM / 'gs1_f1_p3_sightline_and_p2_probe_top_view.png', (330, 130, 1030, 1060))]
CW, CH_, BAR = 420, 300, 38                                       # user 2026-11-17: version 2, a row of four cards along the bottom
CARD_IMG = {}


def card_tile(k):
    if k in CARD_IMG:
        return CARD_IMG[k]
    title, path, box = CARDS[k]
    tile = Image.new('RGBA', (CW, CH_), (0, 0, 0, 0)); d = ImageDraw.Draw(tile)
    d.rounded_rectangle((0, 0, CW - 1, CH_ - 1), 14, fill=(12, 17, 26, 236), outline=(255, 255, 255, 46))
    d.rounded_rectangle((0, 0, CW - 1, BAR), 14, fill=(22, 30, 44, 255)); d.rectangle((0, BAR - 14, CW - 1, BAR), fill=(22, 30, 44, 255))
    txt(d, title, 16, BAR * 2 // 3 + 1, 13, WHITE, 1, 'SemiBold', .04)
    im = Image.open(path).convert('RGB').crop(box)
    s = min((CW - 24) / im.width, (CH_ - BAR - 20) / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.Resampling.LANCZOS)
    tile.paste(im, ((CW - im.width) // 2, BAR + (CH_ - BAR - im.height) // 2))
    CARD_IMG[k] = tile
    return tile


def plate_in(t):
    """User 2026-11-17: the plate starts shrinking at frame 1556 and settles at frame 1575 (about 0.8 s)."""
    return ease((t - 1555 / FPS) / (19 / FPS))


def plate(img, p, s, dx, dy):
    """Shrinks the 3D frame by s and moves it by (dx, dy) at weight p, on its own dark background, so the cards get free space."""
    if p <= 0:
        return img
    s = 1 - (1 - s) * p; w, h = round(W * s), round(H * s)
    bg = Image.new('RGBA', (W, H), img.getpixel((4, H - 4))[:3] + (255,))
    small = img.resize((w, h), Image.Resampling.LANCZOS)
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rectangle((150, 110, w - 150, h - 110), fill=255)
    bg.paste(small, (round((W - w) / 2 + dx * p), round((H - h) / 2 + dy * p)), m.filter(ImageFilter.GaussianBlur(70)))
    return bg


def close(img, u):
    hold = 69.5 - SHOT['close']['t0']
    back = SHOT['close']['t1'] - SHOT['close']['t0']               # plate is full size again at the cut to the end title
    img = plate(img, plate_in(SHOT['close']['t0'] + u) * ease((back - u) / .45), .70, 0, -150)
    for k in range(len(CARDS)):
        a = ease((u - BEAT * k) / .35) * ease((hold - u) / .3)      # one card per beat from bar 27
        if a <= 0:
            continue
        tile = card_tile(k).copy(); tile.putalpha(tile.getchannel('A').point(lambda v: round(v * a)))
        lay = layer(); lay.alpha_composite(tile, (96 + 438 * k, 700 + round(40 * (1 - a)))); img = over(img, lay)
    a = env(u, BEAT * 4, hold, .4, .3)
    lay = layer(); d = ImageDraw.Draw(lay)
    txt(d, 'Linear eigenvalue screening, requirement \u03bb of at least 3. Refining the mesh from 25 to 12.5 mm changes \u03bb by 1.5 %.',
        96, 1048, 20, GREY, a)
    return over(img, lay)


# ---------------------------------------------------------------- end title (bar 29, before the music fade at 72.19 s)
def hero_title(img, u):
    a = env(u, 0.0, END - SHOT['hero']['t0'] - .4, .9, .6)
    arr = np.asarray(img, np.float32); arr[..., :3] *= 1 - .55 * a; img = Image.fromarray(np.uint8(arr))
    lay = layer(); d = ImageDraw.Draw(lay)
    for k, s in enumerate(('ENGINEERING THE VACUUM FACILITY', 'FOR ELECTRIC PROPULSION RESEARCH')):
        ak = a * ease((u - .3 * k) / .8)
        txt(d, s, 960 - tlen(s, 50, 'SemiBold', .08) / 2, 500 + 64 * k, 50, WHITE, ak, 'SemiBold', .08)
    a2 = a * ease((u - 1.0) / .8)
    txt(d, 'Ion-i High Vacuum Chamber', 960, 650, 28, ACC, a2, 'Regular', anchor='ms')
    txt(d, 'Design study  |  CAD visualization  |  November 2026', 960, 692, 19, GREY, a2 * .9, 'Light', anchor='ms')
    return over(img, lay)


# ---------------------------------------------------------------- sponsor endings (user 2026-11-17: three previews; 'orig' stays the default)
HERO_LAYOUT = os.environ.get('HERO_LAYOUT', 'split')     # user 2026-11-17: version B chosen
BAR30 = 72.19 - 69.808                                             # bar line 30 from the shot start; the music closes from here
WELCOME = 'We welcome sponsors and partners who would like to support this project.'   # user wording; details go by e-mail


def gtxt(d, *args, **kw):
    """ImageDraw on an RGBA layer replaces pixels, so text drawn at alpha 0 would erase what lies under it: skip invisible text."""
    a = args[5] if len(args) > 5 else kw.get('a', 1.)
    if a > .004:
        txt(d, *args, **kw)


def darken(img, k):
    arr = np.asarray(img, np.float32); arr[..., :3] *= 1 - k; return Image.fromarray(np.uint8(arr))


def hero(img, u):
    if HERO_LAYOUT == 'orig':
        return hero_title(img, u)
    end = END - SHOT['hero']['t0'] - .4
    if HERO_LAYOUT == 'centre':                                     # A: chamber lower, title then the welcome line on bar 30
        img = plate(img, ease(u / 1.2), .70, 0, 210)
        img = darken(img, .3 * env(u, 0, end, .9, .6)); lay = layer(); d = ImageDraw.Draw(lay)
        a1 = env(u, .3, end, .8, .6)
        gtxt(d, 'Ion-i High Vacuum Chamber', 960, 250, 54, WHITE, a1, 'SemiBold', .03, anchor='ms')
        gtxt(d, 'Design study  |  November 2026', 960, 300, 20, GREY, a1 * ease((u - .8) / .6), 'Light', anchor='ms')
        a2 = env(u, BAR30, end, .9, .6)
        if a2 > .004:
            d.line((900, 345, 1020, 345), fill=(*ACC, round(255 * a2)), width=2)
        gtxt(d, WELCOME, 960, 400, 30, (225, 232, 238), a2, 'Light', .01, anchor='ms')
        return over(img, lay)
    if HERO_LAYOUT == 'split':                                      # B, plan 1 (user 2026-11-17): title, then the welcome card with the film's blue label bar
        b30, b31, b32 = BAR30, BAR30 + 4 * BEAT, BAR30 + 8 * BEAT   # bar lines 30, 31, 32 from the shot start
        push = .045 * ease((u - b30) / (end - b30))                 # slow push-in so the long hold keeps moving
        img = plate(img, ease(u / 1.2), .82 * (1 + push), 420, 0)
        img = darken(img, .2 * env(u, 0, end, .9, .6)); lay = layer(); d = ImageDraw.Draw(lay)
        a = env(u, .3, end, .8, .6)
        t_out = 1 - ease((u - b30 + .1) / .5)                       # bar 30: the title leaves completely
        gtxt(d, 'ION-I HIGH VACUUM CHAMBER', 130, 430, 20, ACC, a * t_out, 'Regular', .18)
        gtxt(d, 'Engineering the vacuum facility', 130, 500, 46, WHITE, a * t_out * ease((u - .4) / .7), 'SemiBold', .02)
        gtxt(d, 'for electric propulsion research', 130, 556, 46, WHITE, a * t_out * ease((u - .7) / .7), 'SemiBold', .02)
        rest = 1 - ease((u - b32) / 1.0)                            # bar 32: only the big words stay with the chamber
        bar = ease((u - b30 - .2) / .7)
        if bar * a * rest > .004:                                   # blue bar grows downward, the label mark used across the film
            d.rectangle((130, 440, 133, 440 + round(220 * bar)), fill=(*ACC, round(255 * a * rest)))
        line = lambda t0: (a * ease((u - b30 - t0) / .5), round(24 * (1 - ease((u - b30 - t0) / .5))))
        al, dx = line(.35); gtxt(d, 'We welcome', 160 - dx, 482, 28, (215, 224, 232), al * rest, 'Light', .02)
        al, dx = line(.6); gtxt(d, 'SPONSORS', 156 - dx, 566, 72, WHITE, al, 'SemiBold', .06)
        al, dx = line(.85); gtxt(d, 'AND PARTNERS', 156 - dx, 640, 72, WHITE, al, 'SemiBold', .06)
        al, dx = line(1.2); gtxt(d, 'who would like to support this project.', 160 - dx, 712, 28, (215, 224, 232), al * rest, 'Light', .02)
        img = over(img, lay)
        k = (u - b31) / 1.3                                        # bar 31: one light sweep across the words and the steel
        if 0 < k < 1:
            arr = np.asarray(img, np.float32); xs = np.arange(W)[None, :] + .35 * np.arange(H)[:, None]
            band = np.exp(-((xs - (-400 + 2900 * ease(k))) / 110.) ** 2) * math.sin(math.pi * k)
            arr[..., :3] *= 1 + .45 * band[..., None]; img = Image.fromarray(np.uint8(np.clip(arr, 0, 255)))
        return img
    # C 'title': the original end title, replaced by the welcome line on bar 30
    a = env(u, 0.0, end, .9, .6)
    img = darken(img, .55 * a); lay = layer(); d = ImageDraw.Draw(lay)
    out = 1 - ease((u - BAR30 + .4) / .5)
    for k, s in enumerate(('ENGINEERING THE VACUUM FACILITY', 'FOR ELECTRIC PROPULSION RESEARCH')):
        gtxt(d, s, 960 - tlen(s, 50, 'SemiBold', .08) / 2, 500 + 64 * k, 50, WHITE, a * out * ease((u - .3 * k) / .8), 'SemiBold', .08)
    a2 = a * ease((u - BAR30) / .9)
    gtxt(d, 'We welcome sponsors and partners', 960, 520, 44, WHITE, a2, 'SemiBold', .02, anchor='ms')
    gtxt(d, 'who would like to support this project.', 960, 578, 44, WHITE, a2 * ease((u - BAR30 - .3) / .7), 'SemiBold', .02, anchor='ms')
    a3 = a * ease((u - 1.0) / .8)
    gtxt(d, 'Ion-i High Vacuum Chamber', 960, 680, 28, ACC, a3, 'Regular', anchor='ms')
    gtxt(d, 'Design study  |  CAD visualization  |  November 2026', 960, 722, 19, GREY, a3 * .9, 'Light', anchor='ms')
    return over(img, lay)
