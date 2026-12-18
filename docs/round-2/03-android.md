# 3 · Android implementation and interaction

> Earlier hand and bridge baseline. Use the [interactive video plan](../../ROUND_2_PLAN.md) and guides 7–9 for current priorities and acceptance tests.

[Plan](../../ROUND_2_PLAN.md) · [Lesson fields](02-backend.md) · [Proof](04-proof.md)

## Start with the existing project

Keep one application and select a role at runtime. Camera A leads, camera B joins and either phone can learn after download. Keep the diagnostic screen available under setup until the full camera flow is stable. The paths below are proposed responsibilities, not pre-existing modules.

| Existing file | Reuse | Change to plan |
| --- | --- | --- |
| [MainActivity](../../app/src/main/java/com/threesix/ghost/MainActivity.kt) | Lifecycle binding, serial analyzer, stale frame handling and preview overlay | Separate the lab from navigation. Share camera resources only with the visible screen. Replace temporary reference with the current recorded checkpoint |
| [BoardReader](../../app/src/main/java/com/threesix/ghost/BoardReader.kt) | Calibrated page dimensions, four anchors, tag IDs, robust plane fit | Keep raw analysis pixels and view transforms distinct. Surface useful tracking failures. Verify actual mat-to-display alignment |
| [Placement](../../app/src/main/java/com/threesix/ghost/Placement.kt) | Pose arithmetic, shortest turn, stability and dwell checks | Add full footprint validation at import. Add step-aware explanations and verify the whole layout before advance |
| [Gradle module](../../app/build.gradle.kts) and [manifest](../../app/src/main/AndroidManifest.xml) | Kotlin, CameraX and OpenCV | Add video capture and network permission. Keep camera optional for viewing lessons. Isolate localhost transport policy in a development variant |

## Work in this order

1. **Lesson and storage.** Create pure Kotlin lesson records, strict reader, expected-layout reducer, sample lookup, playback clock and local repository. Add typed error messages and import, export and delete. Keep a labelled synthetic developer fixture until measured output arrives. Exclude it from the judged demo. Test all coordinate examples and corrupt imports first.
2. **3D view on real Android.** Set up a depth buffer and perspective camera looking at the mat centre. Draw the mat, origin arrow, four fiducials and measured part outlines. Use simple coloured boxes for the pieces, with a distinct top arrow and A, B or deck label. Draw recorded joints as points or small spheres, links as line segments or narrow cylinders and a short fading index-tip trail. Build geometry once and update positions per frame. Render opaque objects before translucent overlays. Distinguish the current piece, dashed destination and unknown observations.
3. **Playback.** Drive the scene from a monotonic clock anchored to playhead time and speed. Seek by binary search in actual timestamps. Interpolate for display only between consecutive valid samples within 100 ms. Use the shortest arc for headings, including 359° to 1°. Never bridge a missing sample, infer a hidden piece or animate gaps in key-pose mode. Pause at each end pose. Playback never marks a placement correct.
4. **Capture.** Add distinct camera profiles for A and B. Bind Preview plus VideoCapture for recording. Test Preview plus ImageAnalysis separately for setup and checking. Avoid relying on three simultaneous use cases. A changed stream configuration may change crop. Verify calibration against the encoded clip. Record silently to app-private files and display role, elapsed time, remaining space and successful finalization. Handle interrupted capture with a retake. Offer an import flow for two supported files with matching profiles.
5. **Session and transfer.** Implement create, join, role confirmation, manual upload consent, progress by bytes, status polling, error recovery and lesson download per [contract](02-backend.md). Keep network and parsing work off the UI thread. Persist the transfer ID and local file references. Reconcile with server status on reopen. Never restart a take or upload silently after cancellation.
6. **Review.** Let A compare both frames at each suggested boundary, see which piece changed and replay the resulting 3D step. Highlight low coverage and missing time spans. Allow selection of alternate measured holds and a short instruction. Show quality rejection with a retake action. Require explicit approval. On B, compare the short lesson ID, revision and three steps before opening.
7. **Learn and check.** Reset the mat to the recorded starting arrangement. Offer Watch only without camera access and Guided practice with permission. In Guided practice verify all starting parts, show one 3D step, then switch to the learner's camera. Overlay the destination and turn cue. Stop the camera when returning to full 3D. Carry the playhead and attempt forward.
8. **Persistence and polish.** Restore the last approved local lesson, selected step and paused time after recreation. Invalidate stale camera evidence and recheck the layout. Add readable labels, 48 dp touch areas and high contrast. Use arrows and text alongside colour. Test long instructions, denied permissions, slow network, airplane mode, small displays, back navigation and process death.

## What the learner should see

| Screen | Primary action | Details that matter |
| --- | --- | --- |
| Home | Teach or Learn | Downloaded lessons, kit instructions, measured demo, storage controls |
| Lesson overview | Watch or practise | Goal, required pieces, number of steps, demonstration type and finished arrangement |
| 3D step | Play or pause | Current instruction, step counter, seek bar, 0.25×, 0.5× and 1×, repeat, previous and next for watch mode |
| Orbit | One-finger drag, pinch zoom, two-finger pan | Rotate around the workspace independently of time. Clamp pitch above the table, bound distance and pan, offer Top, Side, Opposite and Reset. Preserve the playhead during gestures |
| Camera | Check my placement | Dashed goal, solid observed outline, part label and one correction at a time. Replay if needed |
| End | Review or repeat | Show verified checkpoints, correction episodes and time. Label watch-only completion as viewed |

Use the top view to establish the layout and a shallow side view to reveal height. A time scrub must update hand and parts together. A missing hand fades out and shows “Hand out of view”. A missing part leaves its last confirmed outline marked as such. Resolve opaque labels in screen space to avoid mirrored or unreadable text. Rebuild graphics resources on context loss. Stop continuous rendering while paused unless the user moves the camera or seeks. If native GL setup exceeds its budget, use the same world vertices with a perspective view matrix, near-plane clipping and depth-sorted Canvas primitives. Retain orbit, zoom and side-view height. Test overlap explicitly.

## Live checking is a separate camera mode

Map the target's four mat corners through Board.screen to image pixels, then through the exact CameraX image-to-preview transform. Account for rotation, crop, aspect fit and letterboxing once. Recompute when layout changes. Verify against page three from both sides. A raised hand requires a calibrated learner pose and full projection. Do not use the plane transform on raised joints. If time permits, project just the tabletop part path and contact markers from the recorded lesson as a flat ghost overlay.

For step k, rebuild the expected layout from initialPoses and the accepted ends through k. Always check all three parts. If the wrong piece enters the destination, identify it before giving movement hints. Check prior placements and untouched pieces, then distance and shortest angular correction. Use a curved arrow in mat coordinates transformed to the current view. For 180° either direction is acceptable.

Current checker defaults are 8 mm and 12° inclusive. At least five observations spanning 500 ms must remain within 3 mm and 5° of stability, with no gaps over 200 ms. Clear the window on invalid frames. Require a fresh frame under 200 ms old and the same session generation at the actual Next tap, even after a previous match. If a part moved while switching screens, prompt restoration. On missing corner, stale camera or covered code, hide stale overlays and show a recovery cue. Practice time alone never unlocks Next. Show completion only after a final simultaneous check of the three poses.

## Handoff between developers

For the first hardware trial, ensure the CameraX recorder or equivalent file picker is available before profiling. Stock-camera clips are useful for an early geometry trial only with their own calibration. A move to CameraX requires rechecking the encoded geometry and repeating affected tests. The one-step draft opens only in developer review, separate from the strict three-step learner import.

The Android developer owns capture, session UI, reader, playback and live checks. The backend developer owns calibration, time alignment, reconstruction, step extraction and API. Agree on one valid file and rejection examples before parallel work. The first integration point is a real one-step draft from disk. The second is a fresh three-step session over USB. The final proof changes the recorded order and tests the opposite side of the desk.
