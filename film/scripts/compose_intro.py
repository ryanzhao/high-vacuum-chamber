"""Intro: test footage -> defocus with the chamber structure overlaid -> solid 3D model -> pull-back to the whole chamber.

Intro frame i shows tau = (i-1)/24 s. Frames 1-372 are the intro; the next 36 cross-fade into film frames 1-36.
Run with the project .venv Python, -B, after intro_extract.py and intro_render.py. Writes work/chamber_process/intro/comp/i####.png.
Presentation only: the footage is mirrored so the thruster exit points the same way as in the P3 view of the model.
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[3]
INTRO = ROOT / 'work/chamber_process/intro'
FILM = ROOT / 'work/chamber_process/comp'
W, H, FPS = 1920, 1080, 24
LABEL = 'ELECTRIC PROPULSION TESTING'       # source label requested by the user
FADE_IN = 1.0
T_BLUR = (7.0, 9.2)                          # footage goes out of focus (s)
T_GHOST = (7.0, 8.4, 9.2, 10.4)              # translucent chamber structure over the footage: in, hold, out
T_SOLID = (8.6, 10.4)                        # solid 3D model comes into focus
FOOT_LAST = 10.4
SHIFT = 0                                    # px: horizontal offset of the footage against the render
TRACK = json.loads((INTRO / 'intro_track.json').read_text(encoding='utf-8'))
N_INTRO, N_CONT, FIRST_3D, GHOST_LAST = TRACK['n_intro'], TRACK['n_cont'], TRACK['first_3d'], TRACK['ghost_last']
REVIEWED = '--reviewed' in sys.argv
PRE_HOLD = 24 if REVIEWED else 0
DEST_COMP = 'comp_connected' if REVIEWED else 'comp'


def ease(v):
    v = max(0., min(1., v))
    return v * v * (3 - 2 * v)


def footage(i, tau):
    with Image.open(INTRO / 'src' / f's{i:04d}.jpg') as im:
        foot = im.convert('RGB').transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    k = 1.06 + .04 * tau / FOOT_LAST                               # slow push
    w2, h2 = round(W * k), round(H * k)
    x0, y0 = (w2 - W) // 2 + SHIFT, (h2 - H) // 2
    return foot.resize((w2, h2), Image.Resampling.LANCZOS).crop((x0, y0, x0 + W, y0 + H))


def label(image, alpha):
    if alpha <= 0:
        return image
    f = ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf', 22)
    f.set_variation_by_name(b'Regular')
    layer = Image.new('RGBA', (W, H))
    d = ImageDraw.Draw(layer)
    d.rectangle((96, 962, 98, 990), fill=(77, 184, 255, round(255 * alpha)))
    x = 114
    for ch in LABEL:
        d.text((x, 986), ch, font=f, fill=(255, 255, 255, round(230 * alpha)), anchor='ls')
        x += f.getlength(ch) + 22 * .16
    return Image.alpha_composite(image.convert('RGBA'), layer).convert('RGB')


def frame(output_i):
    i = max(1, output_i - PRE_HOLD)
    tau = (i - 1) / FPS
    solid = ease((tau - T_SOLID[0]) / (T_SOLID[1] - T_SOLID[0]))   # 0 footage, 1 solid render
    image = Image.new('RGB', (W, H))
    if solid < 1:
        image = Image.blend(image, footage(i, tau), ease(((output_i-1)/FPS) / FADE_IN))
        blur = 22 * ease((tau - T_BLUR[0]) / (T_BLUR[1] - T_BLUR[0]))
        if blur > .3:
            image = image.filter(ImageFilter.GaussianBlur(blur))
        ga = ease((tau - T_GHOST[0]) / (T_GHOST[1] - T_GHOST[0])) * (1 - ease((tau - T_GHOST[2]) / (T_GHOST[3] - T_GHOST[2])))
        if ga > 0 and FIRST_3D <= i <= GHOST_LAST:                 # structure overlay keeps the footage visible through it
            with Image.open(INTRO / 'ghost' / f'g{i:04d}.png') as im:
                g = im.convert('RGBA')
            g.putalpha(g.getchannel('A').point(lambda v: round(v * .6 * ga)))
            image = Image.alpha_composite(image.convert('RGBA'), g).convert('RGB')
    if solid > 0:
        source_folder = 'r3d_connected_r2' if REVIEWED and 208 <= i <= 372 else 'r3d'
        with Image.open(INTRO / source_folder / f'r{i:04d}.png') as im:
            world = im.convert('RGB')
        blur = 16 * (1 - ease((tau - T_SOLID[0]) / (T_SOLID[1] + .6 - T_SOLID[0])))   # comes into focus as it appears
        if blur > .3:
            world = world.filter(ImageFilter.GaussianBlur(blur))
        image = Image.blend(image, world, solid)
    image = label(image, ease((tau - 1.0) / .5) * ease((T_BLUR[0] - .2 - tau) / .5))
    if i > N_INTRO:                                                # hand over to the film
        with Image.open(FILM / f'f{i - N_INTRO:04d}.png') as im:
            if REVIEWED:
                cream = Image.new('RGB',(W,H),'#efe9e1')
                k = i - N_INTRO
                image = Image.blend(image,cream,ease(k/18)) if k<=18 else Image.blend(cream,im.convert('RGB'),ease((k-18)/18))
            else:
                image = Image.blend(image, im.convert('RGB'), ease((i - N_INTRO) / N_CONT))
    image.save(INTRO / DEST_COMP / f'i{output_i:04d}.png', compress_level=3)
    return output_i


if __name__ == '__main__':
    (INTRO / DEST_COMP).mkdir(exist_ok=True)
    frames = list(range(1, N_INTRO + N_CONT + PRE_HOLD + 1))
    assert FIRST_3D <= 1 + T_GHOST[0] * FPS and GHOST_LAST >= T_GHOST[3] * FPS, 'the 3D passes do not cover the transition'
    source_frames = list(range(1, N_INTRO + N_CONT + 1))
    missing = [i for i in source_frames if (i - 1) / FPS < FOOT_LAST and not (INTRO / 'src' / f's{i:04d}.jpg').exists()]
    missing += [i for i in source_frames if i >= FIRST_3D and not (INTRO / ('r3d_connected_r2' if REVIEWED and 208<=i<=372 else 'r3d') / f'r{i:04d}.png').exists()]
    missing += [i for i in range(FIRST_3D, GHOST_LAST + 1) if not (INTRO / 'ghost' / f'g{i:04d}.png').exists()]
    assert not missing, f'missing intro inputs for frames {missing[:5]}'
    with ProcessPoolExecutor(max_workers=8) as pool:
        done = list(pool.map(frame, frames, chunksize=4))
    print('INTRO COMP', len(done), 'frames')

