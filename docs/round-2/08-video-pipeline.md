# 8 · Two-camera capture, textured replay and hole identification

[Active plan](../../ROUND_2_PLAN.md) · [Research](07-video-research.md) · [Delivery](09-video-delivery.md)

## 1. Make the smallest decisive recording

Use a stationary, unpowered solderless breadboard with visible row and column labels, one contrasting insulated solid-core jumper, a rigid base, the existing two phones on fixed mounts, laptop, USB cable, ruler, diffuse light and matte printouts. Use the [checkerboard and timing patch](../../lab/GHOST-Stereo.pdf) and four reference codes from the [mat](../../lab/GHOST-Print-Kit.pdf). Keep their original measured locations. The three bridge pieces are unnecessary. An opaque cover over distracting printed dock outlines is acceptable if the anchors stay clear.

**Phone A** looks almost straight down. It must resolve the entry point and neighboring holes. **Phone B** looks obliquely from the side least blocked by the working hand. Begin around 20–30° between viewing directions. Compare against 35–40° on a stationary trial if the hand hides the contact. A wider angle helps see past fingers but complicates dense matching. Choose by measured common coverage, depth quality and whether the second view reveals anything useful. Do not move either phone during a take.

- Start at 1080p, 30 fps, landscape, rear 1×, SDR, H.264 MP4, locked focus and exposure where available. Disable changing crops, electronic stabilization, lens switching and digital zoom. Use diffuse light to limit motion blur, shadows and reflections. Keep original files. Existing action limits are 30 s and 100 MiB per view. Aim for 12–18 s.
- Film the calibration sheet with each camera using the same settings. Follow [the existing procedure](01-capture.md#2-calibrate-both-views). Validate in the actual decoded orientation. Save profile hashes, focal settings, size and video mode. Recalibrate after any change to the image geometry.
- Check the image before recording the demonstration. Measure centre-to-centre spacing in pixels for at least ten neighboring hole pairs around the action. Aim for ≥12 px pitch and a visible hole opening in A. At 1,500 px across a 297 mm mat a measured 2.54 mm pitch spans about 12.8 px. Use the actual pitch of the selected board. If A cannot resolve it, refit the scene or take a close-up of the **unchanged** state after the take. A closer setup using smaller anchor spacing needs its own physical marker definition. Never silently rescale the old kit.
- Measure the board surface height above the mat. Photograph the printed orientation and note the chosen ends before insertion for independent evaluation. Use visibly labelled terminal strips first. Exclude power rails until their physical spacing and gaps are mapped.

### Recording script

| Time, approximate | Recorded action |
| --- | --- |
| 0–2 s | Both record against a black sync patch. Reveal white for half a second and cover. Hold the empty board still and unobstructed |
| 2–6 s | Insert the first end slowly. Release and clear the scene for at least one second |
| 6–8 s | Flash the patch a second time. Keep the board fixed |
| 8–13 s | Insert the second end into a chosen hole, lift away and hold for two seconds. Make one take at E12 and a separate take at E13 or two valid adjacent addresses on the actual board |
| 13–16 s | Flash a third time, cover and stop. Save the original pair before moving anything |
| Optional | Leave the completed assembly untouched. Move one phone in an arc at the same focus, pausing at overlapping views. Capture a close-up from the opposite side and return to a known angle. Label every frame with the final state ID |

The existing processor trims playback at the first and last flashes. All required before and after holds must lie inside that interval. Record a third negative take with the target hidden from both cameras. Keep a separate answer sheet with the true ID for every trial. Do not provide it to the matching algorithm.

## 2. Preserve the real videos and common time

1. Decode both files with PyAV. Apply display rotation once. Preserve source PTS, time base, decoded geometry, actual crop and any pixel transformation. Create a mapping from every selected A frame to B with its original PTS, residual and validity. Maintain one master timeline even when the second view is missing.
2. Reuse three flash events and the affine time fit in [guide 1](01-capture.md#4-decode-and-align-time). Check the middle event and falling edges. Retain exact timing residuals. A global 33 ms bound is a first screen. At 100 mm/s even 17 ms is 1.7 mm, more than half of an illustrative 2.54 mm pitch. Use clear stationary frames for the final hole address.
3. Use corresponding stationary board points to test pose stability. Flag zoom changes, movement and missing anchors. If a camera moves, invalidate that segment until a new fit is independently verified. Preserve watchable source recordings even on pose failure. Do not require detection of a hand to export a clear board.
4. Produce one side-by-side video proxy with matched frames, one timestamp table and native-resolution crops from both original frames at important events. Mismatched B frames get an unavailable indicator. Keep the original pixels for close inspection. Record every scale and crop transform. Never feed a contact classifier a synthesized intermediate image.

## 3. Determine which hole the wire enters

**Use two coordinate systems.** Paper tags provide a common rig frame. The breadboard has a raised surface. If the surface is 9 mm above the paper, a viewing direction 30° from vertical can displace a paper-plane prediction by about 5.2 mm. That is about two pitches on a 2.54 mm example grid. The old paper homography and 8 mm tolerance cannot decide this question.

1. Start from a clear empty frame. Identify the exact board variant, printed A–J orientation and number direction. Record an explicit list of valid addresses. Measure pitch across multiple holes and divide by the number of intervals. Model the centre trench, separate terminal banks and any irregular rail groups explicitly.
2. Undistort each source independently. In each view the instructor identifies at least four widely separated known hole centres per terminal bank, plus extra points for checking. Fit a board-surface homography from real addresses and known local coordinates. Use local dark-opening centres to refine the fit inside small windows. With sufficient points use robust fitting. Show a numbered overlay across the whole bank and require the instructor to check orientation against printed labels.
3. Reserve at least ten distributed holes per bank and view for independent error measurement, including near both ends. Reject a mirrored or one-column offset even with low residuals. Compare continuous positions in board coordinates before rounding. Keep registration errors in fractions of local pitch. Refit after any movement.
4. Find stable before and after frames using board-relative motion, sharpness and hand clearance. Compare registered crops with locally normalized exposure. Propose changed openings and the point where the wire or housing meets the board. Start with one isolated, high-contrast jumper, an instructor-selected region and a manual click on the actual contact when automatic localization is weak. Preserve the before and after crops and time IDs.
5. Do not project the top of a connector or elevated wire bend onto the grid as a contact. Use the visible base. If the contact is obscured, offer the second view or a clearly labelled later frame. A fingertip or a red pixel alone does not establish which socket was used.
6. For each clear view calculate the nearest and next-nearest legal holes in units of local pitch. Require the candidate distance plus a conservative error allowance to be below half a pitch. Require the nearest-to-runner-up margin to exceed twice the allowance. Estimate allowance from held-out registration error, endpoint spread across clear frames and local drift. Use at least five clear observations over 0.5 s. Reject disagreements between clear views. Treat these as proposed heuristics until tested.
7. Show the evidence to the instructor. Distinguish **two-view agreement**, **single-view reviewed**, **teacher annotation**, **conflict** and **unseen**. Separate the algorithm's original suggestion from the instructor's decision. A teacher can correct or enter a note with provenance. An invisible contact remains unverified. Suppress automatic claims if the grid fails validation.
8. For a tapped wire, retain an ID and the reviewed contact at each end. With one wire, use the ordered insertion events. For crossings or repeated colours, require manual association until independently tested. An electrical connection or successful insertion depth cannot be verified by this visual evidence.

**Worked decision** — Suppose the nearest hole is E12 at 0.12 pitch, the runner-up E13 at 0.88, and the error allowance is 0.15. The total 0.27 is below 0.5, and the margin 0.76 exceeds 0.30. With stable two-view agreement, propose E12 for review. A second observation at 0.46 pitch with 0.12 uncertainty crosses the boundary. Show both candidates and request clearer evidence.

## 4. Create a movable view of real surfaces

Start with one paused pair, then a short burst, then the full clip. Preserve the source frames as fallback throughout.

1. Obtain each camera's K, distortion and world-to-camera R and t. Derive R_BA = R_B × transpose(R_A) and t_BA = t_B − R_BA × t_A. Use millimetres consistently. Validate pose with independent points above and on the board.
2. Use stereoRectify and initUndistortRectifyMap. Normalize both inputs to a shared processing canvas and transform intrinsics accordingly. Save rectification rotations, projection matrices, Q, valid pixel regions and maps back to native pixels. Check alignment perpendicular to the baseline using independent matches. Start with median ≤0.5 px and p95 ≤1.5 px at matching resolution. Horizontal stereo solvers need horizontal epipolar lines. For a vertical baseline rotate the matched pair consistently with updated calibration or reposition B.
3. Bound disparities using the expected nearest hand and farthest board depth in rectified coordinates. Account for principal-point offsets and signed direction. Round the OpenCV search width to a multiple of 16. Use StereoSGBM in both directions first. Convert fixed-point disparity to pixels once. Verify signs against a known plane before using Q. Compare RAFT-Stereo only if baseline tests warrant the work.
4. Mask nonoverlap, invalid disparity, left/right disagreement, image borders, low texture and ambiguous repeated patterns. Start with ≤1 px round-trip disparity disagreement at matching resolution. Reject large depth jumps across neighboring samples. Preserve masks per view and per frame. Use temporal filtering only through corresponding visible surfaces with consistent motion. Never average a moving finger into the board.
5. Reproject through Q into the rectified camera frame, undo the rectification rotation, then apply the inverse camera pose to obtain world coordinates. Check positive depths in both views, bounds, reprojected agreement, known distances and the breadboard surface. Use the measured board plane for the static base. Do not silently flatten a wire, hand or inserted component onto it.
6. For each camera, project accepted points back into its colour frame. Draw a depth-tested textured mesh or splats. Break triangles across missing data, occlusion edges and large depth discontinuities. Blend only when two samples represent the same surface, using angle, distance and confidence. At the physical endpoints show captured footage directly. Thin wires can disappear in low-resolution depth. In that region prefer the sharp original view and offer a magnifier.
7. Dragging interpolates a virtual camera between physical centres, with a look-at target near the chosen contact. Begin with five evaluated positions along the arc. Keep the time fixed during a paused drag. Let the same control move during playback once frame budget and stability pass. If support is poor, stop at the last supported angle or return to the nearest recorded view with an explanation.
8. **Hide hand** first offers a synchronized alternate camera with a clear contact. Otherwise show a side-by-side clear earlier or later crop with the time difference. A final-state sweep belongs only to the final state. If both recordings hide the area throughout, report “Hidden in both views”. Never use generated fill as proof.

## 5. Optional full-state inspection

Extract sharp photos from the slow sweep, estimate poses from known markers and register against unchanged reference points. For the first pass show actual indexed photos ordered by viewpoint. Where sufficient overlapping texture exists, evaluate a COLMAP model scaled from known distances. Reject inconsistent sweep frames and any capture where the jumper shifted. A static orbit is available only for captured coverage of that particular state. It cannot show an unobserved phase of the insertion.
