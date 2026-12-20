"""Rebuild Ghost's 47–57 s Assembly101 example from local calibrated camera files.
Run from repo root with tmp/asm{42,44,48,46}.mp4, the matching tmp/asm.json
file list and tmp/asm8.json calibration. Requires FFmpeg and DepthPrior.
"""
import cv2 as cv
import numpy as np
import json
import subprocess
from pathlib import Path
from surface import export_html
from refine import DepthPrior
from multiview import Fusion
from geometry import Camera


def build():
    cv.setNumThreads(4)
    m=DepthPrior()
    print(m.device,flush=True)
    cams=[];streams=[];maps=[]
    for num,x,y in [(42,960,390),(44,1100,520),(48,1300,470),(46,720,490)]:
     sid=json.load(open('tmp/asm.json'))[num]['rfilename'].split('/')[-1][:6]
     a=next(e['Camera'] for e in json.load(open('tmp/asm8.json')) if e['Camera']['SerialNo'].startswith(sid))
     K=np.array([[a['fx'],0,a['cx']],[0,a['fy'],a['cy']],[0,0,1.]])
     dist=np.array([a[k] for k in ('k1','k2','p1','p2','k3')])
     new=K.copy();new[:2,2]-=[x-448,y-320]
     maps.append(cv.initUndistortRectifyMap(K,dist,None,new,(896,640),cv.CV_32FC1))
     M=np.array(a['ModelViewMatrix'])
     cams.append(Camera(new,np.zeros(5),M[:3,:3],M[:3,3],896))
     streams.append(subprocess.Popen(['ffmpeg','-v','error','-threads','2','-ss','47','-t','10','-i',f'tmp/asm{num}.mp4','-vf','fps=15','-pix_fmt','bgr24','-f','rawvideo','-'],stdout=subprocess.PIPE))
    f=Fusion(cams,np.array([-150,170,70]),(896,640))
    from surface import jpg
    clahe=cv.createCLAHE(1.65,(8,8))
    def clear(im):
     yuv=cv.cvtColor(im,cv.COLOR_BGR2YCrCb)
     y=yuv[:,:,0]
     local=cv.addWeighted(y,.58,clahe.apply(y),.42,0)
     edge=local.astype(np.float32)-cv.GaussianBlur(local,(0,0),1.55)
     yuv[:,:,0]=np.clip(local+np.clip(edge*1.35,-19,19),0,255)
     return cv.cvtColor(yuv,cv.COLOR_YCrCb2BGR)
    frames=[]
    for i in range(150):
     images=[cv.remap(np.frombuffer(s.stdout.read(1920*1080*3),np.uint8).reshape(1080,1920,3),*mapping,cv.INTER_LANCZOS4) for s,mapping in zip(streams,maps)]
     frames.append(f.frame(images,[m.predict(im,f.grid) for im in images],round(i*1000/15)))
     frames[-1]['src']=[jpg(clear(im),95) for im in images]
     if not i%15: print(i,frames[-1]['matches'],f.fits,flush=True)
    for stream in streams:stream.wait()
    data=f.result(frames,'Assembly101 Â· Sener et al. Â· 9012-c07c Â· 47â€“57 s Â· Four fixed cameras')
    data['assembly']=True
    data['closeup']=True
    Path('output').mkdir(exist_ok=True)
    Path('output/assembly.html').write_text(export_html(data), encoding='utf8')


if __name__=='__main__':
    build()
