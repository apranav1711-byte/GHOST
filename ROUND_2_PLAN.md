# GHOST | Interactive video from two phones

**Active Round 2 plan · 17 December 2026 · Revision 3 · Design only**

An instructor inserts a red jumper. The learner pauses the real recording, moves the viewpoint towards the other camera and zooms to the pin. A tap shows the hole address and the clearest recorded frame supporting it. If fingers cover the insertion in both views, the learner can jump to the first clear view after release. The playhead stays bookmarked.

**Our acceptance question is “Can a learner tell E12 from E13 and show how they know?”** A moving skeleton and a beautiful but ambiguous render both fail this test.

## Product decisions

- Two fixed Android phones capture the action simultaneously. A laptop processes both files into one interactive lesson with a single timeline. The Android phone is the learner's main device. Initial transfer is by USB. No third camera or paid service is assumed.
- Keep real colour, texture and readable details. Source angles A and B always remain available. Between them render the moving scene from depth and source pixels where coverage allows. Distinguish measured video, reconstructed view, other-time evidence and instructor notes in the controls.
- Full rotation of the **stationary assembly** is a separate inspection mode. Use the same phone to film a slow sweep while nothing moves, after the synchronized take. Without extra views a two-camera recording cannot establish what the back looked like. Free movement through a changing scene remains the longer-term objective.
- Use a solderless breadboard and one bright solid-core jumper as the first test case. Confirm the physical board before building its layout. A PCB requires a different map with named component pads or manually surveyed holes. The video engine is shared. The first supported exercise uses no power and makes no claim about electrical continuity.
- The worked example E12 is illustrative. Record two otherwise similar takes where the second endpoint differs by one hole. The chosen address must come from that recording or a disclosed instructor annotation.

## Start here

| Guide | What to decide or produce |
| --- | --- |
| [Research and selection](docs/round-2/07-video-research.md) | Upstream implementations, licences, hardware limits and the choice of depth method |
| [Capture, reconstruction and exact-hole evidence](docs/round-2/08-video-pipeline.md) | Equipment, recording script, camera geometry, moving surfaces, board registration and proof |
| [Player, backend and delivery](docs/round-2/09-video-delivery.md) | Storage and API changes, Android architecture, user flow, tests, schedule and pitch |
| [Submission checklist](docs/round-2/05-delivery.md#five-submission-links) | Five links, review access and team video. Use the new demo and schedule in guide 9 |

## What changes from the first processor

| Existing work | Keep | Change in the next build |
| --- | --- | --- |
| [Studio](processor/studio.py) and [pipeline](processor/pipeline.py) | Import, per-camera checkerboard profiles, PTS, flash detection, health checks | Keep a synchronized index and controlled access to source media. Generate visual assets before temporary files disappear. Decouple success from hand count |
| [Geometry](processor/geometry.py) | Metric board anchors, camera pose, undistortion, reprojection checks | Add an independent breadboard surface above the paper, stereo rectification and dense depth. The existing flat part mapping cannot locate a pin on a raised board |
| [Preview](processor/player.html) | Timeline and gesture concepts, diagnostic overlay | Replace the default schematic with real footage, depth-based view changes, high-resolution detail and verified timestamps |
| [Android lab](BUILD.md) | Android project, CameraX and marker workflow | Add local lesson playback, source comparison, touch inspection and optional practice. Existing 8 mm piece tolerance is much too large for a hole |
| [Previous plan](ROUND_2_HAND_BASELINE.md) | Historical engineering details, trial discipline, approved-revision concept | Guides 7–9 govern scope, sequence, formats, retention and pass criteria. The old bridge demo is a diagnostic |

The current processor was tested on simulated clips. It does not produce textured free-viewpoint video, detect circuit holes or export this proposed lesson format. No real phone pair has passed these tests yet.

## How one recording becomes one lesson

~~~mermaid
flowchart TD
 A[Overhead video] --> S[Shared time and calibrated cameras]
 B[Second angle] --> S
 S --> V[Paired colour video and original detail crops]
 S --> D[Depth and visibility per frame]
 S --> H[Board surface and hole map]
 H --> E[Before and after contact evidence]
 V --> E
 E --> R[Instructor review]
 D --> P[Interactive Android player]
 V --> P
 R --> P
 W[Optional stationary sweep] --> I[Inspect one assembly state]
 I --> P
~~~

## Build order once authorized

| Priority | Milestone | Evidence needed before moving on |
| --- | --- | --- |
| 1 | One real insertion and two-camera source inspection | Pause exactly at release, switch angles and read adjacent holes in an original-resolution crop. Save both clips and timing errors locally with permission |
| 2 | Register the hole grid and author one verified step | A changed destination changes the callout. A hidden destination returns unknown. The reviewer can open the underlying image |
| 3 | Reconstruct a real paused instant | Test the midpoint between the cameras against independent measurements. Preserve fine wires or return to a recorded view |
| 4 | Extend the viewpoint change through time | A continuous 3–5 second insert, pause, orbit, zoom and replay on an Android device. Report missing or unsupported times |
| 5 | Complete a portable reviewable lesson | One validated package, wrong-hole exercise, no network required after import, device and accuracy results |
| 6 | Add stationary sweep and generalization | Inspect a frozen assembled state beyond the moving camera arc. Add other board layouts and multiple wires only after adjacent-hole tests |

**Minimum honest fallback** — synchronized real views, a clear after-frame and a reviewed hole callout form a useful two-angle tutorial. If the moving intermediate view fails, describe the result as a partial prototype. Reserve “interactive 3D video” for a measured moving reconstruction. Never describe a still sweep or a camera cut as a moving reconstruction.

The official [programme](https://iqoobuilderscup.reskilll.com/) prioritizes a central phone experience and allows backend AI. The [terms](https://iqoobuilderscup.reskilll.com/terms/) cover original work and third-party attribution. The team notice sets **20 December 2026 at 23:59 IST** as the deadline. The short runway makes unrestricted dynamic 360° replay a research goal. The protected demo is the visibly correct one-hole decision on a phone.
