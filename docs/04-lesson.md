# 04 · Lesson contract v1

[Home](../README.md) / [Architecture](03-architecture.md) / [Lab](05-lab.md)

**Design specification only.** Both roles use the same reader, validator and geometry library. Freeze this document before the two developers split the implementation. No fixtures or executable schema are included in this planning pack.

## Shared vocabulary

| Record | Required fields and meaning |
| --- | --- |
| Lesson | schemaVersion = 1, random lessonId, revision starting at 1, short title, mode = planar, kitId = bridge-a4-v1, initialPoses, ordered steps |
| Pose | pieceId, xMm, yMm, angleDeg. Centre of the printed tag in mat coordinates. Clockwise orientation in [0,360). Piece outline is centred on the tag. |
| Step | index starting at 1, pieceId, startPose, endPose, durationMs, handSamples and captureQuality. Exactly one active piece. |
| Hand sample | tMs from step start, status = observed or missing. Observed samples contain 21 ordered pairs of projected mat coordinates in MediaPipe landmark order. Missing samples contain no joints. |
| Capture quality | Count of observed samples, longest missing interval in ms, effective sample rate during motion, capture class = traced or target-only. Recompute when importing. |
| Attempt | Local only. Lesson ID and revision, step, elapsedMs, replay count, correction episodes, result and tracking loss count. No person, frames or device identifier. |

Mat and part dimensions, marker dictionary, allowed IDs and tag-to-piece alignment come from the fixed kit definition. Do not accept an external coordinate transform, validation thresholds or an embedded script from a lesson. Board poses, images, microphone data, serial numbers and personal names are never required for replay.

**Timing.** Begin at zero for each step. Require strictly increasing relative millisecond timestamps within the step and a final sample boundary at durationMs. Represent an absent hand explicitly. Linear interpolation is permitted only between adjacent observed samples no more than 150 ms apart, never across a missing entry. Do not interpolate the checker or infer a part moved while hidden. The trace window runs from the first to last observed hand. Require at least five observed poses, at least 8 observed samples/s over that window, at least 500 ms of motion and no internal gap over 500 ms for traced status. Review the visible action, since a high sample rate alone does not prove useful hand capture. Retake a failed trace for the main demo. A target-only step may be reviewed as practice, never counted as a full hand lesson.

## How a recorded lesson determines correctness

- Require three distinct IDs 10, 11, 12. Each moves once in the three-step demo. Capture the starting arrangement in the marked docks. Measure actual start poses and the instructor's observed destinations. Do not supply a hardcoded solution to Learn.
- Build the expected previous state by applying all earlier accepted end poses to initialPoses. Confirm the new step starts from that state. Build the expected next state by replacing exactly one pose. Stable untouched pieces remain at the prior expectations.
- Re-recording an earlier step invalidates later steps if their starting state no longer matches. Keep the last valid saved revision until a replacement is complete. Never splice incompatible states.
- During Learn, verify all three initial positions before playback. If the learner moves the wrong part during a step, guide it back before checking the active piece. Keep checking all prior placements until complete.
- Teach review may run the checker on a single unsaved step. Require the starting layout again on the learner mat, use that step's real endpoint and display “Preview”. Exit to review without modifying the take. No one-step file is imported as a full lesson.

### Worked example for review

Start with A at (55,151), B at (242,151), deck at (148.5,151), all at 0 degrees. The judge chooses B first. Record B at (108.5,94) with 180 degrees, A at (188.5,94) with 0 degrees and deck at (148.5,48) with 0 degrees. This example is one possible recorded outcome.

On step 1, B at (112.5,97) and 176 degrees has 5 mm centre error and 4 degrees angular error. It passes only after the full dwell while A and the deck remain at their starts. B at 0 degrees fails orientation even at the correct centre. A at that target fails identity. Covering B cannot pass any check. Repeat with A first to rule out a scripted lesson.

## State transitions

| Current | Event | Next and invariant |
| --- | --- | --- |
| Setup | Mat and pieces stable | Ready with validated initial state |
| Ready | Select part and start | Recording, start a new step clock |
| Recording | Finish and stable endpoint | Review, or retake if multiple changes, lost anchor or missing evidence |
| Review | Accept | Ready for next part, or Saved after all three |
| Learn setup | Lesson valid and starts match | Playing the first trace |
| Playing | Pause, replay or Try | Paused, Playing from zero or Checking |
| Checking | Continuous valid dwell | Verified, enable Next only while still valid |
| Verified | Next and still valid | Play next step or Complete |
| Any active state | Board lost, stale data, interrupted camera | Hide graphics, invalidate dwell. Retake interrupted recordings. Reacquire and resume learner steps explicitly. |
| Any state | Cancel, new lesson or delete | Reset session generation and release resources |

## File handoff and validation

- Format is UTF-8 JSON, named with a random short ID and revision ending in .ghost.json. Limit the input stream to 2 MiB, nesting to 12 levels, title to 60 printable characters, each step to 30 seconds and 900 samples. Reject oversized streams before building data structures.
- Reject malformed or duplicate keys, missing required fields, unsupported versions or modes, unknown kit, nonfinite values, wrong joint counts, non-monotonic times, duplicated piece IDs, mismatched step chain and physically overlapping or off-page target pieces. Reject poses on board tags. Allow partial hands near the edge, clipping rendering to the workspace. Never treat out-of-frame hand joints as measured contacts.
- Parse into a temporary record. Validate all constraints before atomic save. Never use incoming path strings as file destinations. Same ID and revision with the same content can open the existing lesson. A differing payload must not overwrite it. Require a new revision or a new local copy.
- App-private storage by default, exclude lessons and diagnostics from backup. Teach and Learn can run sequentially on one phone. For transfer, export only on deliberate user action, move the file locally via laptop, then import with the system picker. Compare the displayed short ID, revision and step summary. Verify identical file hashes during testing.
- Delete removes the local copy and associated practice records. Explain that files exported elsewhere require separate cleanup. Do not introduce a live account, remote upload or personal-data requirement.
- Reserve a different schema version for true metric 3D, including axes, calibration references, validity per joint and uncertainty. A v1 reader must explicitly decline that mode.
