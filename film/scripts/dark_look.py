"""First-showcase dark look (values from outputs/chamber_showcase/scripts/build_scene.py): dark studio world with a faint blue
horizon band, six area lights, AgX Medium High Contrast, bloom 4.0 / 0.18 / 0.35. apply(scene) returns the light objects."""
import bpy
from mathutils import Vector

PW = dict(key=250, rim=820, fill=28, low=32, top=100, door=110)


def area(sc, name, loc, target, size, power, color=(1, 1, 1), size_y=None):
    d = bpy.data.lights.new(name, 'AREA'); d.energy = power; d.color = color
    d.shape = 'RECTANGLE'; d.size = size; d.size_y = size_y or size
    o = bpy.data.objects.new(name, d); sc.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


def apply(sc, remove=('key_soft', 'top_soft', 'fill_front', 'rim_back'), hide=('cyclorama',)):
    for n in remove:
        if n in sc.objects:
            bpy.data.objects.remove(sc.objects[n])
    for n in hide:
        if n in sc.objects:
            sc.objects[n].animation_data_clear(); sc.objects[n].hide_render = True
    C = Vector((0.5, 0, 0))
    L = dict(key=area(sc, 'key_strip', (0.9, -1.9, 2.2), C, 3.2, PW['key'], (1.0, 0.97, 0.94), 0.55),
             rim=area(sc, 'rim_strip', (0.2, 2.4, 1.3), C, 3.0, PW['rim'], (0.72, 0.84, 1.0), 0.45),
             fill=area(sc, 'fill_soft', (3.2, -1.4, 0.2), C, 2.2, PW['fill'], (0.80, 0.88, 1.0)),
             low=area(sc, 'under_kick', (0.5, -1.2, -1.6), C, 2.4, PW['low'], (0.45, 0.66, 1.0), 0.6),
             top=area(sc, 'top_box', (0.5, 0.2, 2.8), C, 2.0, PW['top'], (1, 1, 1), 1.2),
             door=area(sc, 'door_box', (3.1, -0.9, 1.0), (1.0, 0, 0), 1.8, PW['door'], (0.92, 0.96, 1.0), 1.0))
    w = bpy.data.worlds.new('studio_dark'); sc.world = w; w.use_nodes = True
    N, Ln = w.node_tree.nodes, w.node_tree.links
    bg = next(n for n in N if n.type == 'BACKGROUND')
    tc = N.new('ShaderNodeTexCoord'); sx = N.new('ShaderNodeSeparateXYZ'); Ln.new(tc.outputs['Generated'], sx.inputs[0])
    s = sx.outputs['Z']
    for op, v in (('DIVIDE', 0.20), ('POWER', 2.0), ('MULTIPLY', -1.0), ('EXPONENT', None)):
        m = N.new('ShaderNodeMath'); m.operation = op; Ln.new(s, m.inputs[0])
        if v is not None:
            m.inputs[1].default_value = v
        s = m.outputs[0]
    mx = N.new('ShaderNodeMixRGB'); mx.inputs[1].default_value = (0.002, 0.003, 0.005, 1); mx.inputs[2].default_value = (0.016, 0.026, 0.044, 1)
    Ln.new(s, mx.inputs[0]); Ln.new(mx.outputs[0], bg.inputs['Color']); bg.inputs['Strength'].default_value = 1.0
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    gl = next((n for n in sc.node_tree.nodes if n.type == 'GLARE'), None) if sc.node_tree else None
    if gl:
        for k, v in (('Threshold', 4.0), ('Strength', 0.18), ('Size', 0.35)):
            if k in gl.inputs:
                gl.inputs[k].default_value = v
    return L
