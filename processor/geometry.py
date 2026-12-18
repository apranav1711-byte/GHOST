"""Calibrated metric reconstruction. Images in pixels, world in mm, Z up."""
from dataclasses import dataclass

import cv2
import numpy as np


def require(condition, message):
    if not condition:
        raise ValueError(message)


def square(x, y, half=13):
    return [[x-half,y+half,0], [x+half,y+half,0],
            [x+half,y-half,0], [x-half,y-half,0]]


BOARD = np.array([square(x,y) for x,y in [(22,188),(275,188),(275,22),(22,22)]],
                 dtype=np.float64).reshape(-1,3)


def timing(a, b):
    a, b = np.array(a, float), np.array(b, float)
    for times in (a, b):
        require(times.shape == (3,) and np.isfinite(times).all()
                and times[0] >= 0 and np.min(np.diff(times)) > .3,
                "Mark three distinct flashes in order on both clips.")
    scale = (b[2]-b[0])/(a[2]-a[0])
    shift = b[0] - scale*a[0]
    residual = abs(scale*a[1]+shift-b[1])
    require(abs(scale-1) <= .005, "Start/end timing differs by over 0.5%. Check flash selections.")
    require(residual <= .033, "Middle flash misses by over 33 ms. Recheck sync or retake.")
    return float(scale), float(shift), float(residual)


def match(a, b, clock):
    scale, shift, _ = clock
    last = -1
    for i, t in enumerate(a):
        target = t*scale + shift
        j = int(np.searchsorted(b, target))
        choices = [k for k in (j-1,j) if last < k < len(b)]
        if choices:
            k = min(choices, key=lambda p: abs(b[p]-target))
            error = abs(b[k]-target)
            if error <= .033:
                yield i,k,error
                last = k


@dataclass
class Camera:
    K: np.ndarray
    dist: np.ndarray
    R: np.ndarray
    t: np.ndarray
    width: int

    @property
    def center(self):
        return -self.R.T @ self.t.reshape(3)

    def normal(self, pixels):
        return cv2.undistortPoints(np.array(pixels, np.float64).reshape(-1,1,2),
                                   self.K,self.dist).reshape(-1,2)

    def project(self, xyz):
        return cv2.projectPoints(np.asarray(xyz, np.float64), self.R, self.t,
                                 self.K, self.dist)[0].reshape(-1,2)

    def error(self, xyz, pixels):
        return np.linalg.norm(self.project(xyz)-pixels, axis=1)

    def planar(self, pixels):
        rays = np.c_[self.normal(pixels),np.ones(len(pixels))] @ self.R
        require(np.all(rays[:,2] < -1e-6), "Camera must face down at the mat.")
        return self.center - rays * (self.center[2]/rays[:,2:3])

    def piece(self, corners):
        pts = self.planar(corners)[:,:2]
        if np.max(abs(np.linalg.norm(np.roll(pts,-1,axis=0)-pts,axis=1)-24)) > 4:
            return None
        x,y = pts.mean(0)
        dx,dy = pts[1]-pts[0]
        return [round(float(x),2),round(float(y),2),round(float(np.degrees(np.arctan2(dy,dx))),2)]


def locate(profile, corners):
    K, dist = np.array(profile["K"],float), np.array(profile["dist"],float)
    width = profile["size"][0]
    result = cv2.solvePnPGeneric(BOARD, corners, K, dist, flags=cv2.SOLVEPNP_IPPE)
    candidates = []
    for rv,t in zip(result[1], result[2]):
        rv,t = cv2.solvePnPRefineLM(BOARD,corners,K,dist,rv,t)
        cam = Camera(K,dist,cv2.Rodrigues(rv)[0],t.ravel(),width)
        if cam.center[2] > 0 and np.min((BOARD @ cam.R.T + cam.t)[:,2]) > 0:
            rms = np.mean(cam.error(BOARD,corners)**2)**.5
            candidates.append((rms,cam))
    require(candidates, "No valid camera pose above the mat.")
    rms, cam = min(candidates,key=lambda c:c[0])
    require(rms <= 3*width/1280, "Poor mat fit. Check print scale, profile and lens.")
    return cam


def triangulate(a,b,pa,pb):
    """Return points, raw validity and maximum two-view error. Never fill gaps."""
    na,nb = a.normal(pa), b.normal(pb)
    h = cv2.triangulatePoints(np.c_[a.R,a.t],np.c_[b.R,b.t],na.T,nb.T).T
    valid = np.isfinite(h).all(1) & (abs(h[:,3]) > 1e-9)
    xyz = h[:,:3] / np.where(valid,h[:,3],1)[:,None]
    valid &= ((xyz > [-180,-180,-20]) & (xyz < [477,390,350])).all(1)
    rays = []
    errors = []
    for cam, pixels in ((a,pa),(b,pb)):
        valid &= (xyz @ cam.R.T + cam.t)[:,2] > 0
        ray = xyz - cam.center
        rays.append(ray / np.maximum(1e-9,np.linalg.norm(ray,axis=1,keepdims=True)))
        err = cam.error(xyz,pixels)
        errors.append(err)
        valid &= err <= 3*cam.width/1280
    valid &= np.abs((rays[0]*rays[1]).sum(1)) <= np.cos(np.deg2rad(10))
    return xyz, valid, np.maximum(*errors)
