# 05 · Physical setup and the route to 3D

[Home](../README.md) / [Architecture](03-architecture.md) / [Validation](06-validation.md)

## What to prepare

[Printable bench kit](../lab/GHOST-Print-Kit.pdf) · [Diagnostic instructions](../BUILD.md)

Two Android phones, laptop, data cables, charger, two copies of a matte A4 landscape mat, two identical three-piece sets, ruler and flat table. Stable holders are useful. A teammate can hold the learner phone for the first demo. Confirm equipment before assuming dedicated stands. A single kit and one phone can exercise Teach then Learn sequentially. The full transfer test needs both phones.

### Kit specification · bridge-a4-v1

Use the same 297 x 210 mm sheet on both desks. Print at actual size and check a 100 mm reference line to within 1 mm. Use distinct quiet zones around all tags. Dimensions below are design targets in mm. All centres use the top-left page origin. Page top is the instructor's reference up.

| Item | Centre x, y | Outer size | Printed square tag |
| --- | --- | --- | --- |
| Board 0, top left | 22, 22 | Fixed | 26 mm |
| Board 1, top right | 275, 22 | Fixed | 26 mm |
| Board 2, bottom right | 275, 188 | Fixed | 26 mm |
| Board 3, bottom left | 22, 188 | Fixed | 26 mm |
| A, ID 10 | 55, 151 | 36 x 36 | 24 mm |
| B, ID 11 | 242, 151 | 36 x 36 | 24 mm |
| Deck, ID 12 | 148.5, 151 | 116 x 36 | 24 mm |

- Use the same OpenCV DICT_4X4_50 dictionary. Tag size includes the black border. Keep at least 4 mm of white around each printed square. Put letters, directional indicators and colour outside the quiet zones. Use distinguishable arrows on the part edges. Check decoder readability before printing duplicates.
- Centre each part tag, with its canonical top parallel to the part's indicated top. Print all board tags upright. Keep material thin, ideally paper or card under 1 mm. Taller blocks would break the common-plane assumption.
- Draw only dock outlines in the working area of the training mat. The instructor can use a removable guide for the reference positions. Never print the solution or a second copy of a part ID underneath a movable piece.
- Example target centres are (108.5,94), (188.5,94) and (148.5,48). The supports span the width under the deck with a 10 mm vertical clearance. The app records the actual demonstrated poses. A separate test sheet carries nine measured crosshairs at the combinations of x = 65, 148.5, 232 and y = 53, 105, 157. Do not use those marks for fitting.
- Start near overhead with the whole page visible, diffuse light, 1x lens, and no strong shadows. Raise or lower the phone to fit the actual lens. Use the measured area and marker-pixel checks rather than a fixed phone height. Keep the instructor's wrist clear of corners.

## Two uses of the phones

**Main demo.** A records, B learns. Different angles test that the lesson is portable. Move the learner camera around the printed mat while keeping all four corners in view. Missing corners interrupt feedback. Phone B does not require a simultaneous connection to A.

**Optional 3D experiment.** Both phones face the same teaching desk during capture. Once the files are combined, one of those phones becomes the learner device. Do not plan for a third phone. This experiment is allowed only after the planar acceptance tests and a reliable rehearsal.

## From a surface trace to measured 3D

1. Fix both devices. Choose overlapping views roughly 35 to 60 degrees apart with the same hand and all anchors visible. Keep the lens, crop, zoom, focus strategy and resolution unchanged. If stable mounting is unavailable, defer stereo.
2. Calibrate each camera independently with a measured calibration pattern across the field of view. Retain intrinsics and distortion per camera configuration. Reserve separate views for evaluation. Start with a held-out RMS reprojection target under 1 pixel. Recalibrate if configuration changes.
3. Establish common 3D axes for this separate mode. Use x right, y toward the top of the sheet and z above the worktop, origin at page bottom left. Convert v1 coordinates with X = x, Y = 210 - y and Z = 0. Estimate each extrinsic pose from the known board using solvePnP. Reject wrong-facing solutions using positive depth and a known raised reference. Track any mount movement.
4. Start with static key poses rather than a moving hand. Record a shared visible change at the start and end of the take, such as uncovering a sync card. Map device timestamps by offset and drift. Pair nearest samples, reject residual disagreement over 33 ms and exclude rapid motion. If the timing cannot be validated, pair distinct held poses manually and describe them as keyframes.
5. Export timestamped image landmarks and calibrated camera parameters from B. On A match corresponding landmarks of one hand. Undistort to normalised rays, triangulate with matching extrinsic matrices, divide by homogeneous scale and reject points behind either camera, weak ray separation, implausible jumps or reprojection error above 3 pixels in either view. Do not apply intrinsics twice.
6. Re-estimate the learner camera pose from its own calibration and board. Project accepted 3D joints onto the preview with the matching distortion convention. Hide uncertain joints and affected bones. Test parallax by moving the learner camera while a raised pose is paused.
7. **Proof before a 3D claim** — Use known points at 0, 40 and 80 mm height at five independent locations, three repeats each. Target at least 40 of 45 valid reconstructions with median absolute height error at most 10 mm and p95 at most 20 mm on valid samples. Report rejection count. Also compare five held finger poses against visible marked references. Check the projected fingertip against an independently captured third viewpoint of a stationary reference. Good calibration alone does not prove finger accuracy.

If these tests fail, retain the planar demo and describe the depth experiment separately. Never pass synthetic depth, a hand-centred model output or a 3D-looking animation off as metric reconstruction. Full dynamic free-viewpoint hands, hidden surfaces, arbitrary objects and scene reconstruction remain research work.
