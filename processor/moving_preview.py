"""GPU preview for three synchronized constant-rate streams with moving cameras."""
from pathlib import Path
import argparse
import cv2
import numpy as np
from refine import DepthPrior
from surface import jpg, encode, export_html


def build(paths, dest):
    captures = [cv2.VideoCapture(str(p)) for p in paths]
    try:
        specs = {tuple(c.get(k) for k in (3,4,5,7)) for c in captures}
        if len(specs)!=1 or not all(c.isOpened() for c in captures):
            raise ValueError("Use synchronized cameras with identical dimensions, fps and frame count.")
        w,h,fps,n = specs.pop()
        w,h,n = int(w),int(h),int(n)
        if not (0 < fps and 0 < n <= fps*60 and 0 < min(w,h) and max(w,h)<=1280):
            raise ValueError("Expected up to one minute of synchronized footage at 1280px or smaller.")
        prior = DepthPrior()
        print(prior.device,flush=True)
        scale = min(1,320/max(w,h))
        dw,dh = round(w*scale),round(h*scale)
        f = 2*dw*.86
        K = np.array([[f,0,dw],[0,f,dh],[0,0,1]])
        view = dict(center=[0,0,0],ray=np.linalg.inv(K).tolist(),
                    projection=np.column_stack((K,np.zeros(3))).tolist(),
                    textureScale=[w/(2*dw),h/(2*dh)])
        frames=[]
        total=0
        prev=[None]*3
        for i in range(n):
            if not all(c.grab() for c in captures):
                raise ValueError("Truncated stream")
            if i%max(1,round(fps/15)) and i!=n-1:
                continue
            images, maps = [], []
            for eye,c in enumerate(captures):
                ok,image=c.retrieve()
                if not ok:
                    raise ValueError("Frame decode failed")
                images.append(jpg(image,96))
                depth=prior.predict(image,(dw,dh))
                low,high=np.percentile(depth,[3,97])
                z=np.clip((depth-low)/max(high-low,1e-5),0,1)
                if prev[eye] is not None:
                    z+=.42*(prev[eye]-z)*np.exp(-25*np.abs(z-prev[eye]))
                prev[eye]=z
                inv=np.rint(1024*(.83+.34*z)).astype(np.uint16)
                maps.append(np.dstack([np.full_like(inv,255),inv>>8,inv&255]).astype(np.uint8))
            packed=encode(np.hstack(maps),'.png',[cv2.IMWRITE_PNG_COMPRESSION,2])
            total+=len(packed)+sum(map(len,images))
            if total>250*1024**2:
                raise ValueError("Split this recording into shorter chapters.")
            frames.append(dict(ms=round(i*1000/fps),src=images,depth=packed))
            if i%120==0: print(i,n,flush=True)
        data=dict(independent=True,views=[view]*3,frames=frames,size=[w,h],depthSize=[dw,dh],
                  supported=len(frames),pivot=0,minimum=0)
        dest.write_text(export_html(data),encoding='utf8')
        print(len(frames),total)
    finally:
        for c in captures:
            c.release()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('videos',nargs=3,type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    build(args.videos,args.output)
