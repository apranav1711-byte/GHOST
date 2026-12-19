"""Experimental marker-free, fixed-camera reconstruction; no invented sync or poses.

COLMAP estimates lenses/poses from one simultaneous triplet. Shared audio aligns
moving lessons; static scenes can use independent recordings. The existing GPU
depth/fusion renderer supplies estimated surfaces, not measured hidden geometry.
"""
import json
from pathlib import Path

import av
import cv2
import numpy as np
from scipy import signal

from geometry import Camera, require
from pipeline import frames

RATE = 8000


def audio(path):
    """Mono PCM on the video-relative timeline, preserving audio start offsets."""
    with av.open(str(path)) as container:
        require(bool(container.streams.video), "A recording has no video track.")
        first = next(container.decode(video=0))
        origin = float(first.pts * first.time_base)
    result = np.zeros(RATE * 90, np.float32)
    end = 0
    with av.open(str(path)) as container:
        require(bool(container.streams.audio),
                "Automatic timing needs shared sound in all three recordings. "
                "Use the original clips with audio enabled. For an unmoving object, choose Still scene.")
        resampler = av.AudioResampler(format="fltp", layout="mono", rate=RATE)
        for source in container.decode(audio=0):
            for chunk in resampler.resample(source):
                require(chunk.pts is not None, "The recording has missing audio timestamps.")
                start = round((float(chunk.pts * chunk.time_base) - origin) * RATE)
                values = chunk.to_ndarray().ravel()
                lo, hi = max(0, start), min(len(result), start + len(values))
                if hi > lo:
                    result[lo:hi] = values[lo-start:hi-start]
                    end = max(end, hi)
            if end >= len(result):
                break
    require(end >= RATE * 3, "Record at least three seconds of shared sound for automatic timing.")
    return result[:end]


class AmbiguousAudio(ValueError):
    """A different reference phone may have a clearer shared signal."""


def sound_offset(reference, other, rate=RATE):
    """Return other_time = reference_time + offset; reject ambiguous/drifting audio."""
    # Pre-emphasis removes persistent room hum. Two independent time windows must
    # agree; a long repeating tone or unrelated sound must not establish a clock.
    a = signal.lfilter([1, -.95], [1], reference).astype(np.float32)
    b = signal.lfilter([1, -.95], [1], other).astype(np.float32)
    require(min(len(a), len(b)) >= 3*rate and min(np.std(a), np.std(b)) > 1e-5,
            "The audio is too short or quiet to align. Keep the same clear sound audible to every phone.")
    length = min(3*rate, len(a)//3, len(b)//3)
    candidates = []
    for fraction in (.15, .5, .8):
        start = min(round(fraction*len(a)), len(a)-length)
        template = a[start:start+length].copy()
        template -= template.mean()
        energy = float(template @ template)
        if energy < 1e-7:
            continue
        corr = signal.correlate(b, template, mode="valid", method="fft")
        sums = np.r_[0., np.cumsum(b, dtype=np.float64)]
        squares = np.r_[0., np.cumsum(b.astype(np.float64)**2)]
        variance = np.maximum(squares[length:]-squares[:-length] -
                              (sums[length:]-sums[:-length])**2/length, 1e-12)
        score = np.abs(corr) / np.sqrt(variance*energy)
        best = int(np.argmax(score))
        peak = float(score[best])
        competitors = score.copy()
        competitors[max(0,best-rate//10):best+rate//10+1] = 0
        ratio = peak/max(float(competitors.max(initial=0)), 1e-8)
        if peak >= .18 and ratio >= 1.35:
            candidates.append(((best-start)/rate, peak))
    if len(candidates) < 2:
        raise AmbiguousAudio(
            "Could not match shared sound. For an unchanged table or object, choose Still scene and upload again. "
            "Moving tutorials need recordings of the same action with clear shared audio.")
    offsets = np.array([value[0] for value in candidates])
    require(float(np.ptp(offsets)) <= .020,
            "The recordings do not keep a consistent timing match. Avoid edited, sped-up or separately repeated actions.")
    return float(np.median(offsets)), float(min(value[1] for value in candidates))


def align_triplet(recordings):
    """Check the timing loop and bridge one ambiguous pair through the third phone."""
    a, b, c = recordings
    def match(x, y):
        try:
            return sound_offset(x, y)
        except AmbiguousAudio:
            return None
    ab, ac, bc = match(a,b), match(a,c), match(b,c)
    require([ab, ac, bc].count(None) <= 1,
            "Could not match shared sound across all phones. Use simultaneous clips or Still scene for an unchanged object.")
    if ab is None:
        ab = (ac[0]-bc[0], min(ac[1],bc[1]))
    elif ac is None:
        ac = (ab[0]+bc[0], min(ab[1],bc[1]))
    elif bc is not None:
        require(abs(ab[0]+bc[0]-ac[0]) <= .020,
                "Phone timings disagree by over 20 ms. Use the original simultaneous recordings.")
    return [0.,ab[0],ac[0]], [1.,ab[1],ac[1]]


def clip_duration(path):
    with av.open(str(path)) as container:
        require(len(container.streams.video)==1,"Choose a recording with one video track.")
        stream = container.streams.video[0]
        duration = float(stream.duration*stream.time_base) if stream.duration else (container.duration or 0)/1e6
        require(.1<duration<=90.1,"Use original recordings up to 90 seconds long for this prototype.")
        return duration


def sample_video(path, targets):
    """Read nearest real frames once, using decoded timestamps (including VFR)."""
    targets = list(targets)
    require(targets and targets[0] >= 0, "The recordings have no usable time overlap.")
    output, previous, index = [], None, 0
    for time, image in frames(path, allow_portrait=True):
        while index < len(targets) and time >= targets[index]:
            chosen = (time, image)
            if previous is not None and abs(previous[0]-targets[index]) < abs(time-targets[index]):
                chosen = previous
            require(abs(chosen[0]-targets[index]) <= .05,
                    "A recording is missing frames near the selected interval.")
            output.append(chosen[1])
            index += 1
        if index == len(targets):
            return output
        previous = (time, image)
    raise ValueError("The videos do not contain the requested overlapping interval. Choose a shorter replay.")


def fixed_camera(first, later):
    """Reject camera movement using robust background registration."""
    size = (640,360)
    a, b = [cv2.cvtColor(cv2.resize(im,size),cv2.COLOR_BGR2GRAY) for im in (first,later)]
    detector = cv2.SIFT_create(2000)
    ka, da = detector.detectAndCompute(a,None)
    kb, db = detector.detectAndCompute(b,None)
    require(da is not None and db is not None, "Not enough visible detail to check the camera position.")
    matches = [m for pair in cv2.BFMatcher().knnMatch(da,db,k=2)
               if len(pair)==2 for m,n in [pair] if m.distance < .7*n.distance]
    require(len(matches)>=35, "Keep a detailed, stationary background visible around the hands.")
    p = np.float32([ka[m.queryIdx].pt for m in matches])
    q = np.float32([kb[m.trainIdx].pt for m in matches])
    homography, mask = cv2.findHomography(p,q,cv2.RANSAC,2.)
    require(homography is not None and int(mask.sum())>=30,
            "Could not verify a stationary background. Keep the phones fixed and the work area visible.")
    grid = np.float32([[[x,y] for x in (100,320,540) for y in (80,180,280)]])
    movement = np.linalg.norm(cv2.perspectiveTransform(grid,homography)-grid,axis=2)
    require(float(np.median(movement))<3.,
            "A camera moved or changed zoom. Automatic moving tutorials currently require fixed phones.")


def estimate_cameras(images, folder):
    import pycolmap as colmap
    folder = Path(folder)
    image_dir = folder / "images"
    image_dir.mkdir(parents=True,exist_ok=True)
    for i,image in enumerate(images):
        cv2.imwrite(str(image_dir/f"{i}.jpg"),image,[cv2.IMWRITE_JPEG_QUALITY,97])
    database = folder / "features.db"
    colmap.extract_features(database,image_dir,camera_mode=colmap.CameraMode.PER_IMAGE,
        reader_options={"camera_model":"SIMPLE_RADIAL"},
        extraction_options={"num_threads":4,"max_image_size":1600,
                            "sift":{"max_num_features":6000}},device=colmap.Device.cpu)
    colmap.match_exhaustive(database,matching_options={"num_threads":4},device=colmap.Device.cpu)
    options = colmap.IncrementalPipelineOptions({"min_model_size":3,"num_threads":4,
        "max_num_models":1,"max_runtime_seconds":180,"random_seed":17,
        "mapper":{"init_min_tri_angle":5.,"init_min_num_inliers":60},
        "triangulation":{"ignore_two_view_tracks":False}})
    models = colmap.incremental_mapping(database,image_dir,folder/"model",options=options)
    require(bool(models), "Camera estimation failed. All three views need sharp, overlapping detail and different positions.")
    model = max(models.values(),key=lambda m:m.num_reg_images())
    require(model.num_reg_images()==3 and model.num_points3D()>=80,
            "Could not connect all three views reliably. Show the same detailed work area in every camera.")
    points = [point for point in model.points3D.values() if point.error<2. and point.track.length()>=3]
    require(len(points)>=35, "Too few reliable details are visible in all three cameras. Increase overlap and lighting.")
    target = np.median([point.xyz for point in points],axis=0)
    cameras = []
    for index in range(3):
        image = next(im for im in model.images.values() if im.name==f"{index}.jpg")
        cam, pose = model.cameras[image.camera_id], image.cam_from_world()
        K = cam.calibration_matrix()
        require(.4 < K[0,0]/max(cam.width,cam.height) < 3. and abs(cam.params[3])<.5,
                "The lens estimate is unstable. Add more shared visual detail and avoid ultrawide lenses.")
        cameras.append(Camera(K,np.array([cam.params[3],0,0,0,0]),
                              pose.rotation.matrix(),pose.translation,cam.width))
    report = {"method":"COLMAP SIMPLE_RADIAL / three simultaneous views",
              "registeredViews":3,"sharedPoints":len(points),
              "medianReprojectionError":float(np.median([p.error for p in points])),
              "metricScale":False,
              "cameras":[{"K":c.K.tolist(),"dist":c.dist.tolist(),
                          "R":c.R.tolist(),"t":c.t.tolist()} for c in cameras]}
    return cameras,target,report


def automatic_replay(paths, config, folder, progress=lambda text:None):
    from multiview import Fusion
    from refine import DepthPrior
    from surface import jpg
    require(len(paths)==3, "Automatic reconstruction needs three camera recordings.")
    static = config.get("scene")=="static"
    progress("Checking recordings" if static else "Matching shared sound across the three recordings")
    offsets, scores = [0.], [1.]
    if not static:
        recordings = [audio(path) for path in paths]
        offsets, scores = align_triplet(recordings)
    else:
        offsets = [0.,0.,0.]
    start = max(0.,-min(offsets)) + float(config.get("start",0))
    duration, fps = float(config.get("duration",10)), int(config.get("fps",12))
    available = min(clip_duration(path)-offset for path,offset in zip(paths,offsets))-start-.05
    require(available>.1,"There is no usable overlapping video after audio alignment.")
    duration = min(duration,available)
    timeline = np.array([start]) if static else start+np.arange(0,duration,1/fps)
    # Store only sampled frames on disk: avoid holding three decoded 4K clips in RAM.
    progress("Selecting views and checking that the phones stayed fixed")
    cache = Path(folder)/"automatic-frames"
    cache.mkdir(exist_ok=True)
    for eye,path in enumerate(paths):
        for index,image in enumerate(iter_samples(path,timeline+offsets[eye])):
            if index==0:
                first = image
            elif not static and (index % max(1,fps*2)==0 or index==len(timeline)-1):
                fixed_camera(first,image)
            ratio = min(1.,1600/max(image.shape[:2]))
            image = cv2.resize(image,None,fx=ratio,fy=ratio,interpolation=cv2.INTER_AREA)
            cv2.imwrite(str(cache/f"{eye}-{index:04}.jpg"),image,[cv2.IMWRITE_JPEG_QUALITY,95])
    def read(index):
        return [cv2.imread(str(cache/f"{eye}-{index:04}.jpg")) for eye in range(3)]
    cameras = None
    for attempt,index in enumerate(sorted(set([0,len(timeline)//3,2*len(timeline)//3]))):
        progress(f"Estimating camera positions and lenses · attempt {attempt+1}")
        try:
            cameras,target,report = estimate_cameras(read(index),Path(folder)/f"camera-fit-{attempt}")
            break
        except ValueError as error:
            last_error = error
    if cameras is None:
        raise last_error
    report.update({"scene":"static" if static else "moving","audioOffsetsSeconds":offsets,
                   "audioMatchScores":scores,"frames":len(timeline)})
    (Path(folder)/"automatic-report.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    first = read(0)[0]
    ratio = min(1.,960/max(first.shape[:2]))
    size = tuple(max(2,round(value*ratio/2)*2) for value in first.shape[1::-1])
    maps, normalized = [],[]
    for camera,image in zip(cameras,read(0)):
        h,w = image.shape[:2]
        K = np.diag([size[0]/w,size[1]/h,1.]) @ camera.K
        maps.append(cv2.initUndistortRectifyMap(camera.K,camera.dist,None,K,size,cv2.CV_32FC1))
        normalized.append(Camera(K,np.zeros(5),camera.R,camera.t,size[0]))
    fusion = Fusion(normalized,target,size)
    progress("Loading the GPU depth model")
    model = DepthPrior()
    report["depthDevice"] = model.device
    output,total = [],0
    for index,time in enumerate(timeline):
        progress(f"Building 3D · frame {index+1} of {len(timeline)}")
        images = [cv2.remap(image,*mapping,cv2.INTER_LINEAR) for image,mapping in zip(read(index),maps)]
        priors = [model.predict(image,fusion.grid) for image in images]
        frame = fusion.frame(images,priors,round((time-timeline[0])*1000))
        frame["src"] = [jpg(image,94) for image in images]
        total += len(frame["depth"])+sum(map(len,frame["src"]))
        require(total < 300*1024**2, "This replay is too large. Choose a shorter interval.")
        output.append(frame)
    result = fusion.result(output)
    result.update(automatic=True,static=static)
    report["limitations"] = "Estimated lenses, scale and surfaces; hidden details are not measured."
    (Path(folder)/"automatic-report.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    return result


def iter_samples(path, targets):
    """Streaming counterpart of sample_video; keeps at most two source frames."""
    previous, index = None,0
    for time,image in frames(path, allow_portrait=True):
        while index<len(targets) and time>=targets[index]:
            chosen = (time,image)
            if previous is not None and abs(previous[0]-targets[index])<abs(time-targets[index]):
                chosen = previous
            require(abs(chosen[0]-targets[index])<=.05,
                    "The selected interval contains missing frames. Use the original, unedited recordings.")
            yield chosen[1]
            index += 1
        if index==len(targets):
            return
        previous = (time,image)
    raise ValueError("Not enough overlapping video. Choose a shorter replay duration.")
