# 06 · Verification and release

[Home](../README.md) / [Milestones](../IMPLEMENTATION_PLAN.md) / [Mat dimensions](05-lab.md)

**All numbers below are proposed acceptance targets. None has been measured.** Use a development set to tune thresholds, then record the frozen configuration and use a different run for evaluation. Report invalid attempts and failures alongside successes.

## Test in order

| ID | Procedure | Pass condition |
| --- | --- | --- |
| T00 Build | After implementation begins, run the wrapper tasks testDebugUnitTest, lintDebug, assembleDebug and connectedDebugAndroidTest. Install the resulting build on each authorised phone. | No failing checks. Record skips separately. Fresh launch loads both native libraries and the model offline. |
| T01 Maths | Synthetic known quadrilaterals, image rotations, crop offsets, letterboxing, matrix round trips, near-singular and mirrored inputs, negative coordinates, wraparound 359/1. | Known points round-trip within 0.1 mm in noiseless test data. Invalid frames never lock. Shortest angle error equals 2 degrees. |
| T02 Real alignment | Both phones, three viewpoints each including opposite side, nine independent crosshairs per view. Freeze each preview and compare predicted and real crosshairs using an independent ruler or grid scale in the same local plane. | Record 54 targets. At least 51 usable, none of the six views entirely lost. Median error at most 3 mm and p95 at most 6 mm on usable targets. No left/right flip. |
| T03 Loss | Cover one board corner, cover an active part, hide a previous piece, interrupt preview, replay stale callbacks and background the app. Repeat each three times. | No progress on missing data. An invalid board hides guidance on its next processed frame. A stalled stream expires within 250 ms plus one display refresh. Resume requires a new lock and fresh dwell. |
| T04 Capture | Teach two different three-step arrangements. Test retakes, simultaneous moves, short traces, missing fingers, and interrupted capture. | Six genuine traced steps retained across the two valid lessons. No invalid step saved as traced. Retake cannot silently invalidate a later step. |
| T05 Transfer | Export A to B. Repeat B to A. Kill and reopen the reader. Test empty file, oversized input, bad version, duplicate IDs, invalid angles, missing fields, broken times, bad joint counts and conflicting revision. | Valid lesson reopens with identical ID, ordered poses and timestamps. Invalid imports give a useful error, retain the prior lesson and cannot crash or allocate without bound. |
| T06 Check logic | Use the recorded pose as ground truth. Run the positive and negative cases below with part order varied. | At least 27/30 clean placements accepted within 2 seconds after the view clears. Zero false passes in 30 deliberately wrong trials. Report every failure. |
| T07 Performance | On each phone run a 10-minute loop containing capture, review, replay and checking. Collect local stage timings, frame throughput, peak memory, thermal status and battery before/after. | No crash, ANR or thermal shutdown. Target p95 analysis work under 100 ms, at least 10 board updates/s with a clear mat and at least 8 hand samples/s during visible motion. Compare the first and last minute. |
| T08 Full journey | Three consecutive runs on a changed arrangement, one cold start, deliberately make and correct an error, interrupt tracking once and repeat without network after the lesson is present. | All three complete without developer intervention. Record time separately for transfer and for stage replay. If aiming at the short pitch, rehearse the 60-second version separately. |
| T09 Data handling | Deny camera, switch away, inspect permissions, exported contents and app files, delete a saved lesson, then relaunch. | Clear recovery, capture stops in background, no raw camera data or personal identifiers retained, no network dependency, local deletion persists. Explain separately held exports. |
| T10 Depth | Only for the optional extension. Execute the [height, parallax and fingertip tests](05-lab.md). | Report valid counts, height errors and hand evidence separately. Label any failed depth experiment as experimental. |

### Design the wrong cases before tuning

Use ten positive placements per piece across both viewpoints. Aim for centres within 3 mm and angles within 5 degrees. For the negatives use six examples each of wrong identity, offset of at least 20 mm, rotation of at least 30 degrees, moved earlier part and a covered required marker. Keep the incorrect state for two seconds. Balance devices as evenly as possible. One verified wrong state counts as a false pass even if corrected later.

Local tests should include exactly 8 versus 8.1 mm, exactly 12 versus 12.1 degrees, 499 versus 500 ms, insufficient frame count, over-200 ms gaps, a stale verified state on Next and a late result from a previous session. State a cause for each failure. Use nearest-rank p95 over recorded values. Count timeouts separately rather than silently excluding them.

## Small learner comparison

Ask four to six consenting volunteers, if available, to complete two matched three-move layouts. No collection of names, faces or recordings is necessary. Compare GHOST with an overhead phone video of the same type of task, with the same opportunity to pause or replay. Alternate order and layout between learners. Keep the camera angle, instructions and help policy comparable. Record setup separately and cap a trial at three minutes.

**Primary outcome** — wrong placements per learner before completion, judged by the same independent observer against a reference for both conditions. Count a placement when a learner releases a part and it remains wrong for one second. Do not use the app's own verdict as the ground truth.

**Secondary outcomes** — completion, time, replay count, instructor interventions, setup time, moments of confusing feedback. Report paired differences, sample size and failures. A small pilot supports a demo observation, not a population claim. With only the team available, label it an internal rehearsal. Never invent a baseline, savings number or user quote.

## Local evidence record for each run

| Record | What to capture |
| --- | --- |
| Context | IST date, build revision, test ID, phone alias, Android API, mode, resolution, lighting, viewpoint and kit revision |
| Expected | Fixture or observed reference, locked thresholds and pass rule |
| Observed | Counts with denominators, medians and p95 where relevant, rejected samples, error reasons and effect on the learner |
| Decision | Pass, fail or untested, cause, next action and owner |
| Evidence | Local relative path to anonymised measurements or permitted screenshots. Keep competition phone restrictions in force. |

## Release blockers and recovery

| Signal | First action | Scope if unresolved |
| --- | --- | --- |
| Native load, signing or model error | Inspect ABI, dependencies, packaging, model licence and asset path | No claim of working hand AI. Use only a labelled technical preview. |
| Consistent rotated or displaced overlay | Verify crop, sensor rotation, print scale and corner order with independent targets | Limit the explicitly tested viewpoint. No arbitrary-view claim. |
| Severe jitter or dim markers | Improve physical setup, matte print, light and tag pixel coverage | Use a fixed overhead view. Do not loosen grading silently. |
| Missing hand trace | Check model input and one-hand framing. Slow down and retake. | Disclose target-only practice. Keep it out of full success counts. |
| False pass | Reproduce with a saved non-personal pose sequence, inspect dwell and identity | Disable automatic verification and label manual review. Core gate remains failed. |
| Transfer blocked | Use local picker with laptop or sequential replay on one phone | Disclose that cross-device replay is unverified. |
| Heat or persistent slowdown | Profile stages and reduce inference cadence or sampling resolution | Reduce visual extras and end with a stable, measured demo. |
| Demo is too long | Use one new move live and an explicitly labelled earlier lesson for full replay | Never present a preloaded lesson as the one just captured. |

Release a full demo only after T00–T09 meet their required checks. Disclose missed performance targets. T10 gates only 3D claims. Archive the tested build revision, reproducible instructions, third-party notices, evidence summary and a copy of the exact pitch. Follow event-specific submission and retention instructions.
