# High Vacuum Chamber

Open hardware design of a stainless-steel high-vacuum test chamber for electric propulsion research: small electric thrusters running on argon.

<p align="center">
  <img src="images/render_front.png" width="49%" alt="Chamber, front view">
  <img src="images/render_rear.png" width="49%" alt="Chamber, rear view">
</p>

## Video

https://github.com/user-attachments/assets/dd3b6aa4-9749-4171-a8e1-b9591046bed1

A showcase animation of the chamber (720p above; full 1080p file: [media/high_vacuum_chamber_showcase.mp4](media/high_vacuum_chamber_showcase.mp4)). It was made from an earlier design revision, so some ports and details differ from the R12 CAD below.

## Contents

| Path | What it is |
| --- | --- |
| `cad/high_vacuum_chamber_R12.step.xz` | Full chamber assembly, revision R12, as one STEP AP214 file in millimetres (about 390 MB unpacked; open the .xz with 7-Zip, `xz -d` or `tar -xf`) |
| `drawings/` | Part drawings (PDF): geometry, overall dimensions, hole callouts and machining notes |
| `images/` | Renders and annotated design figures used in this README |
| `media/high_vacuum_chamber_showcase.mp4` | Showcase video |
| `film/` | Python scripts and tools that made the showcase video (Blender + Pillow), MIT License |
| `LICENSE` | CERN-OHL-P-2.0 |

## Design overview

![Front and rear views with interface callouts](images/overview_callouts.png)

- Cylindrical 304 stainless shell, 600 mm inner diameter, about 1000 mm long, 6 mm wall, standing on two saddles.
- Front and rear doors, each sealed by one FKM O-ring in a face groove and closed with ten M10 through bolts.
- Shell ports: P1 and P4, two ISO-F DN200 ports on top for future cryopumps; P2, an ISO-F DN200 diagnostics plate with two KF40 feedthroughs; P3, a side viewport with 200 mm clear aperture; P5, an ISO-K DN100 turbopump port; K1, K4 and K5, three KF40 service ports.
- Rear door: an electrical cover (EP) with six epoxy-potted KF40 electrode feedthroughs and a fluid cover (FP) for gas, water and sensor lines.
- Front door: a 200 mm clear-aperture viewport (D-W).
- Design pressures: 1 atm external, 20 kPa internal overpressure.

### Sealing faces

The faces that are finish-turned after welding: S1, the main door seal faces on the end rings; S2, the flat seals of the P1, P4, P2, EP and FP flanges; S4, the window seats of P3 and D-W.

![Finish-turned seal faces](images/seal_faces.png)

### Structural check

Linear finite-element result at 1 atm external pressure plus self-weight. The project limit is one third of the 205 MPa minimum yield strength of 304. These results are design screening, not a pressure-vessel certification.

![Peak von Mises stress by location](images/stress_1atm.png)

### Design evolution

The chamber went through about a dozen revisions. Each one removed openings and welded parts that were hard to make or seal.

![Weldment evolution R3 to R9](images/evolution_r3_r9.png)

![R9 against R12](images/r9_vs_r12.png)

![Front door and side window simplification from R9 to R12](images/door_and_window_simplification.png)

## Drawings

All drawings are third-angle projection, in millimetres, generated from the R12 solids. They carry geometry, overall dimensions, hole and thread callouts and the key machining notes; general tolerances and weld symbols are not yet specified.

| No. | Part | Material |
| --- | --- | --- |
| [HVC-R12-02](drawings/HVC-R12-02_end_ring_front.pdf) | Front end ring with main O-ring groove | AISI 304 |
| [HVC-R12-03](drawings/HVC-R12-03_end_ring_rear.pdf) | Rear end ring with main O-ring groove | AISI 304 |
| [HVC-R12-04](drawings/HVC-R12-04_front_door.pdf) | Front door plate | AISI 304 |
| [HVC-R12-05](drawings/HVC-R12-05_rear_door.pdf) | Rear door plate | AISI 304 |
| [HVC-R12-06](drawings/HVC-R12-06_dw_window_seat.pdf) | Front window seat (D-W) | AISI 304 |
| [HVC-R12-07](drawings/HVC-R12-07_p3_window_seat.pdf) | Side window seat (P3) | AISI 304 |
| [HVC-R12-08](drawings/HVC-R12-08_window_retainer.pdf) | Window retainer (P3 and D-W) | AISI 304 |
| [HVC-R12-09](drawings/HVC-R12-09_p2_cover.pdf) | P2 diagnostic plate | AISI 304 |
| [HVC-R12-10](drawings/HVC-R12-10_p1_cover.pdf) | P1 / P4 blank cover | AISI 304 |
| [HVC-R12-11](drawings/HVC-R12-11_ep_cover.pdf) | Rear electrical cover (EP) | AISI 304 |
| [HVC-R12-12](drawings/HVC-R12-12_fp_cover.pdf) | Rear fluid cover (FP) | AISI 304 |
| [HVC-R12-13](drawings/HVC-R12-13_saddle.pdf) | Saddle web | AISI 304 |
| [HVC-R12-14](drawings/HVC-R12-14_saddle_base.pdf) | Saddle base plate | AISI 304 |
| [HVC-R12-15](drawings/HVC-R12-15_saddle_wear_plate.pdf) | Saddle wear plate | AISI 304 |
| [HVC-R12-16](drawings/HVC-R12-16_door_ear.pdf) | Door support ear | AISI 304 |

## Status and limitations

This is a **design-review model, not a released fabrication package**. Weld procedures, general tolerances, window qualification and several load cases are still open. Do not build a pressure-bearing vessel from these files without your own engineering review and leak and pressure testing.

Not included in the CAD:

- Vendor catalogue parts whose geometry came from manufacturers' downloadable CAD files: Pfeiffer Vacuum 312ZRA200 DN200 centring rings, the 320FAN100-101 DN100 flange, the 320FBL100 blank flange and the 320BKL250 clamps. Obtain these from the manufacturer by part number.
- Parts hidden in the design-review state: the epoxy-potted electrode cartridges and the external power lugs and cables.
- Internal equipment (thruster, probes, target).

## License

Copyright 2026 Ryan Zhao.

This source describes Open Hardware and is licensed under the CERN-OHL-P v2. You may redistribute and modify this documentation and make products using it under the terms of the CERN-OHL-P v2 (https://cern.ch/cern-ohl). This documentation is distributed WITHOUT ANY EXPRESS OR IMPLIED WARRANTY, INCLUDING OF MERCHANTABILITY, SATISFACTORY QUALITY AND FITNESS FOR A PARTICULAR PURPOSE. Please see the CERN-OHL-P v2 for applicable conditions.

