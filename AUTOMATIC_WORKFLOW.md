# Ghost automatic uploads

## Try it

Run `python processor/lesson_server.py`, then open http://localhost:8188/app/.
In Professional, create a lesson and leave Processing on **Automatic Â· three videos**.
Select the three original recordings and press **Send to laptop**. No profiles or
flash timestamps are requested. The lesson screen reports each processing stage.
When ready, preview the replay, publish it and copy the lesson link.

Use **A moving tutorial** for three fixed phones recording the same action.
Keep audio in all three originals: this implementation uses shared sound to find
their timing offsets. The phones need overlapping footage, not identical start
times. It does not yet implement visual-only synchronization. Silence, repeating
tones, different actions and inconsistent audio timing produce an actionable error.

Use **A still scene** for an unchanged table/object recorded from different angles.
This produces one explorable moment, not a moving tutorial. No audio is needed.
The current implementation samples one view from each clip; it does not reconstruct
a whole moving-camera scan from every frame.

Replay options are optional: default up to 10 seconds at 12 samples/second, shortened
to fit the shared interval. Current limits: three portrait, landscape or square videos, up to
90 seconds per input, 440 MB each, up to 30 seconds per replay. Use the rear main
lens, good lighting, sharp focus and substantial overlap. Keep the camera position,
zoom and orientation fixed throughout a moving lesson. No printed targets required.

## Backend

Install `python -m pip install -r processor/requirements-automatic.txt` in the backend
environment. Existing processor dependencies, `tmp/depth-small.onnx` and the
DirectML runtime used by `refine.DepthPrior` are also required. This laptop already
has them. There is no cloud service and no model retraining on each upload.

1. Validate videos and decode audio onto each video's timestamp timeline with PyAV.
2. Match multiple audio windows with normalized correlation. Require agreement
   within 20 ms and reject weak/ambiguous matches. This estimates a constant offset;
   large clock drift is rejected, not corrected.
3. Decode the shared interval, respecting frame timestamps. Store sampled JPEGs in
   a temporary workspace rather than retaining decoded 4K sequences in RAM.
4. Check background feature alignment periodically for camera movement.
5. Use COLMAP SIFT matching, triangulation and bundle adjustment on a simultaneous
   triplet. Estimate SIMPLE_RADIAL intrinsics independently for each camera. Try up
   to three moments. Require all three views, sufficient shared 3D tracks, low
   reprojection errors and plausible lens estimates.
6. Undistort into a common image coordinate system, run Depth Anything V2 on the
   laptop GPU, and fit relative depth using multiview correspondences. Reuse Ghost's
   textured replay renderer, temporal stabilization and original-view inspection.
7. Save the replay and `automatic-report.json`, clean temporary media, expose the
   ready state. Publishing remains a separate creator action after preview.

COLMAP's installed Windows wheel runs camera estimation on CPU. Depth inference
uses the GPU; this is not an all-CUDA pipeline. Source uploads are deleted after
success or failure, as in the existing local lesson service. Retry by uploading the
original files again. Existing calibrated processing is preserved under Advanced.

## Accuracy and availability

This is an experimental automatic workflow, not a guarantee of accurate arbitrary
video reconstruction. Three views may not constrain lenses/geometry sufficiently,
especially on plain tables, repeated breadboard holes, shiny components or large
occlusions. A low reprojection error alone does not prove fingertip or hole accuracy.
Depth priors estimate surfaces; hidden geometry is not recovered as measured truth.
Wide-angle orbit can still expose missing areas. No metric measurements are claimed.

Sharing is local Wi-Fi: the laptop must remain running and reachable. Links are not
internet-public. Use the laptop's LAN IP on phones, not localhost. The APK embeds
the same UI; processing continues to run on the laptop.

## Verification

Automated checks cover audio offset direction/gain, unrelated and silent audio,
ambiguous tones, camera movement rejection, upload validation without profiles,
lesson authorization and failure cleanup. Real ZJU multiview frames have also been
processed through automatic camera estimation and GPU depth. End-to-end moving
workflow tests use real video with a deliberately added shared audio test signal;
that is a controlled integration test, not validation of natural phone microphones.
The user's three WhatsApp table recordings were subsequently tested through the
desktop upload UI. Portrait decoding was fixed. Still-scene processing could not
connect all three views reliably; an additional 18-frame affine-feature diagnostic
also left the second clip disconnected. No successful 3D result is claimed for
those recordings. Failed cards now show the backend's reason directly.

References: [COLMAP reconstruction](https://colmap.github.io/tutorial),
[PyCOLMAP](https://colmap.github.io/pycolmap/pycolmap.html).


## Multiple uploads

The automatic picker accepts 3–12 videos, up to 440 MB each and 2 GB combined.
All clips are evaluated for visual overlap. For more than three clips, the backend
tries up to six ranked groups of three; a successful replay reports which uploaded
videos were used. This is viewpoint selection, not fusion of all 12 videos.
Weak overlap/alignment can still fail. Moving tutorials require shared audio.
The Android file chooser permits multiple selection. Use the updated APK.
