# 02 · Android stack and readiness

[Home](../README.md) / [Architecture](03-architecture.md) / [Primary references](08-decisions.md)

**14 December 2026** — CameraX and OpenCV now compile in the [first build](../BUILD.md). The table includes planned dependencies for later milestones. MediaPipe and serialization are not part of the diagnostic APK.

## Proposed build contract

| Area | Choice | Reason and check |
| --- | --- | --- |
| IDE and runtime | Android Studio, embedded JBR 21, source and Kotlin JVM target 17 | Keep Java and Kotlin targets equal. Gradle 8.13 can run on 21. Check the Gradle JVM on each laptop. |
| Build | Gradle wrapper 8.13, Android Gradle Plugin 8.11.1, Kotlin Android 2.2.21, Kotlin DSL | Compatible published ranges. Reuse the stable local Gradle distribution. Set a wrapper checksum at implementation. |
| Platform | compileSdk 36, targetSdk 36, proposed minSdk 26, default build tools 35.0.0 | Confirm both phones meet the floor, permissions and native ABI. Avoid constraining ABI until inspected. |
| UI | Single activity, Android Views, ViewBinding, PreviewView and an overlaid custom Canvas View | One coordinate path for camera and teaching graphics. A projected skeleton only needs lines and circles. |
| Camera | androidx.camera camera-core, camera-camera2, camera-lifecycle, camera-view, all 1.5.3 | Preview and latest-frame analysis. Keep versions identical. |
| Mat and pieces | org.opencv:opencv:4.12.0 Android AAR | ArUco detector, perspective transform, robust fit, later pose estimation. No separate native toolchain in the initial plan. |
| Hand model | com.google.mediapipe:tasks-vision:0.10.29, Hand Landmarker float16 bundle v1, CPU first | One hand, ordered analysis frames. On-device inference with locally packaged model after terms review. |
| Android host | androidx.activity:activity-ktx:1.10.1, Lifecycle runtime and ViewModel KTX 2.8.7, kotlinx-coroutines-android 1.9.0 | Lifecycle state, isolated analysis executor and UI state flow. Inspect resolved transitive versions. |
| Persistence | Kotlin data classes, kotlinx-serialization-json 1.8.1 and Kotlin serialization plugin 2.2.21 | Bounded versioned JSON and atomic local files. No database needed for a handful of lessons. |
| Tests | JUnit 4.13.2, AndroidX test runner 1.6.2 and ext:junit 1.2.1, Android Studio Profiler | Local domain tests, real device camera checks and repeatable performance traces. |
| Transfer | Storage Access Framework create/open document, laptop USB file transfer | Clear explicit handoff without cloud accounts. Android sharesheet with temporary URI grants is optional. |
| Repository | Dedicated GHOST-only root on build approval, one app module and test source sets | Package boundaries before Gradle modules. Keep docs in that root. |

The working title is GHOST. Use a team-owned application ID after confirming ownership. No new server, API keys, Python inference service, Unity runtime, ARCore dependency or paid credits are required for the planned floor.

## Initial machine inventory before the first sync

Read-only checks on the planning laptop found Android Studio AI-252, bundled Java 21.0.8, SDK platforms 33, 34 and 36, build tools 30.0.3, 34.0.0, 35.0.0 and 36.1.0, platform tools 36.0.0 and a Gradle 8.13 distribution directory. The shell did not resolve adb by name. Use Studio's configured SDK location or its platform-tools executable when authorised. Do not infer the Gradle JVM from the system Java shortcut.

The inspected cache contained AGP 8.7.3 and Kotlin 2.0.21. The planned camera, hand and OpenCV versions were not present in the inspected module directories. Budget an online dependency sync before any offline rehearsal. Google Maven or Maven Central returned metadata for the proposed AGP, Kotlin, Activity, CameraX, OpenCV and MediaPipe versions. The model URL answered a headers-only request. This does not prove runtime, licensing, native compatibility or inference speed.

## G0 readiness sheet for physical devices

| Check | Phone A, instructor | Phone B, learner |
| --- | --- | --- |
| Model, OS/API, CPU ABI, page size | Unchecked | Unchecked |
| Rear 1x camera, orientation, stable 720p-class analysis | Unchecked | Unchecked |
| Available storage, sustained heat, charging cable | Unchecked | Unchecked |
| Native libraries load and hand model opens without network | Unchecked | Unchecked |
| Mat fits at intended distance, markers sharp, no glare | Unchecked | Unchecked |
| Can transfer a lesson locally and open it in app | Unchecked | Unchecked |

1. Check SDK location, JBR selection, physical phones, cables with data support and stable holders. Confirm supported phone debugging and file transfer with the owners. Record only aliases A and B in shared notes.
2. In a dedicated GHOST workspace, create the smallest Views app. Use Google Maven, Maven Central and the Gradle plugin portal where necessary. Resolve the pins, inspect dependency reports, verify the wrapper checksum and record a lock or verification metadata. Avoid dynamic versions.
3. Load OpenCV, verify the Java ArUco classes and open Hand Landmarker on both phones. Check packaged native libraries in APK Analyzer for each used ABI and 16 KB alignment, including transitive libraries. Verify ZIP alignment independently. Test launch on the actual devices. Do not mask conflicts with indiscriminate packaging exclusions.
4. Verify the exact model source, release, permitted uses, redistribution terms and required notices. Save its SHA-256 after download and repeat verification on the other build environment. Confirm the asset opens from the installed package with no network. Record library and model licences separately in third-party notices before distribution.
5. If resolution fails, identify the offending artefact and its declared requirements. Change only the affected pin or coherent family, re-run both device checks and update this sheet. A model failure leaves a geometry experiment, not a finished GHOST demo.
6. Freeze the working set. Check a fresh build from the documented instructions and a cached offline rebuild. A successful offline app run is a distinct test.

## Future package layout

| Package | Owns | Must not own |
| --- | --- | --- |
| camera | Permission, PreviewView binding, analysis frames, timestamps and transforms | Lesson policy |
| vision | Marker observations, mat estimation, hand inference, quality flags | UI or storage |
| domain | Mat units, typed poses, step rules, clocks and transitions | Android types or native Mats |
| lesson | Validation, versioned encoding, private files, import and export | Assessment decisions |
| ui | Teach, review, learn and overlay drawing | Inference or blocking I/O |
| diagnostics | Local timings, frame counts, check reasons and test-only overlays | Raw imagery or identity |

