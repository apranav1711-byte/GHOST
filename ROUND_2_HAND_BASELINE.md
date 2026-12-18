# GHOST | Archived hand and bridge baseline

This earlier design is retained for reference. Follow the [interactive video plan](ROUND_2_PLAN.md) for current work.

Team ThreeSix · Productivity · 17 December 2026 · Planning only

**Record one demonstration on two Android phones. Reconstruct a moving 3D hand on the laptop. Let a learner inspect the motion from any angle on their phone, then use its camera to catch a mistake on their own desk.**

The decisive moment is a pause halfway through the movement. Orbit from above to the side and see the fingertip lift away from the surface. Resume, switch to the real desk, reverse a piece and see a turn cue. Repeat with a different recorded order. These two tests show what the second camera contributes and that the recording controls the lesson.

## Read in execution order

| Guide | Decision it settles |
| --- | --- |
| [1 · Capture and reconstruction](docs/round-2/01-capture.md) | Rig, recording, matching clocks, estimating depth, finding steps and deciding when to retake |
| [2 · Backend and data contract](docs/round-2/02-backend.md) | Two uploads, processing, review, recovery, transfer, validation and local deletion |
| [3 · Android tutorial](docs/round-2/03-android.md) | Screens, 3D playback, gestures, alignment to a real bench and correction logic |
| [4 · Tests and failure recovery](docs/round-2/04-proof.md) | Acceptance thresholds, fault tests, fallback decisions and evidence log |
| [5 · Delivery and judging](docs/round-2/05-delivery.md) | Work split, time boxes, submission, demo, business test and rehearsal |
| [6 · Research and decision review](docs/round-2/06-research.md) | Upstream code, official sources, attribution, alternatives and review findings |

## Scope we commit to designing

One person uses one hand to slide three thin pieces into a bridge outline on the [existing A4 kit](lab/GHOST-Print-Kit.pdf). The hand rises between placements. Keep all pieces flat and visible at rest. A and B can swap order, sides and arrow directions. The deck goes last. The same kit can be reset for the learner. This is a workshop setup exercise. It tests layout and orientation, with no structural load or hidden fasteners.

| Aspect | Round 2 target | Boundary |
| --- | --- | --- |
| Capture | Two fixed rear cameras recording the same short action, plus import of compatible paired recordings | Matching calibration, shared timing cues, marked kit and one visible hand required |
| AI and geometry | Detect 21 image landmarks per view, recover valid 3D joints from corresponding rays | Missing joints stay missing. No automatic reconstruction of arbitrary surfaces |
| Objects | Track tag centres and rotations on the table, draw objects from measured kit dimensions | Part height is constrained to the mat. Any drawn thickness is illustrative |
| Teaching | Propose steps from stable changes, have instructor confirm them and add plain instructions | If a boundary is unclear the instructor can select recorded holds |
| Learning | Offline 3D replay, zoom, orbit, seek, pause, slow motion, step loop, aligned target and camera verification | Checks cover visible ID, location and rotation. They cannot establish technique or understanding |
| Additional overlay | Replay a flat contact path on the camera view if validated. Full raised hand projection needs learner camera calibration | Free orbit belongs in the player. Live checks follow the real camera |

This plan replaces the single-camera, no-backend priority in the [earlier plan](IMPLEMENTATION_PLAN.md), [v1 lesson](docs/04-lesson.md) and [earlier decisions](docs/08-decisions.md). The old documents record the proposal. Round 2 changes the capture arrangement and privacy model. Both phones teach at once, then one becomes the learner. The instructor explicitly transfers two recordings to the team's laptop. The learner receives a compact lesson without video. On-device AI during capture is a later optimization. State this change in the pitch.

## What exists at commit 439158e

The [Android lab](BUILD.md) contains a CameraX preview, OpenCV board reader, temporary local target and placement checker. Its documented tests cover synthetic and emulator cases. Physical alignment still needs measurement. There is no working stereo pipeline, lesson server, tutorial player or complete multi-step transfer in that baseline. The [concept film](submission/GHOST-Concept.mp4) is illustrative. All metrics below are targets pending measurement.

## System design

~~~mermaid
flowchart LR
 A[Android A near overhead] -->|MP4 A and profile| S[Session API on laptop]
 B[Android B oblique] -->|MP4 B and profile| S
 S --> Q[SQLite queue and private files]
 Q --> T[Decode and synchronize]
 T --> H[Two hand landmark tracks]
 T --> P[Board and piece poses]
 H --> G[Calibrated 3D joints]
 P --> G
 G --> D[Draft steps and quality report]
 D --> R[Instructor reviews on A]
 R -->|Approve| L[Versioned lesson]
 L --> V[Offline Android 3D player on B]
 V --> C[Local camera check]
 C -->|Replay or advance| V
~~~

## Stack to use when building starts

| Layer | Choice and reason |
| --- | --- |
| Android | Existing Kotlin 2.2.21, Android Gradle Plugin 8.11.1, Java 17 target, SDK 36, minimum 26. Keep Android Views. Add CameraX camera-video at the existing 1.5.3 version. Keep OpenCV Android 4.12.0. Reuse the lab checker and lifecycle patterns |
| App transport and storage | Platform HTTP client on an I/O executor, streaming uploads, typed Kotlin models with strict JSON reading, app-private files, Android document picker for export and recovery. Internet permission for transfer, camera only in capture and check modes |
| Rendering | Kotlin scene model, Android OpenGL ES 2.0 via GLSurfaceView, native gesture detectors, Canvas for live outlines. A software projection of the same 3D data is the time-boxed fallback |
| Backend | Windows laptop, isolated Python 3.11 x64 environment, FastAPI, Uvicorn, Pydantic v2, SQLite and one separate CPU worker. Start with one local project directory outside the public repo for data |
| Vision | PyAV for video timestamps, MediaPipe Tasks Hand Landmarker in VIDEO mode, NumPy and one compatible OpenCV Python wheel with ArUco, PnP and triangulation. Use a measured checkerboard for camera calibration |
| Reproducibility | Gradle wrapper, JUnit, Android instrumentation, pytest, recorded dependency locks and model digest. Verify fresh installs before fixing Python versions. Keep model terms distinct from library licensing |

The available laptop reports 16 GB RAM and an RTX 3060 Laptop GPU. Base the first run on CPU and streaming decode. No GPU setup, paid API, third phone or separate cloud host is on the critical path. Vercel continues to serve the website only. A laptop service is the first backend deployment. A remote HTTPS service can implement the same contract later.

## Ordered build gates

| Gate | Work after authorization | Exit condition |
| --- | --- | --- |
| G0 | Check submission fields and device constraints. Prepare physical kit, fixed mounts, profiled clips, camera settings, model terms and isolated dependency smoke test | Two clips open with reliable timestamps, seven tags at rest and one detected hand in each view. Learner phone runs lab |
| G1 | Calibrate and synchronize. Reconstruct known heights, then one slow lift with the index finger | Independent height and moving evidence satisfy [proof criteria](docs/round-2/04-proof.md). Save quality report before any 3D claim |
| G2 | Turn that real take into one reviewed step. Separately build the phone viewer using a clearly labelled fixture | Phone loads the real result, scrubs, orbits and shows visible height. Fixture and measured output are distinguishable |
| G3 | Join both uploads, worker, step review, download and local storage. Extend to all three moves | A fresh take produces a new approved lesson on B. Repeat a failed upload without duplicating the job |
| G4 | Reset mat, verify starts, run through three steps, intentionally reverse one, obscure a corner, correct and finish | No incorrect advance. New order produces a different checked lesson. Playback and checking survive disconnection |
| G5 | Freeze the measured feature set, run clean installation and timed rehearsals, assemble submission | Five accessible links, reproducible run guide, actual test counts, limitations and credits |

**First build session** should answer whether two recordings recover a believable moving fingertip. Use a short paired clip before automating uploads. A second developer can build the fixture viewer and test the existing checker at the same time. If setup time shrinks, preserve one measured full journey and explicitly report any missing features. [Decision times and cut order](docs/round-2/05-delivery.md) protect submission time.

**Planning status** — All sections are specifications. No implementation, hardware trial, deployment, model download or submission is part of this planning pass.
