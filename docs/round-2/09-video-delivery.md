# 9 · Build, test and deliver the interactive video

[Active plan](../../ROUND_2_PLAN.md) · [Research](07-video-research.md) · [Pipeline](08-video-pipeline.md)

## What a learner does

1. Open one lesson on Android. A high-resolution recording fills the screen. One playhead, one speed setting and one step list remain visible across all views. Audio is optional and excluded in the first version.
2. Pause as the red wire goes in. Press A or B for a real angle. Drag the camera control for an intermediate view, marked Reconstructed. Pinch to zoom, pan with two fingers and double-tap to reset. A small arc shows the available viewing range. Keep the selected instant and board point under inspection pinned when changing view.
3. Tap the wire or hole. Resolve the tap to a reviewed object or address in board coordinates. In the reconstructed view use a ray hit against the registered surface or a reviewed contact marker. If foreground blocks it, offer the clear evidence image. In A or B use the inverse display and board transforms. A free tap merely inspects a location. It cannot establish that a wire is there.
4. A panel shows the selected address, neighboring labels, component note, evidence type and original A/B crops. The instructor can label the component manually. Turn the overlay off to inspect the pixels underneath. Show a time difference for any other-time image. Restore the exact time and angle on closing the panel.
5. Choose Show after release to inspect the unchanged completed move. Keep a separate switch for Final assembly if a sweep is available. Return to motion without silently replacing the recorded instant.
6. In practice mode first ask the learner to tap the destination on a blank calibrated board image. Compare the response against the approved ID. A later live camera exercise requires a fresh registration on the learner's actual board. The earlier bridge checker cannot serve as that verification. Count quizzes and observed placements separately.

## Stack and interfaces

| Area | Planned selection |
| --- | --- |
| Android | Existing Kotlin and CameraX codebase. Start with ordinary rear-camera MP4 files and USB copy. Add CameraX video capture with setup guides after the core proof. Android playback and inspection take priority over pairing UI |
| Local backend | Existing FastAPI, Python, PyAV, OpenCV and NumPy. Single-worker laptop service using the prior session and retry concepts. Keep original files under a private job directory during review |
| Geometry | Per-phone checkerboard profiles, fixed marker rig, distinct breadboard surface model, per-frame rectification, bidirectional matching, depth and confidence maps |
| AI | Existing MediaPipe for hand motion and clearance proposals, checked against changes in real frames. Test RAFT-Stereo only as a measured candidate. No model is authorized to assign invisible contacts |
| Playback | Shared Three.js/WebGL viewer built into the Android app via a local WebView, AndroidX WebKit asset loading, local-only media and a native fallback for source playback. First verify mobile video decode, WebGL and range requests on the actual phones |
| Packaging | Versioned media bundle with normalized timeline, synchronized recording tracks, high-quality evidence crops, contact metadata and optional depth chunks. On Android expose only validated local data to the bundled player |

### Changes to the existing files when implementation begins

| Current code | Next action |
| --- | --- |
| [pipeline.py](../../processor/pipeline.py) | Split source decoding and time matching from the skeleton pass. Add an immutable pair index, retain pixel transforms and export matched colour frames. Missing hands cannot cancel inspection |
| [geometry.py](../../processor/geometry.py) | Keep known anchor geometry. Add a separate board-surface fit and address lookup, stereo pose conversion, rectification and depth validity. Preserve original camera frames for evidence |
| [studio.py](../../processor/studio.py) | Current temporary folder disappears after each request. Produce the bundle before exit for the first experiment. For authoring, use a private job folder, explicit access controls and verified export receipts |
| [studio.html](../../processor/studio.html) | Add a board selection, paired native crops, manual grid setup, before/after time marking, approval and retake controls |
| [player.html](../../processor/player.html) | Keep the old player as a labelled diagnostic. Develop a distinct textured video player with one timeline, evidence inspection and source fallback |
| [test_stereo.py](../../processor/test_stereo.py) | Retain current regression tests. Add deterministic surface, clock, missing-data and neighboring-hole cases, then blind physical trials |
| [Android app](../../app/src/main/java/com/threesix/ghost) | Add lesson import and local viewer. Keep the lab separate. Test airplane mode, unavailable camera, background restore and low-memory recovery |

### Media bundle and API decisions

Call the new draft format **ghost-video-1**. Keep v1 planar files, the standalone skeleton preview and the earlier proposed v2 hand contract separate. The handheld UI presents one lesson. A fixed-view MP4 export can be provided for sharing, but cannot carry an orbit control by itself.

| Data | Required contract |
| --- | --- |
| Manifest | Lesson ID, revision, format, media consent scope, board profile, world axes in mm, times in microseconds, duration, capture configuration hashes, original clip digests, asset list, sizes and SHA-256, optional capabilities |
| Source timeline | Master frame ID, A and B original PTS and time bases, pairing residual, A/B availability, proxy sample time, native-to-proxy crop and rotation transforms. Retain source mapping even if proxy is constant fps |
| Colour track | One side-by-side AVC MP4 with indexed A/B rectangles and short seek intervals. Start at 2 × 960 × 540 at 30 fps. Mark missing B visibly. Keep native evidence crops separate from the proxy |
| Geometry | Original and rectified camera matrices, distortion and valid regions, common board transform, per-view rectified colour lookup, time-indexed depth chunks in mm, validity and confidence. Zero depth is invalid. No fabricated geometry for missing samples |
| Board map | Real addresses and coordinates, bank definitions, orientation, held-out residuals, unknown regions, calibration revision. Validate with independent hole labels |
| Step and contact | Time range, optional component name and note, endpoint and wire IDs, candidate addresses and distances, evidence crops, frame/time IDs, review status, instructor override and reason. Record both original suggestion and decision |
| Static sweep | Explicit assembly state ID, photo poses and image paths, optional scaled mesh with coverage limits. Reject a sweep attached to an unrelated step |

Use the [previous transport design](02-backend.md#transport-contract) for role grants, upload integrity, revision checks and cancellation. Add job-scoped operations for board alignment, reviewed time windows and contacts, validation report, approval and bundle export. Use owner-only access to raw recordings. Changing a camera profile invalidates geometry and contacts. Changing a contact invalidates approval and dependent annotations. Changing playback speed changes neither.

**Media consent changes.** Earlier lessons were designed to exclude workshop footage. This design includes close-up imagery. Obtain permission before sharing, frame only the work area, remove audio and location metadata, preview every exported asset and omit unnecessary identifiers. Include downloaded copies in the deletion explanation. Delete server originals and scratch files after confirmed local save, cancellation or the planned 24-hour expiry. Reapply cleanup at startup. Revoke obsolete exports and keep media out of public source control unless specifically cleared.

Importer limits must be separate from the old 4 MiB JSON limit. Start with a 100 MiB total download target, 256 MiB extracted cap, 2 MiB manifest and bounded asset dimensions and count. Reject unknown versions, unlisted files, duplicate or escaping paths, bad hashes, external URLs, executable content and invalid timestamps. Only the app supplies scripts. Decode in a rolling window. Import atomically. Offer a smaller source-only lesson if the device cannot load depth.

### Memory, timing and fallback

A 5 s burst at 12 depth samples/s, 320 × 180, two views and 3 bytes/pixel for depth and validity costs 20,736,000 bytes before compression. A 20 s proxy at 6 Mbit/s adds about 15 MB. Full HD detail crops preserve terminal evidence. Budget for mesh maps and thumbnails separately. Raw matching can run at a higher resolution than the delivered depth stream.

Drive playback from actual displayed media time. A moving colour frame must use its matching geometry. For the initial 12 Hz reconstruction, use matched colour at the exact sampled times in the virtual view. Either render an indexed set of paired colour keyframes or encode a synchronized burst track with its own PTS table. Never paste a stale depth field onto a newer moving hand. Keep the original-speed source video available. Seek to a validated sample and display its timestamp when switching into reconstructed mode. Prefer a source view when no close match exists. Cancel outdated decode requests after scrubbing.

## Acceptance tests and stop rules

All figures are proposed starting thresholds. Report failures and missing observations. Freeze configuration before evaluating held-out takes.

| Test | Evidence and intended pass |
| --- | --- |
| Adjacent-hole discrimination | Record E12 and E13 in randomized order with similar hand motion. Test at least ten independent clear contacts if time allows. Target ≥8 correct automatic proposals out of 10 and zero wrong confirmed addresses. Report automatic, abstained, corrected and teacher-entered cases separately |
| Negative controls | Hide the contact in both views, cover A only, reverse the board, shift the rig, obscure identifiers and introduce a one-column map offset. No hidden or conflicting case can receive an unqualified confirmation |
| Registration | At least ten held-out hole centres per bank and view. p95 error ≤0.20 local pitch, correct labels and no bank swaps. Recheck after each move. A failure disables automatic proposal for that region |
| Sync | Check independent flash edges and moving features. A/B switch stays within 33 ms for matched frames. Report unmatched percentage. Verify wrong B file, missing flash, duplicate angle and deliberate six-frame delay |
| Novel viewpoint | Record a stationary assembly with A and B, then move one of those phones to the midpoint for a withheld reference photo. Solve its pose independently and render from that pose. Compare ≥10 labelled features at differing heights, wire silhouette and unsupported patches. Aim for median contact alignment ≤0.25 pitch and ≥90% supported area in the chosen inspection crop. Do not use that photo to build the geometry |
| Moving sequence | Repeat with an actual insertion. Check frame-by-frame for double fingers, holes in the wire, floating contacts, shimmer and incorrect time reuse. Measure valid duration at each angle and reject unsupported frames. Static midpoint accuracy does not certify moving surfaces |
| Real phone | Import on both available phones, play offline, pinch, orbit, rewind, change perspective, inspect native detail, background and reopen. Aim for ≥24 fps source playback and ≥12 matched reconstructed pairs/s on the short burst. Measure load time, memory, median seek time and crashes |
| Learner task | Give a new viewer two similar actions and ask which hole was used and where they saw the evidence. Compare against a single-angle video, alternate order, record correct IDs, time and replays. Team rehearsal alone cannot establish user benefit |
| Privacy and integrity | Check exported imagery, deletion, checksum failures, unsupported formats, missing assets, corrupt media and safe fallback. Never treat an import failure as successful playback |

**Stop rules** — If pitch or held-out alignment fails, first improve the physical recording. If stereo depth disagrees on repetitive grid holes, keep the measured board and original wire close-ups. If intermediate frames are unstable, offer a verified paused viewpoint only and disclose the limitation. When the GPU cannot fit a model, return to the CPU baseline. If the deadline arrives without moving reconstruction, submit the proven two-view inspection result and name the missing milestone. Log actual processing time and reachability of each mode.

## Round 2 calendar and ownership

The two roles below assume two contributors and shared hardware. Use the next available work block if a date slips. First cut the optional sweep, neural model comparison and automated component identification. Preserve the two source views, evidence review and mobile run. The deadlines are unchanged from the [submission checklist](05-delivery.md#five-submission-links).

| Internal target, IST | Vision and backend | Android and learner experience | Joint proof |
| --- | --- | --- | --- |
| 17 Dec, first block | Capture a paired test and measure grid resolution, synchronization and parallax | Try the two original clips and zoomed contact crops on a phone | Can a person distinguish adjacent holes from the source? |
| 18 Dec morning | Register terminal banks, compare held frames, author contact evidence | Display synchronized views, magnifier and instructor confirmation | Two takes, one changed hole and one concealed example |
| 18 Dec afternoon | Generate one rectified pair and coloured depth surface, compare withheld midpoint | Display the paused surface with an orbit constraint, A/B return and quality state | Keep usable depth only after the midpoint and missing-region test |
| 19 Dec morning | Process 3–5 seconds and package indexed colour and depth | Play matched burst, seek, pan and return to source on Android | Measured moving replay or explicit fallback decision |
| 19 Dec afternoon | Run blind trials and gather diagnostics | Prepare offline lesson, rehearsal and evidence video | Freeze feature set by 20:00, save a working build and disclose failures |
| 20 Dec morning | Reproduce from clean setup, update run guide and attribution | Finish Android package, pitch deck and separate team video | Freeze reviewed artifacts at noon |
| 20 Dec afternoon | Check access, durations and evidence claims independently | Team lead submits five links and records confirmation | Internal target 20:00, official deadline 23:59 IST |

**Suggested demo** — Begin with a finger covering a red wire. Freeze the recording, orbit toward B and show the real second view. Zoom to the terminal, reveal its address and toggle the label off. Show the clear after-frame and return to the original instant. Repeat with the adjacent hole and a case where the answer remains hidden. End with real processing time, measured identification results and the training-centre use case. Label all time skips and manual annotations. Keep the team introduction separate.

**Business proof** — Ask instructors how often they repeat a close-up demonstration, how much time they spend making a lesson and what errors trainees repeat. Compare prep time with time saved per reuse. Report only measured figures and keep the workshop productivity use case central.
