"""Two-view colour and depth. Keep camera originals separate from the rectified views."""
from dataclasses import dataclass
from base64 import b64encode
import json
import cv2
import numpy as np

from geometry import BOARD, locate, match, require, timing
from pipeline import ROOT, frames, flashes, validate_profile


@dataclass
class Scan:
    times: np.ndarray
    shape: tuple
    marks: np.ndarray
    camera: object
    blocked: set


def scan(path, config, aligned):
    times, samples, anchors = [], [], {}
    if not aligned:
        validate_profile(config["profile"])
        reader = cv2.aruco.ArucoDetector(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50))
    for n,(t,image) in enumerate(frames(path)):
        times.append(t)
        h,w = image.shape[:2]
        if aligned:
            continue
        require([w,h]==config['profile']['size'],"Profile resolution differs from action clip.")
        gray = cv2.cvtColor(image,cv2.COLOR_BGR2GRAY)
        if "patch" in config:
            x,y = (int(config["patch"][0]*w),int(config["patch"][1]*h))
            require(6<=x<w-6 and 6<=y<h-6,"Choose a point inside the timing patch.")
            samples.append(float(np.median(gray[y-5:y+6,x-5:x+6])))
        corners, ids, _ = reader.detectMarkers(gray)
        if ids is None or len(set(ids.ravel()))!=len(ids):
            continue
        tags = {int(i):box.reshape(4,2) for i,box in zip(ids.ravel(),corners)}
        if all(i in tags for i in range(4)):
            anchors[n] = np.vstack([tags[i] for i in range(4)])
    if aligned:
        return Scan(np.array(times),(w,h),None,None,set())
    require(len(anchors)>=5,"Show all four mat markers for at least five frames.")
    camera = locate(config['profile'],np.median(list(anchors.values()),axis=0).astype(float))
    bad = {n for n,obs in anchors.items() if np.mean(camera.error(BOARD,obs)**2)**.5 > 3*w/1280}
    require(not any({n,n+1,n+2} <= bad for n in bad),"Phone or mat moved. Refix the mounts and repeat.")
    marks = flashes([(t,None,None) for t in times],samples) if samples else np.array(config["times"],float)[:,None]
    return Scan(np.array(times),(w,h),marks,camera,bad.union(set(range(len(times)))-anchors.keys()))


def schedule(scans, aligned, start, duration, fps=12):
    a,b=scans
    require(0<=start<90 and .2<=duration<=30,"Choose a valid start and duration.")
    if aligned:
        require(a.shape==b.shape,"Rectified clips need equal resolution.")
        clock=(1.,0.,0.)
        lo,hi=0,min(a.times[-1],b.times[-1])
    else:
        clock=timing(a.marks[:,0],b.marks[:,0])
        require(all(s.marks[-1,0]<=s.times[-1]+.001 for s in scans),"Timing cue outside clip.")
        if a.marks.shape[1]==b.marks.shape[1]==2:
            require(np.max(abs(a.marks[:,1]*clock[0]+clock[1]-b.marks[:,1]))<=.034,
                    "The ends of the flashes do not match. Mark the starts manually.")
        lo,hi=a.marks[0,0],a.marks[2,0]
    lo+=start
    hi=min(hi,lo+duration)
    # Select the nearest real A observation at each requested time, no frame reuse.
    selected=[]
    for t in np.arange(lo,hi,1/fps):
        i=int(np.argmin(abs(a.times-t)))
        if a.times[i]<lo-.001 or a.times[i]>hi+.001 or (selected and i<=selected[-1]):
            continue
        selected.append(i)
    # Pair after sampling so a discarded 60 fps frame cannot consume a 30 fps match.
    choices={k:(j,dt) for k,j,dt in match(a.times[selected],b.times,clock)}
    require(len(choices)>=3,"No usable overlap. Check trim and synchronization.")
    return [(i,*choices.get(k,(None,None))) for k,i in enumerate(selected)],clock


def selected_images(path, indices):
    wanted=set(indices)
    for n,(_,img) in enumerate(frames(path)):
        if n in wanted:
            yield img
            wanted.remove(n)
            if not wanted:
                return


def horizontal_shift(left,right):
    sift=cv2.SIFT_create(5000)
    (p,x),(q,y)=[sift.detectAndCompute(im,None) for im in (left,right)]
    require(x is not None and y is not None and len(y)>=2,"Too little detail for stereo matching.")
    pairs=cv2.BFMatcher().knnMatch(x,y,k=2)
    reverse=cv2.BFMatcher().match(y,x)
    offsets=np.array([np.subtract(p[m.queryIdx].pt,q[m.trainIdx].pt)
                      for m,n in pairs if m.distance < .7*n.distance
                      and reverse[m.trainIdx].trainIdx==m.queryIdx])
    require(len(offsets)>=12,"Too few shared features. Check that both clips show the same scene.")
    good=offsets[abs(offsets[:,1])<max(1.5,left.shape[0]*.004)]
    require(len(good)>=max(10,len(offsets)*.55),"The views are not horizontally rectified. Use camera profiles.")
    shift=float(np.median(good[:,0]))
    require(.5<shift<left.shape[1]*.45,"Check left/right order, overlap and camera separation.")
    return int(round(shift))


def maps_for(scans, images, aligned):
    # Parallel virtual cameras with their X axis along the physical baseline.
    # Converge the two principal points on the mat to keep disparities small.
    if aligned:
        w,h=scans[0].shape
        shift=horizontal_shift(*images)
        return None,(w-shift,h),shift,None
    a,b=[s.camera for s in scans]
    base=b.center-a.center
    length=np.linalg.norm(base)
    require(length>20,"Camera centres too close for this setup.")
    x=base/length
    mid=(a.center+b.center)/2
    aim=np.array([148.5,105.,0.])-mid
    y=np.cross(aim,x)
    require(np.linalg.norm(y)>50,"Both cameras must face the working area.")
    y/=np.linalg.norm(y)
    z=np.cross(x,y)
    R=np.stack([x,y,z])
    dist=aim@z
    require(dist>100 and length/dist<1.25,"Use a smaller angle between the phones.")
    # Keep the horizontal axis along A to B, including vertical phone baselines.
    w,h=960,540
    projected=(BOARD-mid)@R.T
    extents=np.max(abs(projected[:,:2]/projected[:,2:]),axis=0)
    f=float(min(np.array([w,h])*.42/extents))
    shift=f*length/dist
    maps=[]
    lenses=[]
    for cam in (a,b):
        cx=w/2-f*((np.array([148.5,105.,0.])-cam.center)@x)/dist
        K=np.array([[f,0,cx],[0,f,h/2],[0,0,1.]])
        maps.append(cv2.initUndistortRectifyMap(cam.K,cam.dist,R@cam.R.T,K,(w,h),cv2.CV_32FC1))
        lenses.append(dict(ray=(cam.R@R.T@np.linalg.inv(K)).tolist(),
                           K=cam.K.tolist(), distortion=cam.dist.ravel().tolist()))
    return maps,(w,h),shift,dict(focal=f,baseline=float(length),convergence=float(dist),
                                 targetX=float(aim@x),lenses=lenses)


def encode(image,ext,params=()):
    ok,buf=cv2.imencode(ext,image,params)
    require(ok,"Could not encode replay frame.")
    return b64encode(buf).decode("ascii")


def jpg(image,quality):
    return encode(image,".jpg",[cv2.IMWRITE_JPEG_QUALITY,quality])


class Depth:
    """Bidirectional rectified stereo, stored in signed quarter-pixel units."""
    def __init__(self,size,pivot):
        w,h=size
        width=640 if w>=1400 else 448
        self.size=(width,round(width*h/w))
        self.pivot=pivot*width/w
        self.low=-48 if width==640 else -32
        self.span=192 if width==640 else 128
        self.solver=cv2.StereoSGBM_create(minDisparity=self.low,numDisparities=self.span,
            blockSize=5,P1=8*25,P2=32*25,disp12MaxDiff=1,preFilterCap=31,
            uniquenessRatio=6,speckleWindowSize=40,speckleRange=2,mode=cv2.STEREO_SGBM_MODE_SGBM_3WAY)

    def disparity(self,a,b):
        pad=self.span
        l,r=[cv2.copyMakeBorder(im,0,0,pad,pad,cv2.BORDER_REPLICATE) for im in (a,b)]
        return self.solver.compute(l,r)[:,pad:-pad].astype(np.float32)/16

    def compute(self,images,masks):
        a,b=[cv2.cvtColor(cv2.resize(im,self.size,interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY)
             for im in images]
        left=self.disparity(a,b)
        right=self.disparity(cv2.flip(b,1),cv2.flip(a,1))[:,::-1]
        grid=np.arange(self.size[0])[None,:]
        rows=np.arange(self.size[1])[:,None]
        outputs=[]
        support=[]
        for image,mask in zip((a,b),masks):
            # Flat patches have no local correspondence evidence. Ignore samples
            # whose matching window crosses a rectification border.
            kernel=np.ones((5,5),np.uint8)
            textured=cv2.morphologyEx(image,cv2.MORPH_GRADIENT,kernel)>=6
            if mask is not None:
                textured &= cv2.erode(cv2.resize(mask,self.size,interpolation=cv2.INTER_NEAREST),kernel)>0
            support.append(textured)
        for eye,(d,other,sign) in enumerate(((left,right,-1),(right,left,1))):
            col=np.rint(grid+sign*d).astype(np.int32)
            valid=(col>=0)&(col<self.size[0])&(d>self.low)&(d+self.pivot>0)
            other_col=np.clip(col,0,self.size[0]-1)
            valid &= support[eye] & support[1-eye][rows,other_col]
            valid &= abs(d-other[rows,other_col])<=1.
            # Zero is the unsupported sentinel. Preserve signed values around convergence.
            outputs.append(np.where(valid,np.rint((d-self.low)*4)+1,0).astype(np.uint16))
        return outputs


def make_replay(paths,configs,aligned=False,start=0.,duration=5.,credit="",fps=12,refine=False):
    require(len(paths)==len(configs)==2,"Two camera recordings are required.")
    if refine:
        from refine import DepthPrior, refine_disparity
        model=DepthPrior()
    scans=[scan(p,c,aligned) for p,c in zip(paths,configs)]
    require(fps in (12,24,30),"Choose 12, 24 or 30 fps.")
    pairs,clock=schedule(scans,aligned,start,duration,fps)
    readers=[selected_images(path,[pair[k] for pair in pairs if pair[k] is not None])
             for k,path in enumerate(paths)]
    frames_out=[]
    setup=None
    total=0
    origin=scans[0].times[pairs[0][0]]
    # Long takes must fit one offline file. Quality 82 is visually close to 88 at 720p.
    quality=95 if fps==12 else 88 if len(pairs)<=150 else 82
    for i,j,dt in pairs:
        raw=[next(readers[0]),next(readers[1]) if j is not None else None]
        record=dict(ms=round((scans[0].times[i]-origin)*1000),
                    pts=[float(scans[0].times[i]),float(scans[1].times[j]) if j is not None else None],
                    skew=round(float(dt)*1000,2) if dt is not None else None,
                    src=[jpg(im,quality) if im is not None else None for im in raw],coverage=0)
        if j is not None and i not in scans[0].blocked and j not in scans[1].blocked:
            if setup is None:
                setup=maps_for(scans,raw,aligned)
                maps,size,pivot,metric=setup
                stereo=Depth(size,pivot)
                masks=[None,None] if aligned else [cv2.remap(np.ones(im.shape[:2],np.uint8),
                        *mapping,cv2.INTER_NEAREST) for im,mapping in zip(raw,maps)]
            if aligned:
                rect=[raw[0][:,pivot:],raw[1][:,:-pivot]]
            else:
                rect=[cv2.remap(im,*mapping,cv2.INTER_LINEAR) for im,mapping in zip(raw,maps)]
            depth=stereo.compute(rect,masks)
            common=np.hstack(depth)
            record["coverage"]=round(float(np.count_nonzero(common)/common.size),3)
            # A small textured object on a plain mat may have very few matches
            # outside the action. Check the central window independently per eye.
            sw,sh=stereo.size
            centre=min(np.mean(d[sh//3:2*sh//3,sw//3:2*sw//3]>0) for d in depth)
            record["centre"]=round(float(centre),3)
            if record["coverage"]>=.24 or (record["coverage"]>=.07 and centre>=.35):
                # Carry a separate display-only depth estimate into unmeasured areas.
                # Never fill across the seam between camera views.
                filled=[]
                for d in depth:
                    _,labels=cv2.distanceTransformWithLabels((d==0).astype('uint8'),
                                   cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)
                    lut=np.zeros(int(labels.max())+1,dtype=d.dtype)
                    lut[labels[d>0]]=d[d>0]
                    # Suppress isolated disparity spikes before the perspective
                    # renderer magnifies them. Preserve the independent support mask.
                    dense=cv2.medianBlur(lut[labels],5).astype(np.float32)
                    # Interpolate low-support regions from a neighbourhood of
                    # measured samples to avoid nearest-neighbour cliffs.
                    support=(d>0).astype(np.float32)
                    measured=dense*support
                    for sigma in (12.,4.,1.5):
                        weight=cv2.GaussianBlur(support,(0,0),sigma)
                        mean=cv2.GaussianBlur(measured,(0,0),sigma)/np.maximum(weight,1e-5)
                        alpha=np.clip(weight*6,0,1)
                        dense+=alpha*(mean-dense)
                    smooth=cv2.GaussianBlur(dense,(5,5),1)
                    filled.append(np.rint(smooth).astype(np.uint16))
                if refine:
                    filled=[refine_disparity(dense, measured>0, model.predict(image,stereo.size),
                                             stereo.low,stereo.pivot)
                            for dense,measured,image in zip(filled,depth,rect)]
                values=np.hstack(filled)
                packed=np.dstack([(common>0)*255,values>>8,values&255]).astype(np.uint8)
                record["depth"]=encode(packed,".png")
                if not aligned and max(im.shape[1] for im in raw)<=1280:
                    record["rgb"]=[jpg(im,88) for im in rect]
        total+=sum(len(x) for x in record['src'] if x)+len(record.get('depth',''))+sum(map(len,record.get('rgb',[])))
        require(total<155*1024**2,"Replay exceeds the offline size limit. Choose a shorter segment.")
        frames_out.append(record)
    require(setup is not None,"Neither view has stable markers during this segment. Reframe and try again.")
    supported=sum("depth" in f for f in frames_out)
    return dict(format="ghost-video-preview-1",size=size,depthSize=stereo.size,minimum=stereo.low,
                refined=refine,
                pivot=stereo.pivot,crop=pivot if aligned else 0,metric=metric,credit=credit,
                supported=supported,syncMs=round(clock[2]*1000,2),frames=frames_out)


def export_html(data):
    payload=json.dumps(data,separators=(',',':'),allow_nan=False).replace('<',r'\u003c')
    return (ROOT/'replay.html').read_text(encoding='utf8').replace('__CLIP__',payload)
