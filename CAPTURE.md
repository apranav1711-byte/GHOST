# GHOST · Two-phone capture checklist

One page to keep open while recording. Plan for 45 minutes for the first good take. The goal is one clean jumper insertion seen by two phones, checked and processed on the laptop.

## Before you start

- [ ] Print [GHOST-Stereo.pdf](lab/GHOST-Stereo.pdf) (checkerboard and timing card) and [GHOST-Print-Kit.pdf](lab/GHOST-Print-Kit.pdf) (mat) at **100% / actual size**. Measure one checkerboard square. It must be **20 mm**.
- [ ] Tape the checkerboard to something flat and rigid, such as a book or a clipboard.
- [ ] Put the breadboard on the mat, inside the four corner codes. Use an unpowered board and a bright solid-core jumper.
- [ ] Use diffuse light. Use no direct sun and no lamp glare on the board.
- [ ] Two phone mounts or stacks of books that **will not move**.

## Phone settings (both phones, identical, never change mid-session)

| Setting | Value |
| --- | --- |
| Lens | Rear main camera, **1×**. Turn off auto lens switching and macro mode |
| Mode | Video, **1080p at 30 fps** for the first take. Move to 4K only once 1080p works |
| Orientation | **Landscape**. Portrait is rejected |
| HDR / HDR10 / Dolby Vision | **Off** |
| Stabilization (EIS/OIS, "super steady") | **Off** |
| Focus and exposure | Tap the board and long-press to **lock** both |
| Beauty and AI scene filters | Off |

## 1 · Calibrate each phone (once per phone and setting)

1. Record 20–30 s with the phone **handheld or fixed** while you move the checkerboard slowly through the frame. Cover the corners, the centre and near and far positions. Tilt it ±30°. It must stay sharp. Slow is better.
2. In Studio, use **Calculate profile**, then **Save profile** (camera-A.json, camera-B.json). If Studio reports "Only N distinct views", re-record and move more slowly across the whole frame.

Recalibrate if you change resolution, lens or zoom.

## 2 · Set up the shot

- **Phone A** looks straight down, about 40–50 cm above the mat.
- **Phone B** sits to the right of A and looks in at about **20–30°**, at a similar distance.
- Both phones must see **all four mat corner codes**, the breadboard holes and the **timing card** (outside the mat).
- Do not touch the phones or the mat again until both recordings stop.

## 3 · Record the take (both phones recording)

1. Cover the white timing patch. Start recording on **A**, then **B**.
2. **Flash 1:** uncover the patch for about half a second, then cover it.
3. Insert the jumper **slowly**. Keep your fingers off the corner codes.
4. **Flash 2:** halfway through, pause and flash again.
5. Finish. Lift your hands **completely away** for 2 s.
6. **Flash 3:** flash once more, cover, then stop both phones.

Each flash should last 0.3–1 s. Keep the whole clip under 90 s. Aim for 20–40 s.
Then repeat the take with the jumper **one hole over**. The two takes prove the system can tell the holes apart.

## 4 · Check before processing

1. Copy the original MP4s over USB. Don't send them through WhatsApp or Drive, which recompress them.
2. Run Studio: `python processor/studio.py` and open http://127.0.0.1:8173.
3. For A and B: load the profile, load the take, click the **centre of the timing patch** in the preview, then press **Check clip before processing**.
4. Retake on any ✕:

| ✕ Message | Fix |
| --- | --- |
| Mat codes rarely all visible | Reframe. Move the phone up or the mat in. Keep hands off the corners |
| Mat drift | Stabilization is still on, or the mount moved. Fix it and retake |
| Found N flashes | Flash briefly and clearly. Or tick **Enter flash times manually** and type the three listed times that are real flashes |
| Profile is W × H | The take and the calibration used different resolutions |
| 10-bit or HDR | Turn HDR off and retake |

5. When both clips show **Clip is usable**, set Start to about 1 s before the insertion and Length to 2–3 s, then press **Create textured replay** and **Download offline player**.

## What to save for the submission

- Both original MP4s, both profile JSONs and the offline replay HTML for **each** take.
- A screenshot of each clip's check report.
- A screen recording of: pause at the insertion → orbit → switch A/B → zoom on the hole. Repeat for the take one hole over.
