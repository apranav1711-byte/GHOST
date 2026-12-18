# GHOST Stereo Studio

Turn two camera recordings of the same action into a single, silent HTML replay. In [Studio](http://127.0.0.1:8173/) choose a pair, select the time range and press **Create textured replay**. Save **Download offline player** before closing the tab. The file contains the player, JPEG samples from both cameras and compressed depth data. Open it directly in Chrome or Edge. Anyone with the file can see both camera views.

**Recording your own take?** Follow the one-page [capture checklist](../CAPTURE.md).

## Run locally

From the repository root on this laptop, use the existing Python environment.

~~~powershell
python processor/studio.py
~~~

The server runs on 127.0.0.1 port 8173. Keep the terminal open. Ctrl+C stops it. It handles one job at a time and deletes temporary uploads after processing. No hand model, GPU or remote service is required. On a new machine install [the dependencies](requirements.txt) in a virtual environment. The pinned 3.11 setup remains unverified. The development machine used Python 3.13, OpenCV 5 and PyAV 19.

## Try the real recording

[Watch the local demo](http://127.0.0.1:8173/demo) or open [the generated offline replay](../output/GHOST-Electronics.html). The generated file is local and excluded from Git.

1. Pause where the tool meets the workpiece. Drag horizontally and vertically to orbit or use **Auto orbit**. Click the board to centre the orbit on a surface point. Two enlarged crops show its projected position in the recordings. Step forward to a clear frame to check the wire position. The point stays fixed in camera coordinates, so select it again if the board or cameras move.
2. Scroll over a detail, pinch or press **+** to zoom up to 8×. Shift-drag or use two fingers to pan. Double-click to reset. Use the step buttons or arrow keys to move one sample at a time.
3. Toggle **Matched only** in the 3D view to hide estimates. A dark area has no displayed support. Select **Camera A** or **Camera B** to check the source image at the same time. Use these views to inspect a contact or thin wire. Zoom cannot recover hidden or blurred detail.

The sample shows an earphone speaker being soldered. Source [Humyn Labs, APAC Egocentric Stereo (Labeled)](https://huggingface.co/datasets/humyn-labs/APAC-Egocentric-Stereo-Labeled), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The demo clips seconds 2–6 of [the side-by-side original](https://huggingface.co/datasets/humyn-labs/APAC-Egocentric-Stereo-Labeled/resolve/main/videos/49bcaace-d2b6-4095-a413-8e4dfbffaf5a_sbs_rectified.mp4), separates the left and right recordings into MP4s, transcodes and reconstructs them. To regenerate it, save the linked original as tmp/original-stereo.mp4 and run the following with FFmpeg on PATH.

~~~powershell
python processor/electronics_demo.py tmp/original-stereo.mp4
~~~

## Record with two Android phones

**Refine depth on GPU** uses [Depth Anything V2 Small](https://huggingface.co/onnx-community/depth-anything-v2-small) to estimate surface shapes independently in both frames. The processor fits each estimate to stereo disparity, preserves the stereo support mask and uses the cameras for colour. Check the recorded views for thin wires and hidden contacts. The depth estimate can shift during movement.

This laptop has the optional model and DirectML runtime in the local tmp directory. To restore them on Windows, save [the FP16 model](https://huggingface.co/onnx-community/depth-anything-v2-small/resolve/main/onnx/model_fp16.onnx) as tmp/depth-small.onnx and run the following from the repo root. The loader checks the model hash.

~~~powershell
python -m pip install --target tmp/ghost-dml --no-deps onnxruntime-directml==1.24.4
python processor/electronics_demo.py tmp/original-stereo.mp4 --refine
~~~

1. Print the [checkerboard and timing card](../lab/GHOST-Stereo.pdf) and [workbench mat](../lab/GHOST-Print-Kit.pdf) at actual size. Check the rulers. Leave the four corner codes intact. The bridge pieces are optional. Use stable mounts, diffuse light and an unpowered board.
2. Use rear 1×, 4K or 1080p at 30 fps landscape, SDR H.264 MP4. Lock focus and exposure if available. Disable stabilization, automatic lens switching and zoom. Keep these settings unchanged for calibration and action.
3. Record the entire checkerboard from each phone for 20–30 s. Tilt the grid slowly, covering the frame with at least 20 distinct sharp poses. In **Two fixed phones with calibration**, calculate each profile separately and save it for reuse with that phone and mode. Calibration uploads allow 60 s and 400 MiB each.
4. Fix A overhead, B to its right looking in at 20–30°. Keep all four codes and the timing patch visible in both videos. Check that the holes are individually visible in A. Leave the cameras and mat fixed throughout.
5. Start both recordings with the white patch covered. Uncover for half a second, cover, show the action slowly, then pause. Repeat the flash midway. Finish the action, lift both hands away for two seconds, flash again, cover and stop. Follow the [breadboard shot list](../docs/round-2/08-video-pipeline.md#recording-script). Use original MP4s up to 90 s, 440 MiB and 3840 × 2160 per view. Press **Check clip before processing** on each take first.
6. Transfer both files over USB. Load each action clip under its matching profile. Click the patch centre in both previews or mark the first white frame of all three flashes manually. Start is measured from the first flash. The third ends the usable interval. Start with one second at 4K or three seconds at 1080p.

The **Synchronized, rectified stereo pair** option is for equal-sized left and right clips with a common start, timing and aligned scanlines. It estimates horizontal convergence from image features. Arbitrary uncalibrated phone recordings and separately performed actions are unsuitable.

## What the processor checks

- [surface.py](surface.py) decodes timestamps, checks mat stability, fits the flash clock and samples at up to 12, 24 or 30 fps. Studio defaults to 30 fps. Missing B frames stay missing. Mat drift, incorrect order, mismatched timing or poor overlap can block reconstruction.
- WebGL 2 renders the depth grid on the GPU. Turn off **Enhance edges** to compare the camera texture. Playback follows the recording clock and can skip frames under load. Pause and use the step buttons to review each sample. Browsers without WebGL 2 use the slower software renderer.
- Calibrated clips use lens correction, estimated poses and a virtual parallel camera pair centred on the mat. The stereo rig path uses relative depth. StereoSGBM runs both ways at 448 or 640 px width. The mask excludes low texture, invalid overlap, nonpositive depth and round trips exceeding one pixel. Coverage is the share accepted across both depth images. It does not measure accuracy.
- A frame needs 24% coverage, or 7% with at least 35% coverage in the middle third of each view along both axes. These are preview thresholds. Weak frames show a recorded view. In normal mode nearby depth estimates and edge colour reduce holes. Matched-only mode omits both. Neither mode establishes which hole a wire entered.
- [replay.html](replay.html) constructs two textured triangle meshes from smoothed disparities and renders them through a perspective camera with a shared depth buffer. The renderer samples the full camera images through the lens calibration as you zoom. Orbit extends to ±75° horizontally and ±65° vertically. The stereo rig demo uses an assumed focal length. Wide angles expose gaps and stretching. The point marker is an estimate. Read the printed row and column in the recorded views to verify a hole.
- Shorten the requested interval if the embedded payload exceeds 155 MiB. Store the original videos separately. Saved JPEG samples preserve the decoded dimensions but are recompressed.

## Verification

~~~powershell
python -m pytest processor -q
~~~

The tests include a calibrated encoded pair with a known moving plane, six frames of clock offset, a left/right sign check, both camera masks, flat imagery, different frame rates and a missing interval. The real stereo demo exercises a factory recording. Physical Android captures still need [independent trials](../docs/round-2/04-proof.md).

## Earlier hand diagnostic

The [skeleton sample](http://127.0.0.1:8173/skeleton) and legacy POST /process route are separate from POST /video. Only the legacy hand detector requires `python processor/setup_model.py`. Its ghost-stereo-preview-1 motion export omits camera images. The textured ghost-video-preview-1 export includes them. See the [hand baseline](../ROUND_2_HAND_BASELINE.md) for background.

A separate smoke test invokes the actual model using a crop from Google's [sample photograph](https://storage.googleapis.com/mediapipe-tasks/hand_landmarker/woman_hands.jpg) projected into two virtual camera views. To reproduce locally, save the original sample under tmp/hands.jpg and run the command below. It generates two private test videos in tmp and a clearly labelled output/GHOST-Stereo-Test.html. Do not present the moving flat photograph as evidence of articulated motion.

~~~powershell
python processor/test_stereo.py tmp/hands.jpg
~~~
