"""Intro burst options F/G/H (dark film, 2026-11-16; presentation only).
  $env:PYTHONPATH='outputs/chamber_process_film/scripts'; .venv python -B compose_intro_burst.py F|G|H
The footage pushes in, starts to shake slightly at 6.7 s (source time), and at TB = 7.6 s bursts open from the thruster
centre, revealing the dark-studio 3D render (intro_render.py --match --dark, same camera). F glass shards, G shock ring,
H tiles. The CG is shown in its own look (no grade to the footage). Missing 3D frames (stepped preview render) use the
nearest earlier rendered frame. Writes work/chamber_process/intro/opt_<X>/i####.png, frames 1..N_INTRO+HOLD.
"""
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

if len(sys.argv) > 1 and sys.argv[1] in ('F', 'G', 'H', 'I', 'J', 'K', 'L'):   # parent process; workers read the environment
    os.environ['BURST_AWARDS'] = '1' if '--awards' in sys.argv else ''
    os.environ['BURST_K3'] = '1' if '--k3' in sys.argv else ''
    os.environ['BURST_DST'] = sys.argv[sys.argv.index('--dst') + 1] if '--dst' in sys.argv else ''
    os.environ['BURST_SRC3D'] = sys.argv[sys.argv.index('--src3d') + 1] if '--src3d' in sys.argv else ''   # final: r3d_dark_v5_full
    args = [x for k, x in enumerate(sys.argv[1:], 1) if x not in ('--awards', '--k3', '--dst', '--src3d') and sys.argv[k - 1] not in ('--dst', '--src3d')]
    os.environ['BURST_OPT'] = args[0]; os.environ['BURST_RANGE'] = args[1] if len(args) > 1 else ''
OPT = os.environ['BURST_OPT']
AWARDS = bool(os.environ.get('BURST_AWARDS'))                     # dark film preview 2: awards on the footage, date tag, no plume tag
K3 = bool(os.environ.get('BURST_K3'))                             # film 4 (After Hours): 1.375 s hold, held end to bar 7 (frame 418), new 3D look
sys.argv = [sys.argv[0], 'E']                                   # compose_intro_options parses its own option from argv
import compose_intro_options as co   # noqa: E402  (option E machinery: plate, zoom, chart, tag, black tail)

W, H, FPS, ease, INTRO = co.W, co.H, co.FPS, co.ease, co.INTRO
N_INTRO, HOLD = co.N_INTRO, co.HOLD
DST = INTRO / (f'opt_{OPT}2' if AWARDS else f'opt_{OPT}')
END_O = N_INTRO + HOLD                                          # last output frame
TAG_SHIFT = 0.0                                                  # date tag follows the hold change
if K3:
    HOLD, END_O, TAG_SHIFT = 33, 418, .375                       # plume ignition 8.9 s source -> 10.27 s film (first lift 10.26 s)
    co.HOLD = HOLD; co.SRC3D = os.environ.get('BURST_SRC3D') or 'r3d_dark_v5'; co.FADE_END = END_O
    DST = INTRO / (os.environ.get('BURST_DST') or 'opt_K3')
co.PLUME_TAG = not AWARDS
LOGOS = co.ci.ROOT / 'outputs/chamber_showcase_dark2/assets/logos'
ACC2, WHITE2, GREY2 = (77, 184, 255), (238, 242, 246), (170, 182, 196)
AWARD_ROWS = [('isef-phoenix-2026', 'Third Grand Award', 'Engineering Technology:', 'Statics & Dynamics'),   # Grand Award: no amount (user)
              ('adam-r-scripps', 'First Award', '$10,000 per finalist', 'Adam R. Scripps Foundation'),
              ('midjourney-official', 'First Award', '$2,500', 'Midjourney\u2122'),
              ('society-for-science', 'Alumni Special Award', '$1,000', 'Society for Science Alumni')]
TM = 'Midjourney\u2122 is a trademark of Midjourney, Inc. Ion-i is not endorsed by or affiliated with Midjourney, Inc.'


def tracked(d, s, x, y, size, col, a, var=b'Regular', tr=.14):
    f = co.font(size, var)
    for ch in s:
        d.text((x, y), ch, font=f, fill=(*col, round(255 * a)), anchor='ls'); x += f.getlength(ch) + size * tr


def award_band(image, to):
    """Lower band over the footage, output time 0.8-7.0 s: Grand Award first, then the three special awards (preview 2, layout A)."""
    a = ease((to - .8) / .7) * ease((7.0 - to) / .5)
    if a <= 0:
        return image
    arr = np.asarray(image, np.float32)
    yy = np.arange(H)[:, None]; arr *= (1 - .72 * a * np.clip((yy - 720) / 240, 0, 1))[..., None]
    img = Image.fromarray(np.uint8(arr)).convert('RGBA'); d = ImageDraw.Draw(img)
    d.rectangle((96, 796, 98, 822), fill=(*ACC2, round(255 * a))); tracked(d, co.ci.LABEL, 114, 818, 22, WHITE2, a, tr=.16)
    tracked(d, 'REGENERON ISEF 2026  \u00b7  MAY 2026', 96, 862, 18, ACC2, a)
    blocks = []
    for lg, l1, l2, l3 in AWARD_ROWS:                             # measure each block, then spread them evenly between the margins
        im = Image.open(LOGOS / f'{lg}.png').convert('RGBA')
        h = {'isef-phoenix-2026': 96, 'midjourney-official': 70}.get(lg, 56); s = h / im.height
        im = im.resize((round(im.width * s), h), Image.Resampling.LANCZOS)
        tw = max(co.font(23, b'SemiBold').getlength(l1), co.font(21, b'Regular').getlength(l2), co.font(17, b'Light').getlength(l3))
        blocks.append((im, im.width + 18 + tw))
    gap = (1824 - 96 - sum(w for _, w in blocks)) / (len(blocks) - 1)
    x = 96.
    for k, ((lg, l1, l2, l3), (im, bw)) in enumerate(zip(AWARD_ROWS, blocks)):
        ak = a * ease((to - 1.0 - .2 * k) / .5)
        h = im.height; im = im.copy()
        im.putalpha(im.getchannel('A').point(lambda v: round(v * ak)))
        img.alpha_composite(im, (round(x), 940 - h // 2 if lg != 'isef-phoenix-2026' else 892))
        tx = x + im.width + 18
        d.text((tx, 922), l1, font=co.font(23, b'SemiBold'), fill=(*ACC2, round(255 * ak)), anchor='ls')
        d.text((tx, 951), l2, font=co.font(21, b'Regular'), fill=(*WHITE2, round(255 * ak)), anchor='ls')
        d.text((tx, 977), l3, font=co.font(17, b'Light'), fill=(*GREY2, round(255 * ak)), anchor='ls')
        x += bw + gap
    d.text((960, 1060), TM, font=co.font(14, b'Light'), fill=(*GREY2, round(200 * a)), anchor='ms')
    return img.convert('RGB')


def date_tag(image, to):
    """After the dissolve to the CAD render: the new project and its period, top left (output 9.0-13.5 s)."""
    a = ease((to - 9.0) / .6) * ease((13.5 - to) / .6)
    if a <= 0:
        return image
    img = image.convert('RGBA'); d = ImageDraw.Draw(img)
    d.rectangle((96, 70, 99, 150), fill=(*ACC2, round(255 * a)))
    d.text((118, 112), '2026 \u2013 2027', font=co.font(40, b'SemiBold'), fill=(*ACC2, round(255 * a)), anchor='ls')
    tracked(d, 'ION-I ELECTRIC PROPULSION RESEARCH  \u00b7  UIUC', 118, 146, 18, WHITE2, a)
    return img.convert('RGB')
# I (user, 2026-11-16, replaces F-H): slight shake, then a hard cut from the footage to the CAD render (no overlay).
# J: no shake, 0.3 s full-frame dissolve from the footage to the CAD render (no overlay).
# K / L (user, 2026-11-16: J is better, more shake, smoother): continuous shake (peak 14 / 22 px) and a 0.9 s dissolve with a
# light defocus in the middle.
TB, DUR = 7.6, {'F': .75, 'G': .55, 'H': .8, 'I': 1 / 24, 'J': .3, 'K': .9, 'L': .9}[OPT]   # transition start and length (s)
SMOOTH_AMP = {'K': 14., 'L': 22.}.get(OPT)
SHAKE = (6.7, TB, TB + .4)                         # rise, peak at the burst, decay
CX, CY = 730, 597                                  # thruster centre in the frame (px)
RMAX = math.hypot(1920 - CX, CY)


def world(i):
    k = i
    while not (INTRO / co.SRC3D / f'r{k:04d}.png').exists():
        k -= 1
        assert k >= co.FIRST_3D, i
    return co.solid_frame(k)


def affine(im, A, dx=0., dy=0., rot=0.):
    """Scale A about the frame centre, then shift (dx, dy) px and rotate rot degrees."""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    a, b, d, e = c / A, s / A, -s / A, c / A
    x0, y0 = 960 + dx, 540 + dy
    return im.transform((W, H), Image.Transform.AFFINE, (a, b, 960 - a * x0 - b * y0, d, e, 540 - d * x0 - e * y0), Image.Resampling.BICUBIC)


def shake(tau, i):
    if SMOOTH_AMP:                                                # smooth: sum of sines, rise 6.3 s -> TB, hold through the dissolve, settle
        amp = smooth_amp(tau)
        if amp <= 0:
            return 0., 0., 0.
        s = 2 * math.pi * tau
        return (amp * (.6 * math.sin(7.3 * s) + .4 * math.sin(11.1 * s + 1)),
                amp * .7 * (.6 * math.sin(6.1 * s + 2) + .4 * math.sin(12.7 * s)), amp * .03 * math.sin(4.9 * s))
    amp = 7 * ease((tau - SHAKE[0]) / (SHAKE[1] - SHAKE[0])) ** 2 if tau < SHAKE[1] else 9 * (1 - ease((tau - SHAKE[1]) / (SHAKE[2] - SHAKE[1])))
    if amp <= 0:
        return 0., 0., 0.
    rng = np.random.default_rng(i)
    return amp * rng.uniform(-1, 1), amp * .7 * rng.uniform(-1, 1), amp * .025 * rng.uniform(-1, 1)


def smooth_amp(tau):
    return SMOOTH_AMP * (ease((tau - 6.3) / (TB - 6.3)) ** 1.5 if tau < TB + DUR else 1 - ease((tau - TB - DUR) / .7))


# ---- F: Voronoi glass shards (seeds denser near the centre), fixed seed
def shards():
    rng = np.random.default_rng(11)
    n = 70
    r = RMAX * rng.uniform(0, 1, n) ** 1.7; a = rng.uniform(0, 2 * math.pi, n)
    pts = np.c_[CX + r * np.cos(a), CY + r * np.sin(a) * .8]
    yy, xx = np.mgrid[0:H:2, 0:W:2]
    best = np.full(yy.shape, 1e18); lab = np.zeros(yy.shape, np.int32)
    for k, (px, py) in enumerate(pts):
        d = (xx - px) ** 2 + (yy - py) ** 2
        m = d < best; best[m] = d[m]; lab[m] = k
    lab = np.kron(lab, np.ones((2, 2), np.int32))[:H, :W]
    out = []
    for k in range(n):
        ys, xs = np.nonzero(lab == k)
        if ys.size == 0:
            continue
        box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
        mask = Image.fromarray(np.uint8(lab[box[1]:box[3], box[0]:box[2]] == k) * 255)
        cx, cy = xs.mean(), ys.mean(); dist = math.hypot(cx - CX, cy - CY)
        out.append(dict(box=box, mask=mask, c=(cx, cy), dist=dist, v=rng.uniform(.7, 1.3), rot=rng.uniform(-35, 35),
                        dirn=((cx - CX) / (dist + 1e-6), (cy - CY) / (dist + 1e-6))))
    return out


SH = None


def burst_f(foot, wld, p):
    global SH
    if SH is None:
        SH = shards()
    base = wld.convert('RGBA')
    for s in sorted(SH, key=lambda s: -s['dist']):
        q = max(0., min(1., (p - .28 * s['dist'] / RMAX) / .72))
        if q >= 1:
            continue
        crop = foot.crop(s['box']).convert('RGBA')
        m = s['mask']
        if q > 0:
            edge = ImageChops.subtract(m, m.filter(ImageFilter.MinFilter(5)))
            glow = Image.new('RGBA', crop.size, (190, 225, 255, 255)); glow.putalpha(edge.point(lambda v: round(v * .9 * (1 - q))))
            crop.alpha_composite(glow)
        crop.putalpha(ImageChops.multiply(m, Image.new('L', m.size, round(255 * (1 - ease((q - .55) / .45))))))
        sc_ = 1 + .45 * q ** 1.3
        crop = crop.rotate(s['rot'] * q ** 1.4, resample=Image.Resampling.BICUBIC, expand=True)
        crop = crop.resize((max(1, round(crop.width * sc_)), max(1, round(crop.height * sc_))), Image.Resampling.BILINEAR)
        travel = (260 + 1100 * s['v']) * q ** 1.6
        cx = s['c'][0] + s['dirn'][0] * travel + (s['c'][0] - CX) * .25 * q
        cy = s['c'][1] + s['dirn'][1] * travel + (s['c'][1] - CY) * .25 * q
        base.alpha_composite(crop, (round(cx - crop.width / 2), round(cy - crop.height / 2)))
    return base.convert('RGB')


# ---- G: shock ring
YY, XX = np.ogrid[:H, :W]
RR = np.hypot(XX - CX, (YY - CY) * 1.1)


def burst_g(foot, wld, p):
    R = (1 - (1 - p) ** 2.2) * (RMAX * 1.25)
    band = 90.
    f = np.asarray(foot, np.float32); w = np.asarray(wld, np.float32)
    # footage just outside the ring is pushed outward (refraction-like): sample from a smaller radius
    push = np.clip(1 - (RR - R) / band, 0, 1) * (RR > R) * 38 * (1 - p)
    sx = np.clip(CX + (XX - CX) * (1 - push / (RR + 1)), 0, W - 1).astype(np.int32)
    sy = np.clip(CY + (YY - CY) * (1 - push / (RR + 1)), 0, H - 1).astype(np.int32)
    f = f[sy, sx]
    a = np.clip((R - RR) / 26 + .5, 0, 1)[..., None]
    img = f * (1 - a) + w * a
    ring = np.exp(-((RR - R) / (18 + 40 * p)) ** 2) * (1 - p) ** .7
    img += ring[..., None] * np.array([150, 205, 255], np.float32) * 1.1
    return Image.fromarray(np.uint8(np.clip(img, 0, 255)))


# ---- H: tiles
TS = 60


def burst_h(foot, wld, p):
    base = wld.convert('RGBA')
    tiles = []
    for ty in range(0, H, TS):
        for tx in range(0, W, TS):
            cx, cy = tx + TS / 2, ty + TS / 2
            dist = math.hypot(cx - CX, cy - CY)
            q = max(0., min(1., (p - .45 * dist / RMAX) / .55))
            if q < 1:
                tiles.append((dist, tx, ty, cx, cy, q))
    for dist, tx, ty, cx, cy, q in sorted(tiles, key=lambda t: -t[0]):
        crop = foot.crop((tx, ty, tx + TS, ty + TS)).convert('RGBA')
        if q > 0:
            sc_ = 1 + .9 * q
            crop = crop.resize((round(TS * sc_ * .96), round(TS * sc_ * .96)), Image.Resampling.BILINEAR)
            d = ImageDraw.Draw(crop); d.rectangle((0, 0, crop.width - 1, crop.height - 1), outline=(140, 205, 255, round(200 * (1 - q))), width=2)
            crop.putalpha(crop.getchannel('A').point(lambda v: round(v * (1 - ease((q - .35) / .65)))))
        u = (cx - CX, cy - CY); n = math.hypot(*u) + 1e-6
        travel = 700 * q ** 1.8
        x, y = cx + u[0] / n * travel, cy + u[1] / n * travel
        base.alpha_composite(crop, (round(x - crop.width / 2), round(y - crop.height / 2)))
    return base.convert('RGB')


def soft_dissolve(f, w, p):
    q = p * p * p * (p * (6 * p - 15) + 10)                       # smootherstep
    im = Image.blend(f, w, q)
    r = 4.5 * math.sin(math.pi * p)
    return im.filter(ImageFilter.GaussianBlur(r)) if r > .3 else im


BURST = {'F': burst_f, 'G': burst_g, 'H': burst_h, 'I': lambda f, w, p: w, 'J': lambda f, w, p: Image.blend(f, w, ease(p)),
         'K': soft_dissolve, 'L': soft_dissolve}[OPT]


def frame(o):
    i = min(max(1, o - HOLD), N_INTRO); tau = (i - 1) / FPS; to = (o - 1) / FPS   # K3: the last 3D frame holds to frame 418
    G = co.zoom(tau)
    p = (tau - TB) / DUR
    if p < 1:
        foot = co.plate(i, G * co.K_MATCH)
        if to < co.ci.FADE_IN:
            foot = Image.blend(Image.new('RGB', (W, H)), foot, ease(to / co.ci.FADE_IN))
    if p > 0:
        wld = world(i)
        if G != 1:
            wld = affine(wld, G)
    image = foot if p <= 0 else (wld if p >= 1 else BURST(foot, wld, p))
    if 0 < p < .5 and OPT in 'FGH':                              # short flash at the break
        fl = math.exp(-p / .07) * .55
        image = Image.blend(image, Image.new('RGB', (W, H), (215, 232, 255)), fl)
    dx, dy, rot = shake(tau, i) if OPT != 'J' else (0., 0., 0.)
    if dx or dy:
        image = affine(image, 1.012 if not SMOOTH_AMP else 1 + 1.8 * smooth_amp(tau) / 960, dx, dy, rot)   # overscan follows the shake
    if AWARDS:
        image = date_tag(award_band(image, to), to - TAG_SHIFT)
    else:
        image = co.ci.label(image, ease((to - 1.0) / .5) * ease((TB - .3 - tau) / .4))
    co.DST = DST
    return co.finish(o, i, tau, to, image)


if __name__ == '__main__':
    DST.mkdir(exist_ok=True)
    rg = os.environ['BURST_RANGE']
    lo, hi = (int(v) for v in rg.split('-')) if rg else (1, END_O)
    with ProcessPoolExecutor(max_workers=8) as pool:
        done = list(pool.map(frame, range(lo, hi + 1), chunksize=4))
    print('INTRO BURST', OPT, len(done), 'frames ->', DST)
