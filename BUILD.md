# GHOST Android · first engineering build

**Scope** — This lab tests whether a phone can measure a physical layout and reject a misplaced part. Its reference is an observed arrangement held temporarily in memory. It does not yet record hand landmarks, save a lesson or play one on another device. The film in the submission folder illustrates the proposed experience.

## Reproduce

Use Android Studio with SDK 36, Build Tools 35.0.0, JDK 17 or compatible newer Gradle runtime (tested with Studio JBR 21). Set ANDROID_HOME to the SDK directory if Android Studio has not supplied local.properties. The wrapper checks the Gradle 8.13 distribution hash. An initial sync needs network access.

```powershell
.\gradlew.bat testDebugUnitTest assembleDebug assembleDebugAndroidTest lintDebug
```

Use Android Studio Run on a development phone. For the native test with a dedicated Android test emulator as the only connected target, run the following.

```powershell
.\gradlew.bat connectedDebugAndroidTest
```

The output under app/build/outputs/apk/debug is a local debug APK for engineering. Leave it out of Round 1.

## Test the mat

1. Print [the three-sheet kit](lab/GHOST-Print-Kit.pdf) on matte A4 landscape at actual size. Measure the 100 mm rule. Cut the three parts from page 2, keeping the quiet margins. Use page 3 on its own for alignment checks.
2. Enable the rear camera inside GHOST Lab. Fill the view with the mat while keeping every corner visible. Look for the green outline. With no pieces on page 3, compare the nine projected crosses against the print.
3. Put the parts on page 1. When the layout stabilises, save the reference. Move one part, then restore its position but turn it around. Look for different move and turn cues. Rotate it back and hold steady.
4. Cover a corner or part. The app should stop confirming a match. Repeat from across the desk. Reset to choose a different reference. The saved layout is lost on activity recreation or restart.
5. Record the results using [the test plan](docs/06-validation.md). Test each real phone before reporting performance. Neither an emulator nor a generated image measures optical accuracy.

The optional tool tools/kit.py recreates the PDF and Android test image. It uses Python with NumPy, OpenCV including aruco, ReportLab and PyMuPDF. These are development-only packages. The Android app has no Python dependency.

## Evidence and limits

- Local Android debug and test APKs compiled. Nine JVM tests check geometry, angle wrap, position tolerances, freshness, dwell, missing parts, identity and invalid inputs.
- One instrumented test on a read-only x86_64 API 36.1 emulator loaded the actual OpenCV Android library, decoded the generated kit at four rotations, checked flat part coordinates and rejected a covered corner. The app launched on the emulator. The physical camera and preview transform remain unverified.
- The generator separately verified the three rendered sheets and all seven IDs in four upright/rotated composites. APK ZIP alignment passed the 16 KB check. Native-library alignment and runtime performance on both physical phones remain open.
- G0 and G1 are partial. G2 has an initial tested checker. Before G3, check the real mat and the hand model licence, native compatibility, timing and offline loading. No model weights, personal recordings, portal data or signing secrets belong in a public repo.

## Components and credit

[AndroidX CameraX](https://developer.android.com/jetpack/androidx/releases/camera) supplies camera frames and preview transforms. [OpenCV 4.12.0](https://central.sonatype.com/artifact/org.opencv/opencv/4.12.0) supplies marker detection and planar geometry. See [OpenCV licensing](https://opencv.org/license/) and [AndroidX](https://android.googlesource.com/platform/frameworks/support/+/androidx-main/LICENSE.txt). Test tooling uses [JUnit](https://junit.org/junit4/license.html). Preserve dependency notices and review third-party terms before distributing a binary.
