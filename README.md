# GHOST · Copy and paste a human skill into reality

**Team ThreeSix · Productivity · Round 2**

[Lesson uploaded and published on Android](https://ghost-threesix.vercel.app/lesson/79caa1c7d3d437a6) · [Live site](https://ghost-threesix.vercel.app/) · [Interactive lesson](https://ghost-threesix.vercel.app/lesson/5b7daec21ec18332) · [Android preview](https://ghost-threesix.vercel.app/Ghost.apk) · [Walkthrough](https://ghost-threesix.vercel.app/walkthrough.mp4) · [Demo script](docs/ROUND2_DEMO.md)

Ghost adds an interactive lesson link to a YouTube tutorial. Open the public lesson without signing in. Select **Open 3D replay**, slow playback to ¼×, pause and drag. Use **Cameras** to check the original stereo recordings.

### Online submission

[Creator studio](https://ghost-threesix.vercel.app/app/#studio) supports short, silent previews from one to three recordings. Depth Anything V2 Small estimates depth independently per camera in the browser. The [uploaded example](https://ghost-threesix.vercel.app/lesson/9979a4da91b648f4) uses one view. The operator dashboard requires a separate private key. See [deployment notes](website/README.md).

The Android preview is an ARM64 debug build. Build with `gradlew.bat -PsubmissionArm64 assembleDebug`. The signed preview and walkthrough are under `website/`. The [local Wi-Fi setup](SUBMISSION_APP.md) is optional. The local calibrated processor uses separate multi-camera reconstruction tools.

### Try Stereo Studio

1. Set up two fixed phones and record the same task using the [capture checklist](CAPTURE.md).
2. Start the local Studio with `python processor/studio.py`. Follow the [Studio guide](processor/README.md) to calibrate the cameras, check the clips and export the replay.
3. Open the exported HTML in Chrome or Edge. Drag to orbit, then select a recorded camera to inspect a fingertip or component. Wide orbits can expose gaps where the cameras had no clear view.

The first breadboard test asks whether a learner can distinguish E12 from E13 using the recorded evidence. The processor has synthetic tests and dataset demos. Validation on the team's own phone recordings and automatic hole identification are still pending. Android lesson playback is implemented and tested in the emulator. The [Round 2 plan](ROUND_2_PLAN.md) describes those milestones.

## Round 1 proposal and alignment lab

Imagine pointing your phone at a workbench and seeing a transparent hand guide you through a task, one move at a time. When you turn a piece the wrong way, an arrow shows you how to fix it.

[Read the proposal](submission/GHOST-ThreeSix.pdf) · [Open the full 48-second concept video](submission/GHOST-Concept.mp4) · [Explore the printable kit](lab/GHOST-Print-Kit.pdf)

![Concept animation showing the same move from a second viewpoint, a reversed part and a corrected placement](submission/GHOST-preview.gif)

*Concept animation. The prototype will start with flat pieces on a printed mat. The animation illustrates the proposed interaction.*

## Why would a workshop need this?

An instructor says, “Put A on the left.” For a trainee sitting across the bench, that spot is on the right. Rewinding the video shows the same angle. The trainee has to translate the instructions to their own desk or ask the instructor to come over.

GHOST aims to let a vocational instructor teach the same setup across several benches while each trainee practises at their own pace.

## How the proposed lesson works

| Step | What happens |
| --- | --- |
| 1. Teach | An instructor moves a part. On-device AI tracks the hand. The instructor confirms each step. |
| 2. Share | The first phone saves a small file with timed hand movements and part positions. The workshop video can stay private. |
| 3. Replay | The learner points a second phone at a matching mat. Four printed corners help the phone draw the recorded hand in the correct place from the learner’s viewpoint. Replay works offline after transfer. |
| 4. Try | The learner pauses the hand and places the part. The camera reads a marker on each piece to check its identity, location and orientation. If a marker disappears, the check waits. |

## The challenge for our first prototype

A judge chooses which support goes on the left of a three-piece bridge. We record the choice, switch desks and replay the lesson from the opposite side. Then we deliberately turn the correct support backwards.

The phone should flag the rotation, show the correction and advance only after a stable match. If the judge changes the order, the next recording should teach the new sequence without any changes to the app.

## Android alignment lab

[Build instructions](BUILD.md) · [Kotlin source](app/src/main/java/com/threesix/ghost) · [Unit tests](app/src/test/java/com/threesix/ghost) · [Android test](app/src/androidTest/java/com/threesix/ghost)

The current build checks a reference layout in memory. Hand recording and lesson transfer are planned features.

### What we have tested

Our first Android engineering build uses Kotlin, CameraX and OpenCV. Nine local tests passed for placement and timing rules. One Android emulator test detected the seven printed markers in a generated image at four rotations and rejected a view with one corner covered.

**Still to prove on physical phones** — camera alignment under real lighting, recording and replaying an instructor’s hand, and transferring a complete lesson between two phones. These early checks do not establish learner outcomes.

## How we’ll measure the benefit

Learners will try two comparable layouts, one with GHOST and one with a video. We’ll alternate which comes first. An observer will count incorrect placements, requests for help and time to finish. We’ll also measure how much effort the instructor spends setting up the lesson.

## Where this could go

Once flat assembly works reliably, we want to test two calibrated phone cameras for movements above the table. We’ll measure height against known reference points before claiming full 3D replay.

## Explore the project

| Material | What it covers |
| --- | --- |
| [One-page overview](submission/GHOST-One-Page.pdf) · [Short pitch](submission/Idea.txt) | The workshop problem and the proposed demonstration |
| [Delivery plan](IMPLEMENTATION_PLAN.md) · [Schedule](docs/09-delivery.md) | Milestones and acceptance criteria |
| [Product](docs/01-product.md) · [Stack](docs/02-stack.md) | User flow and technology choices |
| [Architecture](docs/03-architecture.md) · [Lesson format](docs/04-lesson.md) | Camera alignment, replay and data handling |
| [Physical kit](docs/05-lab.md) · [Tests](docs/06-validation.md) | Print dimensions and validation plan |
| [Technical decisions](docs/08-decisions.md) · [Generator scripts](tools/) | Design tradeoffs, references and original media sources |
 
## One-minute electronics replay

[Source recording](https://huggingface.co/datasets/humyn-labs/APAC-Egocentric-Stereo-Labeled/blob/main/videos/49bcaace-d2b6-4095-a413-8e4dfbffaf5a_sbs_rectified.mp4) by Humyn Labs, APAC Egocentric Stereo, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Save as tmp/original-stereo.mp4. With the processor dependencies, FFmpeg on PATH and local depth model installed, run from the repository root.

```powershell
python processor/stereo_chapters.py tmp/original-stereo.mp4 output/round2 --credit "Humyn Labs · APAC Egocentric Stereo · 49bcaace · CC BY 4.0 · resized and reconstructed in Ghost"
python -m http.server 8190 --bind 127.0.0.1 --directory output/round2
```

Open http://127.0.0.1:8190/ and press Play. Each chapter loads separately. The 729 sampled frames use a rectified stereo pair at 960×540 per eye. Stereo support averages roughly 53% of the image. Compare the camera views for detail around occlusions. This benchmark bypasses automatic phone calibration. The long replay files are generated locally.
