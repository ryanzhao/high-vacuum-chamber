"""Segment seg_tour of compose_dark.py (B, 41.2-55.5 s, frames 990-1332). Runs inside compose_dark's namespace (exec), so it uses the shared helpers
without imports. Main area of one chat (others may edit too): see docs/PARALLEL_SEGMENTS.md. Do not define names that already exist in compose_dark.py."""

# ---------------------------------------------------------------- tour (film time t)
def tour(img, t):
    img = caption(img, t, 'Pumping the gas out', 'Molecules leave through port P5 to the EXT255H turbopump', SHOT['tour']['t0'] + .4, T_FAR - .2)
    a = env(t, SHOT['tour']['t0'] + .6, T_FAR - .2, .5, .35)
    if a > 0:
        u = t - SHOT['tour']['t0']
        frac = 1.0 if u < .9 else math.exp(-(u - .9) / 1.7)
        lay = layer(); d = ImageDraw.Draw(lay)
        card(d, (1500, 130, 1840, 230), a)
        txt(d, 'GAS IN THE CHAMBER', 1530, 172, 16, GREY, a, 'Regular', .12)
        d.rounded_rectangle((1530, 196, 1810, 212), 8, fill=(255, 255, 255, round(30 * a)))
        d.rounded_rectangle((1530, 196, 1530 + max(16, 280 * frac), 212), 8, fill=(*ACC, round(255 * a)))
        img = over(img, lay)
    img = caption(img, t, 'Activated-carbon cryosorption panels', 'LN2-cooled to 77 K, the carbon traps argon molecules on its surface',
                  T_FAR + .3, T_DOOR - .3)
    t0w, t1w = T_FAR + BEAT, 48.370 - .05                          # WHY label: one thin-blue label on the carbon, inside the carbon shot only
    if t0w <= t < t1w:
        an = json.loads(held(round(t * FPS) + 1, SHOT['tour'], ANCH, '.json').read_text(encoding='utf-8'))
        if an.get('carbon', (0, 0, False))[2]:
            ax, ay = an['carbon'][:2]; lay = layer()
            callout_ref(lay, (ax, ay), 'WHY COLD PANELS', 'Turbopump alone: 0.54 Pa. Target: 0.03 Pa',
                        t - t0w, (ax + 130, ay + 230), t1w - t)   # over the dark floor tiles, clear of the bright shell
            img = over(img, lay)
    t0l, t1l = 48.9, 50.75                                         # user 2026-11-18: name the layers while the upper panel group is apart
    if t0l <= t < t1l:
        an = json.loads(held(round(t * FPS) + 1, SHOT['tour'], ANCH, '.json').read_text(encoding='utf-8'))
        if an.get('carbon', (0, 0, False))[2]:
            ax, ay = an['carbon'][:2]; lay = layer()
            callout_ref(lay, (ax, ay), 'LAYERED CARBON PANELS', 'Two LN2-cooled copper plates, each faced with carbon',
                        t - t0l, (ax - 200, ay - 300), t1l - t)   # dark background upper left, clear of the lit floor
            img = over(img, lay)
    t1 = SHOT['tour']['t1']
    if t >= T_WIN:                                                 # user 2026-11-17: first-showcase sight lines, one label per beat
        an = json.loads(held(round(t * FPS) + 1, SHOT['tour'], ANCH, '.json').read_text(encoding='utf-8'))
        lay = layer()
        for gid, title, sub, t0, (dx, dy) in WIN_ROWS:              # fixed side per label so the three never cross
            if t >= t0 and gid in an and an[gid][2]:
                ax, ay = an[gid][:2]
                callout_ref(lay, (ax, ay), title, sub, t - t0, (ax + dx, ay + dy), t1 - .1 - t)
        img = over(img, lay)
        a = env(t, T_WIN + .3, t1 - .1, .4, .3)
        lay = layer(); d = ImageDraw.Draw(lay)
        w = tlen('ILLUSTRATIVE SIGHT LINES', 16, 'Regular', .16) + 40
        d.rounded_rectangle((1824 - w, 120, 1824, 166), 8, outline=(255, 255, 255, round(120 * a)), width=2)
        txt(d, 'ILLUSTRATIVE SIGHT LINES', 1824 - w + 20, 150, 16, WHITE, a * .9, 'Regular', .16)
        img = over(img, lay)
    return caption(img, t, 'See while you measure', 'Two camera views follow the thruster exit', T_WIN + .3, t1 - .2)   # probe moved to A


WIN_ROWS = [('p3w', 'P3 CAMERA WINDOW', 'Side view of the thruster exit', T_WIN + BEAT + .2, (-150, 120)),
            ('dww', 'DOOR WINDOW D-W', 'Second camera view through the door', T_WIN + 2 * BEAT + .2, (170, -60))]
