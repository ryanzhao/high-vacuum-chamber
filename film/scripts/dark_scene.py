"""Dark film v2, main part: 3D frames in the first-showcase dark look on the process-film scene (real thruster, pump, cryocooler).
  blender -b outputs/chamber_process_film/blend/vessel_s_process.blend -P dark_scene.py -- [--range a-b] [--step 3] [--pct 50]
      [--samples 16] [--frames 1,2,3] [--skip-existing]
Frames m of docs/timeline.json (main part, m = 1 + round(24 t)) -> work/chamber_dark2/r3d/m####.png. The .blend is not saved.
Presentation only. Ghost layer, magnet coil, old display lines and old particles are hidden; the intro display routes are rebuilt.
Particles, flow bands, sight cones and the probe motion are illustrative graphics, not simulations.
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
import dark_look  # noqa: E402
import display_routes  # noqa: E402
import film_overrides  # noqa: E402

a_ = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


def arg(n, d=None):
    return a_[a_.index(n) + 1] if n in a_ else d


TL = json.load(open(os.path.join(os.path.dirname(HERE), 'docs', 'timeline.json'), encoding='utf-8'))
FPS = TL['fps']
DST = os.path.join(ROOT, 'work', 'chamber_dark2', arg('--out', 'r3d')); os.makedirs(DST, exist_ok=True)
ANCH = os.path.join(ROOT, 'work', 'chamber_dark2', arg('--anchors', 'anchors')); os.makedirs(ANCH, exist_ok=True)
sc = bpy.context.scene
bpy.context.preferences.filepaths.temporary_directory = os.path.join(ROOT, 'work', 'chamber_dark2')
F95 = 1 + FPS * 95


def sm(v):
    v = max(0., min(1., v)); return v * v * (3 - 2 * v)


# ---- look and hidden layers
L = dark_look.apply(sc)
film_overrides.apply(sc, FPS)                                   # turbopump directly on P5, gate valve hidden (film only)
if 'ghost' in bpy.data.collections:
    bpy.data.collections['ghost'].hide_render = True
for o in sc.objects:
    if o.name.startswith(('display_line_', 'sightline_', 'gas_particles')):     # coil shown (user 2026-11-16)
        o.animation_data_clear(); o.hide_render = True
for mk in list(sc.timeline_markers):
    sc.timeline_markers.remove(mk)
MAIN = sc.objects['A_main']
CLIP = bpy.data.node_groups['SV_Clip']; CLIP_ACT = CLIP.animation_data.action if CLIP.animation_data else None
INNER = sc.objects['interior_wash']; INNER_ACT = INNER.data.animation_data.action if INNER.data.animation_data else None
sc.frame_set(F95); bpy.context.view_layer.update()
ROUTES = display_routes.build(sc)                                # intro display routes (cables, gas and water tubes)
for o in ROUTES:
    for t, h in ((0, True), (54.6, False)):                     # appear with the thruster in the build (process scene time)
        o.hide_render = h; o.keyframe_insert('hide_render', frame=1 + round(FPS * t))

# ---- emissive helpers
def emit_mat(name, rgb, strength, alpha=1.0):
    mt = bpy.data.materials.new(name); mt.use_nodes = True
    N, Ln = mt.node_tree.nodes, mt.node_tree.links
    for n in list(N):
        if n.type != 'OUTPUT_MATERIAL':
            N.remove(n)
    out = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
    e = N.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (*rgb, 1); e.inputs['Strength'].default_value = strength
    t = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader'); mx.name = 'mix'; mx.inputs[0].default_value = alpha
    Ln.new(t.outputs[0], mx.inputs[1]); Ln.new(e.outputs[0], mx.inputs[2]); Ln.new(mx.outputs[0], out.inputs['Surface'])
    if hasattr(mt, 'surface_render_method'):
        mt.surface_render_method = 'BLENDED'
    return mt


def points_object(name, n, rgb, strength, radius):
    me = bpy.data.meshes.new(name); me.from_pydata([(0, 0, -50)] * n, [], [])
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    ng = bpy.data.node_groups.new(name + '_gn', 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, Ln = ng.nodes, ng.links
    gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput')
    m2p, ico, iop, smat = N.new('GeometryNodeMeshToPoints'), N.new('GeometryNodeMeshIcoSphere'), N.new('GeometryNodeInstanceOnPoints'), N.new('GeometryNodeSetMaterial')
    ico.inputs['Radius'].default_value = radius; ico.inputs['Subdivisions'].default_value = 2
    ico.name = 'ico'
    smat.inputs['Material'].default_value = emit_mat(name + '_m', rgb, strength)
    Ln.new(gi.outputs[0], m2p.inputs['Mesh']); Ln.new(m2p.outputs[0], iop.inputs['Points']); Ln.new(ico.outputs['Mesh'], iop.inputs['Instance'])
    Ln.new(iop.outputs[0], smat.inputs['Geometry']); Ln.new(smat.outputs[0], go.inputs[0])
    ob.modifiers.new('spheres', 'NODES').node_group = ng; ob.visible_shadow = False; ob.hide_render = True
    return ob


def set_points(ob, P):
    ob.data.vertices.foreach_set('co', np.asarray(P, np.float32).ravel()); ob.data.update()


GAS = points_object('dark_gas', 1600, (0.10, 0.48, 1.0), 3.0, 0.0045)
STUCK = points_object('dark_gas_stuck', 160, (1.0, 0.62, 0.22), 4.0, 0.0042)
STUCK2 = points_object('dark_gas_stuck2', 160, (1.0, 0.62, 0.22), 4.0, 0.0042)   # second carbon panel (preview 4 far view)

# ---- particle sims (illustrative), computed for every 24 fps frame of the shot
R_IN, X0, X1 = 0.25, 0.04, 0.96
PORT = np.array([0.80, 0.0, -0.285])


def bounce(p, v):
    r = np.hypot(p[:, 1], p[:, 2]); out = r > R_IN
    if out.any():
        nrm = np.zeros_like(p); nrm[out, 1] = p[out, 1] / r[out]; nrm[out, 2] = p[out, 2] / r[out]
        vn = (v * nrm).sum(1, keepdims=True); v[out] -= 2 * vn[out] * nrm[out]
        p[out, 1:] *= (R_IN / r[out])[:, None]
    for lim, side in ((X0, 1), (X1, -1)):
        m = (p[:, 0] - lim) * side < 0
        v[m, 0] *= -1; p[m, 0] = lim
    return p, v


def sim_pump(n_frames, n=1600, seed=3, drift=False):
    rng = np.random.default_rng(seed)
    r = R_IN * np.sqrt(rng.uniform(0, 1, n)); a = rng.uniform(0, 2 * math.pi, n)
    p = np.c_[rng.uniform(X0, X1, n), r * np.cos(a), r * np.sin(a)]
    d = rng.normal(size=(n, 3)); v = d / np.linalg.norm(d, axis=1)[:, None] * rng.uniform(.22, .38, n)[:, None]
    calm = .5 if drift else 1.                                   # B tour (user 2026-11-17): half speed, less flicker
    v *= calm
    t_exit = 0.9 + rng.exponential(1.7, n)                       # count falls ~ exp(-t / 1.7 s) after 0.9 s
    state = np.zeros(n, np.int8)                                 # 0 free, 1 to port, 2 in the neck, 3 gone
    out = []
    for f in range(n_frames):
        t = f / FPS
        for _ in range(4):
            dt = 1 / FPS / 4
            go = (state == 0) & (t >= t_exit); state[go] = 1
            free = state == 0
            v[free] += rng.normal(scale=.04 * calm, size=(free.sum(), 3))
            if drift:                                            # B tour: weak net drift toward P5 shows the flow direction
                dp = PORT - p[free]; v[free] += dp / (np.linalg.norm(dp, axis=1)[:, None] + 1e-6) * .25 * min(1., t / 1.5) * dt
            to = state == 1
            if to.any():
                dvec = PORT - p[to]; dist = np.linalg.norm(dvec, axis=1)[:, None]
                v[to] = v[to] * .82 + dvec / (dist + 1e-6) * (.80 * .20 if drift else .62 * .18)
                state[np.flatnonzero(to)[dist[:, 0] < .035]] = 2
            neck = state == 2
            v[neck] = (0, 0, -.7 * (.7 if drift else 1.))
            p += v * dt
            p[free], v[free] = bounce(p[free], v[free])
            state[(state == 2) & (p[:, 2] < -.43)] = 3
        q = p.copy(); q[state == 3] = (0, 0, -50)
        out.append(q)
    return out


def carbon_face(name):
    o = sc.objects[name]
    co = np.array([o.matrix_world @ vv.co for vv in o.data.vertices])
    r = np.hypot(co[:, 1], co[:, 2]); face = co[r < r.min() + .003]
    c = face.mean(0); nrm = -np.array([0, c[1], c[2]]) / math.hypot(c[1], c[2])
    tng = np.cross([1, 0, 0], nrm); tng /= np.linalg.norm(tng)
    s = face @ tng
    return c, nrm, tng, (face[:, 0].min(), face[:, 0].max()), (s.min() - c @ tng, s.max() - c @ tng)


PANEL = 'adsorber_panel_1_inner_carbon'
PANEL2 = next((n for n in ('adsorber_panel_2_inner_carbon', 'adsorber_panel_1_outer_carbon') if n in bpy.context.scene.objects), PANEL)
_CF = {}


def carbon_spots(rng, n):
    """n random landing points on the two carbon faces (PANEL, PANEL2, at rest) and which face each one is on (0/1)."""
    side = (rng.uniform(0, 1, n) < .5).astype(np.int8); out = np.zeros((n, 3))
    for s, name in enumerate((PANEL, PANEL2)):
        if name not in _CF:
            _CF[name] = carbon_face(name)
        c, nrm, tng, (xa, xb), (sa, sb) = _CF[name]; k = int((side == s).sum())
        out[side == s] = (np.c_[rng.uniform(xa + .01, xb - .01, k), np.zeros(k), np.zeros(k)] + c * [0, 1, 1]
                          + rng.uniform(sa + .006, sb - .006, k)[:, None] * tng + nrm * .004)
    return out, side


def _pad(P, k=160):                                                # STUCK objects hold 160 points; the rest park out of view
    out = np.full((k, 3), (0, 0, -50.)); P = np.asarray(P, float).reshape(-1, 3)[:k]; out[:len(P)] = P
    return out

# ---- carbon panel layers pulled apart toward the axis (user 2026-11-18, 49 s): wall -> outer plate | outer carbon | inner plate | inner carbon
PANEL_LAYERS, PANEL_DIR = [], {}
for _o in [o for o in sc.objects if o.name.startswith('adsorber_panel_') and o.type == 'MESH']:
    _n = _o.name; _k = 3 if 'inner_carbon' in _n else 1 if 'outer_carbon' in _n else 2 if '_inner' in _n else 0
    _k *= _n.startswith('adsorber_panel_1_')                       # user 2026-11-18: only the upper camera-side group opens
    _c = _o.matrix_world @ (sum((Vector(v) for v in _o.bound_box), Vector()) / 8); _d = Vector((0, -_c.y, -_c.z)).normalized()
    PANEL_LAYERS.append((_o, _o.location.copy(), _d, _k)); PANEL_DIR[_n] = (_d, _k)
STUCK_BASE = {ob: ob.location.copy() for ob in (STUCK, STUCK2)}


def panel_explode(a, step=.02, ax=.045):                          # each layer 2 cm inward and 4.5 cm along the axis: a staircase, every layer seen
    for o, base, d, k in PANEL_LAYERS:
        o.delta_location = (d * step + Vector((ax, 0, 0))) * (k * a)   # delta: the panels carry location keyframes that win at render
    for ob, nm in ((STUCK, PANEL), (STUCK2, PANEL2)):              # trapped molecules ride on their carbon layer
        d, k = PANEL_DIR.get(nm, (Vector(), 0)); ob.location = STUCK_BASE[ob] + (d * step + Vector((ax, 0, 0))) * (k * a)



GAS_T0 = 40.5                                                      # user 2026-11-17: gas starts leaving the thruster at 40.5 s


def sim_fill(n_frames, n=480, seed=7):
    """Illustrative fill + pump-down from GAS_T0 (frame 0): molecules leave the thruster exit at a rising rate, reach most of the chamber
    by 42 s, then drift to P5 and leave at the rate of the 2D gas bar (exp(-t / 1.7 s)). User 2026-11-18: about half as many, the pump
    draws from 41 s, and a quarter fly to the carbon faces and stay there (adsorbed, drawn as STUCK / STUCK2)."""
    rng = np.random.default_rng(seed)
    t_emit = GAS_T0 + 1.45 * np.sqrt(rng.uniform(0, 1, n))         # emission rate grows linearly from 40.5 s to 41.95 s
    t_exit = np.maximum(41.0, t_emit + .4) + rng.exponential(1.7, n)
    tgt, side = carbon_spots(rng, n); cap = rng.uniform(0, 1, n) < .25
    ex = np.array(EXIT, float)
    w = (t_emit - GAS_T0) / 1.45                                   # 0 first molecules -> 1 last: narrow slow jet first, then a wide spray
    p = np.tile(ex, (n, 1)); d = rng.normal(size=(n, 3)); d[:, 0] = np.abs(d[:, 0]) * (1.1 + 3.0 * (1 - w)) + .15 + .6 * (1 - w)
    v = d / np.linalg.norm(d, axis=1)[:, None] * (rng.uniform(.65, 1.15, n) * (.55 + .45 * w))[:, None]
    state = np.full(n, -1, np.int8)                                # -1 not yet emitted, 0 free, 1 to port, 2 in the neck, 3 gone, 4 to carbon, 5 stuck
    out = []
    for f in range(n_frames):
        t = GAS_T0 + f / FPS
        for _ in range(4):
            dt = 1 / FPS / 4
            state[(state == -1) & (t >= t_emit)] = 0
            go = (state == 0) & (t >= t_exit); state[go & ~cap] = 1; state[go & cap] = 4
            free = state == 0
            v[free] *= .99                                         # the jet slows into a random drift
            v[free] += rng.normal(scale=.03, size=(free.sum(), 3))
            if t > 41.0:
                dp = PORT - p[free]; v[free] += dp / (np.linalg.norm(dp, axis=1)[:, None] + 1e-6) * .25 * min(1., (t - 41.0) / 1.5) * dt
            to = state == 1
            if to.any():
                dvec = PORT - p[to]; dist = np.linalg.norm(dvec, axis=1)[:, None]
                v[to] = v[to] * .82 + dvec / (dist + 1e-6) * .16
                state[np.flatnonzero(to)[dist[:, 0] < .035]] = 2
            tc = state == 4
            if tc.any():
                dvec = tgt[tc] - p[tc]; dist = np.linalg.norm(dvec, axis=1)[:, None]
                v[tc] = v[tc] * .82 + dvec / (dist + 1e-6) * .10
                hit = np.flatnonzero(tc)[dist[:, 0] < .012]; p[hit] = tgt[hit]; v[hit] = 0; state[hit] = 5
            v[state == 2] = (0, 0, -.49)
            m = (state >= 0) & (state != 5)
            p[m] += v[m] * dt
            p[free], v[free] = bounce(p[free], v[free])
            state[(state == 2) & (p[:, 2] < -.43)] = 3
        q = p.copy(); q[(state == 3) | (state == -1) | (state == 5)] = (0, 0, -50)
        s5 = state == 5
        out.append((q, _pad(p[s5 & (side == 0)]), _pad(p[s5 & (side == 1)])))
    return out


def fill_frames():
    if 'fill' not in SIMS:                                         # computed once (setdefault would rebuild it every frame)
        SIMS['fill'] = sim_fill(round((TOUR_T0 + T_FAR - GAS_T0) * FPS) + 1)
    return SIMS['fill']


def gas_fill(t):
    """Shows the fill sim at film time t (40.5 s to the end of the pump view), with the molecules already adsorbed on the carbon."""
    F = fill_frames(); P, sa, sb = F[min(max(round((t - GAS_T0) * FPS), 0), len(F) - 1)]
    full = np.full((1600, 3), (0, 0, -50.)); full[:len(P)] = P
    set_points(GAS, full); set_points(STUCK, sa); set_points(STUCK2, sb)
    for ob in (GAS, STUCK, STUCK2):
        ob.hide_render = False
        ob.modifiers['spheres'].node_group.nodes['ico'].inputs['Radius'].default_value = .003   # user 2026-11-18: smaller



def sim_carbon(n_frames, seed=5, panel=None):
    rng = np.random.default_rng(seed)
    c, nrm, tng, (xa, xb), (sa, sb) = carbon_face(panel or PANEL)
    ns = 70                                                      # user 2026-11-17: fewer, each visibly hits and stops
    tgt = np.array([[x, 0, 0] for x in rng.uniform(xa + .01, xb - .01, ns)]) + c * [0, 1, 1] + rng.uniform(sa + .006, sb - .006, ns)[:, None] * tng
    tgt += nrm * .004
    start = tgt + nrm * rng.uniform(.10, .20, ns)[:, None] + rng.normal(scale=.04, size=(ns, 3))
    t_hit = rng.uniform(.6, 2.1, ns); t_go = t_hit - 1.0           # 1 s flight at about 0.15 m/s, then stuck
    nf = 90
    pf = (c + nrm * rng.uniform(.015, .10, nf)[:, None] + rng.uniform(-.16, .16, nf)[:, None] * [1, 0, 0]
          + rng.uniform(-.09, .09, nf)[:, None] * tng)
    d = rng.normal(size=(nf, 3)); vf = d / np.linalg.norm(d, axis=1)[:, None] * .03
    frames = []
    for f in range(n_frames):
        t = f / FPS
        u = np.clip((t - t_go) / (t_hit - t_go), 0, 1)[:, None]
        flying = start + (tgt - start) * u
        hit = (t >= t_hit)
        pf_ = pf + vf * t
        free = np.vstack([flying[~hit], pf_, np.full((ns - (~hit).sum(), 3), (0, 0, -50))])
        stuck = np.vstack([tgt[hit], np.full((160 - hit.sum(), 3), (0, 0, -50))])   # STUCK objects hold 160 points
        frames.append((free, stuck))
    return frames


# ---- flow bands on the LN2 network and the target water tubes (illustrative)
FLOW_OBJS = [o for o in sc.objects if o.name.startswith(('ln2_header', 'ln2_branch', 'ln2_leg', 'ln2_hose', 'target_feed_tubes', 'target_tube_'))]
FLOW_NODES = []
for o in FLOW_OBJS:
    lo = np.array([min((o.matrix_world @ Vector(c))[i] for c in o.bound_box) for i in range(3)])
    hi = np.array([max((o.matrix_world @ Vector(c))[i] for c in o.bound_box) for i in range(3)])
    ax = int(np.argmax(hi - lo))
    water = o.name.startswith('target')
    for k, slot in enumerate(o.material_slots):
        if not slot.material:
            continue
        mt = slot.material.copy(); mt.name = slot.material.name + '_flow_' + o.name; slot.link = 'OBJECT'; slot.material = mt
        N, Ln = mt.node_tree.nodes, mt.node_tree.links
        out = next(n for n in N if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
        src = out.inputs['Surface'].links[0].from_socket
        geo = N.new('ShaderNodeNewGeometry'); sep = N.new('ShaderNodeSeparateXYZ'); Ln.new(geo.outputs['Position'], sep.inputs[0])
        ph = N.new('ShaderNodeValue'); ph.name = 'phase'
        s = N.new('ShaderNodeMath'); s.operation = 'MULTIPLY_ADD'; s.inputs[1].default_value = 2 * math.pi / .04
        Ln.new(sep.outputs['XYZ'[ax]], s.inputs[0]); Ln.new(ph.outputs[0], s.inputs[2])
        sn = N.new('ShaderNodeMath'); sn.operation = 'SINE'; Ln.new(s.outputs[0], sn.inputs[0])
        b = N.new('ShaderNodeMath'); b.operation = 'MULTIPLY_ADD'; b.inputs[1].default_value = .5; b.inputs[2].default_value = .5; Ln.new(sn.outputs[0], b.inputs[0])
        pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 3.0; Ln.new(b.outputs[0], pw.inputs[0])
        gain = N.new('ShaderNodeValue'); gain.name = 'gain'
        g = N.new('ShaderNodeMath'); g.operation = 'MULTIPLY'; Ln.new(pw.outputs[0], g.inputs[0]); Ln.new(gain.outputs[0], g.inputs[1])
        em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (0.10, 0.45, 1.0, 1) if water else (0.62, 0.88, 1.0, 1)
        Ln.new(g.outputs[0], em.inputs['Strength'])
        add = N.new('ShaderNodeAddShader'); Ln.new(src, add.inputs[0]); Ln.new(em.outputs[0], add.inputs[1]); Ln.new(add.outputs[0], out.inputs['Surface'])
        FLOW_NODES.append((ph, gain, 1 if 'return' not in o.name else -1, 24.0 if water else 30.0))
print('FLOW materials', len(FLOW_NODES), 'objects', len(FLOW_OBJS))


def set_flow(on, t):
    for ph, gain, sgn, g in FLOW_NODES:
        ph.outputs[0].default_value = -sgn * 2 * math.pi * 2.0 * t      # bands travel 0.08 m/s (illustrative)
        gain.outputs[0].default_value = g * on


# ---- sight cones (P3, D-W) and the P2 probe (illustrative), positions as in the first showcase
def cone(name, apex, base, r_base, r_apex):
    a, b = Vector(apex), Vector(base); d = b - a
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=r_apex, radius2=r_base, depth=d.length, end_fill_type='NOTHING')
    c = bpy.context.active_object; c.name = name
    c.location = (a + b) / 2; c.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    c.data.materials.append(emit_mat(name + '_m', (0.03, 0.30, 0.95), 2.0, 0.0)); c.visible_shadow = False; c.hide_render = True
    c['apex'], c['dvec'] = tuple(a), tuple(d)                      # tour: the cone grows out of its window
    return c


CONES = [cone('sight_p3', (0.5, -0.361, 0.0), (0.40, 0.0, 0.0), 0.085, 0.07), cone('sight_dw', (1.029, 0.0, 0.2), (0.35, 0.0, -0.02), 0.040, 0.015)]
PROBE = sc.objects['p2_probe_rod_max_insertion']; PROBE.animation_data_clear(); PROBE.hide_render = True
PROBE.data.materials.clear(); PROBE.data.materials.append(emit_mat('dark_probe', (1.0, 0.45, 0.08), 2.2))
PROBE_LOC = PROBE.location.copy()

# ---- cameras
CAM = bpy.data.objects.new('dark_cam', bpy.data.cameras.new('dark_cam')); sc.collection.objects.link(CAM)
CAM.data.sensor_width = 36; CAM.data.clip_start = 0.01; CAM.data.clip_end = 60
c_, n_, t_, _, _ = carbon_face(PANEL)
CAMS = {   # (shot fraction, location, target, lens)
    'pump': [(0, (1.20, -1.90, 0.78), (0.50, 0, -0.04), 36), (.55, (1.10, -1.55, 0.35), (0.62, 0, -0.14), 36), (1, (1.02, -1.18, -0.06), (0.76, 0, -0.24), 36)],
    # carbon: face-on from just outside the thruster envelope (the thruster is behind the camera)
    'carbon': [(0, tuple(c_ + n_ * .155 + np.array([.03, 0, 0])), tuple(c_ + np.array([.01, 0, 0])), 15),
               (1, tuple(c_ + n_ * .14 - np.array([.02, 0, 0])), tuple(c_ - np.array([.01, 0, 0])), 15)],
    'flow': [(0, (0.66, -0.14, 0.10), (0.0, 0.03, 0.04), 22), (1, (0.56, -0.12, 0.08), (0.0, 0.03, 0.04), 22)],   # rear LN2 network
    'flow2': [(0, (0.70, -0.52, 0.12), (0.93, 0.0, 0.0), 26), (1, (0.74, -0.46, 0.08), (0.93, 0.0, 0.0), 26)],     # target water tubes
    'window': [(0, (1.35, -1.30, 0.72), (0.62, 0, 0.0), 32), (1, (1.55, -1.50, 0.82), (0.62, 0, 0.02), 32)],
    'budget': [(0, (3.88, -1.35, 0.33), (0.5, 0, -0.12), 40), (1, (3.34, -1.15, 0.25), (0.5, 0, -0.12), 40)],   # door side, low push-in
}
SHIFT = {'budget': -0.13}                                          # subject in the right part of the frame, card on the left
CAMS['pump'][-1] = (1, (1.15, -1.10, -0.12), (0.78, 0, -0.28), 36)   # ends low on the P5 opening
FLOW_CUT = 2.4                                                     # s into the flow shot: cut from the LN2 network to the target tubes


def cam_at(keys, q):
    for (qa, la, ta, fa), (qb, lb, tb, fb) in zip(keys, keys[1:]):
        if q <= qb:
            u = sm((q - qa) / (qb - qa)); break
    else:
        (qa, la, ta, fa), (qb, lb, tb, fb), u = keys[-2], keys[-1], 1.0
    loc, tgt = Vector(la).lerp(Vector(lb), u), Vector(ta).lerp(Vector(tb), u)
    CAM.location = loc; CAM.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler(); CAM.data.lens = fa + (fb - fa) * u


SIMS = {}


def custom(shot, f_local, n_frames):
    """Complete assembly (scene state at 95 s), section open, custom camera and graphics."""
    sc.frame_set(F95)
    if CLIP.animation_data:
        CLIP.animation_data.action = None
    if INNER.data.animation_data:
        INNER.data.animation_data.action = None
    closed = shot == 'budget'
    CLIP.nodes['open'].outputs[0].default_value = 0.0 if closed else math.radians(160)
    CLIP.nodes['glow'].outputs[0].default_value = 0.0 if closed else 0.25
    INNER.data.energy = 0 if closed else 7; L['rim'].data.energy = dark_look.PW['rim'] if closed else 110
    t = f_local / FPS; q = f_local / max(n_frames - 1, 1)
    sc.camera = CAM
    CAM.data.shift_x = SHIFT.get(shot, 0.0)
    if shot == 'flow' and t >= FLOW_CUT:
        cam_at(CAMS['flow2'], (t - FLOW_CUT) / (n_frames / FPS - FLOW_CUT))
    elif shot == 'flow':
        cam_at(CAMS['flow'], t / FLOW_CUT)
    else:
        cam_at(CAMS[shot], q)
    GAS.hide_render = STUCK.hide_render = True
    rad = .0015 if shot == 'carbon' else .0045                     # the carbon close-up is 0.15 m from the face
    for ob in (GAS, STUCK):
        ob.modifiers['spheres'].node_group.nodes['ico'].inputs['Radius'].default_value = rad
    set_flow(0, t)
    for c in CONES:
        c.hide_render = True
    PROBE.hide_render = True
    if shot == 'pump':
        SIMS.setdefault('pump', sim_pump(n_frames)); set_points(GAS, SIMS['pump'][f_local]); GAS.hide_render = False
    elif shot == 'carbon':
        if 'carbon' not in SIMS:
            SIMS['carbon'] = sim_carbon(n_frames)
        free, stuck = SIMS['carbon'][f_local]
        P = np.full((1600, 3), (0, 0, -50.)); P[:len(free)] = free; set_points(GAS, P); set_points(STUCK, stuck)
        GAS.hide_render = STUCK.hide_render = False
    elif shot == 'flow':
        set_flow(sm(t / .5) if t < FLOW_CUT else sm((t - FLOW_CUT) / .4), t)
    elif shot == 'window':
        for k, c in enumerate(CONES):
            c.hide_render = False
            c.material_slots[0].material.node_tree.nodes['mix'].inputs[0].default_value = .30 * sm((t - .3 - .6 * k) / .6)
        PROBE.hide_render = False
        PROBE.location = PROBE_LOC + Vector((0, .30 * (1 - sm((t - 1.2) / 1.6)), 0))   # CAD max-insertion pose, entering 0.30 m (as in the first showcase)


# ---- build callout anchors: screen position of each part group (bbox centre of its visible objects), every rendered build frame
from bpy_extras.object_utils import world_to_camera_view  # noqa: E402
ANCHOR_GROUPS = {
    'shell': (('shell', 'flange_rings'), None), 'ports': (('neck_P1', 'flange_P1'), None), 'saddles': (('saddle',), None),
    'pads': (('al_',), ('_pad', '_spacer')), 'extrusions': (('al_adsorber_beam_1', 'al_liner_beam_1'), None), 'fasteners': (('fx_',), None),
    'deck': (('deck_cross', 'breadboard_cover'), None), 'liner': (('liner_tile',), None), 'panels': (('adsorber_panel_1',), None),
    'ln2': (('ln2_header',), None), 'thruster': (('thruster_envelope',), None), 'coil': (('coil_',), None),
    'cryo': (('cryocooler',), None), 'p3p2': (('p3_window_module',), None), 'rear': (('rear_closure',), None),
    'target': (('target_tile',), None), 'door': (('front_door',), None), 'pump': (('turbopump',), None),
    'ln2pipe': (('ln2_branch_4_outer_a',), None),                  # a camera-side LN2 branch (the header ring centre is empty)
    'dw': (('dw_window_module',), None),                           # door window, clear of the target behind the door centre
    'probe': (('p2_probe_rod',), None)}


def export_anchors(m):
    out = {}
    for gid, (pfx, must) in ANCHOR_GROUPS.items():
        objs = [o for o in sc.objects if o.name.startswith(pfx) and not o.name.startswith('ghost_') and not o.hide_render and o.type == 'MESH'
                and (must is None or any(s in o.name for s in must))]
        if not objs:
            continue
        ws = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
        c = Vector([(min(v[i] for v in ws) + max(v[i] for v in ws)) / 2 for i in range(3)])
        p = world_to_camera_view(sc, sc.camera, c)
        out[gid] = [round(p.x * 1920, 1), round((1 - p.y) * 1080, 1), bool(p.z > 0 and 0 <= p.x <= 1 and 0 <= p.y <= 1)]
    pts = {'p3w': Vector(CONES[0]['apex']), 'dww': Vector(CONES[1]['apex'])}  # sight-line labels point at the windows themselves
    pts['carbon'] = Vector(carbon_face(PANEL)[0])                   # centre of the camera-side carbon face (B: WHY label)
    if not PROBE.hide_render:                                      # and at the probe tip: the rod end nearest the thruster exit
        ws = [PROBE.matrix_world @ Vector(c) for c in PROBE.bound_box]
        lo, hi = Vector([min(v[i] for v in ws) for i in range(3)]), Vector([max(v[i] for v in ws) for i in range(3)])
        k = max(range(3), key=lambda i: hi[i] - lo[i]); c = (lo + hi) / 2; e = Vector([0, 0, 0]); e[k] = (hi[k] - lo[k]) / 2 - .02
        pts['probe_tip'] = min((c + e, c - e), key=lambda v: (v - Vector((0.40, 0, 0))).length)
    pts.update(diag_points())                                      # segment A diagnostics label anchors (empty in other shots)
    for gid, c in pts.items():
        p = world_to_camera_view(sc, sc.camera, c)
        out[gid] = [round(p.x * 1920, 1), round((1 - p.y) * 1080, 1), bool(p.z > 0 and 0 <= p.x <= 1 and 0 <= p.y <= 1)]
    with open(os.path.join(ANCH, f'm{m:04d}.json'), 'w', encoding='utf-8') as fh:
        json.dump(out, fh)


def scene_time(sh, t):
    """Process-scene time of a scene shot: linear s0-s1, or piecewise-linear 'map' [[t, s], ...] (t from the main-part start)."""
    if 'map' in sh:
        mp = sh['map']
        for (ta, sa), (tb, sb) in zip(mp, mp[1:]):
            if t <= tb:
                return sa + (t - ta) * (sb - sa) / (tb - ta)
        return mp[-1][1]
    return sh['s0'] + (t - sh['t0']) * (sh['s1'] - sh['s0']) / (sh['t1'] - sh['t0'])


CLIP_FC = {n: next(fc for fc in CLIP_ACT.fcurves if f'"{n}"' in fc.data_path) for n in ('open', 'glow')}


def scene_shot(sh, t):
    fr = 1 + FPS * scene_time(sh, t)
    if CLIP.animation_data:                                       # section values are evaluated here (glow pulse added on top)
        CLIP.animation_data.action = None
    if INNER_ACT:
        INNER.data.animation_data.action = INNER_ACT
    sc.frame_set(int(fr), subframe=fr - int(fr))
    sc.camera = MAIN
    op = CLIP_FC['open'].evaluate(fr); gl = CLIP_FC['glow'].evaluate(fr)
    CLIP.nodes['open'].outputs[0].default_value = op; CLIP.nodes['glow'].outputs[0].default_value = gl
    L['rim'].data.energy = dark_look.PW['rim'] - (dark_look.PW['rim'] - 110) * min(1, op / .5)
    hit = TL['beats']['hit']                                      # build: key light 70 % -> 100 % while the bass builds up to the hit
    ramp = .7 + .3 * sm((t - TL['beats']['bass_in']) / (hit - TL['beats']['bass_in'])) if sh['id'] == 'build' and t < hit else 1.0
    L['key'].data.energy = dark_look.PW['key'] * ramp
    door_offset(0.0)
    GAS.hide_render = STUCK.hide_render = STUCK2.hide_render = True; set_flow(0, 0)
    for c in CONES:
        c.hide_render = True
    PROBE.hide_render = True
    experiment(0.0, None); set_hl(-1, 0.0)


# ================================================================ preview 3: continuous tour and BY THE NUMBERS
def main_pose(s):
    fr = 1 + FPS * s
    sc.frame_set(int(fr), subframe=fr - int(fr)); bpy.context.view_layer.update()
    return (tuple(MAIN.matrix_world.translation), tuple(sc.objects['A_main_target'].matrix_world.translation), MAIN.data.lens, MAIN.data.shift_x)


POSE_606, POSE_845 = main_pose(60.6), main_pose(84.5)
sc.frame_set(F95); bpy.context.view_layer.update()


def path_at(keys, u):
    """Camera on a Catmull-Rom path through keys (time, loc, target, lens, shift); tangents halved to limit overshoot."""
    ts = [k[0] for k in keys]
    u = min(max(u, ts[0]), ts[-1])
    i = max(0, min(len(keys) - 2, next((j for j in range(len(ts) - 1) if u <= ts[j + 1]), len(ts) - 2)))
    h = ts[i + 1] - ts[i]; s = (u - ts[i]) / h
    h00, h10, h01, h11 = 2*s**3 - 3*s**2 + 1, s**3 - 2*s**2 + s, -2*s**3 + 3*s**2, s**3 - s**2
    out = []
    for c in range(1, 5):
        p = [np.array(k[c], float) for k in keys]
        def tan(j):
            if j == 0 or j == len(keys) - 1:
                return p[j] * 0
            return .5 * (p[j + 1] - p[j - 1]) / (ts[j + 1] - ts[j - 1])
        out.append(h00 * p[i] + h10 * h * tan(i) + h01 * p[i + 1] + h11 * h * tan(i + 1))
    loc, tgt, lens, shift = Vector(out[0]), Vector(out[1]), float(out[2]), float(out[3])
    CAM.location = loc; CAM.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler()
    CAM.data.lens = lens; CAM.data.shift_x = shift


C0 = np.array(c_)
CARB0 = (tuple(C0 + n_ * .155 + np.array([.03, 0, 0])), tuple(C0 + np.array([.01, 0, 0])))
CARB1 = (tuple(C0 + n_ * .14 - np.array([.02, 0, 0])), tuple(C0 - np.array([.01, 0, 0])))
# preview 4 tour (u from 38.842 s): pump-down | carbon + LN2 far orbit | door slide | window view (bar lines of the music)
T_FAR, T_DOOR, T_WIN = 43.606 - 38.842, 48.370 - 38.842, 9.528   # film 5: the door slide is gone, the window view follows the carbon view
FAR_TGT = (0.19, 0.10, 0.09)
TOUR = [(0.0, *POSE_606),
        (1.0, (1.20, -1.90, 0.78), (0.50, 0, -0.04), 36, 0), (2.6, (1.10, -1.55, 0.35), (0.62, 0, -0.14), 36, 0),
        (3.9, (1.15, -1.10, -0.12), (0.78, 0, -0.28), 36, 0),
        (T_FAR, (0.78, -0.62, 0.30), FAR_TGT, 26, 0), (8.7, (0.70, -0.70, 0.42), FAR_TGT, 26, 0),   # slow far orbit (user: no close-up)
        (10.0, (1.95, -1.45, 0.55), (0.95, 0, 0), 32, 0), (12.9, (1.88, -1.40, 0.52), (0.95, 0, 0), 32, 0),
        (13.7, (1.35, -1.30, 0.72), (0.62, 0, 0.0), 32, 0), (55.516 - 38.842, (1.55, -1.50, 0.82), (0.62, 0, 0.02), 32, 0)]
DOOR_OUT, DOOR_BACK = 48.970 - 38.842, 50.751 - 38.842             # door + target slide 0.20 m out and back on the beats
NUM_END = 65.044 - 55.516
NUM_OUT = NUM_END - 1.191                                           # last half bar: camera hands over to the build-end main camera
NUMBERS = [(0.0, (1.6, -1.9, 0.9), (0.55, 0, -0.05), 34, -0.13), (NUM_OUT, (2.2, -1.4, 0.7), (0.55, 0, -0.05), 34, -0.13),
           (NUM_END, *POSE_606)]

# ---- front door + plume target slide (film only); objects without keyframes are reset explicitly
DOOR_OBJS = [o for o in sc.objects if o.name.startswith(('front_door', 'dw_', 'target_')) and o.type in ('MESH', 'CURVE')]
DOOR_ANIM = {o.name: bool(o.animation_data and o.animation_data.action and any(fc.data_path == 'location' for fc in o.animation_data.action.fcurves))
             for o in DOOR_OBJS}
DOOR_BASE = {o.name: o.location.copy() for o in DOOR_OBJS}
PINS = [sc.objects[n] for n in ('door_guide_pin_pos', 'door_guide_pin_neg') if n in sc.objects]


def door_offset(dx):
    for o in DOOR_OBJS:
        if DOOR_ANIM[o.name]:
            if dx:
                o.location.x += dx                                  # on top of the evaluated build keyframes
        else:
            o.location = DOOR_BASE[o.name] + Vector((dx, 0, 0))

# ---- running experiment: illustrative plume (three nested emissive cones, no volume), steady particle stream
tlo = Vector([min((sc.objects['thruster_envelope'].matrix_world @ Vector(c))[i] for c in sc.objects['thruster_envelope'].bound_box) for i in range(3)])
thi = Vector([max((sc.objects['thruster_envelope'].matrix_world @ Vector(c))[i] for c in sc.objects['thruster_envelope'].bound_box) for i in range(3)])
EXIT = Vector((thi.x, (tlo.y + thi.y) / 2, (tlo.z + thi.z) / 2))
PLUME = []
for nm, r0, half, ln, rgb, st in (('plume_core', .020, 8, .30, (0.85, 0.92, 1.0), 9.0), ('plume_mid', .035, 13, .40, (0.55, 0.62, 1.0), 3.5),
                                  ('plume_halo', .048, 18, .45, (0.32, 0.24, 1.0), 1.4)):
    bpy.ops.mesh.primitive_cone_add(vertices=64, radius1=r0, radius2=r0 + ln * math.tan(math.radians(half)), depth=ln, end_fill_type='NOTHING',
                                    location=(EXIT.x + ln / 2 - .003, EXIT.y, EXIT.z), rotation=(0, math.pi / 2, 0))
    ob = bpy.context.object; ob.name = nm; ob.visible_shadow = False; ob.hide_render = True
    mt = bpy.data.materials.new(nm); mt.use_nodes = True
    N, Ln = mt.node_tree.nodes, mt.node_tree.links
    for n in list(N):
        if n.type != 'OUTPUT_MATERIAL':
            N.remove(n)
    out = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .5
    tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); Ln.new(tc.outputs['Generated'], sp.inputs[0])
    def mm(op, a, b):
        n = N.new('ShaderNodeMath'); n.operation = op
        for k_, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                n.inputs[k_].default_value = v
            else:
                Ln.new(v, n.inputs[k_])
        return n.outputs[0]
    core = mm('POWER', mm('SUBTRACT', 1.0, lw.outputs['Facing']), 1.6)
    axial = mm('POWER', mm('SUBTRACT', 1.0, sp.outputs['Z']), 2.2)
    gain = N.new('ShaderNodeValue'); gain.name = 'gain'
    em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*rgb, 1)
    Ln.new(mm('MULTIPLY', mm('MULTIPLY', core, axial), mm('MULTIPLY', gain.outputs[0], st)), em.inputs['Strength'])
    tr = N.new('ShaderNodeBsdfTransparent'); ad = N.new('ShaderNodeAddShader')
    Ln.new(tr.outputs[0], ad.inputs[0]); Ln.new(em.outputs[0], ad.inputs[1]); Ln.new(ad.outputs[0], out.inputs['Surface'])
    if hasattr(mt, 'surface_render_method'):
        mt.surface_render_method = 'BLENDED'
    ob.data.materials.append(mt); PLUME.append((ob, gain))
STEADY = points_object('dark_gas_stream', 700, (0.10, 0.48, 1.0), 3.0, 0.0030)


def sim_steady(n_frames, n=700, seed=9, pre=4.0):
    """Steady firing: molecules leave the exit; most are drawn into P5 by the turbopump, 30 % land on the carbon (user 2026-11-18)."""
    rng = np.random.default_rng(seed)
    ex = np.array(EXIT) + [.008, 0, 0]

    def spawn(k):
        r = .035 * np.sqrt(rng.uniform(0, 1, k)); a = rng.uniform(0, 2 * math.pi, k)
        th = np.radians(rng.uniform(0, 25, k)); ph = rng.uniform(0, 2 * math.pi, k)
        p = ex + np.c_[np.zeros(k), r * np.cos(a), r * np.sin(a)]
        v = np.c_[np.cos(th), np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph)] * rng.uniform(.4, .65, k)[:, None]
        return p, v, rng.uniform(1.0, 3.0, k)
    p, v, life = spawn(n); life *= rng.uniform(0, 1, n)                # staggered ages
    tgt, side = carbon_spots(rng, n); stuck = [[], []]
    state = np.zeros(n, np.int8); age = np.zeros(n)
    out = []
    steps = int((pre + n_frames / FPS) * FPS)
    for f in range(steps):
        for _ in range(4):
            dt = 1 / FPS / 4; age += dt
            go = (state == 0) & (age > life)
            cap = go & (rng.uniform(0, 1, n) < .3) & (len(stuck[0]) + len(stuck[1]) < 300)
            state[go & ~cap] = 1; state[cap] = 4
            to = state == 1
            if to.any():
                dvec = PORT - p[to]; dist = np.linalg.norm(dvec, axis=1)[:, None]
                v[to] = v[to] * .82 + dvec / (dist + 1e-6) * .62 * .18
                state[np.flatnonzero(to)[dist[:, 0] < .035]] = 2
            tc = state == 4
            if tc.any():
                dvec = tgt[tc] - p[tc]; dist = np.linalg.norm(dvec, axis=1)[:, None]
                v[tc] = v[tc] * .82 + dvec / (dist + 1e-6) * .10
                hit = np.flatnonzero(tc)[dist[:, 0] < .012]
                for i in hit:
                    stuck[side[i]].append(tgt[i].copy())
                if hit.size:                                       # an adsorbed molecule stays on the carbon; a new one leaves the exit
                    p[hit], v[hit], life[hit] = spawn(hit.size); state[hit] = 0; age[hit] = 0
                    tgt[hit], side[hit] = carbon_spots(rng, hit.size)
            v[state == 2] = (0, 0, -.7)
            p += v * dt
            free = state == 0
            p[free], v[free] = bounce(p[free], v[free])
            gone = np.flatnonzero((state == 2) & (p[:, 2] < -.43))
            if gone.size:
                p[gone], v[gone], life[gone] = spawn(gone.size); state[gone] = 0; age[gone] = 0
        if f >= steps - n_frames:
            out.append((p.copy(), _pad(stuck[0]), _pad(stuck[1])))
    return out


def experiment(level, u):
    for ob, gain in PLUME:
        ob.hide_render = level <= 0
        gain.outputs[0].default_value = level * (1 + .08 * math.sin(7.3 * (u or 0)) + .05 * math.sin(17.0 * (u or 0)))
    STEADY.hide_render = True


# ---- component highlights by budget category (emission added to the materials, strength from the object property 'hl')
HL_GROUPS = [
    (('shell', 'flange_rings', 'neck_P', 'flange_P', 'saddle'), ('al_', ('_pad',))),
    (('front_door', 'rear_closure', 'rear_iface', 'p1_adapter', 'p1_clamp', 'p2_diagnostic', 'door_stand', 'door_guide'), None),
    (('p3_window', 'p3_shutter', 'dw_window', 'dw_shutter'), None),
    (('gate_valve', 'p1_isok', 'p1_kf40', 'rear_kf'), None),
    (('fx_', 'deck_cross', 'g10_', 'liner_bridge', 'liner_clamp', 'coil_support'), ('al_', None)),
    (('liner_tile', 'breadboard_cover', 'target_'), None),
    (('adsorber_panel', 'ln2_', 'coil_cold'), None)]
HL_OBJS = []
for k, (pfx, extra) in enumerate(HL_GROUPS):
    objs = []
    for o in sc.objects:
        if o.type not in ('MESH', 'CURVE') or o.name.startswith(('ghost_', 'route_', 'display_')):
            continue
        if o.name.startswith(pfx):
            objs.append(o)
        elif extra and o.name.startswith(extra[0]):
            pad = '_pad' in o.name
            if (extra[1] is not None and pad) or (extra[1] is None and not pad):
                objs.append(o)
    HL_OBJS.append(objs)
HL_MATS = {s.material for objs in HL_OBJS for o in objs for s in o.material_slots if s.material}
# Tested 2026-11-16 (work/chamber_dark2/look_v1/hl_check.py): (0.12, 0.50, 1.0) gave B-R 38-49 at gains 5/4/3.5 (AgX washes it out);
# (0.04, 0.30, 1.0) at gain 3.5 gives B-R 62.5 / 65.0 with no clipped white -> the highlight reads as blue.
HL_GAIN = float(arg('--hl-gain', 3.5))
HL_RGB = tuple(float(v) for v in arg('--hl-rgb', '0.04,0.30,1.0').split(','))
for mt in HL_MATS:
    N, Ln = mt.node_tree.nodes, mt.node_tree.links
    out = next(n for n in N if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
    if not out.inputs['Surface'].links:
        continue
    src = out.inputs['Surface'].links[0].from_socket
    at = N.new('ShaderNodeAttribute'); at.attribute_type = 'OBJECT'; at.attribute_name = 'hl'
    gm = N.new('ShaderNodeMath'); gm.operation = 'MULTIPLY'; gm.inputs[1].default_value = HL_GAIN; Ln.new(at.outputs['Fac'], gm.inputs[0])
    em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*HL_RGB, 1); Ln.new(gm.outputs[0], em.inputs['Strength'])
    ad = N.new('ShaderNodeAddShader'); Ln.new(src, ad.inputs[0]); Ln.new(em.outputs[0], ad.inputs[1]); Ln.new(ad.outputs[0], out.inputs['Surface'])
print('HIGHLIGHT groups', [len(g) for g in HL_OBJS], 'materials', len(HL_MATS))
HL_T0, HL_STEP = 56.707 - 55.516, 1.191                            # half-bar steps, first category on the beat after bar 23


def set_hl(k_on, level):
    for k, objs in enumerate(HL_OBJS):
        for o in objs:
            o['hl'] = level if k == k_on else 0.0


def section(open_rad, glow):
    if CLIP.animation_data:
        CLIP.animation_data.action = None
    if INNER.data.animation_data:
        INNER.data.animation_data.action = None
    CLIP.nodes['open'].outputs[0].default_value = open_rad; CLIP.nodes['glow'].outputs[0].default_value = glow
    f = min(1, open_rad / .5)
    INNER.data.energy = 7 * f; L['rim'].data.energy = dark_look.PW['rim'] - (dark_look.PW['rim'] - 110) * f


def tour(u):
    sc.frame_set(F95); film5_reset()
    section(math.radians(160), .25)                                # continuous camera from A: the section stays open (user 2026-11-17)
    shot_cam(TOUR_T0 + u)
    L['key'].data.energy = dark_look.PW['key']
    experiment(.45 * (1 - sm(u / .6)), u)                          # A's plume fades out (continuous camera from A, user 2026-11-17)
    if u < T_FAR:                                                  # A's hung target stays and the coil stays hidden until the move to the carbon
        _dg_reach(DG_TX - .01 - EXIT.x)
        for o in DG_TARGET:
            o.hide_render = False
        DG_PIV.rotation_euler = (0, dg_swing(TOUR_T0), 0)
    for o in COIL:                                                 # coil stays hidden through the whole tour (user 2026-11-18: no thruster jump at 46 s)
        o.hide_render = True
    GAS.hide_render = STUCK.hide_render = STUCK2.hide_render = True
    for c in CONES:
        c.hide_render = True
    PROBE.hide_render = True
    for ob in (GAS, STUCK, STUCK2):
        ob.modifiers['spheres'].node_group.nodes['ico'].inputs['Radius'].default_value = .003   # user 2026-11-18: smaller molecules
    n_pump = round(T_FAR * FPS) + 1
    n_carb = round((9.2 - T_FAR) * FPS) + 1
    if u < T_FAR:
        gas_fill(TOUR_T0 + u)                                      # continues the fill that started at 40.5 s
    elif u < 9.2:                                                  # molecules settle on the +Y carbon faces seen in the far view
        SIMS.setdefault('carbon4a', sim_carbon(n_carb, 5, PANEL))
        SIMS.setdefault('carbon4b', sim_carbon(n_carb, 6, PANEL2))
        f = min(round((u - T_FAR) * FPS), n_carb - 1)
        (fa, sa), (fb, sb) = SIMS['carbon4a'][f], SIMS['carbon4b'][f]
        _, ea, eb = fill_frames()[-1]                              # keep what the carbon adsorbed during the pump view
        sa, sb = (_pad(np.vstack([e[e[:, 2] > -40], s[s[:, 2] > -40]])) for e, s in ((ea, sa), (eb, sb)))
        P = np.full((1600, 3), (0, 0, -50.)); fr_ = np.vstack([fa, fb]); P[:len(fr_)] = fr_
        set_points(GAS, P); set_points(STUCK, sa); set_points(STUCK2, sb)
        GAS.hide_render = STUCK.hide_render = STUCK2.hide_render = False
    lvl = .5 * sm((u - T_FAR) / .5) * (1 - sm((u - 8.9) / .5))     # carbon panels + LN2 network at half highlight in the far view
    set_hl(6 if lvl > 0 else -1, lvl)
    set_flow(sm((u - T_FAR) / .5) * (1 - sm((u - 9.0) / .5)), u)
    door_offset(0.0)                                               # film 5: no door slide, guide pins stay hidden
    for p in PINS:
        p.hide_render = True
    tw, bt = u - T_WIN, 2.382 / 4                                  # user 2026-11-17: as in the first showcase, one view per beat
    if tw > 0:
        for k, c in enumerate(CONES):                              # P3 on beat 1, D-W on beat 2: each beam grows from its window
            g = sm((tw - bt * (1 + k)) / .7)
            c.hide_render = g <= 0
            c.scale = (1, 1, max(g, 1e-3)); c.location = Vector(c['apex']) + Vector(c['dvec']) * (max(g, 1e-3) / 2)
            c.material_slots[0].material.node_tree.nodes['mix'].inputs[0].default_value = .32 * g
        PROBE.hide_render = True                                   # user 2026-11-17: the probe moved to segment A (diagnostics)
    t_ = TOUR_T0 + u                                               # panel layers apart on the 48.6 s beat, held, back before the window view
    pe = sm((t_ - 48.6) / .7) * (1 - sm((t_ - 50.4) / .6)); panel_explode(pe)
    if pe > 0 and lvl > 0:
        set_hl(6, lvl * (1 - .7 * pe))                             # highlight dims so the layer materials read


def numbers(u):
    sc.frame_set(F95)
    film5_reset()
    section(math.radians(160), .25); shot_cam(NUM_T0 + u)          # section stays open; it closes in the next shot
    L['key'].data.energy = dark_look.PW['key']; door_offset(0.0)
    GAS.hide_render = STUCK.hide_render = STUCK2.hide_render = True
    for c in CONES:
        c.hide_render = True
    PROBE.hide_render = True
    experiment(sm(u / .6) * (1 - sm((u - NUM_OUT) / 1.0)), u)
    if u < NUM_OUT + .9:
        if 'steady' not in SIMS:
            SIMS['steady'] = sim_steady(round(NUM_END * FPS) + 1)
        S, sa, sb = SIMS['steady'][min(round(u * FPS), round(NUM_END * FPS))]
        set_points(STEADY, S); set_points(STUCK, sa); set_points(STUCK2, sb)
        for ob in (STEADY, STUCK, STUCK2):
            ob.hide_render = False
        for ob in (STUCK, STUCK2):
            ob.modifiers['spheres'].node_group.nodes['ico'].inputs['Radius'].default_value = .003
    set_flow(sm((u - .3) / .5) * (1 - sm((u - NUM_OUT) / .8)), u)
    k = int((u - HL_T0) // HL_STEP)
    if 0 <= k < len(HL_OBJS):
        h0 = HL_T0 + k * HL_STEP
        set_hl(k, sm((u - h0) / .15) * (1 - sm((u - (h0 + HL_STEP - .25)) / .25)))
    else:
        set_hl(-1, 0.0)


# ================================================================ film 5 (2026-11-17): two continuous camera splines, opening, D-W pull-out, exploded view
def make_path(keys):
    """Clamped cubic spline (C2, zero velocity at both ends) through keys (t, loc, target, lens, shift_x, shift_y)."""
    ts = np.array([k[0] for k in keys], float); ys = np.array([[*k[1], *k[2], k[3], k[4], k[5]] for k in keys], float)
    n, h = len(ts), np.diff(ts)
    A = np.zeros((n, n)); r = np.zeros_like(ys)
    A[0, :2] = 2 * h[0], h[0]; r[0] = 6 * (ys[1] - ys[0]) / h[0]
    A[-1, -2:] = h[-1], 2 * h[-1]; r[-1] = -6 * (ys[-1] - ys[-2]) / h[-1]
    for i in range(1, n - 1):
        A[i, i - 1:i + 2] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]
        r[i] = 6 * ((ys[i + 1] - ys[i]) / h[i] - (ys[i] - ys[i - 1]) / h[i - 1])
    return ts, ys, np.linalg.solve(A, r)


def path_value(path, t):
    ts, ys, M = path
    t = min(max(t, ts[0]), ts[-1]); i = int(min(np.searchsorted(ts, t, 'right') - 1, len(ts) - 2))
    h = ts[i + 1] - ts[i]; a = (ts[i + 1] - t) / h; b = 1 - a
    return a * ys[i] + b * ys[i + 1] + ((a ** 3 - a) * M[i] + (b ** 3 - b) * M[i + 1]) * h * h / 6


CAM_TGT = [Vector()]


def cam_path(path, t):
    v = path_value(path, t)
    loc, tgt = Vector(v[:3]), Vector(v[3:6])
    CAM.location = loc; CAM.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler()
    CAM.data.lens, CAM.data.shift_x, CAM.data.shift_y = float(v[6]), float(v[7]), float(v[8])
    sc.camera = CAM; CAM_TGT[0] = tgt


def bbox(objs):
    ws = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    return Vector([min(v[i] for v in ws) for i in range(3)]), Vector([max(v[i] for v in ws) for i in range(3)])


TOUR_T0, NUM_T0 = 41.224, 55.516
TARGETS = [o for o in sc.objects if o.name.startswith('target_') and o.type in ('MESH', 'CURVE')]
TFACE = bbox([o for o in TARGETS if o.name.startswith('target_tile')])[0].x          # graphite face of the plume target (x 0.882)
D_AX = min(0.50, 0.8 * (TFACE - EXIT.x))                         # axial camera between the thruster exit and the target face
# footage A: thruster face on axis; the look-at point sits 0.75 m behind the exit on the axis (same view, slower turn on approach)
# 30 mm: the CAD front disc then spans about 670 px, as the white thruster face in unzoomed footage A (gate 1, 2026-11-17)
# shift_x -0.059: the thruster sits at x 1074 px in the footage (fixed camera, measured on frames 1711/2101/2187)
MATCH_A = ((EXIT.x + D_AX, EXIT.y, EXIT.z), (EXIT.x - 0.75, EXIT.y, EXIT.z), float(arg('--lens-a', 30.0)), -0.059, 0.0)
# side footage (P3 window, flipped as in film 4): the film-4 intro match (intro_render.py --match: 0.225 m from the thruster centre,
# 12.5 deg yaw, 40 mm along the axis, 19.1 mm lens, shift 0.047 / 0.022)
_lo, _hi = bbox([sc.objects['thruster_envelope']]); _T = (_lo + _hi) / 2
# 24 deg (user 2026-11-17: the right end leans further into the screen than the film-4 12.5 deg; chosen from work/chamber_dark2/yaw_compare.jpg)
YAW_S = math.radians(float(arg('--yaw-s', 24.0)))
_side = Vector((-math.sin(YAW_S), -math.cos(YAW_S), 0))
MATCH_P3 = (tuple(_T + _side * 0.225 + Vector((0.04, 0, 0))), tuple(_T + Vector((0.04, 0, 0))), 19.1, 0.047, 0.022)
# user 2026-11-17: chamber nearer the centre in the overview (34 mm, shift -0.06); footage A in on the 21.57 s beat (match at 20.97 s)
OPEN_KEYS = [(0.0, (-1.35, -2.05, 0.62), (0.42, 0.05, -0.06), 34, -0.06, 0), (8.5, (-0.85, -2.30, 0.68), (0.42, 0.05, -0.06), 34, -0.06, 0),
             # front-left interior view: the turn to the axial match stays under 0.8 deg per frame (cam_smooth_check, 2026-11-17)
             (13.4, (0.85, -1.25, 0.45), (0.38, 0, -0.05), 27, 0, 0), (16.0, (1.05, -0.95, 0.30), (0.20, 0, -0.03), 30, 0, 0),
             (20.97, *MATCH_A), (21.6, (EXIT.x + D_AX - .013, EXIT.y, EXIT.z), *MATCH_A[1:])]
P606, P62, P91, P96 = (main_pose(s) + (0.0,) for s in (60.6, 62.0, 91.0, 96.0))
sc.frame_set(F95); bpy.context.view_layer.update()
# pull-out from the side match through the P3 window (x 0.44-0.48 at the glass), outside by 33.3 s when the P3 module moves
# key times re-spread for the 24 deg start pose (start acceleration within limits, cam_smooth_check 2026-11-17)
MAIN_KEYS = [(28.123, *MATCH_P3), (30.6, (0.39, -0.28, 0.0), (0.42, 0, 0), 20, 0.02, 0.01), (32.0, (0.53, -0.50, 0.02), (0.48, 0, 0), 22, 0, 0),
             (33.3, (0.66, -0.92, 0.15), (0.50, 0, -0.02), 25, 0, 0), (35.8, (1.40, -2.50, 0.75), (0.45, 0, -0.03), 34, 0, 0),
             (38.6, (1.85, -3.25, 1.05), (0.52, 0, -0.03), 38, 0, 0),
             (41.224, (1.25, -3.10, 1.00), (0.50, 0, -0.05), 38, 0, 0), (44.0, (1.05, -2.30, 0.62), (0.58, 0, -0.18), 36, 0, 0),
             (48.4, (1.25, -1.85, 0.65), (0.19, 0.10, 0.09), 28, 0.20, 0), (52.5, (1.35, -1.30, 0.72), (0.62, 0, 0.0), 32, 0, 0),
             (55.0, (1.55, -1.50, 0.82), (0.62, 0, 0.02), 32, 0, 0), (57.0, (1.60, -1.90, 0.90), (0.55, 0, -0.05), 34, -0.13, 0),
             (62.0, (2.20, -1.40, 0.70), (0.55, 0, -0.05), 34, -0.13, 0),
             (66.5, *P606), (69.808, *P62), (74.5, *P91), (79.417, *P96)]
OPENP, MAINP = make_path(OPEN_KEYS), make_path(MAIN_KEYS)

# ---- film 5c (user 2026-11-17): cut-based shot list learned from the first version - short shots cut on bars, each one constant-speed
# move (loc, target, lens, shift_x linear in time); the footage matches (OPENP from 17.404 s, MAINP 28.123-34.078 s) and the end stay on
# the splines. Close/hero: extra shift_x keeps the chamber centred (v5b drifted to 0.57 of the width).
def _k(loc, tgt, lens, sx=0.0):
    return (Vector(loc), Vector(tgt), lens, sx)


# segment A (user 2026-11-17): from frame 756 one continuous move - straight out of the chamber as the section opens, then the probe,
# the laser and the hung thrust target without cuts. It starts on MAINP's own samples (30.6, 31.0, DG_T0) so position and speed carry
# over; the keys are spaced for an even pace (MAINP raced to its 35.8 s key between 33 and 34 s). Clamped: it settles at the 41.224 cut.
DG_T0 = 755 / 24
_mv = [path_value(MAINP, _t) for _t in (30.6, 31.0, DG_T0)]
DG_KEYS = [(_t, tuple(v[:3]), tuple(v[3:6]), *map(float, v[6:9])) for _t, v in zip((30.6, 31.0, DG_T0), _mv)] + [
    (32.8, (0.68, -0.85, 0.22), (0.50, 0.0, 0.0), 26, 0, 0),      # out of the section view
    (34.0, (1.10, -1.02, 0.38), (0.51, 0.01, 0.0), 27.5, 0, 0),   # easing into the wide view (no overshoot)
    (35.2, (1.28, -1.09, 0.44), (0.53, 0.02, 0.0), 28, 0, 0),     # wide: probe rod, laser path and plate all in frame
    (38.2, (1.115, -1.005, 0.29), (0.595, 0.01, 0.02), 28, 0, 0), # user 2026-11-18: one slow straight drift (about 3 mm/frame)
    (41.224, (0.95, -0.92, 0.14), (0.66, 0.0, 0.04), 28, 0, 0)]  # = TOURP start (B continues from here)
DGP = make_path(DG_KEYS)

# opening "light reveal" (user 2026-11-17): O1-O4 in the dark, each lit by its own moving light (open_lights), lights snap on at 10.258 s
# 41.2 s to the end as one spline (user 2026-11-17/18: no teleport cuts, smoother overall plan; cam check: v <= 0.6 m/s, turn <= 0.4 deg/frame,
# accel <= 0.8 m/s2): A's resting last pose -> pull back to the whole chamber + P5 (wider 25 mm, shorter travel) -> in to the carbon, slow
# orbit -> rise to the window view -> settle on the numbers pose (slow drift for reading) -> blend into the close/hero keys of MAIN_KEYS
TOURP = make_path([(41.224, (0.95, -0.92, 0.14), (0.66, 0, 0.04), 28, 0, 0), (44.6, (1.13, -1.58, 0.40), (0.55, 0, -0.10), 26, 0, 0),   # user 2026-11-18: slower, nearer
                   (45.6, (1.10, -1.50, 0.30), (0.55, 0, -0.12), 26, 0, 0), (47.3, (1.02, -1.12, 0.42), (0.26, 0.08, 0.04), 28, .06, 0),
                   (49.8, (0.70, -1.28, 0.55), (0.26, 0.06, 0.06), 28, .06, 0), (52.2, (1.31, -1.85, 0.88), (0.60, 0, -0.04), 28, 0, 0),
                   (54.6, (1.62, -1.66, 0.80), (0.58, 0, -0.04), 31, -.08, 0), (56.4, (1.62, -1.88, 0.88), (0.55, 0, -0.05), 34, -.13, 0),
                   (60.6, (1.72, -1.76, 0.85), (0.55, 0, -0.05), 34, -.13, 0),
                   (64.6, (1.84, -1.66, 0.80), (0.55, 0, -0.05), 34, -.13, 0), (66.5, *P606), (69.808, *P62), (74.5, *P91), (79.417, *P96)])

SHOTS = [(0.0, 3.112, _k((-0.46, -0.44, 0.16), (-0.04, -0.14, 0.06), 50, -.08), _k((-0.42, -0.34, 0.26), (-0.04, -0.10, 0.10), 50, -.08)),  # O1 rear feedthroughs, light sweep
         (3.112, 5.494, _k((-0.30, -0.16, 0.37), (1.0, -0.02, 0.33), 50), _k((-0.30, 0.04, 0.39), (1.0, 0.02, 0.33), 50)),       # O2 horizon along the shell top
         (5.494, 7.876, _k((0.50, -1.35, 0.06), (0.50, -0.36, -0.12), 50), _k((0.50, -1.08, 0.04), (0.50, -0.36, -0.12), 50)),   # O3 P3 window, title
         (7.876, 10.258, _k((-0.70, -2.25, -0.38), (0.50, 0, 0.05), 34), _k((-0.55, -2.15, 0.10), (0.50, 0, 0.0), 34)),         # O4 backlit silhouette
         (10.258, 12.640, _k((-0.55, -2.15, 0.10), (0.50, 0, 0.0), 34), _k((0.30, -1.55, 0.60), (0.40, 0, -0.05), 28)),         # same camera as O4: lights on, section opens
         (12.640, 17.404, _k((0.08, -0.42, 0.14), (0.22, 0, 0), 32), _k((0.26, -0.40, 0.10), (0.30, 0, 0), 32)),               # thruster side
         (17.404, 21.6, OPENP),
         (28.123, DG_T0, MAINP),
         (DG_T0, 41.224, DGP),                                                                                                   # A: one move, probe -> laser -> target
         (41.224, 55.516, TOURP),                                  # B: one continuous move, A's last pose -> C's first pose (user 2026-11-17: no jump cuts)
         (55.516, 65.044, TOURP),                                  # numbers: same spline (slow drift), no cut into the close shot
         (65.044, 79.5, TOURP)]
CUT_TIMES = [s[0] for s in SHOTS[1:]]

# ---- one-take opening (user 2026-11-17: v5b single move, more premium): dark close-up on the feedthroughs -> over the shell top ->
# backlit 3/4 silhouette (title) -> lights switch on in the same move -> section opens, interior callouts -> axial match (v5b keys from 13.4 s)
OPEN_TAKE = arg('--open', 'take') == 'take'
# three variants (--take a|b|c); all meet the same 10.258 s pose, then the v5b keys from 13.4 s
_T10 = (10.258, (-0.30, -2.15, 0.42), (0.48, 0, -0.03), 31, 0, 0)   # nearer the 13.4 s pose: turn into the section stays < 0.8 deg/frame
TAKES = {
    'a': [(0.0, (-0.46, -0.44, 0.16), (-0.04, -0.14, 0.06), 50, -0.08, 0), (2.6, (-0.52, -0.32, 0.36), (0.10, -0.05, 0.24), 45, 0, 0),   # light reveal
          (5.2, (-0.78, -0.62, 0.62), (0.50, 0, 0.22), 38, 0, 0), (8.0, (-1.15, -1.75, 0.45), (0.50, 0, 0.0), 34, 0, 0)],
    'b': [(0.0, (2.20, -1.20, 0.90), (0.50, 0, 0.0), 34, 0, 0), (3.0, (1.40, -2.20, 0.70), (0.50, 0, 0.0), 34, 0, 0),                    # orbit
          (6.0, (0.20, -2.60, 0.55), (0.50, 0, 0.0), 34, 0, 0), (8.5, (-0.90, -2.10, 0.40), (0.50, 0, -0.02), 33, 0, 0)],
    'c': [(0.0, (0.35, -0.95, -0.42), (0.40, 0, -0.30), 24, 0, 0), (3.0, (0.10, -1.25, -0.30), (0.45, 0, -0.10), 26, 0, 0),             # crane up
          (6.0, (-0.35, -1.70, 0.05), (0.50, 0, 0.0), 30, 0, 0), (8.5, (-0.80, -2.05, 0.35), (0.50, 0, -0.02), 32, 0, 0)]}
TAKE_KEYS = [*TAKES[arg('--take', 'a')], _T10, *OPEN_KEYS[2:]]
if OPEN_TAKE:
    SHOTS = [(0.0, 21.6, make_path(TAKE_KEYS))] + SHOTS[7:]


def shot_cam(t):
    t0, t1, *spec = next(s for s in SHOTS if s[0] <= t < s[1])
    if len(spec) == 1:
        cam_path(spec[0], t)
        if t >= 65.044:                                            # follows the v5b drift (centre 0.50 / 0.53 / 0.57 / 0.54 / 0.51 at 66.5-74 s)
            CAM.data.shift_x += .067 * sm((t - 66.0) / 3.2) * (1 - sm((t - 70.2) / 3.8))
        return
    (la, ta, fa, sa), (lb, tb, fb, sb) = spec; u = (t - t0) / (t1 - t0)
    loc, tgt = la.lerp(lb, u), ta.lerp(tb, u)
    CAM.location = loc; CAM.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler()
    CAM.data.lens, CAM.data.shift_x, CAM.data.shift_y = fa + (fb - fa) * u, sa + (sb - sa) * u, 0.0
    sc.camera = CAM; CAM_TGT[0] = tgt


# ---- opening lights (film 5c): thin sweep strip, grazing "sunrise" strip, blue window light, glowing backdrop card for the silhouette
def _area(name, sx, sy, rgb):
    d = bpy.data.lights.new(name, 'AREA'); d.shape = 'RECTANGLE'; d.size, d.size_y = sx, sy; d.color = rgb; d.energy = 0
    o = bpy.data.objects.new(name, d); sc.collection.objects.link(o); o.hide_render = True
    return o


def _aim(o, loc, at):
    o.location = Vector(loc); o.rotation_euler = (Vector(at) - o.location).to_track_quat('-Z', 'Y').to_euler()


SWEEP, GRAZE, WBLUE = _area('op_sweep', .015, .8, (0.92, 0.96, 1.0)), _area('op_graze', 1.2, .04, (0.80, 0.88, 1.0)), _area('op_blue', .3, .3, (0.30, 0.55, 1.0))
bpy.ops.mesh.primitive_plane_add(size=1, location=(0.5, 1.3, 0.05), rotation=(math.pi / 2, 0, 0))
BACKCARD = bpy.context.object; BACKCARD.name = 'op_backcard'; BACKCARD.scale = (7.0, 3.6, 1); BACKCARD.visible_shadow = False; BACKCARD.hide_render = True
_bm = bpy.data.materials.new('op_backcard'); _bm.use_nodes = True; _bn, _bl = _bm.node_tree.nodes, _bm.node_tree.links
for n in list(_bn):
    if n.type != 'OUTPUT_MATERIAL':
        _bn.remove(n)
_c, _mp, _gr, _em = (_bn.new(k) for k in ('ShaderNodeTexCoord', 'ShaderNodeMapping', 'ShaderNodeTexGradient', 'ShaderNodeEmission'))
_mp.inputs['Scale'].default_value = (2, 2, 0); _mp.inputs['Location'].default_value = (-1, -1, 0); _gr.gradient_type = 'QUADRATIC_SPHERE'
_em.inputs['Color'].default_value = (0.35, 0.55, 1.0, 1)
_ms = _bn.new('ShaderNodeMath'); _ms.operation = 'MULTIPLY'; BACK_GAIN = _ms.inputs[1]
_pw = _bn.new('ShaderNodeMath'); _pw.operation = 'POWER'; _pw.inputs[1].default_value = 4.0   # soft falloff, no visible card edge
_bl.new(_c.outputs['Generated'], _mp.inputs['Vector']); _bl.new(_mp.outputs[0], _gr.inputs['Vector']); _bl.new(_gr.outputs['Fac'], _pw.inputs[0])
_bl.new(_pw.outputs[0], _ms.inputs[0])
_tr, _ad = _bn.new('ShaderNodeBsdfTransparent'), _bn.new('ShaderNodeAddShader')   # see-through where dark: no card edge against the world
_bl.new(_ms.outputs[0], _em.inputs['Strength']); _bl.new(_tr.outputs[0], _ad.inputs[0]); _bl.new(_em.outputs[0], _ad.inputs[1])
_bl.new(_ad.outputs[0], next(n for n in _bn if n.type == 'OUTPUT_MATERIAL').inputs['Surface'])
if hasattr(_bm, 'surface_render_method'):
    _bm.surface_render_method = 'BLENDED'
BACKCARD.data.materials.append(_bm)
WORLD_BG = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND')
OP_LIGHTS = (SWEEP, GRAZE, WBLUE, BACKCARD)


def open_lights_off():
    for o in OP_LIGHTS:
        o.hide_render = True
    for k in L:                                                    # studio powers back (shots then set key / rim themselves)
        L[k].data.energy = dark_look.PW[k]
    WORLD_BG.inputs['Strength'].default_value = 1.0; CAM.data.dof.use_dof = False


def open_lights(t):
    """0-10.258 s: studio lights off, one motivated light per shot; pressure readout and title are 2D (compose_dark.py)."""
    for k in L:
        L[k].data.energy = 0.0
    INNER.data.energy = 0.0
    WORLD_BG.inputs['Strength'].default_value = .35
    for o in OP_LIGHTS:
        o.hide_render = True
    dof = CAM.data.dof; dof.use_dof = t < (4.0 if OPEN_TAKE else 7.876); dof.focus_distance = (CAM_TGT[0] - CAM.location).length
    dof.aperture_fstop = 2.0 if t < 3.112 else 4.0 if t < 5.494 else 2.8
    if OPEN_TAKE:  # user 2026-11-17: a little more depth of field, racked onto the part being explained; opens out before the lights
        dof.use_dof = True; dof.focus_distance = (_focus(t) - CAM.location).length
        dof.aperture_fstop = 2.0 + 14.0 * sm((t - 9.6) / .6)
    if OPEN_TAKE:                                                   # one take: sweep -> rising graze -> backdrop glow, overlapping
        u = (t - .73) / 2.0; SWEEP.hide_render = not 0 < u < 1.2
        SWEEP.data.energy = 3.0 * sm(u / .15) * (1 - sm((u - .9) / .3)); y = -.55 + .75 * u; _aim(SWEEP, (-.38, y, .12), (0, y, .05))
        g = (t - 2.4) / 4.2; GRAZE.hide_render = not 0 < g < 1.3
        GRAZE.data.energy = 22 * sm(g / .3) * (1 - sm((g - 1.0) / .3)); _aim(GRAZE, (1.8, 0, .22 + .40 * min(g, 1)), (-.2, 0, .30))
        g0, gd = (5.8, 1.6) if arg('--take', 'a') == 'a' else (0.8, 3.0)   # b / c: wide from the start, silhouette rises from the dark
        BACKCARD.hide_render = t < g0; BACK_GAIN.default_value = 5.0 * sm((t - g0) / gd)
        L['rim'].data.energy = .45 * dark_look.PW['rim'] * sm((t - g0) / gd)
        if arg('--take', 'a') == 'b':
            fl = sm((t - .135) / (.730 - .135))  # first two beats of the music, not the bar lines
            for light in ('door', 'top', 'low'):
                L[light].data.energy = dark_look.PW[light] * fl
            L['rim'].data.energy = dark_look.PW['rim'] * (.6 * fl + .4 * sm((t - g0) / gd))
        else:
            fl = sum(.22 * sm((t - bt) / .25) for bt in (3.112, 5.494, 7.876))
        L['key'].data.energy = dark_look.PW['key'] * fl; L['fill'].data.energy = dark_look.PW['fill'] * fl
    elif t < 3.112:                                                 # O1: strip sweeps across the copper / ceramic feedthroughs
        u = (t - .73) / 2.2; SWEEP.hide_render = False; SWEEP.data.energy = 3.0 * sm(u / .15) * (1 - sm((u - .9) / .2))
        y = -.55 + .75 * u; _aim(SWEEP, (-.38, y, .12), (0, y, .05))
    elif t < 5.494:                                                 # O2: grazing strip behind the far end rises like a sunrise
        u = (t - 3.112) / 2.382; GRAZE.hide_render = False; GRAZE.data.energy = 22 * sm(u / .4)
        _aim(GRAZE, (1.8, 0, .22 + .40 * u), (-.2, 0, .30))
    elif t < 7.876:                                                 # O3: blue light slides across the P3 window module
        u = (t - 5.494) / 2.382; WBLUE.hide_render = False; WBLUE.data.energy = 30 * sm(u / .3)
        _aim(WBLUE, (1.05 - .5 * u, -1.0, .45), (.50, -.36, 0))
    else:                                                           # O4: glowing backdrop + rim light: full silhouette
        u = (t - 7.876) / 2.382; BACKCARD.hide_render = False; BACK_GAIN.default_value = 5.0 * sm(u / .35)
        L['rim'].data.energy = .45 * dark_look.PW['rim'] * sm(u / .35)

# ---- coil hidden in the opening only (the tested thruster had no magnet coil)
COIL = {o: o.hide_render for o in sc.objects if o.name.startswith(('coil_',)) and o.type in ('MESH', 'CURVE')}
for o in list(COIL) + ROUTES:                                     # build keys on hide_render are re-evaluated at render time and
    ad = o.animation_data                                          # would override the film's setting: mute them (state at 95 s kept)
    for fc in (ad.action.fcurves if ad and ad.action else []):
        if fc.data_path == 'hide_render':
            fc.mute = True

# ---- clear P3 glass while the camera backs out through the window (as intro_render.py does for the intro)
_gm = bpy.data.materials.new('film_p3_glass'); _gm.use_nodes = True
for n in list(_gm.node_tree.nodes):
    if n.type != 'OUTPUT_MATERIAL':
        _gm.node_tree.nodes.remove(n)
_tr, _gl, _mx = (_gm.node_tree.nodes.new(k) for k in ('ShaderNodeBsdfTransparent', 'ShaderNodeBsdfGlossy', 'ShaderNodeMixShader'))
_gl.inputs['Roughness'].default_value = 0.03; _mx.inputs[0].default_value = 0.07
_gm.node_tree.links.new(_tr.outputs[0], _mx.inputs[1]); _gm.node_tree.links.new(_gl.outputs[0], _mx.inputs[2])
_gm.node_tree.links.new(_mx.outputs[0], next(n for n in _gm.node_tree.nodes if n.type == 'OUTPUT_MATERIAL').inputs['Surface'])
if hasattr(_gm, 'surface_render_method'):
    _gm.surface_render_method = 'BLENDED'
P3_GLASS = next(o for o in sc.objects if o.name.startswith('p3_') and o.name.endswith('window_glass'))
P3_MATS = list(P3_GLASS.data.materials)


def p3_glass(clear):
    P3_GLASS.data.materials.clear()
    for mt in ([_gm] if clear else P3_MATS):
        P3_GLASS.data.materials.append(mt)

# ---- exploded view: removed (user 2026-11-17, the opening already has exploded explanations); explode_set stays as a no-op
EXPLODE = []
EXP = []
for pfx, d in EXPLODE:
    objs = [o for o in sc.objects if o.name.startswith(pfx) and o.type in ('MESH', 'CURVE', 'EMPTY')
            and not (o.parent and o.parent.name.startswith(pfx))]
    EXP.append((objs, Vector(d)))
EXP_BASE = {o.name: o.delta_location.copy() for objs, _ in EXP for o in objs}   # offsets go to delta_location: build keyframes
                                                                               # re-evaluate location at render time
X_OUT, X_SET, X_BACK = 32.887, 34.078, 40.033                     # separate on bar 14 (staggered), all apart by the next accent, back on 40.03


def explode_set(t):
    moved = False
    for k, (objs, d) in enumerate(EXP):
        t0 = X_OUT + .08 * k
        f = sm((t - t0) / (X_SET - t0)) - sm((t - X_BACK) / 1.191) if t is not None else 0.0
        moved |= f > 1e-4
        for o in objs:
            o.delta_location = EXP_BASE[o.name] + d * f
    for o in ROUTES:                                               # display lines end on the rear plate: hidden while it is away
        if moved:
            o.hide_render = True

# ---- segment A diagnostics (user 2026-11-17, replaces the exploded view): one continuous move from DG_T0 (frame 756, DGP): the section
# opens while the camera pulls out of it, the Langmuir probe on P2 sweeps and withdraws, the laser head fades in and fires through P3,
# then the thrust target hung from the shell top fades in and the re-lit plume swings it. Illustrative geometry (not CAD); every object
# is 'diag_*' and diag_off() (film5_reset) hides it again.
DG_B0, DG_B1, DG_B2, DG_B3, DG_BT = 34.078, 36.460, 38.842, 41.224, 2.382 / 4
DG_PX, DG_LX, DG_TX, DG_TR, DG_ZP = 0.50, 0.50, 0.72, 0.15, 0.255  # probe station (P2 rod x), laser station, plate x / radius, pivot z
DG_SWING = math.radians(-5.0)                                     # user 2026-11-17: 5 deg, bottom downstream; real deflection is far smaller
DG_LASER_IN, DG_LASER_OFF, DG_TGT_IN = 36.0, 39.3, 39.3    # user 2026-11-18: target after the LIF cone is off (no cone through the plate)           # laser head fades in, beam off, target fades in (each over 0.4 s)
DIAG, DG_STATE = [], {}


def _dg_pbr(name, rgb, metal, rough, em=None, es=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    if em:
        b.inputs['Emission Color'].default_value = (*em, 1); b.inputs['Emission Strength'].default_value = es
    return m


def _dg_keep(o, mat, shadow=True, parent=None):
    o.data.materials.append(mat); o.visible_shadow = shadow; o.hide_render = True; DIAG.append(o)
    if parent:                                                     # identity parent inverse: keep the world position
        o.parent = parent; o.location -= parent.location
    return o


def _dg_cyl(name, a, b, r, mat, shadow=True, verts=32, parent=None):
    a, b = Vector(a), Vector(b); d = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=d.length, location=(a + b) / 2)
    o = bpy.context.active_object; o.name = name; o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    return _dg_keep(o, mat, shadow, parent)


def _dg_ball(name, p, r, mat, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=r, location=p)
    o = bpy.context.active_object; o.name = name; return _dg_keep(o, mat, False, parent)


def _dg_box(name, c, s, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c); o = bpy.context.active_object; o.name = name; o.scale = s
    return _dg_keep(o, mat)


def _dg_empty(name, loc):
    e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e.location = loc; return e


def _dg_fade(objs, a):
    """Fade a group in: Principled alpha (dithered) or the emit_mat mix factor; hidden at zero."""
    for o in objs:
        o.hide_render = a <= .01
        N = o.material_slots[0].material.node_tree.nodes
        if 'Principled BSDF' in N:
            N['Principled BSDF'].inputs['Alpha'].default_value = a
        elif 'mix' in N:
            N['mix'].inputs[0].default_value = a


_DS = _dg_pbr('diag_steel', (0.62, 0.63, 0.65), 1.0, .28); _DC = _dg_pbr('diag_ceramic', (0.88, 0.87, 0.84), 0.0, .42)
_DT = _dg_pbr('diag_tip', (0.45, 0.45, 0.47), 1.0, .22, em=(1.0, 0.55, 0.25), es=6.0)
# probe: built with the tip at y = 0 on an empty that moves along y (the P2 drive axis); tip and sleeve enlarged for the picture
DG_PRB = _dg_empty('diag_probe', (DG_PX, 0, 0))
_dg_cyl('diag_probe_tip', (DG_PX, 0, 0), (DG_PX, .016, 0), .0016, _DT, verts=16, parent=DG_PRB)
_dg_cyl('diag_probe_sleeve', (DG_PX, .016, 0), (DG_PX, .086, 0), .0055, _DC, parent=DG_PRB)
_dg_cyl('diag_probe_shaft', (DG_PX, .086, 0), (DG_PX, .62, 0), .0095, _DS, parent=DG_PRB)
_dg_cyl('diag_probe_collar', (DG_PX, .082, 0), (DG_PX, .098, 0), .0105, _DS, parent=DG_PRB)
_dg_ball('diag_probe_sheath', (DG_PX, .007, 0), .013, emit_mat('diag_sheath_m', (0.55, 0.75, 1.0), 2.0, 0.25), parent=DG_PRB)
DG_PROBE = DIAG[:]
# laser: head outside the P3 side (own materials, it fades in), beam across the axis (glow in 2D), fluorescence spot, cone to D-W
DG_A, DG_B, DG_SPOT, DG_DWW = Vector((DG_LX, -0.738, 0)), Vector((DG_LX, 0.29, 0)), Vector((DG_LX, 0, 0)), Vector((1.029, 0.0, 0.2))
DG_FS = (DG_SPOT - DG_A).length / (DG_B - DG_A).length
_n = len(DIAG)
_dg_box('diag_laser_head', (DG_LX, -0.86, 0), (.07, .14, .07), _dg_pbr('diag_laser_body', (0.03, 0.035, 0.04), 0.6, .38))
_dg_cyl('diag_laser_barrel', (DG_LX, -0.79, 0), (DG_LX, -0.74, 0), .018, _dg_pbr('diag_laser_steel', (0.62, 0.63, 0.65), 1.0, .28))
_dg_cyl('diag_laser_lens', (DG_LX, -0.741, 0), (DG_LX, -0.738, 0), .013, emit_mat('diag_lens_m', (1.0, 0.12, 0.05), 6.0), shadow=False)
DG_LASER_FIXED = DIAG[_n:]
DG_CORE = _dg_cyl('diag_laser_core', DG_A, DG_B, .0011, emit_mat('diag_core_m', (1.0, 0.20, 0.10), 60.0), shadow=False, verts=12)
DG_SPOTO = _dg_ball('diag_lif_spot', DG_SPOT, .007, emit_mat('diag_spot_m', (1.0, 0.55, 0.30), 60.0))
_d = DG_DWW - DG_SPOT
bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=.004, radius2=.035, depth=_d.length, location=(DG_SPOT + DG_DWW) / 2, end_fill_type='NOTHING')
DG_CONE = bpy.context.active_object; DG_CONE.name = 'diag_lif_cone'; DG_CONE.rotation_euler = _d.to_track_quat('Z', 'Y').to_euler()
_dg_keep(DG_CONE, emit_mat('diag_cone_m', (0.20, 0.55, 1.0), 1.4, 0.18), False)
# thrust target hung from the inside of the shell top (own materials, it fades in): rail, flexures, hangers, plate about the pivot (y)
_TA, _TS, _TG = (_dg_pbr('diag_t_body', (0.03, 0.035, 0.04), 0.6, .38), _dg_pbr('diag_t_steel', (0.62, 0.63, 0.65), 1.0, .28),
                 _dg_pbr('diag_t_graphite', (0.05, 0.05, 0.055), 0.0, .55))
_n = len(DIAG)
_dg_box('diag_hang_rail', (DG_TX, 0, DG_ZP + .018), (.06, .26, .022), _TA)
DG_PIV = _dg_empty('diag_pivot', (DG_TX, 0, DG_ZP))
for _s in (-1, 1):
    _dg_box(f'diag_flexure_{_s}', (DG_TX, _s * .07, DG_ZP + .002), (.022, .012, .012), _TS)
    _dg_cyl(f'diag_hanger_{_s}', (DG_TX, _s * .07, DG_ZP), (DG_TX, _s * .07, DG_TR * .55), .0045, _TS, parent=DG_PIV)
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=DG_TR, depth=.012, location=(DG_TX, 0, 0), rotation=(0, math.pi / 2, 0))
DG_PLATE = bpy.context.active_object; DG_PLATE.name = 'diag_thrust_plate'; _dg_keep(DG_PLATE, _TG, parent=DG_PIV)
bpy.ops.mesh.primitive_torus_add(major_radius=DG_TR, minor_radius=.0025, location=(DG_TX - .007, 0, 0), rotation=(0, math.pi / 2, 0))
_o = bpy.context.active_object; _o.name = 'diag_thrust_ring'; _dg_keep(_o, emit_mat('diag_ring_m', (0.04, 0.30, 1.0), 6.0), False, DG_PIV)
DG_SENS = Vector((DG_TX + .19, 0, -.07))
_dg_box('diag_disp_sensor', DG_SENS + Vector((.02, 0, 0)), (.04, .05, .04), _TA)
DG_TARGET = DIAG[_n:]
DG_PL0 = [(ob, ob.location.copy(), ob.scale.copy(), ob.dimensions.z) for ob, _ in PLUME]   # cone length before any stretch


def dg_probe_y(t):                                                 # sweep on bar 14, then back out through P2 (seg_explode.py: same sweep)
    return .11 - .22 * sm((t - (DG_B0 + .3)) / 1.85) + .51 * sm((t - 36.3) / .6)


def dg_beam_f(t):                                                  # beam head leaves the lens on beat 2 of bar 15 and crosses in 0.25 s
    return 0.0 if t >= DG_LASER_OFF else max(0., min(1., (t - DG_B1) / .25))   # on from bar 15 (user 2026-11-18: laser shown longer)


def dg_swing(t):                                                   # plume re-lit on beat 2 of bar 16, damped swing to DG_SWING
    u = t - (DG_B2 + DG_BT)
    return 0.0 if u <= 0 else DG_SWING * (1 - math.exp(-3 * u) * math.cos(8 * u))


def dg_plume(t):                                                   # lit as the section opens, brighter for the laser, off, re-lit for the target
    if t < 39.05:                                                  # stays lit while the longer laser shot runs (user 2026-11-18)
        return (.3 + .15 * sm((t - 36.0) / .5)) * sm((t - 32.6) / .4)
    if t < DG_B2 + DG_BT:
        return .45 * (1 - sm((t - 39.05) / .25))
    return .45 * sm((t - (DG_B2 + DG_BT)) / .3)


def diag_off():
    for o in DIAG:
        o.hide_render = True
    for ob, loc, scl, _ in DG_PL0:
        ob.location, ob.scale = loc.copy(), scl.copy()
    DG_PIV.rotation_euler = (0, 0, 0); DG_CORE.scale.z = 1; DG_CORE.location = (DG_A + DG_B) / 2
    CAM.data.dof.use_dof = False; DG_STATE.clear()


def _dg_reach(r):                                                  # stretch the illustrative plume cones to end at axial distance r
    for ob, loc, scl, ln in DG_PL0:
        k = r / .45; ob.scale.z = k; ob.location.x = EXIT.x + ln * k / 2 - .003


def diag_shot(t):
    section(math.radians(160), 0.0)                                # user 2026-11-18: already a section view - no opening, no cut glow
    L['key'].data.energy = dark_look.PW['key']; INNER.data.energy = 7.0
    for o in COIL:
        o.hide_render = True
    p3_glass(True); set_flow(0, t); set_hl(-1, 0.0)
    GAS.hide_render = STUCK.hide_render = STUCK2.hide_render = True
    for c in CONES:
        c.hide_render = True
    PROBE.hide_render = True
    shot_cam(t)
    ta = sm((t - DG_TGT_IN) / .4)
    experiment(dg_plume(t), t); _dg_reach((DG_TX - .01 if ta > 0 else TFACE) - EXIT.x)
    y = dg_probe_y(t); DG_PRB.location.y = y; pr = t < 36.95
    for o in DG_PROBE:
        o.hide_render = not pr
    _dg_fade(DG_LASER_FIXED, sm((t - DG_LASER_IN) / .4))
    f = dg_beam_f(t); DG_CORE.hide_render = f <= 0
    DG_CORE.scale.z = max(f, 1e-4); DG_CORE.location = DG_A + (DG_B - DG_A) * (max(f, 1e-4) / 2)
    on = f >= DG_FS; DG_SPOTO.hide_render = DG_CONE.hide_render = not on
    _dg_fade(DG_TARGET, ta)
    DG_PIV.rotation_euler = (0, dg_swing(t), 0)
    DG_STATE.update(probe=pr, tip_y=y, f=f, spot=on, target=ta > .5, ang=dg_swing(t))
    if t >= GAS_T0:                                                # user 2026-11-17: the gas starts leaving the thruster here
        gas_fill(t)


def diag_points():
    """Extra label anchors (export_anchors) for the diagnostics move."""
    s, p = DG_STATE, {}
    if not s:
        return p
    if s['probe']:
        p['dg_tip'] = Vector((DG_PX, s['tip_y'], 0))
    if s['f'] > 0:
        p['dg_beam_a'] = DG_A; p['dg_beam_head'] = DG_A + (DG_B - DG_A) * s['f']
    if s['spot']:
        p['dg_spot'] = DG_SPOT; p['dg_dww'] = DG_DWW
    if s['target']:
        p['dg_pivot'] = Vector((DG_TX, 0, DG_ZP)); p['dg_exit'] = EXIT; p['dg_face'] = DG_PLATE.matrix_world @ Vector((0, 0, .007))
        p['dg_sens'] = DG_SENS; p['dg_hit'] = Vector((DG_TX + .006 + (DG_ZP - DG_SENS.z) * math.tan(-s['ang']), 0, DG_SENS.z))
    return p



# ---- opening explain beats (user 2026-11-17: frames 64, 112, 169): (objects, offset m, start, out, back0, back1); parts return before the lights
def _tops(pfx):
    return [o for o in sc.objects if o.name.startswith(pfx) and o.type in ('MESH', 'CURVE', 'EMPTY')
            and not (o.parent and o.parent.name.startswith(pfx))]


OPEN_EX = [(_tops(('front_door', 'dw_')), (.45, 0, 0), 63 / FPS, 4.00, 4.55, 5.35),             # door plate clear of the target water circuit
           (_tops(('target_',)), (.20, 0, 0), 63 / FPS + .10, 4.00, 4.55, 5.35),             # target + water feed half out, between shell and door
           # P3 viewport stays mounted: label only (user 2026-11-17)
           (_tops(('cryocooler', 'p1_')), (0, 0, .10), 111 / FPS + .08, 5.18, 6.50, 7.00),   # kept inside the frame top
           (_tops(('turbopump',)), (0, 0, -.10), 111 / FPS + .16, 5.26, 6.50, 7.00),
           (_tops(('rear_',)) + ROUTES, (-.30, 0, 0), 168 / FPS, 7.55, 9.50, 10.05),         # service lines travel with their plate
           (_tops(('ln2_',)), (-.16, 0, 0), 168 / FPS + .10, 7.65, 9.50, 10.05)]
OPEN_EX_BASE = {o.name: o.delta_location.copy() for objs, *_ in OPEN_EX for o in objs}


def open_explode(t):
    for objs, d, t0, t1, b0, b1 in OPEN_EX:
        u = min(1., max(0., (t - t0) / (t1 - t0))) if t is not None else 0.
        f = (sm(u) if t1 - t0 > 1 else 1 - (1 - u) ** 3) * (1 - sm((t - b0) / (b1 - b0))) if t is not None else 0.   # long moves ease in and out
        for o in objs:
            o.delta_location = OPEN_EX_BASE[o.name] + Vector(d) * f


def _focus(t):
    """Focus point: chamber centre, then the exploded target, P3 (in front of the cryocooler and pump), the rear opening."""
    tgt, p3, rear = Vector((1.16, 0, 0)), Vector((.5, -.3, 0)), Vector((-.2, 0, 0))
    keys = [(2.5, CAM_TGT[0]), (2.9, tgt), (4.5, tgt), (4.9, p3), (6.8, p3), (7.2, rear)]
    if t <= keys[0][0]:
        return keys[0][1]
    for (ta, pa), (tb, pb) in zip(keys, keys[1:]):
        if t <= tb:
            return pa.lerp(pb, sm((t - ta) / (tb - ta)))
    return keys[-1][1]


# ---- volumetric argon plume for the opening (intro_render.py material; display only), length kept clear of the axial camera
PL_L, PL_R0, PL_HALF = 0.9 * D_AX, 0.048, math.radians(18)
bpy.ops.mesh.primitive_cone_add(vertices=64, radius1=PL_R0, radius2=PL_R0 + PL_L * math.tan(PL_HALF), depth=PL_L,
                                location=(EXIT.x + PL_L / 2 - .004, EXIT.y, EXIT.z), rotation=(0, math.pi / 2, 0))
VPLUME = bpy.context.object; VPLUME.name = 'plume_argon_volume'; VPLUME.visible_shadow = False; VPLUME.hide_render = True
_pm = bpy.data.materials.new('plume_argon_volume'); _pm.use_nodes = True
N, Ln = _pm.node_tree.nodes, _pm.node_tree.links
for n in list(N):
    if n.type != 'OUTPUT_MATERIAL':
        N.remove(n)
_out = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
_tc = N.new('ShaderNodeTexCoord'); _sep = N.new('ShaderNodeSeparateXYZ'); Ln.new(_tc.outputs['Generated'], _sep.inputs[0])


def _m(op, a, b=None):
    n = N.new('ShaderNodeMath'); n.operation = op
    for k, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[k].default_value = v
        else:
            Ln.new(v, n.inputs[k])
    return n.outputs[0]


_q = (PL_R0 / (PL_R0 + PL_L * math.tan(PL_HALF))) ** 2
_t = _sep.outputs['Z']
_dx, _dy = _m('SUBTRACT', _sep.outputs['X'], .5), _m('SUBTRACT', _sep.outputs['Y'], .5)
_rr = _m('ADD', _m('MULTIPLY', _dx, _dx), _m('MULTIPLY', _dy, _dy))
_ma = N.new('ShaderNodeMath'); _ma.operation = 'MULTIPLY_ADD'; Ln.new(_t, _ma.inputs[0]); _ma.inputs[1].default_value = .25 - .25 * _q; _ma.inputs[2].default_value = .25 * _q
_rel = _m('DIVIDE', _rr, _ma.outputs[0])
_core, _halo = _m('EXPONENT', _m('MULTIPLY', _rel, -16.0)), _m('EXPONENT', _m('MULTIPLY', _rel, -3.5))
_axial, _neck = _m('POWER', _m('SUBTRACT', 1.0, _t), 2.6), _m('EXPONENT', _m('MULTIPLY', _t, -9.0))
_nz = N.new('ShaderNodeTexNoise'); _nz.noise_dimensions = '4D'; _nz.inputs['Scale'].default_value = 3.0; _nz.inputs['Detail'].default_value = 3
Ln.new(_tc.outputs['Object'], _nz.inputs['Vector']); VP_NOISE = _nz.inputs['W']
_flick = N.new('ShaderNodeMath'); _flick.operation = 'MULTIPLY_ADD'; Ln.new(_nz.outputs['Fac'], _flick.inputs[0]); _flick.inputs[1].default_value = .5; _flick.inputs[2].default_value = .75
_ign = N.new('ShaderNodeValue'); VP_IGN = _ign.outputs[0]
_gain = _m('MULTIPLY', _m('MULTIPLY', _axial, _flick.outputs[0]), VP_IGN)
_pv = N.new('ShaderNodeVolumePrincipled'); _pv.inputs['Density'].default_value = 0.0
_mix = N.new('ShaderNodeMixRGB'); _mix.inputs[1].default_value = (0.30, 0.22, 1.0, 1); _mix.inputs[2].default_value = (0.82, 0.90, 1.0, 1)
Ln.new(_core, _mix.inputs[0]); Ln.new(_mix.outputs[0], _pv.inputs['Emission Color'])
_nk = N.new('ShaderNodeMath'); _nk.operation = 'MULTIPLY_ADD'; Ln.new(_neck, _nk.inputs[0]); _nk.inputs[1].default_value = 260.0; _nk.inputs[2].default_value = 90.0
Ln.new(_m('MULTIPLY', _m('ADD', _m('MULTIPLY', _core, _nk.outputs[0]), _m('MULTIPLY', _halo, 7.0)), _gain), _pv.inputs['Emission Strength'])
Ln.new(_pv.outputs[0], _out.inputs['Volume'])
VPLUME.data.materials.append(_pm)
sc.eevee.volumetric_start = 0.01; sc.eevee.volumetric_end = 8.0; sc.eevee.volumetric_tile_size = '2'; sc.eevee.volumetric_samples = 96


def film5_reset():
    """State shared by every film-5 shot after sc.frame_set: parts home, coil as in the scene, P3 glass as in the scene, no volume plume."""
    explode_set(None)
    open_explode(None)
    if 'open_lights_off' in globals():
        open_lights_off()
    for o, h in COIL.items():
        o.hide_render = h
    for o in ROUTES:
        o.hide_render = False
    p3_glass(False)
    VPLUME.hide_render = True
    diag_off()                                                     # segment A diagnostics objects, DOF and plume length
    if 'panel_explode' in globals():
        panel_explode(0.0)


def open_shot(t, m):
    sc.frame_set(F95); film5_reset(); door_offset(0.0)
    open_explode(t)
    for o in COIL:
        o.hide_render = True
    op = sm((t - 10.76) / 1.1)                                     # lights snap on at 10.258 s, the section opens half a second later
    section(math.radians(160) * op, .25 * op + .75 * math.sin(math.pi * min(1., max(0., (t - 10.76) / 1.6))))
    INNER.data.energy *= 1 - .75 * sm((t - 18.4) / 2.0)           # darker interior on the axis, closer to the exposure of footage A
    L['key'].data.energy = dark_look.PW['key'] * (1 - .3 * sm((t - 17.0) / 1.6) + .3 * sm((t - 18.6) / (20.97 - 18.6)))
    experiment(0.0, t); set_flow(0, t); set_hl(-1, 0.0)
    GAS.hide_render = STUCK.hide_render = STUCK2.hide_render = True
    for c in CONES:
        c.hide_render = True
    PROBE.hide_render = True
    # ignition 19.4-20.0 s; flare as the dissolve into footage A starts (20.97 s), footage fully in on the 21.57 s beat
    ign = sm((t - 19.4) / .6) * (1 + .4 * math.sin(math.pi * min(1., max(0., (t - 20.97) / .3))))
    VPLUME.hide_render = ign <= 0; VP_IGN.default_value = .35 * ign; VP_NOISE.default_value = m / 6   # seen down its full length
    shot_cam(t)
    if t < 10.258:
        open_lights(t)
    elif t < 11.2:                                                  # studio lights switch on one after another, backdrop glow fades
        for i, k in enumerate(('rim', 'top', 'key', 'door', 'fill', 'low')):
            start = {'rim': .45, 'key': .66, 'fill': .66}.get(k, 0.) if OPEN_TAKE else 0.
            if OPEN_TAKE and arg('--take', 'a') == 'b':
                start = 1.
            L[k].data.energy *= start + (1 - start) * sm((t - 10.258 - .12 * i) / .3)
        BACKCARD.hide_render = False; BACK_GAIN.default_value = 5.0 * (1 - sm((t - 10.258) / .8))
        WORLD_BG.inputs['Strength'].default_value = .35 + .65 * sm((t - 10.258) / .8)


def explode_shot(t):
    sc.frame_set(F95); film5_reset(); door_offset(0.0)
    if t >= DG_T0:                                                 # user 2026-11-17: from frame 756 the diagnostics move (no exploded view)
        diag_shot(t)
        return
    section(math.radians(160) * sm((t - 30.3) / 1.15), 0.0)      # user 2026-11-18: opens after the P3 window pass (frame 728), done by 756: no light jump
    L['key'].data.energy = dark_look.PW['key']
    INNER.data.energy = 7.0                                        # user 2026-11-17: interior stays lit, the P3 window is never black
    for o in COIL:                                                 # the side footage shows the thruster without the magnet coil;
        o.hide_render = True                                       # it returns in the tour, after the parts are home
    p3_glass(True)
    experiment(0.0, t)                                             # the side footage is a cold thruster: no plume
    set_flow(0, t); set_hl(-1, 0.0)
    GAS.hide_render = STUCK.hide_render = STUCK2.hide_render = True
    for c in CONES:
        c.hide_render = True
    PROBE.hide_render = True
    explode_set(t)
    shot_cam(t)


sc.render.engine = 'BLENDER_EEVEE_NEXT'
e = sc.eevee
e.taa_render_samples = int(arg('--samples', 32)); e.use_raytracing = True; e.use_shadows = True
e.ray_tracing_options.resolution_scale = '1'; e.ray_tracing_options.trace_max_roughness = 0.25   # film_look: no glow halos on rough plates
e.use_overscan = True; e.shadow_ray_count = 2; e.shadow_step_count = 6; e.fast_gi_method = 'GLOBAL_ILLUMINATION'
sc.render.resolution_percentage = int(arg('--pct', 100)); sc.render.film_transparent = False
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'

if arg('--frames'):
    frames = [int(x) for x in arg('--frames').split(',')]
else:
    lo, hi = (int(x) for x in arg('--range', '1-%d' % TL.get('frames', 2160)).split('-'))
    frames = list(range(lo, hi + 1, int(arg('--step', 1))))
done = 0
CAMLOG = arg('--camlog')                                           # positions only, no render (continuity check)
camrows = []
for m in frames:
    t = (m - 1) / FPS
    sh = next((s for s in TL['shots'] if s['t0'] <= t < s['t1']), None)
    if sh is None or sh['kind'] in ('2d', 'intro'):
        continue
    path = os.path.join(DST, f'm{m:04d}.png')
    if '--skip-existing' in a_ and os.path.exists(path) and not CAMLOG:
        continue
    if sh['kind'] == 'scene':
        scene_shot(sh, t)
        film5_reset(); shot_cam(t)                                  # film 5: model state from the scene, camera from the shot list
    elif sh['id'] == 'open':
        open_shot(t, m)
    elif sh['id'] == 'explode':
        explode_shot(t)
    elif sh['id'] == 'tour':
        tour(t - sh['t0'])
    elif sh['id'] == 'numbers':
        numbers(t - sh['t0'])
    else:
        f0 = round(sh['t0'] * FPS); custom(sh['id'], m - 1 - f0, round((sh['t1'] - sh['t0']) * FPS))
    if sh['id'] in ('open', 'explode', 'tour') and not CAMLOG:
        bpy.context.view_layer.update(); export_anchors(m)
        if '--anchors-only' in a_:
            continue
    if CAMLOG:
        bpy.context.view_layer.update()
        camrows.append([m, sh['id'], *[round(v, 5) for v in sc.camera.matrix_world.translation], round(sc.camera.data.lens, 3),
                        *[round(v, 5) for v in CAM_TGT[0]]])
        continue
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True); done += 1
if CAMLOG:
    with open(os.path.join(ROOT, CAMLOG), 'w', encoding='utf-8') as fh:
        json.dump(camrows, fh)
print('DARK 3D done', done, 'frames')
