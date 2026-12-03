"""Segment seg_explode of compose_dark.py (A, 28.1-41.2 s, frames 676-989). Runs inside compose_dark's namespace (exec), so it uses the shared helpers
without imports. Main area of one chat: see docs/PARALLEL_SEGMENTS.md. Do not define names that already exist in compose_dark.py.
User 2026-11-17: the exploded view is replaced by three diagnostics in one continuous move from frame 756: Langmuir probe (bar 34.078),
laser-induced fluorescence (36.460), thrust target hung from the shell top (38.842). 3D in dark_scene.py (diag_shot); anchors from diag_points()."""

DG_T = (34.078, 36.460, 38.842, 41.224)
DG_BEAT = 2.382 / 4
DG_BEAM0 = DG_T[1]                                                 # laser fires on bar 15 (dark_scene.py dg_beam_f, user 2026-11-18)
DG_RED = (255, 80, 50)
DG_BOX = (1424, 128, 1840, 368)                                     # one mini-plot card, same place for every tool
DG_SWING_EXAG = 'swing exaggerated'


def _dg_glow(img, a, b, col, al=1., core=3, widths=((34, 46, 22), (12, 110, 6))):
    """Laser look in 2D: wide soft halo + tighter glow + bright core along the projected segment a-b."""
    for w, aa, blur in widths:
        lay = layer(); ImageDraw.Draw(lay).line([tuple(a), tuple(b)], fill=(*col, round(aa * al)), width=w)
        img = over(img, lay.filter(ImageFilter.GaussianBlur(blur)))
    if core:
        lay = layer(); ImageDraw.Draw(lay).line([tuple(a), tuple(b)], fill=(255, 225, 210, round(235 * al)), width=core)
        img = over(img, lay.filter(ImageFilter.GaussianBlur(.8)))
    return img


def _dg_bloom(img, p, r, col, al=150):
    lay = layer(); x, y = p
    ImageDraw.Draw(lay).ellipse((x - r, y - r, x + r, y + r), fill=(*col, round(al)))
    img = over(img, lay.filter(ImageFilter.GaussianBlur(r * .55)))
    lay = layer(); ImageDraw.Draw(lay).ellipse((x - 7, y - 7, x + 7, y + 7), fill=(255, 240, 225, round(255 * min(1., al / 150))))
    return over(img, lay.filter(ImageFilter.GaussianBlur(2)))


def _dg_card(d, a, title, xlab, ys, prog, col=ACC, tag='ILLUSTRATIVE', marker=None, note=None):
    """Mini-plot card: axes, a curve drawn up to prog (0-1), no numbers (nothing has been measured)."""
    card(d, DG_BOX, a)
    x0, y0, x1, y1 = DG_BOX[0] + 34, DG_BOX[1] + 70, DG_BOX[2] - 30, DG_BOX[3] - 46
    txt(d, title, DG_BOX[0] + 30, DG_BOX[1] + 42, 16, ACC, a, 'SemiBold', .12)
    txt(d, tag, DG_BOX[2] - 26, DG_BOX[1] + 42, 12, GREY, .8 * a, 'Regular', anchor='rs')
    d.line([(x0, y0), (x0, y1), (x1, y1)], fill=(255, 255, 255, round(70 * a)), width=1)
    txt(d, xlab, x1, y1 + 26, 14, GREY, .9 * a, 'Regular', anchor='rs')
    if note:
        txt(d, note, DG_BOX[2] - 26, DG_BOX[3] + 30, 13, GREY, .85 * a, 'Regular', anchor='rs')
    if marker is not None:
        mx = x0 + (x1 - x0) * marker; d.line([(mx, y0), (mx, y1)], fill=(255, 255, 255, round(60 * a)), width=1)
    n = len(ys); k = int((n - 1) * max(0., min(1., prog))) + 1
    if k < 2:
        return
    pts = [(x0 + (x1 - x0) * i / (n - 1), y1 - (y1 - y0) * ys[i]) for i in range(k)]
    d.line(pts, fill=(*col, round(255 * a)), width=3, joint='curve')
    ex, ey = pts[-1]; d.ellipse((ex - 5, ey - 5, ex + 5, ey + 5), fill=(*col, round(255 * a)))


def _dg_sm(v):
    v = max(0., min(1., v)); return v * v * (3 - 2 * v)


def _dg_probe_prog(t):                                              # same curve as dark_scene.py dg_probe_y, as 0-1 progress
    return _dg_sm((t - (DG_T[0] + .3)) / 1.85)


def _dg_swing(t):                                                   # same curve as dark_scene.py dg_swing, normalised to 1
    u = t - (DG_T[2] + DG_BEAT)
    return 0. if u <= 0 else 1 - math.exp(-3 * u) * math.cos(8 * u)


DG_PROFILE = [math.exp(-((i / 60 - .5) / .16) ** 2) * .9 + .04 for i in range(61)]
DG_VEL = [math.exp(-((i / 60 - .66) / .09) ** 2) * .88 + .04 for i in range(61)]


def explode(img, t, m, sh):
    """One continuous move from frame 756 (dark_scene.py DGP): overlays follow time windows, not shots (anchors dg_* when visible)."""
    if t < DG_T[0] - .3:
        return img                                                  # pull-out and section opening: no overlay
    an = json.loads(held(m, sh, ANCH, '.json').read_text(encoding='utf-8'))
    ok = lambda k: k in an and an[k][2]
    P = lambda k: an[k][:2]
    if ok('dg_beam_a') and ok('dg_beam_head'):                      # laser: 2D glow along the beam, lens and travelling head
        img = _dg_glow(img, P('dg_beam_a'), P('dg_beam_head'), DG_RED)
        img = _dg_bloom(img, P('dg_beam_a'), 28, (255, 70, 40), 160)
        if t < DG_BEAM0 + .25:
            img = _dg_bloom(img, P('dg_beam_head'), 22, (255, 120, 80), 200)
    if ok('dg_spot'):
        img = _dg_bloom(img, P('dg_spot'), 70, (255, 140, 90), 170 * max(0., min(1., (t - (DG_BEAM0 + .18)) / .25 + .3)))
    if ok('dg_face') and ok('dg_exit'):                             # plume re-lit on beat 2 of bar 16 reaches the plate
        lv = _dg_sm((t - (DG_T[2] + DG_BEAT)) / .3)
        if lv > 0:
            img = _dg_glow(img, P('dg_exit'), P('dg_face'), (150, 160, 255), lv, core=0, widths=((150, 80, 60), (60, 90, 26)))
            img = _dg_bloom(img, P('dg_face'), 120, (170, 185, 255), 230 * lv)
        if ok('dg_sens') and ok('dg_hit'):
            img = _dg_glow(img, P('dg_sens'), P('dg_hit'), DG_RED, _dg_sm((t - 38.95) / .3), core=2, widths=((16, 50, 10), (6, 120, 3)))
            img = _dg_bloom(img, P('dg_hit'), 16, (255, 90, 60), 170 * _dg_sm((t - 38.95) / .3))
    lay = layer(); d = ImageDraw.Draw(lay)
    a = env(t, DG_T[0] + .25, DG_T[1] - .1, .35, .25)               # one card per tool, same place, never two at once
    if a > 0:
        _dg_card(d, a, 'ION CURRENT PROFILE', 'probe position', DG_PROFILE, _dg_probe_prog(t))
    a = env(t, DG_T[1] + .25, DG_T[2] - .12, .35, .25)
    if a > 0:
        _dg_card(d, a, 'ION VELOCITY', 'velocity along the axis', DG_VEL, (t - (DG_BEAM0 + .3)) / .8, col=DG_RED, tag='CONCEPT',
                 marker=.33)
    a = env(t, DG_T[2] + .25, DG_T[3] - .12, .35, .25)
    if a > 0:
        ys = [.06 + .68 * _dg_swing(DG_T[2] + DG_BEAT + i * 1.6 / 60) for i in range(61)]
        _dg_card(d, a, 'FORCE ON THE TARGET', 'time', [min(.95, y) for y in ys], (t - (DG_T[2] + DG_BEAT)) / 1.6, tag='CONCEPT',
                 note=DG_SWING_EXAG)
        if ok('dg_face'):                                           # plume force on the plate, pointing downstream
            fa = a * _dg_sm((t - (DG_T[2] + DG_BEAT + .15)) / .3)
            if fa > 0:
                bx, by = P('dg_face'); ex = bx + 150
                d.line([(bx + 12, by), (ex, by)], fill=(*ACC, round(255 * fa)), width=3)
                d.polygon([(ex + 14, by), (ex - 4, by - 9), (ex - 4, by + 9)], fill=(*ACC, round(255 * fa)))
                txt(d, 'F', ex + 22, by + 10, 26, WHITE, fa, 'SemiBold', anchor='ls')
    for gid, title, sub, c0, c1, att in DG_ROWS:
        if c0 <= t < c1 and ok(gid):
            ax, ay = P(gid)
            callout_ref(lay, (ax, ay), title, sub, t - c0, att(ax, ay), c1 - t)
    return over(img, lay)


# (anchor, title, sub, start, end, attach(ax, ay)): one label per tool, 1.5-1.9 s, short leader into a dark area; they ride the move
DG_ROWS = [('dg_tip', 'LANGMUIR PROBE', 'Bare tip on a ceramic sleeve, swept across the plume by P2', DG_T[0] + .30, DG_T[1] - .15,
            lambda ax, ay: (ax + 220, ay + 230)),
           ('dg_spot', 'LASER-INDUCED FLUORESCENCE', 'Laser in through P3, glow seen through the door window', DG_T[1] + .30,
            DG_T[2] + .15, lambda ax, ay: (ax - 120, ay - 240)),
           ('dg_pivot', 'THRUST TARGET', 'A plate hung from the top swings slightly in the plume', 39.55, DG_T[3] - .15,
            lambda ax, ay: (ax - 300, ay + 150))]
