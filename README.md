# GHOST · Copy and paste a human skill into reality

**Team ThreeSix · Productivity · Round 1 proposal**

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
