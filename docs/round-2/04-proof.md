# 4 · Test plan, failure recovery and evidence

> Earlier hand and bridge baseline. Use the [interactive video plan](../../ROUND_2_PLAN.md) and guides 7–9 for current priorities and acceptance tests.

[Plan](../../ROUND_2_PLAN.md) · [Capture](01-capture.md) · [Submission](05-delivery.md)

These are proposed engineering thresholds, not results or organiser criteria. Record failures and denominators. Capture an exploratory set first, freeze thresholds, then test on fresh takes without tuning against the answers. Mark anything unrun as unverified.

## Acceptance sequence

| Test | Procedure | Proposed pass and what it establishes |
| --- | --- | --- |
| T1 · Physical lab | Run both phones on all nine independent crosshairs at four orientations. Repeat the opposite-side and light-change cases. Measure with a ruler or aligned photo | Aim for median ≤3 mm, worst ≤6 mm overlay error, no flipped axes. Log all losses. Reframe if real optics invalidate the checker |
| T2 · Calibration | Evaluate each camera on five unseen checkerboard views. Compare stationary board projections before and after take | Held-out RMS ≤1 px at HD. No sustained anchor drift above 3 px. Check independent raised reference to resolve pose ambiguity |
| T3 · Static depth | Use five separate marked positions and heights 0, 40 and 80 mm, three repetitions each. Exclude calibration references from evaluation. Triangulate independent points with the same geometry | ≥40/45 valid, median absolute Z error ≤10 mm and nearest-rank p95 ≤20 mm among valid samples. Report XYZ errors, per-height bias and rejections. Measures rig accuracy only |
| T4 · Timing and moving depth | Film a visible point sliding along a measured horizontal 40 mm rail. Repeat at two speeds in both directions. Test a pair with an artificial timestamp offset and dropped frames. Compare independent cue times | Middle and holdout edge residuals ≤33 ms, valid point coverage ≥80% and moving p95 absolute height error ≤20 mm at the demonstrated speed. Known time offset should be recovered to one frame. No interpolated data in scores |
| T5 · Human movement | Hold fingertip near five known references, inspect predictions overlaid on both original views and capture a slow touch, lift and return. Repeat in three takes | Report landmark offsets separately from rigid targets. Require correct lift direction and return, ≥30 mm observed height change on a deliberate 60 mm lift, visible in both source views. Record uncertainty about fingertip surface versus model joint |
| T6 · Evidence per step | Annotate active movement window by hand in source video, independent of detected coverage. Count real time with valid wrist, index tip and ≥15 valid joints | Target ≥75% of active time, ≥10 usable paired hand samples/s and no internal loss over 300 ms. Require at least 500 ms measured motion per step and all four stable layouts. If below, retake or downgrade the affected lesson |
| T7 · Schema parity | Encode the worked example and a changed order. Exercise invalid version, duplicate keys, missing joints, wrong masks, overlapping targets, bad timing and oversize file in producer and reader | Both accept or reject the same payloads. Preserve angles across wrap, mm units, missing samples and offline file identity |
| T8 · Interactive viewer | Pause above the mat, orbit 180°, seek forward then back, zoom, loop and resume after backgrounding. Test on both phones | Same world point and playhead on camera rotation. No popping across gaps. Target 30 fps on the slower device, p95 frame time ≤50 ms. Report observed device and dropped frames |
| T9 · Negative camera checks | Five trials each of wrong ID, 20 mm offset, 180° reversal, changed prior part, hidden tag, lost corner, frozen frame and early Next | Zero false advances across 40 deliberately invalid trials. For 20 valid holds, target ≥18 passes within 2 s. Report false rejections and recovery time. Any false advance blocks a claim of reliable checking |
| T10 · Full flow | Repeat three complete sessions on two phones, including changed order and reversal. Export, reboot learner, disconnect server, replay and check | Three independent successes, correct revision and no scripted destinations. Measure recording-to-ready time, separate transfer, CPU and review. Target ≤120 s processing per 20 s pair, approved file ≤4 MiB |
| T11 · Fresh judge run | Clean install, deny camera, play sample, then allow camera and run with printed kit. Open links anonymously | Review works without a creator account. No private media or dead links. Disclose actual requirements for new recording |

For time coverage, give each valid raw pair the interval to the next pair capped at one nominal frame period, clipped to the annotated window. Count missing frames against the denominator. For deliberate subsampling use the declared analysis period and document it. Report raw frame rate and selected rate separately. A tiny reprojection error cannot prove height, synchronization or hand identity.

## Troubleshooting during the build

### Software release checks

Before integration, run the Android wrapper tasks testDebugUnitTest, lintDebug, assembleDebug and connectedDebugAndroidTest on intended devices. Run the Python test suite in the locked environment. Check geometry with known synthetic projections, degenerate rays, swapped profiles and rotated frames. Exercise wrong-role access, expired join, swapped or identical clips, interrupted upload, duplicate job request, worker crash, stale approvals, checksum mismatch, receipt retry and session deletion during processing. Require no unexpected file access, duplicated publication or lingering raw files after cleanup. Verify that signed reviewer packaging can play the included real lesson without a network or camera permission. Record checks skipped and why.

### Field problems

| Symptom | Likely cause and diagnostic | Action |
| --- | --- | --- |
| Camera B cannot see all tags | Foreshortening, small far tags, glare | Move closer to overhead, illuminate evenly, compare recorded resolution, recalibrate if settings change |
| Focus pulses or board drifts | Stabilization, switching lens, autofocus, cable pulling | Secure mount and cables, lock supported controls, measure residuals and redo affected capture |
| Arrows mirrored, rotation doubles | Selfie transform, metadata or coordinate sign | Use rear camera, apply one rotation transform, verify asymmetric corner IDs and known headings in both languages |
| Depth reversed or huge | Wrong PnP solution, baseline, mismatched units or double intrinsics | Check positive depths, measured scale, ray angles and one raised point before any hand inference |
| Good flat fit and wrong height | Degenerate planar solution or wrong intrinsics | Retest held-out raised positions and calibration at the exact video crop |
| Smooth motion in each clip but finger splits | Different starts, rolling shutter, dropped frames or clock drift | Inspect original PTS and cue residuals. Slow the action, increase lighting, remove rapid turns and retake |
| Flash missed or false edge | Auto exposure or patch outside crop | Check patch region, hold each state longer, mark corresponding frames manually and verify other transitions |
| One hand becomes two or fingers cross | Occlusion, reflection, second person | Remove reflective surfaces, demonstrate with an open hand, change B angle, mark uncertain joints absent |
| Plausible but incorrect hand joints | Detector predicts hidden points consistently | Review both original overlays, flag bone jumps, inspect side view and measure against independent holds |
| Part vanishes under grasp | Small centred code hidden | Push at outer edge, slide from a tab, clear hand at every checkpoint. Pause checking during loss |
| Piece flips from 359° to 0° | Linear heading arithmetic | Use shortest signed turn and circular averages, test near wrap and exactly 180° |
| Extra steps or no steps | Pauses, jitter or multiple parts moved | Merge equivalent holds, allow measured trim and require single changed ID. Retry if layout evidence is absent |
| Calibration and app disagree | Different profiles or video vs preview resolution | Compare profile hash and raw corner projections, separate camera mode transforms |
| App cannot connect | Cable reconnect, wrong port, missing permission or server stopped | Run health check per role, restore mapping, reopen status, transfer files manually if needed |
| Upload interrupted or repeated | Lost success response, conflicting take | Confirm digest and session before retry. Preserve successful view, restart pair on mismatched take |
| Damaged or unsupported recording | Interrupted Finalize, unsupported codec, missing times | Probe short test first, reject partial files, repeat shorter in supported mode |
| Worker stalls or runs out of memory | Decoding full movies, duplicate processes, oversized inputs | Stream frames, limit one worker, bound inputs and memory, resume from clean phase with lease protection |
| Windows install fails | Incompatible Python wheels or multiple cv2 distributions | Fresh virtual environment, confirm model and ArUco smoke tests, isolate inference in a second environment with timestamped point exchange if needed |
| Long processing | Hand inference dominates | Profile each stage, crop work area with reversible transforms, sample paired frames at 15 Hz after full-rate sync, remeasure coverage. Use measured preprocessed replay in timed demo |
| Heat, low storage or low battery | Repeated capture and decoding | Check storage before take, cool phones between runs, stop analysis in viewer, keep laptop powered |
| Session interrupted or stale match | Backgrounding, rotation, camera freeze | Cancel capture if incomplete. Invalidate timers, generation and geometry before checking again |
| Player stutters or loses context | Per-frame allocations or shader/device issues | Reuse buffers, rebuild on resume, simplify mesh or project the real 3D geometry in Canvas |
| Import contains invalid data | Broken transfer or old schema | Verify bytes and limits before saving. Retain last approved file and offer a clean re-download |
| Reviewer has one phone or no network | Creation rig unavailable | Bundled approved lesson, printable kit, offline learner flow and separate evidence video of real creation |
| Model distribution uncertain | Library and model have different terms | Verify exact asset source and allowed use, record terms and hash. Use documented acquisition only where permitted or replace model and retest |
| Results cannot be reproduced | Hidden profile, unrecorded inputs, demo-only settings | Save settings, dependency versions, anonymized diagnostics and failure counts. Repeat clean install and take |

## Honest fallback decisions

1. **Verified stereo motion** needs the rig, timing, moving point, actual hand and step evidence. Quote only measured tests.
2. **Stereo key poses** use verified stationary correspondence when time alignment fails. Show discrete, labelled poses and no interpolated movement. This is a partial delivery of the locked target.
3. **Planar lesson** uses observed mat locations and flat part movements if depth fails. Disclose the missing 3D milestone. Never invent depth from a raised model score or play an animation as captured evidence.
4. **Unverified practice** allows viewing and manual progression when checks fail, clearly marked. In a judged demonstration show any working verified steps separately.

## Trial record to fill later

| Run and build | Phones and profiles | Lighting, angle, take, order | Sync and valid pairs | Depth errors and rejected count | Hand coverage and max gap | Process time and playback fps | Negative and valid checks | Result, issue and next action |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Pending | — | — | — | — | — | — | — | — |

Keep private raw clips separately. For sharing, use only permitted material and anonymous aggregates. Record numerator, denominator and exclusion reason even on the best run.
