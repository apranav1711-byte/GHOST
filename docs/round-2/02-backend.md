# 2 · Backend and lesson contract

> Earlier hand and bridge baseline. Use the [interactive video plan](../../ROUND_2_PLAN.md) and guides 7–9 for current priorities and acceptance tests.

[Plan](../../ROUND_2_PLAN.md) · [Capture](01-capture.md) · [Android](03-android.md)

## Deployment and responsibilities

Run the prototype backend on the laptop. One FastAPI service handles transfers, review and status. A separate Python worker claims a SQLite job and runs the same pipeline used for early file-based trials. Avoid decoding inside an HTTP request. Keep the workstation awake during capture and processing. The app continues offline after lesson download.

**First transport** — Connect each authorized development phone over USB. For each device individually map device port 8080 to laptop port 8080 with ADB reverse using that device's serial. The service listens only on laptop loopback. Use a development-only Android network policy limited to localhost, with INTERNET permission and no general cleartext exception. Verify a health request from both phones. Reapply the mapping after reconnect. With one cable, upload sequentially after recording. For manual recovery use the document picker and local files. No debugging setup is needed to play a downloaded lesson.

**Portable review path** — A judge with one phone can open a bundled, consent-cleared measured lesson in airplane mode. Include a print kit link and an import option. Clearly mark when a lesson was preprocessed. If the portal requires a hosted creation path, use the same API behind TLS with upload limits, authentication, persistent private disk and a worker on a suitable host. Check network time and quotas first. Do not send videos to the marketing website. No hosted service is assumed available for judging.

## Build sequence

1. Define typed request, draft and lesson records, errors and fixed kit definitions. Produce matching valid and invalid fixtures for Kotlin and Python. Compare round trips by values, IDs, masks and time units. Keep measured and synthetic fixtures distinct.
2. Separate the processing entry point from transport. It consumes A/B MP4 paths, profile hashes and setup selections and returns a quality report, step candidates and preview. Exercise it on local clips before wrapping it as a job.
3. Create tables for sessions, role grants, clips, calibration profiles, jobs, draft revisions and approved lesson hashes. Use random opaque IDs, unique constraints on session plus role and on job input fingerprint, and transactional state changes. Store binary files by server-generated paths outside the repo. Never derive paths from filenames.
4. Add session pairing and upload endpoints. Stream to temporary disk with a running byte counter and SHA-256. Validate actual media, copy into final place atomically and persist metadata. Never store complete decoded movies in RAM.
5. Add durable job scheduling. One worker claims the oldest queued row atomically, stamps a lease and updates a heartbeat. Save phase progress and diagnostic counts. A lost 60 s lease permits one clean restart after fencing off the old attempt. Acquire a new attempt ID and publish only if it still owns the job. Bound runtime and discard partial output on failure.
6. Add draft review and revision checks. Reviewer selects measured windows and plain notes. Worker recomputes and validates. Publish only the approved bytes and a digest. Serve the same revision to both phones. Keep last approved data available while a new take is reviewed.
7. Exercise retries, disconnects, cancellation, corrupted clips and cleanup. Record actual durations by phase, bundle size and peak memory. Supply a fresh-environment run guide with dependency locks, model provenance and a one-pair smoke test during implementation.

## Transport contract

Prefix all routes with /v1. API version and file version are independent. For the local prototype show a temporary pairing secret on the laptop. Require it for session creation. Give A a private owner token and a single-use, rate-limited join code for B expiring after five minutes. On join, issue B its own scoped token. Never use a session ID alone as authority. Return tokens only on creation or join, store digests, send in authorization headers and omit from logs. B can upload its own view and retrieve the approved lesson. Only A reviews raw drafts or deletes the session.

| Request | Input | Success and retry behaviour |
| --- | --- | --- |
| GET /health | No media | Service and worker availability, model and free space readiness |
| GET /profiles | Laptop pairing credential | List locally calibrated profile IDs, nonidentifying device labels, configuration summaries and hashes. Enrol profiles offline on the laptop from calibration clips before use. Both phones select the matching profile |
| POST /sessions | Kit, role A profile, request ID | Session ID, owner credential, join code, limits. Recover lost creation response by expiring unused session and starting again |
| POST /sessions/{id}/join-code | Owner | Issue another single-use B code and revoke the prior grant. Keep any accepted B clip immutable |
| POST /sessions/join | Join code and B profile | Role B grant and matching short session label. A may reissue a code and revoke stale B |
| PUT /sessions/{id}/setup/{role} | Role grant, ready flag, canonical image dimensions and normalized patch bounds for that role | Return setup version. Each role confirms its own patch on the same canonical frame geometry as the encoded clip. The worker rejects mismatched profiles |
| PUT /sessions/{id}/clips/{role} | Stream video/mp4 with expected digest, length and profile ID. Profile includes canonical orientation | Return actual bytes, digest and media summary. Same role and digest is idempotent. A different take needs a new session to prevent mismatched pairs |
| GET /sessions/{id} | Scoped grant | Role readiness, job ID, phase, reason and available revision. Exclude raw paths and credentials |
| POST /sessions/{id}/jobs | A confirms both hashes and setup versions | Return 202 and job ID. Duplicate identical requests return the existing job. Missing clips or wrong roles return conflict |
| GET /jobs/{id} | Either session grant | Phase, completed units, total if known, recoverable error and next action. Poll every 1–2 s while visible and back off on failures |
| GET /jobs/{id}/draft | Owner only | Revision, quality report, miniature paired previews, valid candidate windows and preview lesson. Page thumbnails on demand |
| PUT /jobs/{id}/draft | Expected revision, selected time ranges, optional notes and corrected sync cues | Recompute from original observations. Increment revision. Stale update returns conflict |
| POST /jobs/{id}/approve | Owner and expected validated revision | Publish lesson ID, revision, byte count and SHA-256. Repeating approval returns that same result |
| GET /lessons/{id}/revisions/{rev} | Scoped session grant | Stream immutable approved lesson bytes. Download again after interruption, verify digest before parsing |
| POST /lessons/{id}/revisions/{rev}/receipt | Authorized phone supplies matching SHA-256 after atomic local save and successful reopen | Record saved revision once. Queue removal of raw inputs and derived scratch data. Keep the approved file available for the other phone until session deletion or expiry |
| DELETE /sessions/{id} | Owner | Cancel any job, revoke grants, delete session data and report cleanup. Pending work cannot republish it |

Processing order runs through collecting, queued, decoding, synchronizing, tracking, reconstruction, segmentation, review and ready. Terminal outcomes include rejected, failed, cancelled and expired. A quality rejection needs better input or revised measured windows. A temporary worker failure may retry once. Separate technical failures from an empty or missing hand.

Keep correctable sync or boundary errors in review with the relevant thumbnails. A terminal rejection requires a new take. A request to edit queued data creates a new immutable processing revision only after the old attempt has stopped. Include both clip hashes, profiles, setup versions, processing version and review selections in the job fingerprint. Expire server copies of approved lessons and grants with the session. Offer removal of app-owned originals after successful export. Imported gallery files remain under the instructor's control.

Use 401/403 for authorization, 409 for state conflicts, 413 for limits, 415 for unsupported media, 422 for unusable evidence and 503 for unavailable capacity. Return a short reason code, role, phase, affected time if known and recovery action. Example codes include PROFILE_MISMATCH, SYNC_UNCERTAIN, RIG_MOVED, LOW_HAND_COVERAGE and AMBIGUOUS_HOLD. Do not leak stack traces.

## Proposed limits and data handling

- Two distinct files, one per role, each ≤100 MiB, ≤30 s, ≤1920 × 1080 after canonical landscape rotation and ≤1,800 decoded frames. Prefer AVC MP4. Probe actual codecs before recording a full take. Reject unsupported tracks or corrupted timestamps. Ignore audio. Decode in a bounded worker with updated libraries, no execution of uploaded content, no remote inputs and no arbitrary archive extraction.
- Allow one active processing job with a bounded queue. Require 2 GiB free before accepting a pair and measure actual usage. At 30 fps, 20 s per view gives about 1,200 frames. A decoded HD RGB pair of movies could consume over 3 GB. Retain only sampled thumbnails, points and metadata. Limit numerical and inference threads to avoid CPU oversubscription.
- Retry a broken upload from byte zero at most twice with backoff. Query committed status before sending again. Keep the other completed upload. Clean orphan partial files on startup. Never transcode or strip timestamps just to meet a size cap. Retake shorter clips.
- Explain local transfer and retention before upload. Crop the scene physically to hands and work area. No faces or identifying material in evidence. Delete server originals, draft thumbnails and hand tracks after both approval and verified local export, on cancellation or after 24 hours at latest. Sweep on startup and periodically. Preserve approved local lesson copies only until user deletion. Explain that exported copies are independent. Keep raw clips, calibration photos, grants and private logs out of Git and cloud backup.
- Digest verifies integrity against the expected transfer. It cannot authenticate a file offered by a stranger. Treat imports as data only. Use TLS and separate authenticators for any remote deployment.

## Lesson file v2

UTF-8 JSON with suffix .ghost.json. No scripts, arbitrary links, embedded images, meshes or camera files. Agree these fields before splitting work.

| Record | Required content |
| --- | --- |
| Header | schemaVersion 2, random lessonId, positive revision, title, kitId bridge-a4-v1, mode stereo-motion or stereo-keyposes or planar, source measured or synthetic, space mat-mm-zup-v2, processing version, two profile hashes for stereo |
| Layout | initialPoses keyed by 10, 11, 12. Each value holds xMm, yMm and angleDeg in top-left mat convention. Angles in [0,360). ID identifies the real tag. Kit dimensions come from the app |
| Step | One-based index, pieceId, startPose, endPose, durationMs, instruction, optional teacherNote, ordered samples, quality. Three steps for a complete lesson. One-step engineering previews are explicitly draft only |
| Sample | tMs relative to step, joints array of 21 ordered XYZ triples in world mm or null per absent joint, activePose in mat coordinates or null, partEvidence both, A, B or missing. A planar fallback uses a separately named 21-entry matXY array and omits joints. Key poses carry measured times only |
| Quality | Paired count, rejected counts by reason, maximum sync residual, joint coverage, longest gap, valid rate, reprojection summary and any warnings. Preserve measurement mode through export |
| Local attempt | Separate private record keyed to lesson and revision. Track step, retries, elapsed practice time, corrections, losses and verified poses. Do not include learner footage or identity |

Validate before authoring approval and again on import. Bound the stream to 4 MiB, nesting to 12, title to 60 characters, instruction and note to 240 each, and each step to 900 samples and 30 seconds. Reject malformed or duplicate keys, unknown required semantics, nonfinite values, wrong lengths, broken masks, out-of-order times, unsupported modes, unknown IDs, repeated moves or missing deck. Require motion samples from zero through duration with explicit absent entries at missing boundaries. Key poses require increasing times within the step and permit no inferred motion. Limit hand positions to plausible working volume with edge margin and reject extreme coordinates before rendering.

Validate rotated piece footprints within the page and outside anchors and each other at holds. Rebuild expected layouts by applying one end pose at a time. Check each recorded start against the previous state. Require stable visible evidence for the other parts at authoring. Never accept imported tolerances or code. Save validated bytes atomically. Same ID and revision with different bytes must conflict. Open identical imports once. Unknown versions produce a readable error. Planar v1 never silently becomes stereo.

**Cross-platform acceptance example** — A at (55,151), B at (242,151), deck at (148.5,151), all 0°. Move B first to (108.5,94) at 180°. Its world centre is (108.5,116,0). Move A to (188.5,94) at 0°, then the deck to (148.5,48) at 0°. B at (112.5,97) and 176° has 5 mm error and 4° turn error, within the checker tolerances once stable. B at 0° fails. A recorded A-first take must yield a different first check.
