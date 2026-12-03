"""Extract the firing shots A/B/C of inputs/testing.mp4 at the source rate (30 fps) for the film-5 footage cuts.
  blender -b --factory-startup -P extract_fire.py
Writes work/chamber_process/intro/src_fire/s<source frame>.jpg (source frame n shows source time (n - 1) / 30 s)."""
import os
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
OUT = os.path.join(ROOT, 'work', 'chamber_process', 'intro', 'src_fire')
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
sc.sequence_editor_create()
ed = sc.sequence_editor
s = (ed.strips if hasattr(ed, 'strips') else ed.sequences).new_movie('m', os.path.join(ROOT, 'inputs', 'testing.mp4'), 1, 1)
sc.render.fps = 30; sc.frame_start = 1; sc.frame_end = s.frame_final_duration
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, 100
sc.render.use_sequencer = True
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 95
n = 0
for a, b in ((46.5, 50.0), (56.5, 61.5), (69.5, 73.5)):          # B, A (to 61.5 s: A runs 20.97-24.55 s in film 5), C windows
    for f in range(1 + int(a * 30), 2 + int(b * 30)):
        path = os.path.join(OUT, 's%05d.jpg' % f)
        if not os.path.exists(path):
            sc.frame_set(f); sc.render.filepath = path; bpy.ops.render.render(write_still=True); n += 1
print('FIRE frames written', n)

