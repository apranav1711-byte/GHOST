"""Calibrated RGB-D fusion. One camera coordinate system, with distances normalized to the target."""
import cv2
import numpy as np

from geometry import BOARD, Camera, require
from surface import scan, schedule, selected_images, jpg, encode
from refine import DepthPrior


def regularize_depth(inv):
    """Limit abrupt depth slopes while keeping texture coordinates intact."""
    # A one-pixel jump in inverse depth can project a triangle across a
    # fingertip. Bound the detail added at each spatial scale.
    surface = cv2.GaussianBlur(inv, (0, 0), 12)
    for sigma, limit in ((6, .024), (3, .010), (1.5, .005), (.7, .002)):
        finer = cv2.GaussianBlur(inv, (0, 0), sigma)
        surface += np.clip(finer - surface, -limit, limit)
    # Limit slopes in depth-grid pixels. Steep slopes fold over when viewed
    # obliquely. Diffuse only where adjacent samples would pull apart.
    surface = cv2.GaussianBlur(surface, (5, 5), 1.2)
    for _ in range(6):
        gradient = cv2.morphologyEx(surface, cv2.MORPH_GRADIENT, np.ones((3,3),np.uint8))
        alpha = np.clip((gradient-.004)/.009,0,1)
        surface += alpha*(cv2.GaussianBlur(surface,(0,0),3)-surface)
    detail = cv2.bilateralFilter(inv.astype(np.float32), 7, .018, 2.5)
    return surface + np.clip(detail-surface, -.008, .008)


class Fusion:
    def __init__(self, cameras, target, size):
        self.size = size
        self.grid = (size[0] // 2, size[1] // 2)
        first = cameras[0]
        self.scale = float((first.R @ (target - first.center))[2])
        require(self.scale > 0, "The target must be in front of the overhead camera.")
        self.views = []
        self.projections = []
        self.fits = [None] * len(cameras)
        self.mat = None
        self.history = {}
        self.previous_gray = {}
        self.extractor = cv2.SIFT_create(1200, contrastThreshold=.025)
        for cam in cameras:
            rotation = first.R @ cam.R.T
            center = first.R @ (cam.center - first.center) / self.scale
            ray = rotation @ np.linalg.inv(cam.K)
            projection = np.linalg.inv(ray) @ np.column_stack([np.eye(3), -center])
            self.projections.append(projection)
            self.views.append(dict(center=center.tolist(), ray=ray.tolist(), projection=projection.tolist()))
        self.focal = float(first.K[0, 0])

    def features(self, images):
        features = [self.extractor.detectAndCompute(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), None)
                    for im in images]
        anchors = [[] for _ in images]
        for i in range(len(images)):
            for j in range(i):
                a, x = features[i]
                b, y = features[j]
                if min(len(a), len(b)) < 3:
                    continue
                pairs = [m for m,n in cv2.BFMatcher().knnMatch(x,y,k=2) if m.distance < .76*n.distance]
                if len(pairs) < 4:
                    continue
                u = np.float64([a[m.queryIdx].pt for m in pairs])
                v = np.float64([b[m.trainIdx].pt for m in pairs])
                p, q = self.projections[i], self.projections[j]
                points = cv2.triangulatePoints(p,q,u.T,v.T)
                points /= np.where(abs(points[3])>1e-9,points[3],1.)
                left, right = (p @ points).T, (q @ points).T
                good = np.ones(len(u),bool)
                for projected, pixels in [(left,u),(right,v)]:
                    z = projected[:,2]
                    error = np.linalg.norm(projected[:,:2]/np.maximum(z[:,None],1e-6)-pixels,axis=1)
                    good &= (z>.24)&(z<3.5)&(error<1.7)
                for eye,pixels,projection in [(i,u,left),(j,v,right)]:
                    anchors[eye].extend(np.column_stack((pixels[good],1/projection[good,2])))
        return anchors

    def depth(self, i, prior, samples, gray=None):
        # Fit relative inverse depth to triangulated points with outlier rejection.
        mask = np.zeros(prior.shape,np.uint8)
        fit = self.fits[i]
        if self.mat is not None:
            # Use measured corner positions even when the mat has little texture.
            samples = list(samples) + self.mat[i]
        if len(samples)>=8:
            x,y,z = np.asarray(samples).T
            u,v = (x*.5).astype(int),(y*.5).astype(int)
            values = prior[v,u]
            design = np.column_stack((values,np.ones_like(values)))
            weights = np.ones_like(z)
            for _ in range(5):
                coeff = np.linalg.lstsq(design*weights[:,None],z*weights,rcond=None)[0]
                err = np.abs(design @ coeff-z)
                weights = 1/np.sqrt(1+(err/.035)**2)
            valid = err<.045
            if valid.sum()>=6 and coeff[0]>0:
                fit = coeff if fit is None else .7*fit+.3*coeff
                self.fits[i] = fit
                mask[v[valid],u[valid]]=255
            elif self.mat is not None and fit is None and len(samples)>len(self.mat[i])+6:
                # A plane at nearly constant range makes the slope ill-conditioned.
                # Anchor the offset to triangulation and limit the depth excursion.
                span = np.percentile(z,90)-np.percentile(z,10)
                slope = np.clip(span,.02,.25)/max(float(np.ptp(values)),.01)
                fit = np.array([slope,np.median(z-slope*values)])
                self.fits[i] = fit
        if fit is None:
            # Keep low-texture footage viewable while waiting for enough matches.
            inv = 1+.12*(prior-np.median(prior))/max(float(np.std(prior)),.01)
        else:
            inv = fit[0]*prior+fit[1]
        code = np.rint(np.clip(self.stabilize(i,inv,gray),.3,3.8)*4096).astype(np.uint16)
        return np.dstack((mask,code>>8,code&255)).astype(np.uint8)

    def stabilize(self, i, inv, gray=None):
        surface = regularize_depth(inv)
        if gray is not None and i in self.previous_gray:
            previous = self.previous_gray[i]
            # Backward flow samples the previous surface at the current pixel.
            flow = cv2.calcOpticalFlowFarneback(gray, previous, None,
                                              .5, 3, 19, 3, 5, 1.2, 0)
            y, x = np.indices(surface.shape, dtype=np.float32)
            map_x, map_y = x + flow[:, :, 0], y + flow[:, :, 1]
            warped = cv2.remap(self.history[i], map_x, map_y, cv2.INTER_LINEAR)
            appearance = cv2.remap(previous, map_x, map_y, cv2.INTER_LINEAR)
            valid = ((map_x >= 0) & (map_x < surface.shape[1]-1) &
                     (map_y >= 0) & (map_y < surface.shape[0]-1))
            delta = warped - surface
            photo = (appearance.astype(np.float32)-gray.astype(np.float32))/12.
            weight = .55 * np.exp(-np.square(delta/.018)-np.square(photo)) * valid
            surface += weight * delta
        self.history[i] = surface.copy()
        if gray is not None:
            self.previous_gray[i] = gray.copy()
        return surface

    def frame(self, images, priors, ms):
        refresh = any(fit is None for fit in self.fits) or ms >= getattr(self, "next_fit", 0)
        anchors = self.features(images) if refresh else [[] for _ in images]
        if refresh:
            self.next_fit = ms + 200
        grays = [cv2.resize(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY), self.grid,
                            interpolation=cv2.INTER_AREA) for image in images]
        layers = [self.depth(i,prior,anchors[i],grays[i]) for i,prior in enumerate(priors)]
        if len(layers)>=3:
            from consensus import DepthConsensus
            if not hasattr(self, "consensus"):
                self.consensus = DepthConsensus(self.views, self.grid)
            layers = self.consensus.refine(layers)
        return dict(ms=ms,src=[jpg(im,88) for im in images],depth=encode(np.hstack(layers),".png"),
                    matches=int(sum(np.count_nonzero(layer[:,:,0]) for layer in layers)),coverage=0)

    def result(self, frames, credit=""):
        require(all(fit is not None for fit in self.fits),
                "Insufficient shared detail. Improve the overlap, focus and lighting.")
        return dict(format="ghost-multiview-1",views=self.views,size=self.size,depthSize=self.grid,depthUnit=4096,
                    frames=frames,metric=dict(focal=self.focal),pivot=1,minimum=0,crop=0,
                    supported=len(frames),refined=True,credit=credit)


def phone_replay(paths, configs, start, duration, fps):
    require(fps in (12,24,30),"Choose 12, 24 or 30 fps.")
    scans = [scan(path,config,False) for path,config in zip(paths,configs)]
    ab,_ = schedule(scans[:2],False,start,duration,fps)
    ac,_ = schedule([scans[0],scans[2]],False,start,duration,fps)
    third = {i:k for i,k,_ in ac}
    triples = [(i,j,third.get(i)) for i,j,_ in ab]
    require(all(idx is not None and idx not in scans[eye].blocked
                for triple in triples for eye,idx in enumerate(triple)),
            "Choose a synchronized segment with all four corner markers visible in every camera.")
    size = (960,540)
    maps,cameras = [],[]
    for eye,s in enumerate(scans):
        cam = s.camera
        scale = np.diag([size[0]/s.shape[0],size[1]/s.shape[1],1])
        K = scale @ cam.K
        # Keep overhead detail for inspection while fitting geometry at a
        # common resolution. Avoid upscaling HD captures.
        ratio = min(2.,s.shape[0]/size[0]) if eye==0 else 1.
        output_size = tuple(round(x*ratio) for x in size)
        texture_K = np.diag([ratio,ratio,1.]) @ K
        maps.append(cv2.initUndistortRectifyMap(cam.K,cam.dist,None,texture_K,output_size,cv2.CV_32FC1))
        cameras.append(Camera(K,np.zeros(5),cam.R,cam.t,size[0]))
    fusion = Fusion(cameras,np.array([148.5,105.,0.]),size)
    fusion.views[0]["textureScale"] = [maps[0][0].shape[1]/size[0],maps[0][0].shape[0]/size[1]]
    fusion.mat = []
    for cam in cameras:
        projected = (cam.K @ (cam.R @ BOARD.T + cam.t.reshape(3,1))).T
        fusion.mat.append([(x/z,y/z,fusion.scale/z) for x,y,z in projected
                           if z>0 and 0<=x/z<size[0] and 0<=y/z<size[1]])
    readers = [selected_images(path,[t[i] for t in triples]) for i,path in enumerate(paths)]
    model = DepthPrior()
    frames = []
    total = 0
    try:
        for i,_,_ in triples:
            images = [cv2.remap(next(reader),*mapping,cv2.INTER_LINEAR) for reader,mapping in zip(readers,maps)]
            priors = [model.predict(image,fusion.grid) for image in images]
            ms = round((scans[0].times[i]-scans[0].times[triples[0][0]])*1000)
            geometry_images = [cv2.resize(images[0],size,interpolation=cv2.INTER_AREA),*images[1:]]
            frame = fusion.frame(geometry_images,priors,ms)
            frame["src"][0] = jpg(images[0],92)
            total += len(frame["depth"])+sum(map(len,frame["src"]))
            require(total<300*1024**2,"Choose a shorter interval or lower sampling rate.")
            frames.append(frame)
    finally:
        for reader in readers:
            reader.close()
    return fusion.result(frames)
