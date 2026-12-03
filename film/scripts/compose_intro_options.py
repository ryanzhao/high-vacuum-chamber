"""Intro overlay options A/B/C with the smoothed thrust chart (presentation only).
  .venv python -B compose_intro_options.py A|B|C
The model is laid over the footage in place (camera matched to the footage thruster: intro_render.py --match), sharp throughout.
A direct dissolve, B dissolve with a held half-and-half overlap, C chamber structure lines first, then the model.
The 3D camera is static until 9.4 s (source time). Output frame o shows source frame o-24 (1 s hold under the fade-in).
Chart: assets/thrust/thrust_trace.csv (digitized from the user's chart), upper envelope (column maxima), Gaussian smoothed
(sigma 4 s), gaps in the record interpolated. The 213 s record is drawn over 9.5 s of screen time; the axis keeps real seconds.
Writes work/chamber_process/intro/opt_<X>/i####.png.
"""
import csv
import math
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import compose_intro as ci

OPT = sys.argv[1]
assert OPT in 'ABCDE'
# E (2026-11-16): D in the dark studio of the first showcase (intro_render.py --dark -> r3d_dark), ends by fading to black
# for the award opening. STEP > 1 composes every STEP-th frame only (low-fps preview from a stepped 3D render).
STEP = int(sys.argv[2]) if len(sys.argv) > 2 else 1
SRC3D = 'r3d_dark' if OPT == 'E' else 'r3d_match_y12'
W, H, FPS, INTRO, ease = ci.W, ci.H, ci.FPS, ci.INTRO, ci.ease
N_INTRO, N_CONT, FIRST_3D, HOLD = ci.N_INTRO, ci.N_CONT, ci.FIRST_3D, 24
DST = INTRO / f'opt_{OPT}'
KEYS = {'A': ((7.6, 0), (9.0, 1)), 'B': ((7.2, 0), (7.9, .5), (8.7, .5), (9.4, 1)), 'C': ((7.9, 0), (9.2, 1)), 'D': ((7.3, 0), (9.4, 1)),
        'E': ((7.3, 0), (9.4, 1))}[OPT]
# D (object first): a light sweep along the thruster axis swaps only the thruster (matte), the CG thruster sits graded in the
# real shot, then the CG world opens radially from the thruster before the camera starts to move at 9.4 s.
SWEEP, ENV, GRADE_OUT = (7.3, 8.3), (8.75, 9.4), (9.4, 11.4)
T0 = KEYS[0][0]                        # the model starts to appear (source seconds)
ACC = (77, 184, 255)

with open(ci.ROOT / 'outputs/chamber_process_film/assets/thrust/thrust_trace.csv', encoding='utf-8') as fh:
    rows = [(float(r['time_s']), float(r['thrust_max_n'])) for r in csv.DictReader(fh)]
rows = [r for r in rows if r[1] > .03]                         # columns that hold only a downward spike are not the envelope
TT = np.arange(0, 213.01, 0.5)
raw = np.interp(TT, [r[0] for r in rows], [max(r[1], 0) for r in rows])
kern = np.exp(-.5 * (np.arange(-24, 25) / 8) ** 2); kern /= kern.sum()
TREND = np.convolve(np.pad(raw, 24, mode='edge'), kern, mode='valid')
assert TREND.size == TT.size and 0.10 < TREND.min() and TREND.max() < 0.25, (TREND.min(), TREND.max())


def font(size, var=b'Regular'):
    f = ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf', size); f.set_variation_by_name(var); return f


def chart(image, to):
    a = ease((to - 1.2) / .6) * ease((12.6 - to) / .8)
    if a <= 0:
        return image
    p = max(0., min(1., (to - 1.8) / 9.5))
    X0, Y0, PW, PH = 1290, 160, 500, 170          # plot area, top right: clear of the thruster, its mount and the sensor
    layer = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(layer)
    d.rounded_rectangle((X0 - 56, Y0 - 96, X0 + PW + 44, Y0 + PH + 58), 18, fill=(8, 12, 18, 195), outline=(255, 255, 255, 40))
    d.text((X0 - 28, Y0 - 76), 'THRUST', font=font(30, b'SemiBold'), fill=(255, 255, 255, 240))
    d.text((X0 + PW + 16, Y0 - 72), '60 A  |  74 V', font=font(26, b'SemiBold'), fill=(*ACC, 255), anchor='ra')
    d.text((X0 - 28, Y0 - 40), 'Prototype test record, smoothed envelope', font=font(17, b'Light'), fill=(255, 255, 255, 170))
    sx, sy = PW / 213., PH / .25
    for v in (0, .1, .2):
        y = Y0 + PH - v * sy
        d.line((X0, y, X0 + PW, y), fill=(255, 255, 255, 38))
        d.text((X0 - 10, y), f'{v:.1f}', font=font(16, b'Light'), fill=(255, 255, 255, 170), anchor='rm')
    for s in (0, 50, 100, 150, 200):
        d.text((X0 + s * sx, Y0 + PH + 10), str(s), font=font(16, b'Light'), fill=(255, 255, 255, 170), anchor='ma')
    d.text((X0 + PW + 16, Y0 + PH + 30), 'time, s', font=font(15, b'Light'), fill=(255, 255, 255, 140), anchor='ra')
    d.text((X0 - 28, Y0 - 4), 'N', font=font(15, b'Light'), fill=(255, 255, 255, 140))
    n = max(2, int(p * (TT.size - 1)) + 1)
    pts = [(X0 + t * sx, Y0 + PH - v * sy) for t, v in zip(TT[:n], TREND[:n])]
    d.polygon(pts + [(pts[-1][0], Y0 + PH), (X0, Y0 + PH)], fill=(*ACC, 34))
    glow = Image.new('RGBA', (W, H)); ImageDraw.Draw(glow).line(pts, fill=(*ACC, 150), width=9, joint='curve')
    layer.alpha_composite(glow.filter(ImageFilter.GaussianBlur(7)))
    d = ImageDraw.Draw(layer)
    d.line(pts, fill=(*ACC, 255), width=3, joint='curve')
    cx, cy = pts[-1]
    d.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), fill=(255, 255, 255, 255))
    d.text((min(cx + 12, X0 + PW - 40), cy - 14), f'{TREND[n - 1]:.2f} N', font=font(19, b'SemiBold'), fill=(255, 255, 255, 235), anchor='ls')
    layer.putalpha(layer.getchannel('A').point(lambda v: round(v * a)))
    return Image.alpha_composite(image.convert('RGBA'), layer).convert('RGB')


def solid_frame(i):
    with Image.open(INTRO / SRC3D / f'r{i:04d}.png') as im:
        im = im.convert('RGB')
        return im if im.size == (W, H) else im.resize((W, H), Image.Resampling.BICUBIC)   # preview renders are half size


def footage(i, tau):
    with Image.open(INTRO / 'src' / f's{i:04d}.jpg') as im:
        foot = im.convert('RGB').transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    k = 1.06 + .04 * min(tau, 7.875) / ci.FOOT_LAST               # push stops at the frame the camera was matched to
    w2, h2 = round(W * k), round(H * k)
    return foot.resize((w2, h2), Image.Resampling.LANCZOS).crop(((w2 - W) // 2, (h2 - H) // 2, (w2 - W) // 2 + W, (h2 - H) // 2 + H))


def mix(tau):
    for (ta, va), (tb, vb) in zip(KEYS, KEYS[1:]):
        if tau <= tb:
            return va + (vb - va) * ease((tau - ta) / (tb - ta))
    return 1.


def frame(o):
    i = max(1, o - HOLD); tau = (i - 1) / FPS; to = (o - 1) / FPS
    if OPT in 'DE':
        return frame_d(o, i, tau, to)
    q = mix(tau)                                                  # 0 footage, 1 model
    if q < 1:
        image = Image.blend(Image.new('RGB', (W, H)), footage(i, tau), ease(to / ci.FADE_IN))
        ga = ease((tau - 6.9) / .8) if OPT == 'C' else 0          # structure lines over the sharp footage
        if ga > 0 and i >= FIRST_3D:
            with Image.open(INTRO / 'ghost_match' / f'g{i:04d}.png') as im:
                g = im.convert('RGBA')
            g.putalpha(g.getchannel('A').point(lambda v: round(v * .5 * ga)))
            image = Image.alpha_composite(image.convert('RGBA'), g).convert('RGB')
    if q > 0:
        world = solid_frame(i)
        image = world if q >= 1 else Image.blend(image, world, q)
    image = ci.label(image, ease((to - 1.0) / .5) * ease((T0 - .2 - tau) / .5))
    image = chart(image, to)
    if i > N_INTRO:                                               # intro -> cream -> process film, never overlapping
        with Image.open(ci.FILM / f'f{i - N_INTRO:04d}.png') as im:
            cream = Image.new('RGB', (W, H), '#efe9e1'); k = i - N_INTRO
            image = Image.blend(image, cream, ease(k / 18)) if k <= 18 else Image.blend(cream, im.convert('RGB'), ease((k - 18) / 18))
    image.save(DST / f'i{o:04d}.png', compress_level=3)
    return o


MATTE = None


def grade_params():
    """Per-channel mean/std transfer from the CG thruster to the footage thruster (Reinhard-style colour match)."""
    m = np.asarray(Image.open(INTRO / 'matte_match_y12_r0208.png').getchannel('A'), dtype=np.float32) / 255
    sel = m > .9
    F, C = np.asarray(footage(200, 199 / 24), dtype=np.float32), np.asarray(solid_frame(208), dtype=np.float32)
    obj = (C[sel].mean(0), C[sel].std(0) + 1, F[sel].mean(0), F[sel].std(0) + 1)
    env = (C.reshape(-1, 3).mean(0), C.reshape(-1, 3).std(0) + 1, F.reshape(-1, 3).mean(0), F.reshape(-1, 3).std(0) + 1)
    return m, obj, env


def graded(world, w):
    m, obj, env = MATTE
    a = np.asarray(world, dtype=np.float32)
    def tx(p):                                                    # 85 % of the way to the footage statistics
        cm, cs, fm, fs = p
        return (a - cm) / cs * (fs * .85 + cs * .15) + (fm * .85 + cm * .15)
    g = tx(obj) * m[..., None] + tx(env) * (1 - m[..., None])     # thruster and room matched separately
    return Image.fromarray(np.uint8(np.clip(a + (g - a) * w, 0, 255)))


def frame_d(o, i, tau, to):
    global MATTE
    if MATTE is None:
        MATTE = grade_params()
    m = MATTE[0]
    G = zoom(tau)
    if tau < SWEEP[0] - .1:                                       # footage only: push straight from the plate (G may be < 1)
        image = Image.blend(Image.new('RGB', (W, H)), plate(i, G * K_MATCH), ease(to / ci.FADE_IN))
        image = ci.label(image, ease((to - 1.0) / .5) * ease((SWEEP[0] - .3 - tau) / .5))
        return finish(o, i, tau, to, image)
    image = footage(i, tau) if tau < ENV[1] else None
    w = 1 - ease((tau - GRADE_OUT[0]) / (GRADE_OUT[1] - GRADE_OUT[0]))
    world = graded(solid_frame(i), w) if tau >= SWEEP[0] - .1 else None
    if image is not None and world is not None:
        x0, x1 = 232, 1227                                        # matte extent along the thruster axis (px)
        sx = x0 - 60 + ease((tau - SWEEP[0]) / (SWEEP[1] - SWEEP[0])) * (x1 - x0 + 120)
        ramp = np.clip((sx - np.arange(W)) / 40, 0, 1)[None, :]  # soft 40 px sweep edge
        e = ease((tau - ENV[0]) / (ENV[1] - ENV[0]))
        yy, xx = np.ogrid[:H, :W]
        r = np.hypot(xx - 730, (yy - 597) * 1.15)
        radial = np.clip((e * 1500 - r) / 260, 0, 1)            # wide feather so the room opens softly
        a = np.maximum(m * ramp, radial)
        comp = np.asarray(image, np.float32) * (1 - a[..., None]) + np.asarray(world, np.float32) * a[..., None]
        glint = m * np.exp(-((np.arange(W) - sx) / 14.) ** 2)[None, :] * (0 < tau - SWEEP[0] < SWEEP[1] - SWEEP[0] + .1)
        comp += glint[..., None] * np.array([150, 205, 255], np.float32) * .55
        image = Image.fromarray(np.uint8(np.clip(comp, 0, 255)))
    elif image is None:
        image = world
    if G != 1:                                                    # same push on the composite keeps footage and CG registered
        image = image.transform((W, H), Image.Transform.AFFINE, (1 / G, 0, 960 - 960 / G, 0, 1 / G, 540 - 540 / G), Image.Resampling.BICUBIC)
    image = ci.label(image, ease((to - 1.0) / .5) * ease((SWEEP[0] - .3 - tau) / .5))
    return finish(o, i, tau, to, image)


K_MATCH = 1.06 + .04 * 7.875 / 10.4                               # plate scale the 3D camera was matched to
FADE_END = None                                                   # film 4: fade to black over the 18 output frames before FADE_END
PLUME_TAG = True                                                  # compose_intro_burst.py --awards turns the plume tag off (user 2026-11-16)


def zoom(tau):
    """Opening push-in about the frame centre: full plate at 0 s, 1.10 at 8.9 s (during the swap), back to 1.0 by 9.8 s."""
    if tau < 8.9:
        return 1 / K_MATCH + (1.10 - 1 / K_MATCH) * ease(tau / 8.9)
    return 1.10 - .10 * ease((tau - 8.9) / .9)


def plate(i, A):
    with Image.open(INTRO / 'src' / f's{i:04d}.jpg') as im:
        raw = im.convert('RGB').transpose(Image.Transpose.FLIP_LEFT_RIGHT).resize((W, H), Image.Resampling.LANCZOS)
    return raw.transform((W, H), Image.Transform.AFFINE, (1 / A, 0, 960 - 960 / A, 0, 1 / A, 540 - 540 / A), Image.Resampling.BICUBIC)


def finish(o, i, tau, to, image):
    pa = ease((tau - 9.3) / .5) * ease((N_INTRO / FPS - .6 - tau) / .5)          # tag while the illustrative plume is on
    if pa > 0 and PLUME_TAG:
        layer = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(layer)
        d.rectangle((96, 962, 98, 990), fill=(*ACC, round(255 * pa)))
        d.text((114, 986), 'ILLUSTRATIVE ARGON PLUME', font=font(22), fill=(255, 255, 255, round(230 * pa)), anchor='ls')
        image = Image.alpha_composite(image.convert('RGBA'), layer).convert('RGB')
    image = chart(image, to)
    if OPT == 'E':                                                # dark film: fade to black for the award opening
        q = ease((o - (FADE_END - 18)) / 18) if FADE_END else ease((i - (N_INTRO - 18)) / 18)
        image = Image.blend(image, Image.new('RGB', (W, H)), q)
    elif i > N_INTRO:
        with Image.open(ci.FILM / f'f{i - N_INTRO:04d}.png') as im:
            cream = Image.new('RGB', (W, H), '#efe9e1'); k = i - N_INTRO
            image = Image.blend(image, cream, ease(k / 18)) if k <= 18 else Image.blend(cream, im.convert('RGB'), ease((k - 18) / 18))
    image.save(DST / f'i{o:04d}.png', compress_level=3)
    return o


if __name__ == '__main__':
    DST.mkdir(exist_ok=True)
    frames = list(range(1, (N_INTRO + HOLD if OPT == 'E' else N_INTRO + N_CONT + HOLD) + 1, STEP))
    with ProcessPoolExecutor(max_workers=8) as pool:
        done = list(pool.map(frame, frames, chunksize=4))
    print('INTRO OPTION', OPT, len(done), 'frames')
