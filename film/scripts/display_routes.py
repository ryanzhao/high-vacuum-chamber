"""Display routes behind the thruster (presentation only, not CAD), same construction as intro_render.py --match:
rigid gas/water tubes with round bends and end fittings, sagging power cables with boots and lugs.
shortcut: copied from intro_render.py (2026-11-16) so the approved intro is untouched; merge both if the routes change again.
build(scene) expects the complete assembly (scene state at 95 s) and returns the new curve objects."""
import math

import bpy
import numpy as np
from mathutils import Vector


def build(sc):
    def bounds(o):
        ws = [o.matrix_world @ Vector(c) for c in o.bound_box]
        return Vector([min(v[i] for v in ws) for i in range(3)]), Vector([max(v[i] for v in ws) for i in range(3)])

    lo, hi = bounds(sc.objects['thruster_envelope']); T = (lo + hi) / 2
    mats = {k: sc.objects['display_line_' + k].data.materials[0] for k in ('anode_cable', 'cathode_cable', 'gas', 'water_in')}
    routes = []

    def pin_centres(node):
        o = sc.objects[node]
        co = np.empty(len(o.data.vertices) * 3, dtype=np.float32); o.data.vertices.foreach_get('co', co)
        w = co.reshape(-1, 3) @ np.array(o.matrix_world.to_3x3()).T + np.array(o.matrix_world.translation)
        cents = []
        for p in w[w[:, 0] > w[:, 0].max() - 1e-4]:
            hit = next((c for c in cents if np.hypot(*((c[0] / c[1])[1:] - p[1:])) < 0.012), None)
            if hit:
                hit[0] += p; hit[1] += 1
            else:
                cents.append([p.copy(), 1])
        return sorted((Vector(c[0] / c[1]) for c in cents), key=lambda v: (round(v.y, 3), round(v.z, 3)))

    def poly(name, pts, radius, mt, res=8):
        cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = radius; cu.bevel_resolution = res; cu.use_fill_caps = True
        sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
        for p, v in zip(sp.points, pts):
            p.co = (*v, 1)
        ob = bpy.data.objects.new(name, cu); sc.collection.objects.link(ob); cu.materials.append(mt)
        routes.append(ob)

    def tube(name, corners, radius, mt, bend=0.018):
        pts = [corners[0]]
        for a, b, c in zip(corners, corners[1:], corners[2:]):
            u1, u2 = (a - b).normalized(), (c - b).normalized()
            half = u1.angle(u2) / 2
            t = min(bend / math.tan(half), (a - b).length * .45, (c - b).length * .45)
            centre = b + (u1 + u2).normalized() * (t / math.cos(half))
            w1, w2 = b + u1 * t - centre, b + u2 * t - centre
            om = w1.angle(w2)
            pts += [centre + (w1 * math.sin((1 - k / 10) * om) + w2 * math.sin(k / 10 * om)) / math.sin(om) for k in range(11)]
        pts.append(corners[-1])
        poly(name, pts, radius, mt)
        for end, nxt in ((corners[0], corners[1]), (corners[-1], corners[-2])):
            poly(name + '_nut', [end, end + (nxt - end).normalized() * .014], radius * 1.9, mats['gas'], res=1)

    def cable(name, start, end, t_end, radius, mt, sag):
        m0, m1 = Vector((.10, 0, 0)), t_end * .12
        pts = []
        for k in range(41):
            s = k / 40; h1, h2, h3, h4 = 2*s**3 - 3*s**2 + 1, s**3 - 2*s**2 + s, -2*s**3 + 3*s**2, s**3 - s**2
            pts.append(start * h1 + m0 * h2 + end * h3 + m1 * h4 + Vector((0, 0, -sag * math.sin(math.pi * s) ** 2)))
        poly(name, pts, radius, mt)
        poly(name + '_boot', [start, start + Vector((.022, 0, 0))], radius * 1.35, mats['cathode_cable'])
        poly(name + '_lug', [end - t_end * .020, end], radius * 1.15, mats['water_in'], res=2)

    power, fluids = pin_centres('rear_feedthroughs_A_power'), pin_centres('rear_feedthroughs_D_fluids')
    rx = hi.x - 0.195
    ax = Vector((0, T.y, T.z))
    body = rx + 0.010
    for k, (nm, pin, off, mt, r) in enumerate((('gas', fluids[len(fluids) // 2], (0, 0, -.030), mats['gas'], .0032),
                                                ('water_in', fluids[0], (0, -.034, -.022), mats['water_in'], .003),
                                                ('water_out', fluids[-1], (0, .034, -.022), mats['water_in'], .003))):
        e = ax + Vector(off); e.x = body
        xs = pin.x + .028 + .016 * k
        tube('route_' + nm, [pin, Vector((xs, pin.y, pin.z)), Vector((xs, e.y, e.z)), e], r, mt)
    cable('route_anode_cable', power[0], ax + Vector((rx + .030, 0, .056)), Vector((.25, 0, -1)).normalized(), .0065, mats['anode_cable'], .035)
    cable('route_cathode_cable', power[-1], ax + Vector((rx + .001, 0, 0)), Vector((1, 0, 0)), .0065, mats['cathode_cable'], .045)
    return routes
