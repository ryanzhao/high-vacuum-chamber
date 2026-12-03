"""Dark film 5 (music audio/dark_film_v7.wav, 79.4 s): 2D layers over the dark 3D frames and the real firing footage (presentation only).
  .venv python -B compose_dark.py [a-b] [--r3d r3d_v6 --anchors anchors_v6 --dst comp_v6] [--frames 1,2,3]
Film frame m = 1 + round(24 t) on the film clock (= music clock, docs/timeline.json). 3D frames work/chamber_dark2/<r3d>/m####.png and
callout anchors <anchors>/m####.json come from dark_scene.py; stepped previews are held (nearest rendered frame of the same shot).
Footage A/B/C: work/chamber_process/intro/src_fire (extract_fire.py); award band, thrust chart and source label from compose_intro_burst.py.
Drawing helpers, build callouts and the CAD/budget numbers are shared with preview 3 (compose_dark_v4.py). No tags of any kind on screen.
Numbers: parts_stats.json, budget.json, build_steps.json, process-film fact table (S1, S2, D4), structure run
ch-gs1_structure_linear-20261114T170958Z (lambda 31.56 with ports, 31.29 without, 19,817 elements), sight lines ch-gs1_calcs-20261115T223844Z.
"""
import json
import math
import os
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compose_dark_v4 as v4  # noqa: E402  (helpers: txt, tlen, card, caption, callout, layer, over, bg_dark, CALLOUTS, data)

ease, env, txt, tlen, card, caption, callout, layer, over = v4.ease, v4.env, v4.txt, v4.tlen, v4.card, v4.caption, v4.callout, v4.layer, v4.over
WHITE, GREY, ACC, W, H, FPS = v4.WHITE, v4.GREY, v4.ACC, v4.W, v4.H, v4.FPS
ROOT, OUT = v4.ROOT, v4.OUT


def _arg(n, d):
    return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d


WORK = ROOT / 'work/chamber_dark2'
R3D, ANCH, DST = WORK / _arg('--r3d', 'r3d_v6'), WORK / _arg('--anchors', 'anchors_v6'), WORK / _arg('--dst', 'comp_v6')
TL = json.loads((OUT / 'docs/timeline.json').read_text(encoding='utf-8'))
SHOT = {s['id']: s for s in TL['shots']}
NFR, HIT, BASS = TL['frames'], TL['beats']['hit'], TL['beats']['bass_in']
END = NFR / FPS
BEAT = 2.382 / 4
T_FAR, T_DOOR, T_WIN = 45.988, 50.752, 50.752                    # film 5 tour: pump-down | carbon + LN2 | window (no door slide)
FOOT = TL['footage']
FIRE = ROOT / FOOT['frames_dir']

_argv = sys.argv[:]                                              # compose_intro_burst reads its option from the environment on import
sys.path.insert(0, str(ROOT / 'outputs/chamber_process_film/scripts'))
os.environ.update(BURST_OPT='K', BURST_AWARDS='1', BURST_K3='1', BURST_RANGE='', BURST_DST='', BURST_SRC3D='')
import compose_intro_burst as cb  # noqa: E402  (award_band, thrust chart via cb.co.chart, source label via cb.co.ci.label)
sys.argv = _argv


def section_label(sid, t):
    if sid == 'open':
        return '01  INSIDE THE CHAMBER' if 10.6 <= t < 20.6 else None
    if sid == 'explode':
        return '02  DIAGNOSTICS' if t >= 30.0 else None
    if sid == 'tour':
        return '03  PUMP-DOWN' if t < T_FAR else '04  CRYOSORPTION' if t < T_WIN else '05  VIEWING ACCESS'
    return {'numbers': '06  BY THE NUMBERS', 'close': '07  CHECKS'}.get(sid)


def hud(img, t, sid):
    label = section_label(sid, t)
    a = .6 * (env(t, 10.6, 20.6, .6, .4) if sid == 'open' else env(t, 30.0, SHOT['hero']['t0'], .6, .4))
    if a <= 0 or label is None:
        return img
    lay = layer(); d = ImageDraw.Draw(lay)
    txt(d, 'ION-I HIGH VACUUM CHAMBER  /  DESIGN STUDY - CAD VISUALIZATION', 96, 62, 15, WHITE, a, 'Regular', .14)
    txt(d, label, 96, 90, 15, ACC, a, 'Regular', .14)
    return over(img, lay)


def held(m, sh, folder, ext):
    lo, hi = 1 + round(sh['t0'] * FPS), 1 + round(sh['t1'] * FPS)
    k = m
    while k >= lo and not (folder / f'm{k:04d}{ext}').exists():
        k -= 1
    if k < lo:
        k = m
        while k <= hi and not (folder / f'm{k:04d}{ext}').exists():
            k += 1
    p = folder / f'm{k:04d}{ext}'
    assert p.exists(), (m, sh['id'], str(folder))
    return p


def frame3d(m, sh):
    im = Image.open(held(m, sh, R3D, '.png')).convert('RGBA')
    return im if im.size == (W, H) else im.resize((W, H), Image.Resampling.BICUBIC)


def mapped(mp, t):
    for (ta, sa), (tb, sb) in zip(mp, mp[1:]):
        if t <= tb:
            return sa + (t - ta) * (sb - sa) / (tb - ta)
    return mp[-1][1]


def inv_mapped(mp, s):
    for (ta, sa), (tb, sb) in zip(mp, mp[1:]):
        if s <= sb:
            return ta + (s - sa) * (tb - ta) / (sb - sa)
    return mp[-1][0]


def callouts(img, t, m, sh, rows, t_end):
    """Leader-line callouts (gid, title, sub, t0, end) in the first-showcase style; each retracts so it is gone at its end (or t_end)."""
    anchors = json.loads(held(m, sh, ANCH, '.json').read_text(encoding='utf-8'))
    lay = layer()
    nearby = OPEN_TAKE and sh['id'] == 'open'
    for gid, title, sub, t0, end in rows:
        v = min(end, t_end) - t
        if t < t0 or v <= 0 or gid not in anchors or not anchors[gid][2]:
            continue
        ax, ay = anchors[gid][:2]; w = ref_width(title, sub)
        if nearby:  # box to the upper left of the part, a short elbow, constant side through the camera move
            ox, oy = (330, 190) if gid == 'thruster' else (90, 80)   # user 2026-11-17: longer thruster leader
            attach = (ax - ox + 16, ay - oy + 30)
        else:
            right = ax <= 1100; lx = min(max(ax + 260 if right else ax - 360 - w, 96), 1824 - w)
            attach = (lx - 16 if right else lx + w + 16, min(max(ay - 160, 140), 800) + 30)
        age = t - t0
        if nearby and gid != rows[0][0]:
            age += .35  # the next label is readable on the melodic cue; the previous one finished retracting on it
        callout_ref(lay, (ax, ay), title, sub, age, attach, v)
    return over(img, lay)


def callout(d, anchor, title, sub, u, offset=None, box=None):
    """v4 callout scaled up (user 2026-11-17: more visible): title 36, line 24, ring 13, 3 px leader."""
    ax, ay = anchor
    nearby = offset is not None
    g = ease(u / .35); a = ease(u / .18) if nearby else ease((u - .15) / .35)
    w = max(tlen(title, 36, 'SemiBold', .06), tlen(sub, 24)) + 24
    right = ax <= 1100
    lx = ax + 260 if right else ax - 360 - w
    lx = min(max(lx, 96), 1824 - w); ly = min(max(ay - 160, 140), 800)
    if box:  # attach point beside the part; the box sits on its far side and travels with the part
        px, py = box; right = px > ax
        lx = min(max(px + 16 if right else px - 16 - w, 96), 1824 - w); ly = min(max(py - 34, 120), 800)
    if nearby:  # Keep a short elbow and a constant side throughout the camera move.
        lx, ly, right = max(96, ax - w - offset[0]), ay - offset[1], False
    cx = lx - 16 if right else lx + w + 16
    cy = ly + 34; elbow = 20 if nearby else 44
    ex = cx - elbow if right else cx + elbow
    seg1 = max(math.dist((ax, ay), (ex, cy)), 1e-6)
    sx, sy = ax + 13 * (ex - ax) / seg1, ay + 13 * (cy - ay) / seg1    # leader starts on the ring
    seg1 = max(seg1 - 13, 1e-6); seg2 = abs(cx - ex); L = (seg1 + seg2) * g
    q1 = min(1., L / seg1)
    pts = [(sx, sy), (sx + (ex - sx) * q1, sy + (cy - sy) * q1)]
    if L > seg1:
        pts.append((ex + (cx - ex) * (L - seg1) / max(seg2, 1e-6), cy))

    def paint(dd, p, k):
        dd.ellipse((*p(ax - 13, ay - 13), *p(ax + 13, ay + 13)), outline=(*WHITE, round(240 * g)), width=3 * k)
        dd.ellipse((*p(ax - 5, ay - 5), *p(ax + 5, ay + 5)), fill=(*ACC, round(255 * g)))
        dd.line([p(*q) for q in pts], fill=(*WHITE, 220), width=3 * k, joint='curve')
    xs, ys = [ax - 14, ax + 14] + [q[0] for q in pts], [ay - 14, ay + 14] + [q[1] for q in pts]
    _aa(d, (min(xs), min(ys), max(xs), max(ys)), paint)
    if a > 0:
        d.rounded_rectangle((lx - 18, ly - 4, lx + w + 12, ly + 96), 10, fill=(6, 9, 14, round(190 * a)))
        d.rectangle((lx - 5, ly + 6, lx - 1, ly + 78), fill=(*ACC, round(255 * a)))
        txt(d, title, lx + 14, ly + 42, 36, WHITE, a, 'SemiBold', .06)
        txt(d, sub, lx + 14, ly + 78, 24, (214, 224, 232) if nearby else GREY, a)


def co_(step, k=0):
    return v4.CALLOUTS[step][k][:3]


def _aa(d, bbox, paint, k=4):
    """Supersample thin strokes: PIL lines and rings are not antialiased. d._image is the ImageDraw target."""
    x0, y0 = max(0, int(bbox[0]) - 4), max(0, int(bbox[1]) - 4); x1, y1 = int(bbox[2]) + 5, int(bbox[3]) + 5
    big = Image.new('RGBA', ((x1 - x0) * k, (y1 - y0) * k))
    paint(ImageDraw.Draw(big), lambda x, y: ((x - x0) * k, (y - y0) * k), k)
    d._image.alpha_composite(big.resize((x1 - x0, y1 - y0), Image.Resampling.BOX), (x0, y0))


# ---------------------------------------------------------------- opening (film time t): title, design brief, interior callouts
# thruster callout: no thruster type and no operating detail on screen (user 2026-11-17)
# film 5c: liner and panels in the lights-on shot (10.258-12.64 s), thruster in the close-up after it (12.64-17.404 s)
OPEN_TAKE = _arg('--open', 'take') == 'take'
IGNITION_SHAKE_START = 19.0
# Manual review: cue boundaries are one-based frames 339 and 397.
OPEN_ROWS = ([('liner', 'GRAPHITE LINER', '6 mm graphite facets', 11.449, 338 / FPS),
              ('panels', 'ACTIVATED CARBON PANELS', 'LN2-cooled copper backing', 338 / FPS, 396 / FPS),
              ('thruster', 'THRUSTER', 'Argon propellant', 396 / FPS, 467 / FPS)]   # user: gone on frame 468 (retracts from 18.858 s)
             if OPEN_TAKE else [(*co_(8), 11.15, 12.55), (*co_(9), 11.6, 12.55), ('thruster', 'THRUSTER', 'Argon propellant', 13.3, 17.0)])
# pressure readout (narrative, compressed pump-down to the 0.03 Pa design target): (t, log10 p)
P_KEYS = [(.73, math.log10(101325)), (2.7, math.log10(101325)), (3.112, math.log10(1200)), (5.494, math.log10(40)),
          (7.876, math.log10(.5)), (9.0, math.log10(.03))]


def p_text(t):
    lg = P_KEYS[-1][1] if t >= P_KEYS[-1][0] else next(a[1] + (b[1] - a[1]) * (t - a[0]) / (b[0] - a[0])
                                                       for a, b in zip(P_KEYS, P_KEYS[1:]) if t < b[0])
    p = 10 ** lg
    return (f'{p:,.0f}'.replace(',', ' ') if p >= 10 else f'{p:.1f}' if p >= 1 else f'{p:.2f}') + ' Pa'


def _logo():
    """Remove the white paper around the complete Ion-i seal for dark footage."""
    with Image.open(ROOT / 'inputs/brand/ion-i-seal-white.png') as source:
        mask = source.convert('L').point(lambda v: min(255, max(0, (238 - v) * 255 / 225)))
    mask = mask.crop(mask.getbbox())
    mask.thumbnail((168, 168), Image.Resampling.LANCZOS)
    out = Image.new('RGBA', mask.size, (220, 228, 235, 0))
    out.putalpha(mask)
    return out


LOGO = _logo()


def opening_take(img, t, m):
    lay = layer()
    d = ImageDraw.Draw(lay)
    a = env(t, .8, 10.2, .75, .45)
    if a > 0:
        # One baseline beneath the chamber, shared by the brand, title and count.
        mark = LOGO.copy()
        mark.putalpha(LOGO.getchannel('A').point(lambda v: round(v * a)))
        lay.alpha_composite(mark, (96, 946 - mark.height // 2))
        txt(d, 'HIGH VACUUM CHAMBER', 302, 927, 21, (164, 190, 207), a, 'Regular', .19)
        title = a * ease((t - 1.15) / .8)
        txt(d, 'Electric Propulsion Research', 299, 985, 54, WHITE, title, 'Regular')
        count = round(533 * ease((t - 1.) / 8.))
        txt(d, 'COMPONENTS', 1824, 925, 19, (164, 190, 207), a, 'Regular', anchor='rs')
        txt(d, str(count), 1824, 980, 44, WHITE, a, 'Light', anchor='rs')
        img = over(img, lay)
    if 2.7 <= t < 9.9:
        img = explain(img, t, m)
    return callouts(img, t, m, SHOT['open'], OPEN_ROWS, FOOT['dissolve_in'][0]) if 11.0 <= t < FOOT['dissolve_in'][0] else img


# explain beats in the one-take opening, with dark_scene.py OPEN_EX: (gid, title, sub, t0, t1, attach offset from the part in px)
# each group retracts (0.6 s) while its parts start to close and travels with them (dark_scene.py OPEN_EX back 4.55 / 6.50 / 9.50 s)
EXPLAIN_ROWS = [('dw', 'FRONT DOOR', '18 mm door and door window D-W', 2.85, 4.85, (-90, -230)),   # above the target, on clear background
                ('target', 'PLUME TARGET', '0.50 m, water-cooled graphite tiles', 2.97, 4.85, (-100, 120)),
                ('p3p2', 'VIEWPORT P3', 'DN200 ISO-F window module', 4.95, 6.85, (170, -110)),
                ('cryo', 'CRYOCOOLER', 'STI Hybrid 98 on port P1, cools the coil', 5.05, 6.85, (130, 25)),
                ('pump', 'TURBOPUMP', 'Edwards EXT255H on port P5', 5.15, 6.85, (150, -40)),
                ('rear', 'REAR CLOSURE', '20 mm plate, four service plates', 7.25, 9.85, (130, 200)),      # below and above the opening:
                ('ln2pipe', 'LN2 NETWORK', 'Headers, branches and feed legs', 7.37, 9.85, (150, -170))]    # the gap stays clear


def explain(img, t, m):
    sh = SHOT['open']; now = json.loads(held(m, sh, ANCH, '.json').read_text(encoding='utf-8')); lay = layer()
    for gid, title, sub, t0, t1, (dx, dy) in EXPLAIN_ROWS:
        if not t0 <= t < t1 or not now.get(gid, (0, 0, False))[2]:
            continue
        ax, ay = now[gid][:2]
        callout_ref(lay, (ax, ay), title, sub, t - t0, (ax + dx, ay + dy), t1 - t)
    return over(img, lay)


def ref_width(title, sub):
    return max(tlen(title, 28, 'SemiBold', .08), tlen(sub, 20)) + 20


def callout_ref(lay, anchor, title, sub, u, attach, v=99.):
    """First-showcase label (user 2026-11-17 reference): blue ring and thin blue leader, blue bar, no box; a soft shadow keeps it legible.
    u: time since it started; v: time left. It leaves in reverse over the last 0.6 s: text fades, the leader runs back, the ring goes."""
    ax, ay = anchor; px, py = attach; right = px > ax
    a = min(ease((u - .2) / .35), ease((v - .3) / .3))
    g = min(ease(u / .4), ease((v - .05) / .4)); ring = min(ease(u / .4), ease(v / .3))
    w = ref_width(title, sub)
    lx = min(max(px + 16 if right else px - 16 - w, 96), 1824 - w); ly = min(max(py - 30, 120), 820)
    cx = lx - 12 if right else lx + w + 12; cy = ly + 30; ex = cx - 40 if right else cx + 40
    seg1 = max(math.dist((ax, ay), (ex, cy)), 1e-6); sx, sy = ax + 9 * (ex - ax) / seg1, ay + 9 * (cy - ay) / seg1
    seg1 = max(seg1 - 9, 1e-6); seg2 = abs(cx - ex); L = (seg1 + seg2) * g; q1 = min(1., L / seg1)
    pts = [(sx, sy), (sx + (ex - sx) * q1, sy + (cy - sy) * q1)] + ([(ex + (cx - ex) * (L - seg1) / max(seg2, 1e-6), cy)] if L > seg1 else [])
    if a > 0:  # shadow under the text only, no visible edge
        sh = Image.new('L', lay.size); ImageDraw.Draw(sh).rectangle((lx + 4, ly + 6, lx + w - 14, ly + 62), fill=round(120 * a))
        dark = Image.new('RGBA', lay.size, (2, 4, 8, 0)); dark.putalpha(sh.filter(ImageFilter.GaussianBlur(30))); lay.alpha_composite(dark)
    d = ImageDraw.Draw(lay)

    def paint(dd, p, k):
        dd.ellipse((*p(ax - 9, ay - 9), *p(ax + 9, ay + 9)), outline=(*ACC, round(235 * ring)), width=2 * k)
        dd.ellipse((*p(ax - 4, ay - 4), *p(ax + 4, ay + 4)), fill=(*ACC, round(255 * ring)))
        if g > 0:
            dd.line([p(*q) for q in pts], fill=(*ACC, 235), width=2 * k, joint='curve')
    xs, ys = [ax - 10, ax + 10] + [q[0] for q in pts], [ay - 10, ay + 10] + [q[1] for q in pts]
    _aa(d, (min(xs), min(ys), max(xs), max(ys)), paint)
    if a > 0:
        d.rectangle((lx - 3, ly + 2, lx - 1, ly + 66), fill=(*ACC, round(255 * a)))
        txt(d, title, lx + 12, ly + 30, 28, WHITE, a, 'SemiBold', .08)
        txt(d, sub, lx + 12, ly + 62, 20, (205, 216, 226), a)


def opening(img, t, m):
    if OPEN_TAKE:
        return opening_take(img, t, m)
    lay = layer(); d = ImageDraw.Draw(lay)
    ap = env(t, .9, 10.1, .5, .3)                                  # pressure readout, lower right, blue once it settles
    if ap > 0:
        done = ease((t - 9.0) / .4)
        txt(d, 'CHAMBER PRESSURE', 1824, 958, 15, GREY, ap * .8, 'Regular', .2, anchor='rs')
        txt(d, p_text(t), 1824, 1004, 34, tuple(round(w + (c - w) * done) for w, c in zip(WHITE, ACC)), ap, 'Light', .06, anchor='rs')
    a = env(t, 5.6, 7.85, .7, .35)                                 # O3: centred title, letter spacing tightens
    if a > 0:
        sp = .32 - .2 * ease((t - 5.6) / 2.2)
        ttl = 'ION-I HIGH VACUUM CHAMBER'                          # txt() tracks only left-anchored text: centre by width
        txt(d, ttl, 960 - tlen(ttl, 58, 'SemiBold', sp) / 2, 560, 58, WHITE, a, 'SemiBold', sp)
        txt(d, 'An Experimental Platform for Electric Propulsion Research', 960, 616, 24, WHITE, a * ease((t - 6.3) / .7), anchor='ms')
        txt(d, '2026 \u2013 2027  \u00b7  ION-I ELECTRIC PROPULSION RESEARCH  \u00b7  UIUC', 960, 660, 17, ACC, a * ease((t - 6.7) / .7), 'Regular', .14, anchor='ms')
    ab = env(t, 8.1, 10.1, .5, .3)
    if ab > 0:
        d.rectangle((96, 846, 99, 998), fill=(*ACC, round(255 * ab)))
        txt(d, 'DESIGN BRIEF', 116, 874, 18, ACC, ab, 'SemiBold', .14)
        txt(d, 'A high-vacuum chamber for electric propulsion research', 116, 924, 24, WHITE, ab, 'Regular')
        txt(d, '600 mm bore \u00d7 1000 mm  \u00b7  304 stainless steel', 116, 964, 22, GREY, ab * ease((t - 8.4) / .5))
        txt(d, '0.03 Pa at about 1 mg/s argon', 116, 996, 22, GREY, ab * ease((t - 8.7) / .5))
    img = over(img, lay)
    return callouts(img, t, m, SHOT['open'], OPEN_ROWS, 17.0) if t >= 11.0 else img


# ---------------------------------------------------------------- real footage: A (firing, end-on), S (side view through P3) (film time t)
def footage(t):
    cut = next((c for c in FOOT['cuts'] if c['t0'] <= t < c['t1']), FOOT['cuts'][-1] if t >= FOOT['cuts'][-1]['t0'] else FOOT['cuts'][0])
    if cut['shot'] == 'S':                                         # film-4 side view: flipped, slow push that stops at the matched frame
        tau = cut['tau_end'] - (cut['t1'] - t)
        with Image.open(ROOT / cut['dir'] / f"s{max(1, 1 + round(tau * cut['fps'])):04d}.jpg") as im:
            src = im.convert('RGB').transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        k = 1.06 + .04 * min(tau, cut['tau_end']) / 10.4
        w2, h2 = round(W * k), round(H * k)
        return src.resize((w2, h2), Image.Resampling.LANCZOS).crop(((w2 - W) // 2, (h2 - H) // 2, (w2 - W) // 2 + W, (h2 - H) // 2 + H))
    p = min(1., max(0., (t - cut['t0']) / (cut['t1'] - cut['t0'])))
    n = 1 + round((cut['src0'] + t - cut['t0']) * FOOT['fps'])
    with Image.open(FIRE / f's{n:05d}.jpg') as im:
        src = im.convert('RGB')
    z0, z1 = cut['zoom']; k = z0 + (z1 - z0) * p
    cx, cy = FOOT['centre_px']
    # the thruster sits on the frame centre when zoomed, at its own x when unzoomed (a 1.0 crop cannot centre it)
    xo = 960 + (cx - 960) * max(0., (1.16 - k) / .16)
    x0 = min(max(cx - (xo - 960) / k - 960 / k, 0), 1920 - 1920 / k); y0 = min(max(cy - 540 / k, 0), 1080 - 1080 / k)
    return src.crop((round(x0), round(y0), round(x0 + 1920 / k), round(y0 + 1080 / k))).resize((W, H), Image.Resampling.LANCZOS)


def footage_overlays(img, t):
    start = FOOT['dissolve_in'][0]
    overlay_start = 534 / FPS  # frame 535
    if t <= overlay_start:
        return img
    out, end = FOOT['dissolve_out']
    overlay_full = 556 / FPS  # frame 557
    enter = ease((t - overlay_start) / (overlay_full - overlay_start))
    opacity = enter * ease((end - t) / (end - out))
    # Sample the legacy award layout on its fully visible plateau, including the source caption.
    progress = min(1., max(0., (t - start) / (out - start)))
    def draw_group(background):
        return cb.co.chart(cb.award_band(background, 3.0), 1.8 + 9.5 * progress)
    group = draw_group(img)
    if enter < 1:
        # A black backing isolates the graphics' light contribution from the moving footage.
        graphics = draw_group(Image.new('RGB', img.size))
        group = ImageChops.subtract(group, graphics.point(lambda v: round(v * .75 * (1 - enter))))
    return Image.blend(img, group, opacity)


def shake(img, t):
    """Shake the CAD ignition plate and the late side view; keep the incoming end-on footage steady."""
    d0, full = FOOT['dissolve_in']
    out, end = FOOT['dissolve_out']
    downbeat = 26.932  # first bar line in the second half of the side view (v7 music)
    side_start = 620 / FPS  # frame 621
    if t <= full:
        attack = ease((t - IGNITION_SHAKE_START) / (d0 - IGNITION_SHAKE_START)) ** 1.5
        base, accent = 4.5 * attack, 9.5 * attack
    elif t < side_start:
        return img
    else:
        settle = 1 - ease((t - end) / .55)
        base = 4.5 * ease((t - downbeat) / .09) * settle
        accent = 9.5 * ease((t - downbeat) / (out - downbeat)) * settle
        if t < out:
            lead = .25 + 1.25 * ease((t - side_start) / (downbeat - side_start))
            blend = ease((t - downbeat) / (out - downbeat))
            base = lead * (1 - blend) + base * blend
            accent *= blend
    amp = base + accent
    if amp <= 0:
        return img
    s = 2 * math.pi * t
    dx = base * (.7 * math.sin(2.1*s) + .3 * math.sin(4.3*s)) + accent * (.6 * math.sin(7.3*s) + .4 * math.sin(11.1*s + 1))
    dy = base * (.5 * math.sin(2.7*s + 2) + .2 * math.sin(3.9*s)) + accent * .7 * (.6 * math.sin(6.1*s + 2) + .4 * math.sin(9.7*s))
    rot = math.radians(amp * .03 * math.sin(4.9*s))
    sc_ = 1 + amp / 390  # cover the rotated corners as well as the translation
    c, sn = math.cos(rot) / sc_, math.sin(rot) / sc_
    return img.transform((W, H), Image.Transform.AFFINE, (c, sn, 960 - c * (960 + dx) - sn * (540 + dy), -sn, c, 540 + sn * (960 + dx) - c * (540 + dy)),
                         Image.Resampling.BICUBIC)


def dissolve(a, b, q):
    """Cross-dissolve a -> b with a light defocus in the middle (K)."""
    r = 5 * math.sin(math.pi * q)
    if r > .3:
        a, b = a.filter(ImageFilter.GaussianBlur(r)), b.filter(ImageFilter.GaussianBlur(r))
    return Image.blend(a, b, q)


# ---------------------------------------------------------------- segment files (parallel chats, docs/PARALLEL_SEGMENTS.md)
# Each runs in this module's namespace, so the shared helpers above stay the only definitions.
for _seg in ('seg_explode.py', 'seg_tour.py', 'seg_numbers_end.py'):
    _p = Path(__file__).resolve().parent / _seg
    exec(compile(_p.read_text(encoding='utf-8'), str(_p), 'exec'), globals())


def open_grade(img, t):
    """Opening 0-10.26 s (film 5c, after the first version): one cool steel grade, slow rise from black, dips to dark between shots."""
    a = np.asarray(img.convert('RGB'), np.float32)
    w = .65 * (1 - ease((t - 10.258) / .7))                       # grade released while the lights switch on
    y = (a @ np.array([.2126, .7152, .0722], np.float32))[..., None]
    a = a * (1 - w) + y * np.array([.80, .92, 1.08], np.float32) * w
    f = .48 + .52 * ease(t / .730) if OPEN_TAKE else ease(t / 2.2)
    for c in (() if OPEN_TAKE else (3.112, 5.494, 7.876)):
        f *= .08 + .92 * ease(abs(t - c) / .4)
    if OPEN_TAKE:
        # Roll off the hottest steel reflections while the first lights are active.
        a -= (.00095 * w) * np.maximum(a - 135., 0.) ** 2
    return Image.fromarray(np.uint8(np.clip(a * f, 0, 255)))


def frame(m):
    t = (m - 1) / FPS
    sh = next(s for s in TL['shots'] if s['t0'] <= t < s['t1'] + 1e-9)
    out = DST / f'f{m:04d}.png'
    u = t - sh['t0']
    (d0, d1), (e0, e1) = FOOT['dissolve_in'], FOOT['dissolve_out']
    if sh['id'] == 'open':
        img = frame3d(m, sh)
        if t < 11.0:
            img = open_grade(img, t)
        if t >= 19.0:
            gain = 1 - .5 * ease((t - 19.) / (d0 - 19.))
            img = img.convert('RGB').point(lambda v: round(v * gain))
            img = shake(img, t)  # transform only the outgoing CAD plate during the entry dissolve
        if t >= d0:
            img = dissolve(img, footage(t), ease((t - d0) / (d1 - d0)))
    elif sh['id'] == 'footage':
        img = footage(t)
    elif sh['id'] == 'explode' and t < e1:                         # side footage -> CAD side match, then the pull-out through P3
        img = dissolve(footage(t), frame3d(m, sh).convert('RGB'), ease((t - e0) / (e1 - e0)))
    else:
        img = frame3d(m, sh)
    if sh['id'] != 'open':
        img = shake(img.convert('RGB'), t)
    img = img.convert('RGBA')
    if sh['id'] in ('numbers', 'close'):                           # soft vignette on the card side
        v = np.clip(1 - np.linspace(0, 1, W) / .6, 0, 1)[None, :, None] ** 1.5
        w = env(u, 0, sh['t1'] - sh['t0'], .5, .4) if sh['id'] == 'numbers' else env(u, 0, 69.5 - sh['t0'], .3, .3)
        arr = np.asarray(img, np.float32); arr[..., :3] *= 1 - .45 * v * w; img = Image.fromarray(np.uint8(arr))
    if FOOT['dissolve_in'][0] <= t < FOOT['dissolve_out'][1]:
        img = footage_overlays(img.convert('RGB'), t).convert('RGBA')
    img = {'open': lambda i: opening(i, t, m) if t < 21.2 else i, 'footage': lambda i: i,
           'explode': lambda i: explode(i, t, m, sh),
           'tour': lambda i: tour(i, t), 'numbers': lambda i: numbers(i, u),
           'close': lambda i: close(i, u), 'hero': lambda i: hero(i, u)}[sh['id']](img)
    img = hud(img, t, sh['id'])
    fade = max(1 - ease(t / .3), ease((t - (END - 1.2)) / 1.2))   # 0.3 s fade-in, 1.2 s fade-out; no dips between sections
    o = img.convert('RGB')
    if fade > 0:
        o = Image.blend(o, Image.new('RGB', (W, H)), min(1., fade))
    o.save(out, compress_level=3)
    return m


if __name__ == '__main__':
    DST.mkdir(parents=True, exist_ok=True)
    rg = next((a for a in sys.argv[1:] if '-' in a and a[0].isdigit()), None)
    lo, hi = (int(x) for x in rg.split('-')) if rg else (1, NFR)
    todo = [int(x) for x in _arg('--frames', '').split(',') if x] or list(range(lo, hi + 1))
    with ProcessPoolExecutor(max_workers=8) as pool:
        n = len(list(pool.map(frame, todo, chunksize=6)))
    print('DARK COMP', n, 'frames ->', DST)
