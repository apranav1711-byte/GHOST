# GHOST · Delivery plan

**Round 2 is now active.** Use the [interactive video plan](ROUND_2_PLAN.md) for the two-camera architecture, circuit-board inspection tests and submission schedule. The material below preserves the earlier single-camera proposal.

**14 December 2026 · First engineering build authorised.** [Project proposal](submission/GHOST-ThreeSix.pdf) · [Detailed schedule](docs/09-delivery.md) · [Acceptance tests](docs/06-validation.md)

**The proof** — An instructor chooses the order, records it, and hands the lesson to a learner at an identical mat. A phone across the table must guide the correct move, reject a reversed piece and stop checking when it loses the reference. Change the order and repeat without changing code. The target is one repeatable bench setup with fewer instructor interventions.

## Keep the rounds separate

1. **Now · Idea round.** Team manually submits the paragraph, viewable PDF and optional labelled animation by 15 December, 23:59 IST. No production app claims. Start local feasibility work with the printed kit, pose maths and a camera diagnostic. Preserve dated changes.
2. **16–20 December · If shortlisted.** Team checks any new restrictions with the mentor and confirms the exact cutoff. Build and measure the actual lesson prototype. If earlier experiments cannot carry over, rebuild the permitted parts in the round. Reserve four hours for the submission itself.
3. **22–27 December · If invited.** Confirm roster, RSVP, allowed carryover and supplied-device rules. Rehearse in the 30-hour final window and freeze when instructed. [Official terms](https://iqoobuilderscup.reskilll.com/terms/)

## Gates in dependency order

| Gate | Owner and work | Proof needed before claiming success |
| --- | --- | --- |
| G0 · toolchain | Both. Pin SDK and dependencies, inspect model terms, build offline after initial sync. | Clean APK, checks and offline launch of native vision and hand model on A and B. |
| G1 · mat | A. Print two kits at 100%. Verify marker geometry and preview orientation. | 54 independent points. At least 51 usable, median error ≤3 mm, p95 ≤6 mm. Cover any corner to suppress the overlay. |
| G2 · decisions | B. In parallel with G1, test piece identity, distance, shortest angle, stability, timeout and rechecks. | No stale or hidden part can pass. Confirm the worked example, wrong order and reversed tile. |
| G3 · one move | Both. Record an actual 21-point hand trace with instructor-defined boundaries. Reproject it at a new angle. | Replay a fresh trace on the same phone. Reject a wrong turn and accept its correction. A target alone is insufficient. |
| G4 · three moves | B owns validated local file exchange. A owns tracking quality. | A to B and B to A. Two distinct orders, relaunch, corrupted-file recovery and deletion, with no video in the lesson. |
| G5 · measurement | Both. Freeze thresholds, test errors, loss, privacy, heat and a small counterbalanced comparison against video. | ≥27/30 clean matches, 0/30 wrong passes, ten minutes on each phone. Report incomplete runs and learner outcomes separately. |
| G6 · release | Both verify from a clean checkout. Keep a tested fallback. | Three uninterrupted rehearsals including one cold start, actual demo footage, accurate limitations, licence notices and working links. |

**Critical path** — G0 → G1 and G2 → G3 → G4 → G5 → G6. Until G1 works, improve geometry before adding playback. A failed G2 blocks automatic grading. A failed G4 means a labelled same-phone demo only. Freeze extra features ahead of the delivery buffer.

## Non-negotiable design decisions

- One Kotlin app with Teach and Learn. The laptop transfers a file if necessary. No cloud account or backend. Two marked A4 mats establish the same coordinates.
- Save teacher-observed end poses, never a prewritten answer. Grade all required parts using independent measurements. A visible hand teaches motion but cannot prove correctness.
- Hold within 8 mm and 12 degrees for 500 ms with at least five distinct observations. Missing or late data resets the dwell. Never use the last good frame as proof.
- First demonstrate flat placements. Treat any 3D reconstruction as a separate experiment after G6 with calibrated cameras and [independent height tests](docs/05-lab.md). Cut it first under time pressure.
- Track wrong placements, help requests and completion time against video. A small rehearsal is evidence about that rehearsal only. Log configuration, aliases, denominators and failures. Keep personal information out.

## Handoff

Round 1 files checked locally. No portal changes or uploads. Next engineering evidence belongs in [build notes](BUILD.md). See [stack](docs/02-stack.md), [camera pipeline](docs/03-architecture.md) and [file contract](docs/04-lesson.md) for implementation details.
