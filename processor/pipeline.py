"""Offline stereo processor. Only compact observations survive each decoded frame."""
import hashlib
import json
from pathlib import Path

import av
import cv2
import numpy as np

from geometry import BOARD, locate, match, require, timing, triangulate

ROOT = Path(__file__).resolve().parent
MODEL = ROOT.parent / "tmp" / "hand_landmarker.task"
BONES = [(0,1),(1,2),(2,3),(3,4),(0,5),(5,6),(6,7),(7,8),
         (5,9),(9,10),(10,11),(11,12),(9,13),(13,14),(14,15),
         (15,16),(13,17),(17,18),(18,19),(19,20),(17,0)]


def frames(path, seconds=90, allow_portrait=False):
    with av.open(str(path), format="mov", options={"enable_drefs":"0"}) as video:
        require(len(video.streams.video)==1,"Expected one video stream.")
        stream = video.streams.video[0]
        stream.thread_type = "AUTO"  # Multithreaded decode. 4K HEVC is otherwise very slow.
        require(max(stream.width,stream.height)<=3840 and min(stream.width,stream.height)<=2160,
                "Choose a video up to 3840 × 2160.")
        first, prev, layout = None,-1,None
        for n, frame in enumerate(video.decode(stream)):
            require(frame.pts is not None, "Missing video timestamps.")
            timestamp = float(frame.pts * frame.time_base)
            if first is None:
                first = timestamp
            t = timestamp-first
            require(t > prev and t <= seconds and n < 60*seconds,
                    f"Use increasing timestamps and clips up to {seconds}s at 60 fps.")
            prev = t
            rotation = frame.rotation
            require(rotation%90==0,"Unsupported display rotation.")
            current = (frame.width,frame.height,rotation)
            if layout is None:
                layout = current
            require(layout==current,"Camera orientation changed during recording.")
            image = np.rot90(frame.to_ndarray(format="bgr24"),rotation//90).copy()
            require(allow_portrait or image.shape[1] >= image.shape[0],"Use landscape video for both phones.")
            yield t,image
        require(prev > 0,"Empty or unreadable video.")


def calibrate(path):
    points, last = [], -1
    for t, img in frames(path,60):
        if t-last < .38:
            continue
        last = t
        gray = cv2.cvtColor(img,cv2.COLOR_BGR2GRAY)
        size = gray.shape[::-1]
        ok, pts = cv2.findChessboardCorners(gray,(9,6),cv2.CALIB_CB_FAST_CHECK |
                                cv2.CALIB_CB_NORMALIZE_IMAGE | cv2.CALIB_CB_ADAPTIVE_THRESH)
        if ok:
            pts = cv2.cornerSubPix(gray,pts,(6,6),(-1,-1),(3,30,.01))
            pts = pts.reshape(-1,2)
            if all(np.mean(np.linalg.norm(p-pts,axis=1)) > size[0]*.022 for p in points):
                points.append(pts)
    require(len(points)>=20, f"Only {len(points)} distinct checkerboard views. Tilt slowly across the frame for 20 s.")
    grid = np.zeros((54,3),np.float32)
    grid[:,:2] = np.mgrid[:9,:6].T.reshape(-1,2)*20
    test = set(np.linspace(0,len(points)-1,5,dtype=int))
    train = [p for i,p in enumerate(points) if i not in test]
    _,K,d,_,_ = cv2.calibrateCamera([grid]*len(train),train,size,None,None)
    errors = []
    for i in test:
        ok,rv,tv = cv2.solvePnP(grid,points[i],K,d)
        require(ok,"Board pose failed in calibration.")
        projected = cv2.projectPoints(grid,rv,tv,K,d)[0]
        errors.extend(np.sum((projected.reshape(-1,2)-points[i])**2,axis=1))
    rms = float(np.sqrt(np.mean(errors)))
    require(rms <= size[0]/1280 and .3*size[0]<K[0,0]<3*size[0],
            f"Unreliable calibration (held-out RMS {rms:.2f} px). Check sharpness, tilt and board scale.")
    return dict(size=list(size),K=K.tolist(),dist=d.ravel().tolist(),rms=round(rms,4),views=len(points))


def validate_profile(profile):
    k,d = np.asarray(profile["K"],float),np.asarray(profile["dist"],float)
    require(k.shape==(3,3) and d.shape==(5,) and np.isfinite(k).all()
            and np.isfinite(d).all() and min(k[0,0],k[1,1])>0
            and np.allclose(k[2],[0,0,1]),"Invalid camera calibration.")


class Hands:
    def __init__(self):
        import mediapipe as mp
        self.mp = mp
        require(MODEL.is_file(),"Download the hand model first. See the setup guide.")
        vision = mp.tasks.vision
        options = vision.HandLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_path=str(MODEL)),
            running_mode=vision.RunningMode.VIDEO,num_hands=2)
        self.model = vision.HandLandmarker.create_from_options(options)

    def __call__(self, t, img):
        frame = self.mp.Image(image_format=self.mp.ImageFormat.SRGB,
                              data=cv2.cvtColor(img,cv2.COLOR_BGR2RGB))
        hands = self.model.detect_for_video(frame,round(t*1000)).hand_landmarks
        if len(hands)==1:
            return np.array([[p.x*frame.width,p.y*frame.height] for p in hands[0]])

    def close(self):
        self.model.close()


def analyze(path, profile, detect, patch=None):
    validate_profile(profile)
    reader = cv2.aruco.ArucoDetector(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50))
    records, fits, intensity = [], [], []
    try:
        for t, img in frames(path):
            h,w = img.shape[:2]
            require([w,h]==profile["size"],"Video size differs from calibration. Use the same lens and settings.")
            gray = cv2.cvtColor(img,cv2.COLOR_BGR2GRAY)
            if patch is not None:
                x,y = (int(patch[0]*w),int(patch[1]*h))
                require(6<=x<w-6 and 6<=y<h-6,"Click near the centre of the timing patch.")
                intensity.append(float(np.median(gray[y-5:y+6,x-5:x+6])))
            corners,ids,_ = reader.detectMarkers(gray)
            tags = {} if ids is None else {int(i):p.reshape(4,2) for i,p in zip(ids.ravel(),corners)}
            if ids is not None and len(tags)!=len(ids):
                tags = {}
            board = np.vstack([tags[i] for i in range(4)]) if all(i in tags for i in range(4)) else None
            if board is not None:
                fits.append(board)
            records.append((t,board,tags,detect(t,img)))
    finally:
        detect.close()
    require(len(fits)>=5,"Show all four mat tags clearly for at least five frames.")
    camera = locate(profile,np.median(fits,axis=0).astype(float))
    observations = []
    drift = 0
    for t,board,tags,hand in records:
        bad = board is not None and np.mean(camera.error(BOARD,board)**2)**.5 > 3*w/1280
        drift = drift+1 if bad else 0
        require(drift<3,"Board moved relative to the lens. Secure phone and mat, disable stabilization.")
        visible = board is not None and not bad
        parts = {i:camera.piece(tags[i]) for i in (10,11,12) if visible and i in tags}
        observations.append((t,hand if visible else None,parts))
    return camera, observations, intensity


def flashes(records, values):
    lo,hi = np.percentile(values,[1,99])
    require(hi-lo>=50,"Timing patch lacks contrast. Select the area that changes from black to white.")
    high = False
    events = []
    for (t,_,_),v in zip(records,values):
        if not high and v>lo+.65*(hi-lo):
            start = t
            high = True
        elif high and v<lo+.35*(hi-lo):
            if t-start >= .18:
                events.append((start,t))
            high = False
    if len(events)>3:
        # Hands or lighting can add long bright spans. The card flashes are short.
        short = [e for e in events if e[1]-e[0] <= 1.5]
        if len(short)==3:
            events = short
    found = ", ".join(f"{s:.2f}" for s,_ in events) or "none"
    require(len(events)==3,f"Found {len(events)} complete flashes (at {found} s). Need exactly 3. "
            "Choose a clearer patch or enter the three times manually.")
    return np.array(events)


def reconstruct(paths, profiles, cues, factory=Hands, progress=lambda message:None):
    data = []
    for role,path,profile,cue in zip("AB",paths,profiles,cues):
        progress("Reading camera "+role)
        data.append(analyze(path,profile,factory(),cue.get("patch")))
    (a,ra,la),(b,rb,lb) = data
    progress("Matching clocks and recovering depth")
    times = [np.array([r[0] for r in rows]) for rows in (ra,rb)]
    auto = [flashes(rows,light) if light else None for rows,light in ((ra,la),(rb,lb))]
    marks = [e[:,0] if e is not None else np.array(c["times"],float) for e,c in zip(auto,cues)]
    clock = timing(*marks)
    require(all(m[-1]<=t[-1]+.001 for t,m in zip(times,marks)), "Flash outside clip duration.")
    if all(e is not None for e in auto):
        require(np.max(abs(auto[0][:,1]*clock[0]+clock[1]-auto[1][:,1]))<=.034,
                "Falling flash edges disagree. Check timing patch or retake.")
    pairs = {i:(j,error) for i,j,error in match(*times,clock)}
    result,errors,skew = [],[],[]
    first = marks[0][0]
    for i,(t,pa,parts) in enumerate(ra):
        if t<first or t>marks[0][2]:
            continue
        joints = [None]*21
        other = {}
        if i in pairs:
            j,delta = pairs[i]
            _,pb,other = rb[j]
            skew.append(delta)
            if pa is not None and pb is not None:
                points,good,err = triangulate(a,b,pa,pb)
                errors.extend(err[good])
                joints = [p.round(2).tolist() if keep else None for p,keep in zip(points,good)]
        poses = {}
        for k in (10,11,12):
            p,q = parts.get(k),other.get(k)
            if p and q and (np.linalg.norm(np.subtract(p[:2],q[:2]))>5 or abs((p[2]-q[2]+180)%360-180)>8):
                continue
            if p or q:
                poses[k] = [*(p or q),"AB" if p and q else "A" if p else "B"]
        result.append(dict(ms=round((t-first)*1000),j=joints,p=poses))
    require(len(skew)>=5,"Too few matched frames. Verify camera timing.")
    # Reject skeletal outliers without propagating a bad point to its neighbours.
    for u,v in BONES:
        lengths = [(r,np.linalg.norm(np.subtract(r["j"][u],r["j"][v]))) for r in result
                   if r["j"][u] and r["j"][v]]
        if len(lengths)>=5:
            median = np.median([n for _,n in lengths])
            for r,n in lengths:
                if abs(n-median)>.30*median:
                    r["j"][v] = None
    usable = [r for r in result if r["j"][0] and r["j"][8] and sum(map(bool,r["j"]))>=15]
    require(len(usable)>=5, f"Only {len(usable)} usable hand frames. Check profile, timing and visibility in both views.")
    quality = dict(paired=len(skew), usable=len(usable), frames=len(result),
                   syncMs=round(clock[2]*1000,2), maxPairMs=round(max(skew)*1000,2),
                   medianPx=round(float(np.median(errors)),2),
                   missingJoints=sum(r["j"].count(None) for r in result),
                   cameras=[cam.center.round(1).tolist() for cam in (a,b)],
                   profiles=[hashlib.sha256(json.dumps(p,sort_keys=True).encode()).hexdigest() for p in profiles])
    return dict(format="ghost-stereo-preview-1",source="camera estimate",bones=BONES,
                frames=result,quality=quality)
