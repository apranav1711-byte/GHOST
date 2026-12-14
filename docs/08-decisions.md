# 08 · Decisions, unknowns and reference notes

[Home](../README.md) / [Execution sequence](../IMPLEMENTATION_PLAN.md)

## Decisions to carry forward

| Decision | Status and reason | Reopen when |
| --- | --- | --- |
| D1 GHOST in Productivity | Team choice. Teach a repeatable workshop operation with phones. | Only on a team change of direction |
| D2 Kotlin and a shared Android app | Proposed around confirmed Kotlin experience and two Android phones. One capture path and one reader reduce integration risk. | Native libraries fail on a confirmed device |
| D3 Printed anchors and flat parts | Proposed. A known plane gives a common frame on different desks without a cloud map. | Workshop feedback rejects the fixture, or independent error tests fail |
| D4 Use the hand to teach and the part to grade | Proposed. Visible endpoints are verifiable. A hidden hand contact or technique cannot be judged reliably from a single view. | A separate validated sensing approach exists |
| D5 Portable lesson file | Proposed. Offline, no backend accounts or pairing service. Laptop is available. | Local transfer is blocked or doesn't fit the rehearsal |
| D6 Explicit step boundaries | Proposed. Instructor confirmation prevents incorrect automatic splitting. | Several real lessons establish where automatic segmentation can help |
| D7 Defer continuous 3D and ECHO | Proposed. Calibrated depth needs a separate measurement and both viewpoints. Reverse playback needs its own correctness criteria. | Stable planar release, validated equipment and authorised time |
| D8 Avoid a general 3D engine at first | Proposed. Projected joints can be drawn with Canvas. ARCore, Unity, Gaussian splatting and a cloud reconstruction service would add dependencies without solving part identity or occlusion. | A tested 3D requirement justifies them |

### Open items and who should resolve them

- **Both teammates before submission** — confirm current portal contents, GHOST-only idea link, final scope, use of the bridge as a proxy and the roster. The team will submit the entry through the event portal.
- **A before G0** — record the two phone models privately, camera capabilities, support arrangements and print access. No phone has been inspected.
- **B before distributing any build** — confirm model and library licences including redistribution, document attribution and make sure exported lessons contain no identifying data.
- **Both before pilot** — determine whether a workshop instructor will test the concept. Learn what counts as a costly repeat error. If no independent user is available, explicitly report internal rehearsal only.
- **Team lead on invitation** — verify the exact prototype cutoff, required submission formats, mentor schedule, final carryover policy, permitted data transfer and hardware. Open uncertainties are planning questions, not new organiser rules.

## Primary sources checked on 14 December 2026

### Event

- [Builders Cup programme and rubric](https://iqoobuilderscup.reskilll.com/) — tracks, scoring, prototype on Android, finale on the iQOO 16 and FAQ.
- [Official terms](https://iqoobuilderscup.reskilll.com/terms/) — sections 3–6 cover team formation, dates, original work, attribution, submission, freeze, loan devices and integrity. Check the current terms before action.
- [Participant portal](https://iqoobuilderscup.reskilll.com/portal/#signup) — use the active account's form for current field limits. No credentials or private team links belong here.

### Toolchain and packaging

- [AGP 8.11 release notes](https://developer.android.com/build/releases/agp-8-11-0-release-notes), [Kotlin Gradle plugin compatibility](https://kotlinlang.org/docs/gradle-configure-project.html) and [Gradle JVM support](https://docs.gradle.org/current/userguide/compatibility.html) — basis for the proposed version set. [Android Kotlin support](https://developer.android.com/build/kotlin-support) covers Android compiler constraints.
- [Android 16 KB page guidance](https://developer.android.com/guide/practices/page-sizes) — check both packaged alignment and native libraries. Device checks remain required for this project.
- [CameraX releases](https://developer.android.com/jetpack/androidx/releases/camera) and [the proposed CameraX metadata](https://dl.google.com/dl/android/maven2/androidx/camera/camera-core/1.5.3/camera-core-1.5.3.pom) — a pinned candidate rather than an automatic update.
- [OpenCV Android package](https://central.sonatype.com/artifact/org.opencv/opencv/4.12.0) and [MediaPipe Android metadata](https://dl.google.com/dl/android/maven2/com/google/mediapipe/tasks-vision/0.10.29/tasks-vision-0.10.29.pom) — published dependencies. Java documentation can describe newer 4.x releases. Check the exact installed bindings at G0.

### Camera and inference

- [CameraX analysis](https://developer.android.com/media/camera/camerax/analyze), [output transforms](https://developer.android.com/media/camera/camerax/transform-output) and [CoordinateTransform](https://developer.android.com/reference/androidx/camera/view/transform/CoordinateTransform) — rotation, crop, backpressure and view alignment.
- [MediaPipe Hand Landmarker](https://developers.google.com/edge/mediapipe/solutions/vision/hand_landmarker) — 21 landmarks and processing modes. [Earlier hand coordinate description](https://mediapipe.readthedocs.io/en/latest/solutions/hands.html) explains the approximate hand-centred origin. No output is assumed to be registered to our paper mat.
- [Candidate hand model asset](https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task) — binary file location, version 1. Only response headers were checked. No model has been downloaded or licensed for distribution by this plan.

### Geometry and files

- [OpenCV ArUco detection](https://docs.opencv.org/4.x/d5/dae/tutorial_aruco_detection.html) and [ArucoDetector Java interface](https://docs.opencv.org/4.x/javadoc/org/opencv/objdetect/ArucoDetector.html) — IDs and corner conventions.
- [OpenCV planar homography](https://docs.opencv.org/4.x/d9/dab/tutorial_homography.html) and [camera calibration and reconstruction](https://docs.opencv.org/4.x/d9/d0c/group__calib3d.html) — independent plane and stereo approaches.
- [Android document access](https://developer.android.com/training/data-storage/shared/documents-files) and [secure file sharing](https://developer.android.com/training/secure-file-sharing/share-file) — user-selected files and temporary permissions.

Kit geometry, test thresholds, timings, business hypotheses and milestones are proposed engineering choices. They do not originate from the event rubric or represent measured outcomes.
