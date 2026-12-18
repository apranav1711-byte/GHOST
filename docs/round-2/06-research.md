# 6 · Upstream research and design review

> Earlier hand and bridge baseline. Use the [interactive video plan](../../ROUND_2_PLAN.md) and guides 7–9 for current priorities and acceptance tests.

[Plan](../../ROUND_2_PLAN.md) · Reviewed 17 December 2026

This is a reading of public project descriptions, selected source files and documentation. No upstream program was run or imported. Repository branches can change. Pin the exact revision of any material used during implementation.

## Closest open-source work

| Reference and repository licence as displayed | What it demonstrates | GHOST decision |
| --- | --- | --- |
| [TemugeB/handpose3d](https://github.com/TemugeB/handpose3d) · MIT · [capture and reconstruction code](https://github.com/TemugeB/handpose3d/blob/main/handpose3d.py) | Two camera reads, a fixed square crop, paired MediaPipe keypoints and DLT reconstruction | Closest technical example. Retain the per-joint geometry idea. Phone videos need their own PTS pairing, profile-aware pixel coordinates, gaps and independent error tests. Avoid its fixed crop and legacy runtime assumptions |
| [Caliscope](https://github.com/mprib/caliscope) · BSD-2-Clause | Calibration of multiple cameras and inspection of the resulting rig | Useful independent diagnostic if a camera pose appears wrong. Start with OpenCV and our measured board frame. Any external calibration must agree on scale, axes and encoded resolution |
| [Pose2Sim](https://github.com/perfanalytics/pose2sim) · BSD-3-Clause · [sync source](https://github.com/perfanalytics/pose2sim/blob/main/Pose2Sim/synchronization.py) | Aligns motion observations using correlation and supports a larger multi-camera pipeline | Compare timing against motion peaks as a diagnostic. Repeated assembly gestures and two distinct perspectives make a correlation peak ambiguous. Use three explicit visual events |
| [aniposelib](https://github.com/lambdaloop/aniposelib) · BSD-2-Clause · [camera implementation](https://github.com/lambdaloop/aniposelib/blob/master/aniposelib/cameras.py) | Triangulation with camera models, valid observations and reprojection error | Cross-check conventions. A two-view setup cannot vote out an inconsistent camera. Reject ambiguous pairs. Avoid adding both the classical and newer backends |
| [FreeMoCap](https://github.com/freemocap/freemocap) · AGPL-3.0 | Broader multi-camera motion capture application | Study the workflow. No runtime dependency or source reuse planned |
| [Google MediaPipe samples](https://github.com/google-ai-edge/mediapipe-samples) · Apache-2.0 · [Android helper](https://github.com/google-ai-edge/mediapipe-samples/blob/main/examples/hand_landmarker/android/app/src/main/java/com/google/mediapipe/examples/handlandmarker/HandLandmarkerHelper.kt) | Hand detector initialization and video versus live operation | Server uses ordered video processing. Android inference can later provide capture quality feedback. Keep it off the first recording path until the phone budget is measured |
| [Android camera samples](https://github.com/android/camera-samples) and [OpenCV triangulation source](https://github.com/opencv/opencv/blob/4.x/modules/calib3d/src/triangulate.cpp) | Practical camera patterns and the triangulation implementation | Reference during implementation. Keep original code for session logic, data quality, timeline, review, lesson generation and feedback |

The reviewed examples support individual stages. None of these sources establishes end-to-end accuracy or usability on our two phones. GHOST's proposed contribution is connecting the recorded movement, a freely inspectable lesson, and checks against the recorded physical outcome.

## Official technical references by decision

- [CameraX video recording](https://developer.android.com/media/camera/camerax/video-capture) covers recorder, quality choice, binding and completion. [CameraX transforms](https://developer.android.com/media/camera/camerax/transform-output) explains how analysis and displayed pixels differ.
- [MediaPipe Hand Landmarker](https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker) and [Python setup](https://ai.google.dev/edge/mediapipe/solutions/setup_python) describe image and model outputs and video processing. Check [published Python wheels](https://pypi.org/project/mediapipe/) in the selected Windows environment. A published wheel alone does not verify all packages together.
- [OpenCV calibration](https://docs.opencv.org/4.x/dc/dbb/tutorial_py_calibration.html), [camera geometry](https://docs.opencv.org/4.x/d9/d0c/group__calib3d.html) and [ArUco detection](https://docs.opencv.org/4.x/d5/dae/tutorial_aruco_detection.html) define the intrinsics, projection, corner ordering and plane assumptions.
- [PyAV timing](https://pyav.org/docs/stable/api/time.html) explains PTS and time bases. [FastAPI background tasks](https://fastapi.tiangolo.com/tutorial/background-tasks/) discusses expensive processing. One persistent worker and SQLite keep laptop operation recoverable without a distributed broker.
- [OpenGL ES on Android](https://developer.android.com/develop/ui/views/graphics/opengl/about-opengl) describes GLSurfaceView and renderer lifecycle. [USB reverse forwarding](https://developer.android.com/develop/ui/views/layout/webapps/access-local-server), [network security configuration](https://developer.android.com/privacy-and-security/security-config) and [local network permissions](https://developer.android.com/privacy-and-security/local-network-permission) inform local transport. Check again if moving to LAN or changing target SDK.
- [Official scoring](https://iqoobuilderscup.reskilll.com/) and [terms sections 4–6](https://iqoobuilderscup.reskilll.com/terms/) govern the event. The direct shortlist message provides the five links and exact cutoff. Keep private messages and team credentials out of shared documentation.

## Options evaluated

| Question | Selection | When to reconsider |
| --- | --- | --- |
| Reconstruct every visible surface or use measured joint and part geometry? | A schematic with real 3D movement and known parts supports a repeatable check. Two moving views leave many surfaces unseen | Add scanned object assets or more views once the simple task works. Investigate dynamic scene reconstruction independently |
| Infer depth from a single model output? | Use image observations from both views in one calibrated frame. A hand-relative prediction lacks a measured relationship to the table | Single-view performance may be compared experimentally with independent height data |
| Use an LLM to produce tutorials? | Generate instructions from measured changes and allow teacher edits. The vision model supplies AI hand detections | Add optional language support only after grounding all part names, directions and targets |
| Host video processing in the cloud immediately? | A local worker fits the two-phone demonstration and permits offline replay. Measure before paying for hosting | Remote teachers, mandatory hosted creation or reproducible performance needs could justify managed compute |
| Integrate a full 3D game engine? | Simple geometry and a bounded scene fit the current Kotlin app and native renderer | More complex assets, lighting or interactions could justify an engine after profiling |

## Attribution and package verification for implementation

Create an inventory during the build for each dependency, model, media item and adapted example. Record exact source, revision, licence link, required notice, redistribution status, modifications, where it ships and test result. Include Android native dependencies and codec libraries bundled with PyAV. Preserve required notices. Keep a link and revision for reference-only work separate from code incorporated into the app.

The precise model artifact and its distribution permission remain open. Verify from the selected publisher before adopting it. Do not assume a sample's licence covers model weights. Record the hash and lawful setup procedure. Prefer keeping the model on the laptop so the reviewer app can play a measured lesson without the model. If rights are unclear, choose a documented alternative and repeat landmark tests.

## Planning review results

| Walkthrough | Issue identified | Decision carried into the plan |
| --- | --- | --- |
| Hardware and time | Both phones are busy during teaching and there is no dedicated learner device | Finalize both files before repurposing B. Permit sequential uploads and reset the same kit |
| Measurement | A planar checker may look correct while raised points are wrong. Two timing anchors can fit perfectly even with bad correspondence | Use held-out heights, a moving point, a separate middle flash and real fingertip trials |
| Interoperability | Original v1 uses a top-left, y-down mat and two-dimensional joints | Fix the v2 world transform, sample validity rules, version rejection and cross-platform example |
| User journey | A marker can vanish under a hand and a recorded movie can end before the learner is ready | Separate teaching motion from held endpoints and replay from camera verification. Never advance from elapsed time |
| Privacy and judging | The original offline statement could imply that creator video never leaves the phone. Judges may lack a rig | Disclose the upload to the laptop, bound retention and provide an offline measured lesson for one phone |
| Schedule | Full automation competes with verification and five deliverables | Protect the first real moving step, allow instructor-selected boundaries and reserve the final day for proof and submission |

Outstanding evidence includes physical phone profiles, achievable hand coverage, runtime, exact model licence, quiet-room capture conditions, judge artifact constraints and actual learner benefit. The plan names tests for these. Only implementation and field trials can establish the results.
