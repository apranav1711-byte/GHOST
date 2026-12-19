# Ghost submission app

Ghost adds an interactive 3D companion to a professional's YouTube tutorial. The Android app packages the existing Ghost design and example lessons. Your laptop hosts the lesson library and processes source recordings. Both phones and the laptop use the same Wi-Fi.

## Run

1. From D:\iqoo run `python processor/lesson_server.py` and keep the laptop awake.
2. Install `output/GHOST-Submission.apk` on each Android phone (Android 8 or newer).
3. Open Ghost â†’ Connect laptop â†’ enter `http://192.168.1.12:8188`. Check `ipconfig` if the laptop address changes. If Windows asks, allow Python on your private network. Guest Wi-Fi with device isolation will not work.
4. Browser preview: `http://192.168.1.12:8188/app/`.

## Professional flow

Open Professional â†’ Create profile â†’ New lesson. Enter your title, description, category and optional YouTube watch link. Then select one source:

- Camera recordings: **Automatic Â· three videos** is now the default. Upload three original recordings; no camera JSON, marker mat or flash times. Choose a moving tutorial (fixed phones recording the same action, with shared audio) or a still scene (nothing changes between views). The experimental backend estimates camera lenses/poses, aligns moving lessons using shared audio, and generates depth on the laptop GPU. It rejects ambiguous timing or insufficient visual overlap. See [AUTOMATIC_WORKFLOW.md](AUTOMATIC_WORKFLOW.md).
- Advanced calibrated phones and already rectified stereo remain available in the Processing menu. A YouTube URL alone cannot reconstruct the scene.
- Existing Ghost replay: upload a textured HTML replay exported by the laptop processor.
- Submission example: demonstrate publishing immediately with credited Humyn Labs footage.

Wait for Ready â†’ preview the replay â†’ Publish lesson â†’ Copy description link. Paste the HTTP lesson link into your YouTube description manually.

The existing processor handles reconstruction. This app adds uploading, job status, a persistent library and sharing; it does not improve the underlying depth accuracy. Processing runs one job at a time. Interrupted jobs become retryable after server restart. Source uploads are removed after processing; resulting replays and lesson metadata remain in `captures/library/`.

## Learner flow

Tap the description link while on the same Wi-Fi. The lesson opens in the browser, with an **Open app** button that opens the matching lesson in Ghost. This local prototype uses a custom deep link, not verified HTTPS app links. If YouTube's embedded browser blocks the button, open the link in the system browser or paste it into Ghost's lesson-link field.

Open 3D replay â†’ pause â†’ drag to orbit â†’ zoom â†’ compare Camera A/B for fine contact details. Save lessons for later. Saved lessons are bookmarks; server lessons still need the laptop. The three bundled examples work offline.

## Demo script

1. Show the professional workspace and create an example lesson.
2. Preview, publish and copy its description link.
3. Open that link on the second phone as a learner.
4. Tap Open app, pause the replay, rotate, zoom and compare the original camera view.
5. Explain that source recordings are uploaded over Wi-Fi to the laptop for reconstruction.

Use your own YouTube tutorial URL when presenting the real workflow. The sample footage is Humyn Labs APAC Egocentric Stereo, CC BY 4.0; it is not footage recorded by Team ThreeSix.

## Submission scope and limits

- Local Wi-Fi demonstration only: judges outside this network cannot open laptop links. Submit the APK, repository and a recorded walkthrough for remote evaluation.
- Professional identity is a device-stored key scoped to a laptop server. Clearing app storage loses that identity; there is no cloud login or account recovery.
- Anyone on the network can view published lessons. Use a trusted private Wi-Fi network.
- Reconstruction is best within recorded viewpoints. Hidden surfaces, fingertips, wires and small contacts can still be inaccurate. Original camera views are the reference.
- Current APK is a debug-signed submission build, not a Play Store release.

## Implementation

Android Kotlin shell, AndroidX WebKit, packaged HTML/CSS/JavaScript UI; FastAPI, SQLite and the existing Python reconstruction pipeline on the laptop. No cloud service is required. Existing CameraX/OpenCV lab activity is preserved in source.

Build: `./gradlew.bat assembleDebug testDebugUnitTest lintDebug` with Android Studio's JBR as JAVA_HOME and the Android SDK as ANDROID_HOME.
Backend checks: `python -m unittest discover -s processor -p test_lesson_server.py`.

Validation covers creator publishing, guest replay, saved lessons, ownership, unpublished access, failed-import retry, processing failure cleanup, APK build, Android lint/unit tests and emulator Wi-Fi/deep-link flow. Physical-phone performance and cross-device Wi-Fi connectivity still need a final check on your phones.


## Multiple uploads

The automatic picker accepts 3–12 videos, up to 440 MB each and 2 GB combined.
All clips are evaluated for visual overlap. For more than three clips, the backend
tries up to six ranked groups of three; a successful replay reports which uploaded
videos were used. This is viewpoint selection, not fusion of all 12 videos.
Weak overlap/alignment can still fail. Moving tutorials require shared audio.
The Android file chooser permits multiple selection. Use the updated APK.
