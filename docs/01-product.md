# 01 · Product and experience

[Home](../README.md) / [Plan](../IMPLEMENTATION_PLAN.md)

## The job

A workshop instructor sets up the same bench repeatedly for new learners. A learner watching an overhead video must mentally rotate the demonstration, find the right piece, hold a phone and remember the sequence. A placement can look right while the part is turned backwards. GHOST should let the learner keep looking at their own surface, see a motion at the right location and get a correction before continuing.

Start with **one instructor teaching one repeatable flat assembly**. A training centre or workshop supervisor is the prospective buyer. The hypothesis is that a reusable lesson reduces repeated demonstrations and interruptions. Ask instructors how they teach now, what mistakes require intervention and whether printing a mat is realistic. No interviews, adoption, savings or willingness to pay have been established.

## One lesson, three moves

Use the [kit](05-lab.md). A bridge silhouette is a safe tabletop proxy for a placement and orientation task in a vocational workshop. Everything stays flat. The two supports look similar but carry different IDs, colours, printed letters and arrows.

1. The instructor chooses one support and slides it from its starting dock to the left position. The arrow points up in mat coordinates. The instructor lifts their hand and accepts the captured end pose.
2. The instructor moves the other support to the right, optionally turning it half a turn. The learner will have to match that orientation.
3. The instructor centres the wide deck above the two supports. The learner completes the lesson only when all three final poses are visible and correct together.

A judge may choose which support moves first, the first side and the final arrow directions. Those decisions come from recorded marker poses. Demonstrate two different recordings with the same app. Repeating the steps on a second mat from a new angle is the core proof.

## Screens and states

| Screen | What the person sees | Action and recovery |
| --- | --- | --- |
| Home | Teach, Learn, saved lessons with step counts, local-data notice | Create, open, import or delete. Ask for camera only when entering a camera flow. |
| Setup | Full mat outline, corner checks, required piece IDs, hand model readiness | Show the missing corner by name. If permission is denied, retain non-camera features and explain how to retry. |
| Teach | Live preview, current step, tracked hand, highlighted selected piece | Select the piece, capture a still start, move once, remove hand, confirm the stable result. Retake only this step. |
| Review | A short replay for each move, missing-hand warning, source and destination | Approve, retake, save locally, then explicitly export. Show a short lesson ID and revision. |
| Learn | Align the matching mat, verify start arrangement, play the recorded hand, then show a dashed target | Replay or pause. A large Try control moves to checking. Never advance based on playback time. |
| Check | Target outline, current arrow, one correction at a time, progress such as 2 of 3 | Prioritise lost view, changed previous piece, wrong part, position, then rotation. On success, offer Next. |
| Complete | Three verified moves, replays, elapsed time and corrections | Restart, keep or delete the lesson. Clearly identify any unverified steps in practice mode. |

### Interaction details

- One dominant camera view. Place controls outside the mat. Use a solid outline for a recognised real part, dashed outline for a target and a fading skeleton for the teacher. Fade the hand before the learner places a part.
- Show part letter, arrow and plain text as well as colour. Aim for 48 dp controls, labelled buttons and a high-contrast overlay. A small vibration can reinforce success if supported. No audio dependency.
- Use cues such as “Show the top right marker”, “Move A into the dashed outline”, “Turn B half a turn” and “Lift your hand to check”. Draw a curved arrow for rotation and avoid confusing camera-left directions.
- For a two-person demo, the teammate can hold the phone while the learner uses both hands. For independent use, a stable overhead holder is a usability dependency to validate. Keep it visible in the pitch.
- Pausing or backgrounding freezes the lesson clock, clears check timers and invalidates camera geometry. On return reacquire the mat and recheck the current step. Restart a partially captured move after interruption.

## Scope by value

| Layer | Deliverable | Evidence required |
| --- | --- | --- |
| Required | Record actual hand traces, save and transfer three steps, anchor to a second mat, reject a wrong placement, resume correctly | Real two-phone run, changed lesson and negative checks |
| Usability | Pause, replay, retake, understandable recovery, accessible labels, local deletion | A new learner can recover without developer controls |
| Optional | Slower replay, short lesson gallery, richer cues, calibrated two-view key poses | Core tests remain green and enough rehearsal time remains |
| Later | Two-hand work, stacking, marker-free objects, true occlusion, reverse lessons, remote classes | New tracking and user studies |

Do not expand this into a general-purpose skill model or a safety-critical training system. A passing check establishes a visible part pose at a checkpoint. It cannot judge pressure, hidden connections, technique quality or whether the learner followed the exact hand path.

## Value test after the prototype

Compare the lesson with an equally clear video using the [paired test](06-validation.md). If instructors report setup takes longer than repeating the lesson, investigate reusable mats and lesson reuse before adding features. After the Cup, pilot one real, non-critical fixture with one willing training centre. Evaluate supervision time, setup time per new lesson and repeat use before considering a per-site lesson library subscription.
