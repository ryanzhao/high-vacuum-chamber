# Showcase film: scripts and tools

These are the scripts that made the chamber showcase video. The 3D scenes are rendered in [Blender](https://www.blender.org/) (4.5) and driven entirely by Python; text, labels and charts are drawn over the frames with Pillow; Blender's sequencer encodes the final MP4.

The scripts are published as a reference for how the film was built. They are not a turnkey package: they expect the Blender scene, footage, music and logos that are not in this repository (see "Not included").

## How it works

1. **Scene and motion** (`scripts/dark_scene.py`). Opens the chamber scene in Blender and, for each frame, sets the camera on a smooth spline, moves groups of parts (exploded views), shows or hides parts, switches lights and runs simple illustrative particle animations (gas filling the chamber, the turbopump drawing it out, molecules sticking to the cold carbon panels). It writes one PNG per frame, plus a JSON file with the screen position of each labelled part.
2. **2D layers** (`scripts/compose_dark.py` and `seg_*.py`). Draws titles, thin leader-line labels, captions, charts and cards over each frame, using the JSON positions so labels follow their parts. Real test footage is cross-dissolved in at the planned cuts. Each film section lives in its own `seg_*.py` file so it can be edited independently.
3. **Encoding** (`scripts/encode.py`). Joins the frames and the music into an H.264/AAC MP4 with Blender's sequencer. `--over <dir>[@first-last]` replaces a range of frames with frames from another folder, so a re-worked section can be previewed inside the full film.
4. **Timing** (`docs/timeline.json`). Shot boundaries and music beats; every cut and label is placed on the beat grid.

## Tools

- `tools/timing_review.html`: a frame-accurate review page. Put the film next to it as `video.mp4`, scrub to any frame, drag an event marker onto that frame or add a note, and copy the list of changes. That list is the input for the next round of script edits.
- `tools/contact_sheet.py`: puts selected frames on one sheet for a quick visual check.

## Typical commands

```
blender -b <chamber scene>.blend -P scripts/dark_scene.py -- --take b --out r3d --anchors anchors --pct 50 --samples 16 --range 1-1906
python scripts/compose_dark.py 1-1906 --open take --r3d r3d --anchors anchors --dst comp
blender -b --factory-startup -P scripts/encode.py -- --src <frames dir> --prefix f --first 1 --last 1906 --fps 24 --audio <music.wav> --out film.mp4
```

Previews use 50 % resolution and 16 samples; the final film used 100 % and 64 samples at 24 fps.

## Not included

- The Blender scene of the chamber (built from the CAD in `cad/`, with materials and lighting).
- Test footage, the thrust trace, the music and third-party logos.
- Paths inside the scripts are relative to the original working folder (`work/...`, `outputs/...`) and need adjusting for another setup.

The particle and gas animations are illustrative, not flow simulations.

## License

The code in this folder is released under the MIT License (`LICENSE`). The rest of the repository stays under CERN-OHL-P-2.0.

