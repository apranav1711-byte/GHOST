# 03 · Camera, spatial alignment and feedback

[Home](../README.md) / [Lesson contract](04-lesson.md) / [Kit and 3D](05-lab.md)

## One app, two roles

```text
Rear camera
  +--- Preview -----------------------------> PreviewView
  +--- Latest analysis frame
         | pixels, monotonic time, crop, rotation, session
         +--- board tags -> mat fit -> validity
         +--- piece tags -> poses in mat millimetres
         +--- hand model -> trace in mat coordinates (Teach only)
                         |
                  immutable observation
                     /             \
              Teach recorder       Learn checker <--- validated lesson
                 |                       |
              review -> save       playback clock and feedback
                       |                 |
               local file transfer       +--> projected overlay on preview
```

The lesson travels between phones. A camera matrix does not. Both phones estimate the same physical coordinate system independently. The target comes from the teacher's observed endpoint. The learner's observed pose decides whether that target has been reached.

## Camera loop

- Use rear main camera, 1x lens, fixed landscape UI for the demo and a common CameraX ViewPort for preview and analysis. Request a 1280 x 720 class stream, inspect actual resolution and crop. Avoid digital zoom and lens changes. Reacquire on any camera/configuration change.
- Bind preview and ImageAnalysis to the foreground lifecycle. Keep only the latest frame. A single analysis executor owns detector state. Begin with one synchronous MediaPipe VIDEO call per selected teach frame and strictly increasing millisecond timestamps derived from the camera clock. Do not feed duplicate rounded timestamps.
- Start with upright, unmirrored pixels for both detectors. Respect row and pixel strides. Make grayscale for markers, RGB-compatible input for the model. If downsampling or letterboxing, undo it before fusion. Cache buffers by dimensions. Release frame and temporary native resources on every path, including errors. Clear analyser and close model on teardown.
- Emit a timestamped value snapshot with session generation and transform revision. Draw on the UI thread using the latest valid revision. Use a monotonic arrival clock for expiry rather than assuming clock origins match. Reject old generation, out-of-order and delayed snapshots. Keep camera frames out of saved state.
- In Learn, use saved skeletons for playback and live markers for assessment. Disable live hand inference unless a measured need emerges. A hidden part is unknown even if another sensor detects a hand.

## Transform convention

| Frame | Definition |
| --- | --- |
| B | Unrotated analysis buffer pixels including negotiated crop metadata |
| U | Upright unmirrored image pixels, origin top left, x right and y down |
| M | Printed mat, origin top left of the full page, x right and y down in millimetres |
| V | Preview overlay pixels, including actual view offset, rotation, crop and scaling |

Let H map M to U. Fit it from identified marker corners, never from a guessed rectangle around all dark pixels. Let T map U to V. If CameraX provides B to V, compose it with the inverse of B to U. Map the crop and rotation exactly once. Test known image corners and centre after layout. Never map the whole analysis bitmap to the screen by width ratio alone.

- **Teach** — For each visible point in U, multiply its homogeneous vector by inverse H and divide by the third component to get an M position. Reject nonfinite results, near-zero divisors and degenerate fits.
- **Learn** — Map each saved M point through the current H, normalise, then T. Recompute when the camera moves, even if playback is paused. A new physical viewpoint should move the overlay on screen while its mat position stays fixed.
- **Piece pose** — Map all four decoded tag corners to M. Average in M to get centre. Use the vector from the tag's canonical top left to top right for clockwise degrees in y-down coordinates. Preserve the decoded tag orientation. Average angles circularly and compare using the shortest signed turn.
- **Hand trace** — Convert 21 normalised image landmarks back into U, then approximate their projection onto M. Store only visible samples for one hand. Display with translucent bones and joints. The hand sits above the paper, so this projection has parallax. Its appearance is instructional. It never determines piece position. The model's hand-relative coordinates are not table depth.

## Tracking gate

These starting thresholds are engineering hypotheses at the requested resolution. Scale pixel thresholds with analysis width, validate against independent marks and freeze before the scored test.

1. Detect DICT_4X4_50 tags. Require all four unique board IDs, correct layout winding, consistent decoded corners and board polygon area at least 20% of the image. Reject duplicate known IDs, mirrored frames and a shortest visible marker edge below 24 px at 1280 width. Unknown tags cannot vote.
2. Fit H with robust outlier rejection from the 16 corner pairs. Start with a 3 px inlier threshold. Require at least 12 inliers with at least two per marker and inlier RMS at most 2.5 px. Reject a non-convex or folded projection. Check independent crosshair error separately.
3. Enter locked state after five consecutive valid observations. On an invalid frame hide world-anchored graphics immediately, stop playback, clear dwell and show the missing requirement. A watchdog does the same after 250 ms without a valid fresh result. Reacquire for five frames and ask to resume. Never reuse the last transform to pass a check.
4. Filter only small marker jitter. If there is a large motion or pose jump, reset the filter and reacquire. Use current raw geometry for assessment so smoothing cannot turn drift into success. Test alignment while moving as well as when still.

## Capture, replay and correction

**Capture.** Wait for all three pieces visible and stationary. Instructor taps the part name to arm a step. Store a stable start pose, sample hand movement and wait for the instructor's Finish action with the hand clear. Use the last stable window after placement. Accept exactly one changed piece. Reject a move below 20 mm unless rotation alone changed by at least 30 degrees. Verify the other two stayed at their starts. A missing board anchor invalidates that take. A temporarily covered moving part is normal between checkpoints.

**Replay.** Render the recorded trace in its own timebase, support pause, replay and slower playback. Interpolate only short valid gaps per the contract. If the hand is absent, hide it and keep the saved target visible. Draw the destination outline using the part dimensions and angle. Do not animate a made-up grip or claim an unseen path.

**Check.** Enter Try only on learner action. Require all known pieces visible. First detect disturbed previous placements or early moves of future pieces. Then compare the selected ID's centre to its target and test the orientation. For example, 359 degrees versus 1 degree is a 2 degree error. Show one actionable cue and a target outline. No colour-only grading.

**Commit.** Require centre error at most 8 mm and angle error at most 12 degrees for every expected piece for a continuous 500 ms with at least five fresh observations and no gap over 200 ms. A bad sample resets the timer. Require marker stability within 3 mm and 5 degrees over the dwell window. On Next, revalidate before committing. At the final check verify the complete state. Backtracking requires a fresh check.

## Performance policy

Target smooth preview, at least 10 valid board updates per second when unobstructed and 8 hand samples per second during the visible movement. Profile each stage separately. If over budget, remove debug drawing, reuse buffers, reduce hand sampling or input size, then retest. Keep tag resolution and the loss watchdog. Try a hardware delegate only after measuring a CPU baseline, checking thread affinity and confirming native support. Never raise tolerances just to hide latency.

The [verification plan](06-validation.md) defines the measured gates. The optional [two-view experiment](05-lab.md) is independent of this planar path.
