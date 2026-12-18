"""Fast check of one phone clip before the full reconstruction. Report problems the user can retake."""
import av
import cv2
import numpy as np

from geometry import BOARD, locate
from pipeline import flashes, frames, validate_profile


def check(path, profile=None, patch=None, seconds=90):
    items = []
    add = lambda level, text: items.append(dict(level=level, text=text))

    with av.open(str(path), format="mov", options={"enable_drefs": "0"}) as video:
        streams = video.streams.video
        if streams:
            s = streams[0]
            fmt = s.codec_context.pix_fmt or ""
            trc = str(getattr(s.codec_context, "color_trc", "") or "")
            add("info", f"{s.codec_context.name.upper()} · {fmt}")
            if "10" in fmt or "p010" in fmt or trc.lower() in ("smpte2084", "arib-std-b67", "16", "18"):
                add("warn", "10-bit or HDR video. Colours may look washed out. Turn HDR off in the camera app.")

    reader = cv2.aruco.ArucoDetector(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50))
    times, light, boards, sharp = [], [], [], []
    size = None
    try:
        for n, (t, image) in enumerate(frames(path, seconds)):
            times.append(t)
            h, w = image.shape[:2]
            size = (w, h)
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            if patch is not None:
                x, y = int(patch[0]*w), int(patch[1]*h)
                if 6 <= x < w-6 and 6 <= y < h-6:
                    light.append(float(np.median(gray[y-5:y+6, x-5:x+6])))
            if n % 5:
                continue
            small = cv2.resize(gray, (1280, round(1280*h/w)), interpolation=cv2.INTER_AREA)
            sharp.append(cv2.Laplacian(small, cv2.CV_64F).var())
            corners, ids, _ = reader.detectMarkers(gray)
            tags = {} if ids is None else {int(i): c.reshape(4, 2) for i, c in zip(ids.ravel(), corners)}
            boards.append(np.vstack([tags[i] for i in range(4)]) if all(i in tags for i in range(4)) else None)
    except ValueError as e:
        add("fail", str(e))
        return dict(ok=False, items=items)

    times = np.array(times)
    gaps = np.diff(times)
    fps = 1/np.median(gaps)
    add("info", f"{size[0]} × {size[1]} · {fps:.1f} fps · {times[-1]:.1f} s")
    if fps < 23:
        add("warn", "Below 24 fps. Fast hand moves will blur between samples. Use 30 fps.")
    if np.mean(abs(gaps-np.median(gaps)) > .5/fps) > .05:
        add("warn", "Variable frame timing. Timestamps are used, but lock exposure to keep 30 fps steady.")

    seen = [b for b in boards if b is not None]
    share = len(seen)/max(1, len(boards))
    if len(seen) < 5:
        add("fail", "The four mat corner codes are rarely all visible. Reframe so every corner code is in shot.")
    else:
        level = "ok" if share >= .8 else "warn"
        add(level, f"All four mat codes visible in {share:.0%} of sampled frames."
            + ("" if level == "ok" else " Keep hands and tools off the corner codes."))
        median = np.median(seen, axis=0)
        wobble = float(np.percentile([np.sqrt(np.mean(np.sum((b-median)**2, 1))) for b in seen], 95))
        limit = 3*size[0]/1280
        add("ok" if wobble <= limit/2 else "warn" if wobble <= limit else "fail",
            f"Mat drift {wobble:.1f} px (limit {limit:.1f})."
            + ("" if wobble <= limit/2 else " Turn off stabilization and fix the phone and mat."))
        if profile is not None:
            try:
                validate_profile(profile)
                if list(size) != list(profile["size"]):
                    add("fail", f"Profile is {profile['size'][0]} × {profile['size'][1]}. Record the take at the calibration resolution.")
                else:
                    cam = locate(profile, median.astype(float))
                    tilt = np.degrees(np.arccos(min(1, abs(cam.R[2, 2]))))
                    err = float(np.sqrt(np.mean(cam.error(BOARD, median)**2)))
                    add("ok", f"Camera {cam.center[2]:.0f} mm above the mat, {tilt:.0f}° from vertical. Mat fit {err:.1f} px.")
            except (ValueError, KeyError, TypeError) as e:
                add("fail", f"Profile does not fit this clip: {e}")

    blur = float(np.median(sharp)) if sharp else 0
    add("ok" if blur >= 60 else "warn", f"Sharpness {blur:.0f}."
        + ("" if blur >= 60 else " Image looks soft. Lock focus on the board and add light."))

    if patch is None:
        add("info", "Click the timing patch to check the three flashes.")
    elif len(light) == len(times):
        try:
            events = flashes([(t, None, None) for t in times], light)
            add("ok", "Three flashes at " + ", ".join(f"{a:.2f}" for a, _ in events) + " s.")
        except ValueError as e:
            add("fail", str(e))
    else:
        add("fail", "Timing patch point is too close to the frame edge.")
    return dict(ok=not any(i["level"] == "fail" for i in items), items=items)
