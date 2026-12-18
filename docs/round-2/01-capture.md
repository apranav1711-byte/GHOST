# 1 · From two recordings to one lesson

> Earlier hand and bridge baseline. Use the [interactive video plan](../../ROUND_2_PLAN.md) and guides 7–9 for current priorities and acceptance tests.

[Plan](../../ROUND_2_PLAN.md) · [Backend contract](02-backend.md) · [Checks](04-proof.md)

## 1. Prepare the workbench

1. Print the [three-page kit](../../lab/GHOST-Print-Kit.pdf) at actual size on matte paper. Check the 100 mm line within 1 mm. Tape the mat flat and cut three thin pieces. Use [kit dimensions](../05-lab.md), dictionary DICT_4X4_50, corners 0–3, supports 10 and 11, deck 12. Keep quiet zones intact. Use a narrow paper tab outside each printed code if necessary to slide it without hiding the tag.
2. Prepare two stable supports, diffuse light, USB data cables, ruler, flat checkerboard with 9 × 6 inner corners at measured 20 mm pitch and measured spacers. Use a high-contrast point on a small rigid reference at 0, 40 and 80 mm. Measure actual heights. The checkerboard, spacers and sync patch are extra setup items beyond the PDF.
3. Fix A near overhead, B oblique, initially about 40° between optical axes. Place B toward the side where the wrist hides least. Aim both at the centre. Check the entire mat and the volume 100 mm above it. Inspect actual angles between viewing rays later. Keep all four anchor codes visible and fill enough of each image that even the most distant tag decodes reliably.
4. Put a small matte black/white flip card just outside the mat in both frames. Mark its two image regions once on the setup stills. Avoid glare, hands across the patch and movement of the desk. No audio needed.
5. Use fixed rear 1× lenses, landscape, SDR, no digital zoom. Request HD around 30 fps first. Record actual resolution, camera, orientation, stabilization and focus behaviour. Disable dynamic stabilization and lens switching where supported. Use the same recording path and settings for calibration and takes. Reject wandering crop or focus changes that shift the board. If tags are too small, improve framing or recalibrate in FHD.

## 2. Calibrate both views

**Intrinsic calibration** establishes how a camera maps rays to pixels. For each device record the checkerboard separately in video mode at a similar focus distance. Cover corners, centre and different tilts. Extract 15–25 sharp, distinct views and reserve at least five more for independent checks. Use measured grid coordinates, findChessboardCornersSB or refined corners, then calibrateCamera. Inspect per-view errors and residuals around the edges. Evaluate held-out frames with fixed intrinsics and a new pose fit. Aim for ≤1 px RMS at 720p. If poor, inspect print scale, blur, crops and sample diversity before redoing it.

Store a profile ID and hash over camera settings, decoded pixel dimensions, fixed rotation convention, K, distortion coefficients, grid dimensions, measured pitch and calibration revision. Link roles to profiles explicitly. Reuse only under the same configuration. A different mount requires fresh extrinsics even when the intrinsics remain valid.

**Extrinsic calibration** locates both cameras in the same workspace. Detect all sixteen corners of the four board tags in several clean frames. Assign object corners in canonical marker order. Solve planar PnP using both IPPE candidates, refine the best fit and validate camera-above-plane, positive camera depths, orientation, reprojection and independent raised point. Resolve ambiguity with the raised point or reframe. Hold out the nine crosshairs on the diagnostic sheet from fitting. Check scale and mirror direction. Use the actual teaching mat again for final poses.

Keep the following conventions across Python, Kotlin and rendering.

| Space | Meaning |
| --- | --- |
| Image | Decoded pixels, top left origin, right and down positive. Apply orientation metadata once in the same way for calibration and lesson videos. Preserve the inverse of any model crop or resize |
| Mat | mm from page top left, x right, y down, heading clockwise from canonical tag orientation. Matches the existing checker |
| World | Right-handed mm, origin bottom left. X = x, Y = 210 − y, Z up, positive yaw counterclockwise. An on-mat heading α renders at −α |
| Camera | OpenCV X right, Y down, Z forward. Camera point = R times world point plus t. Centre = −R transpose times t. Use the same mm units |

Check anchor residuals throughout capture against fixed poses. Start with 3 px at HD over three frames for movement detection. Require clean anchors around each step. Reject an unexplained jump, zoom or sustained loss. A hidden corner breaks validity until the same pose is verified again. Re-estimate after moving a mount and retake affected action. Never map a raised finger into 3D with a plane homography.

## 3. Record a repeatable paired take

1. Create a session on A. Join B via the same session code with its own role. Confirm A/B preview labels and show both ready. Countdown is a convenience. Local camera start times may differ.
2. Start both recorders independently. Wait until both indicate recording. Flip the card black to white, hold and return to black. Keep each state visible for about half a second. Show the initial layout with hands clear for one second.
3. Demonstrate one step over about 2–3 seconds. Approach with one open hand, touch the edge, slide a part without lifting it, release and raise the finger visibly. Keep the rest still. Hold clear for one second. Repeat for the other support and the deck. Include a middle flash during a stationary break after step one. Keep synchronization gestures outside the work area.
4. Show the final state for one second and flash again. Stop both after the last black interval. Target 15–22 seconds, cap 30 seconds per clip. Wait for successful CameraX Finalize and validate actual playable files before upload.
5. Let the instructor inspect both clips and explicitly send them for processing. For early experiments use the same workflow with manual file selection. Record a second take changing the first support and orientation. Reset both layouts between trials.

## 4. Decode and align time

For the one-step engineering trial, place the middle timing event between the approach and a deliberate stationary pause, with a helper operating the card from outside the working area. Leave the camera mounts untouched. For all takes, include black intervals before the first and after the last flash. A flat sliding cover revealing a white square at a fixed location is preferable to a rotating card whose brightness might change at different times from the two views.

- Probe both containers first. Verify profile and display matrix, unique roles, usable PTS, overlap, resolution, duration and patch visibility. Decode in presentation order. Use frame PTS multiplied by its time base in microseconds. Keep original times. Never join by frame number or network receipt.
- Sample the patch luminance at full frame rate. Estimate black/white levels from robust low/high percentiles. Detect three distinct rising edges with hysteresis and minimum holds. Keep falling edges as cross-checks. Exclude the patch movements from lesson windows.
- Map A time to B time. Slope equals the B last-minus-first interval divided by A's equivalent interval. Offset equals first B time minus slope times first A time. Test the unused middle rising edge and falling edges against that map. Require positive scale, sensible overlap and residuals within one HD 30 fps frame, approximately 33 ms. If drift exceeds 0.5%, inspect missed cues and variable rates manually before accepting.
- Match each A frame to the nearest B timestamp in mapped time, with monotonically increasing distinct pairs. Target ≤17 ms, discard above 33 ms, count gaps. A perfect timestamp match alone cannot prove simultaneous exposure. At 300 mm/s, 33 ms represents roughly 10 mm of motion. Use slow movements and test the moving reference in [the proof plan](04-proof.md).
- If detection fails, display side-by-side contact sheets and let the instructor select three corresponding events. Recompute and validate independently. If the evidence remains weak, use paired stationary holds only and label them as key poses or retake. Never create a continuous stereo label by joining unrelated poses.

## 5. Recover movement

1. Stream frames through a separate Hand Landmarker VIDEO instance per view with strictly increasing time in ms. Convert to RGB and retain full precision image points for all 21 landmark indices. Start with detection of up to two hands to detect ambiguity. Require one in the work area per view during measured samples. Discard ambiguous frames. Handedness is diagnostic only.
2. Map matched landmarks back to calibrated pixels. Check epipolar consistency and motion continuity. For each matched index undistort to normalized coordinates. Use triangulatePoints with [R | t] for each camera. Divide XYZ by the homogeneous fourth component only if finite and safely nonzero. Do not apply K a second time. MediaPipe model-relative depth is excluded from measured bench geometry.
3. Reject negative camera depth, ray angles below 10°, implausible positions or reprojection error over 3 px in either original HD image using projectPoints with distortion. Scale pixel thresholds with resolution. Check finger order, jumps and bone length against robust within-take medians. Begin by flagging deviations above 30% for review. Two views offer little redundancy when both predictions are wrong.
4. Retain raw validity masks and residuals. For display only use a short centred three-sample median within valid runs and compare against raw paths. Avoid smoothing over contact, sudden rotation or missing points. Render bones only with both endpoints. Keep confidence summaries based on raw observations.
5. Track pieces separately. Undistort image points and map visible tag corners to the mat plane. Derive centre and heading from the ordered top edge. Require a plausible 24 mm square. Use A as the primary track and compare B at each stationary endpoint. Reject disagreement above 5 mm or 8° until resolved. A visible single-view planar observation may illustrate the path with provenance. No hidden part can certify a checkpoint.

## 6. Turn motion into teaching steps

Find four stable layouts with all three IDs and anchors. Require at least 500 ms and five fresh observations with centre spread ≤3 mm and angular spread ≤5°. Merge identical adjacent holds. Use coordinate medians and circular heading averages. Compare consecutive holds against the 8 mm and 12° tolerances and require one meaningful change, initially ≥20 mm displacement or ≥30° rotation. Review borderline cases. Verify untouched pieces against their last accepted state to avoid accumulating drift.

Select the motion interval between holds with short context on either side. Include the approach and lift. Trim sync gestures, preserve recorded timing and show A/B thumbnails beside a draft playback. Derive instructions from ID, destination and signed turn. For example, “Slide B to the left outline. Turn its arrow toward the bottom edge.” State directions relative to the mat. Use a short teacher note for purpose. Confirm the actual bridge layout, not just three arbitrary movements.

If holds are ambiguous, offer selection of four recorded stable windows. Recompute validation from frames. Retain the last visible hand lift after the tag stops moving by letting the instructor extend the motion window into a hold. Reject any extension into another move. Do not let an edit inject a destination. Retake the short pair on conflicting evidence, two moving parts or bad hand coverage. Approval freezes the version. A new take generates a fresh draft. A changed earlier boundary invalidates all dependent steps.
