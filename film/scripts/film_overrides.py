"""Film-only changes to the process-film scene (user 2026-11-16). The CAD, BOM, budget and parts statistics are unchanged.
apply(scene):
- the turbopump sits directly on port P5 - the gate valve is hidden and the pump (with its build keyframes) is raised by
  dz = lowest z of flange_P5 - top z of the pump, measured on the complete assembly (scene time 95 s);
- the front-door stand (door_stand_*) is never shown;
- the door guide pins are shown only while the front door moves (every interval between front_door location keyframes
  with different values), from the start of the move until 0.2 s after it ends; their location animation is kept.
The current frame is restored afterwards. Returns dz in metres."""
import bpy
from mathutils import Vector


def _zrange(o):
    zs = [(o.matrix_world @ Vector(c)).z for c in o.bound_box]
    return min(zs), max(zs)


def apply(sc, fps=24):
    frame, sub = sc.frame_current, sc.frame_subframe
    sc.frame_set(1 + fps * 95); bpy.context.view_layer.update()
    pump, flange = sc.objects['turbopump_envelope'], sc.objects['flange_P5']
    dz = _zrange(flange)[0] - _zrange(pump)[1]
    for name in ('gate_valve_envelope', 'ghost_gate_valve_envelope'):
        if name in sc.objects:
            o = sc.objects[name]; o.animation_data_clear(); o.hide_render = True; o.hide_viewport = True
    act = pump.animation_data.action if pump.animation_data else None
    fcs = [fc for fc in (act.fcurves if act else []) if fc.data_path == 'location' and fc.array_index == 2]
    for fc in fcs:
        for kp in fc.keyframe_points:
            kp.co[1] += dz; kp.handle_left[1] += dz; kp.handle_right[1] += dz
        fc.update()
    if not fcs:
        pump.location.z += dz
    if 'ghost_turbopump_envelope' in sc.objects:
        sc.objects['ghost_turbopump_envelope'].location.z += dz
    stand = [o for o in sc.objects if o.name.startswith(('door_stand', 'ghost_door_stand'))]
    for o in stand:
        o.animation_data_clear(); o.hide_render = True; o.hide_viewport = True
    door = sc.objects['front_door']
    dact = door.animation_data.action if door.animation_data else None
    moves = []
    for fc in (dact.fcurves if dact else []):
        if fc.data_path != 'location':
            continue
        kps = sorted(fc.keyframe_points, key=lambda k: k.co[0])
        moves += [(a.co[0], b.co[0]) for a, b in zip(kps, kps[1:]) if abs(a.co[1] - b.co[1]) > 1e-6]
    moves = sorted(set(moves))
    for name in ('door_guide_pin_pos', 'door_guide_pin_neg', 'ghost_door_guide_pin_pos', 'ghost_door_guide_pin_neg'):
        if name not in sc.objects:
            continue
        o = sc.objects[name]
        act = o.animation_data.action if o.animation_data else None
        if act:
            for fc in [f for f in act.fcurves if f.data_path == 'hide_render']:
                act.fcurves.remove(fc)
        if name.startswith('ghost_'):
            o.hide_render = True
            continue
        o.hide_render = True; o.keyframe_insert('hide_render', frame=0)
        for f0, f1 in moves:
            o.hide_render = False; o.keyframe_insert('hide_render', frame=int(round(f0)))
            o.hide_render = True; o.keyframe_insert('hide_render', frame=int(round(f1 + 0.2 * fps)))
        for fc in o.animation_data.action.fcurves:
            if fc.data_path == 'hide_render':
                for kp in fc.keyframe_points:
                    kp.interpolation = 'CONSTANT'
    print('FILM_OVERRIDES door stand hidden: %d objects; guide pins shown during door moves (frames): %s'
          % (len([o for o in stand if not o.name.startswith('ghost_')]), [(round(a), round(b + 0.2 * fps)) for a, b in moves]))
    sc.frame_set(1 + fps * 95); bpy.context.view_layer.update()
    top, bottom = _zrange(pump)[1], _zrange(flange)[0]
    print('FILM_OVERRIDES pump on P5: dz %.4f m, pump top %.4f, P5 flange bottom %.4f, gap %.2f mm' % (dz, top, bottom, (bottom - top) * 1000))
    assert abs(bottom - top) < 0.001, (top, bottom)
    import film_fittings                                             # real fluid fittings on rear plate D (film only)
    sc.frame_set(1 + fps * 95); bpy.context.view_layer.update()
    film_fittings.build(sc)
    import film_look                                                 # surface finish and render quality (film only)
    film_look.apply(sc)
    sc.frame_set(frame, subframe=sub); bpy.context.view_layer.update()
    return dz
