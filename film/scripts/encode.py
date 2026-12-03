"""Encode a numbered PNG sequence (+ optional audio) to H.264 MP4 with the Blender sequencer (presentation only).
  blender -b --factory-startup -P encode.py -- --src <dir> --prefix i --first 1 --last 396 [--step 3] [--fps 8]
      --out <mp4> [--audio <wav>] [--crf MEDIUM] [--over <dir> ...]
Paths are relative to the project root. With --step k the frames first, first+k, ... are played at --fps (low-fps preview).
Each --over folder replaces the --src frame of the same name where it has one (first --over wins): a segment preview inside the full film.
--over <dir>@<first>-<last> limits that folder to those frame numbers.
"""
import os
import sys

import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
a = sys.argv[sys.argv.index('--') + 1:]


def arg(name, default=None):
    return a[a.index(name) + 1] if name in a else default


src = os.path.join(ROOT, arg('--src')); out = os.path.join(ROOT, arg('--out')); pre = arg('--prefix', 'i')
nums = list(range(int(arg('--first', 1)), int(arg('--last')) + 1, int(arg('--step', 1))))
files = [f'{pre}{f:04d}.png' for f in nums]
overs = []
for i, x in enumerate(a):
    if x == '--over':
        d, _, rng = a[i + 1].partition('@')
        lo, hi = (int(v) for v in rng.split('-')) if rng else (0, 10 ** 9)
        overs.append((os.path.join(ROOT, d), lo, hi))
dirs = [next((d for d, lo, hi in overs if lo <= n <= hi and os.path.exists(os.path.join(d, f))), src) for n, f in zip(nums, files)]
missing = [f for f, d in zip(files, dirs) if not os.path.exists(os.path.join(d, f))]
assert not missing, f'{len(missing)} frames missing in {src}, first {missing[:3]}'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bpy.context.preferences.filepaths.temporary_directory = os.path.join(ROOT, 'work', 'chamber_dark2')
sc.render.fps = int(arg('--fps', 24)); sc.frame_start, sc.frame_end = 1, len(files)
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, int(arg('--pct', 100))
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'   # frames are already display-referred
se = sc.sequence_editor_create()
strips = se.strips if hasattr(se, 'strips') else se.sequences
k = 0
while k < len(files):                                            # one image strip per run of frames from the same folder
    j = k
    while j + 1 < len(files) and dirs[j + 1] == dirs[k]:
        j += 1
    st = strips.new_image(f'picture{k}', os.path.join(dirs[k], files[k]), 1, k + 1)
    for f in files[k + 1:j + 1]:
        st.elements.append(f)
    print('RUN', k + 1, j + 1, dirs[k])
    k = j + 1
if arg('--audio'):
    strips.new_sound('audio', os.path.join(ROOT, arg('--audio')), 2, 1)
r = sc.render
r.image_settings.file_format = 'FFMPEG'; r.ffmpeg.format = 'MPEG4'; r.ffmpeg.codec = 'H264'
r.ffmpeg.constant_rate_factor = arg('--crf', 'MEDIUM'); r.ffmpeg.ffmpeg_preset = 'GOOD'; r.ffmpeg.gopsize = 12
r.ffmpeg.audio_codec = 'AAC' if arg('--audio') else 'NONE'; r.ffmpeg.audio_bitrate = 192; r.ffmpeg.audio_mixrate = int(arg('--mixrate', 48000))
if arg('--kbps'):                                                # size-limited copy (e.g. for WeChat): fixed video bitrate instead of CRF
    k = int(arg('--kbps')); r.ffmpeg.constant_rate_factor = 'NONE'; r.ffmpeg.video_bitrate = k
    r.ffmpeg.minrate = 0; r.ffmpeg.maxrate = round(k * 1.5); r.ffmpeg.buffersize = 2 * k; r.ffmpeg.audio_bitrate = 128
os.makedirs(os.path.dirname(out), exist_ok=True); r.filepath = out
bpy.ops.render.render(animation=True)
print('VIDEO', out, os.path.getsize(out), 'bytes', len(files), 'frames')
