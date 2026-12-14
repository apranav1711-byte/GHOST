# Prototype and finale runbook

[Active plan](../IMPLEMENTATION_PLAN.md)

## Five-day prototype plan

For shortlisted teams, 16–20 December 2026. Time boxes are internal planning estimates per person across a two-person team. They are not official session times. Confirm the actual deadline on invitation and reserve the last four hours before that cutoff for delivery. If the available window shrinks, follow the cut order below.

### Day 1 · 16 December · G0, G1 and G2

**First 90 minutes after approval.** Confirm physical supplies and phone capabilities. Establish the clean project, toolchain and repeatable build. Mount the camera or appoint a holder. Install and launch the smallest test build on both phones. Resolve native-library and model loading before polishing anything. Capture evidence for [T00](06-validation.md).

**Next 3–4 hours.** A prepares and measures the [kit](05-lab.md), binds the preview, detects board IDs and projects a crosshair. B implements the [lesson types](04-lesson.md), angle and dwell rules, validates a synthetic changed lesson and prepares a debug view of the board and part poses. Both agree the observation boundary before integration.

**Last 1–2 hours.** Run the opposite-side test first. Compare projected crosshairs, switch devices, cover an anchor and restore it. Verify a live hand produces a real skeleton on both phones. Check the target remains on paper after moving the phone.

**Exit** — G0 both phones load camera, OpenCV and hand model. G1 matched corners with no mirror, demonstrated loss recovery and preliminary T02 readings. G2 domain tests pass on the worked example and its inverse. If alignment fails, fix crop, orientation, print and mapping before adding recording.

### Day 2 · 17 December · G3

**Morning, 3 hours.** A produces ordered, timestamped hand samples in mat coordinates and independent start/end piece poses. B builds the setup, selection, recording, Finish, retake and review states. Store only derived data.

**Afternoon, 3 hours.** Record one actual move. Take the piece away, move the phone to the opposite side, replay the trace and ask someone to restore the part. Reuse Learn's checker for a local one-step preview in review. A preview never counts as an exported full lesson.

**Exit** — One genuine recording survives a viewpoint change. A wrong orientation fails, then correction succeeds. Record how long it took, gaps and errors. If the hand trace drifts while the target stays correct, reduce capture angle, keep the hand near the surface and retake. Do not confuse either correction with a valid depth measurement.

### Day 3 · 18 December · G4

**Morning, 3 hours.** A tunes marker visibility, continuity and jitter using development examples. B completes the three-step chain, versioned file reader, explicit export, private save, import and deletion. Confirm a fresh installation on B opens the lesson.

**Afternoon, 3 hours.** Transfer two different lessons and test both directions. Introduce screen reversal, wrong piece, wrong turn and tracking loss. Reopen the app and finish the lesson. Capture a clean end-to-end recording on permitted prototype devices using demo-only data.

**Exit** — T04 and T05 pass, with a visibly different first step when the teacher changes it. Save a known-good integrated revision. If transfer fails, retain local replay as a disclosed fallback while isolating the failure. Do not start 3D.

### Day 4 · 19 December · G5

**Morning, 3 hours.** Freeze thresholds and run T01–T03 and T06 on held-out positions. A measures geometry and throughput. B records expected and actual outcomes without using app verdicts as ground truth. Stop on false passes.

**Afternoon, 3 hours.** Run the two ten-minute performance loops, interruptions, privacy checks and learner comparison if volunteers are available. Keep a short issue list ordered by demo impact. Any fix to a checker threshold requires a new configuration record and a separate retest.

**Exit** — T00–T07 and T09 have results. A first complete rehearsal works. Ensure remaining time protects the submission. If core tests fail, apply the [failure plan](06-validation.md) and adjust claims.

### Day 5 · 20 December · G6

- Freeze features. Reproduce a clean build, install the release candidate, confirm airplane-mode function and run T08 three times. Recheck prior failures and any affected tests.
- Finish the video, deck, setup instructions, test results, notices and repository handoff. Keep verification and fallback behaviour visible. Use the actual portal requirements for formats and durations.
- Have the other teammate open every requested link independently. Match the video, deck and repository to the same tested revision. Check no private files or irrelevant competition data are present.
- Reserve the delivery buffer. Only upload or submit when authorised. Record the receipt and exact revision. Do not leave the only copy on the competition device.

**Exit** — The team has a tested revision and explicit pass/fail record, a reviewed package and, once submitted, a verified receipt. No new feature after freeze.

## Time pressure and escalation

| Situation | Decision |
| --- | --- |
| One hour lost to toolchain setup | Both inspect the smallest failure. Return to checked pins. Isolate native dependencies individually before changing versions. |
| No reliable mat by end of day 1 | Fix the setup and limit viewpoints. Allow a labelled fixed-camera experiment, never claim cross-view portability until tested. |
| No trace by day 2 | Use stable start/end hand key poses and deliberate pauses. A target outline alone is an interaction test, not hand capture. |
| No cross-device demo by day 3 | Preserve same-device replay, use explicit file transfer and report the limitation. Freeze scope. |
| Any false pass or privacy issue | Stop adding features. Disable untrustworthy automatic checks or persistence until resolved. |
| Time remains | First improve retake, recovery and readability. Explore S1 only on a separate revision after core release rehearsal and within an allowed window. |

Cut the depth experiment first, followed by visual effects, optional sharing routes, advanced replay controls and cosmetic refinements. Protect real capture, correct coordinate mapping, explicit feedback, privacy, independent checks and a working phone demonstration. Record any reduced scope in the pitch.

## Final · 26–27 December if invited

Check RSVP and current rules on 22–23 December. Confirm exactly what can carry over. Follow any tighter organiser times. This is a 30-hour elapsed window, including handover, mentor reviews, breaks and pitching. Schedule sleep and breaks in shifts.

| Elapsed hours | Objective | Evidence before moving on |
| --- | --- | --- |
| 0–2 | Check handover conditions, permitted data, permitted reuse and supplied phones | Permissions recorded, working camera and known freeze time |
| 2–8 | Rebuild or adapt permitted work on iQOO 16. Prioritise board projection and hand model | Live trace and stable overlay on event device |
| 8–14 | Record, replay and verify a new move, then full sequence | Changed lesson, deliberate wrong turn and recovery for mentor review |
| 14–20 | Fix measured latency, lighting and native issues. Test transfer if permitted | Reliable full run, selected fallback and measured performance |
| 20–24 | Execute negative checks, rehearsal and second review as scheduled | Clear pass/fail record, scope frozen |
| 24–27 | Finalise permitted repository, video and slides before actual freeze | Open working links, correct revision and submission confirmation |
| 27–30 | Allow for organiser schedule, rehearsals, live pitch and return duties | No edits past freeze. Return devices as instructed. |

If a fresh final build is required, compress to a one-step live vertical slice first. Retain the correctness and privacy gates. Do not present a prototype recording as the live final build.

