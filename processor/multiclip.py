"""Rank uploaded viewpoints; reconstruct a supported three-view group explicitly."""
from itertools import combinations
from pathlib import Path
import json
import cv2
import numpy as np
from automatic import sample_video, clip_duration, automatic_replay
from geometry import require

MAX_CLIPS = 12
MAX_TOTAL_BYTES = 2 * 1024**3


def rank_groups(paths, start=0):
    features = []
    detector = cv2.SIFT_create(1600)
    for path in paths:
        time = min(float(start)+.2, max(0,clip_duration(path)-.1))
        image = sample_video(path,[time])[0]
        scale = min(1.,900/max(image.shape[:2]))
        gray = cv2.cvtColor(cv2.resize(image,None,fx=scale,fy=scale),cv2.COLOR_BGR2GRAY)
        features.append(detector.detectAndCompute(gray,None))
    scores = {}
    for a,b in combinations(range(len(paths)),2):
        ka,da=features[a];kb,db=features[b]
        score=0
        if da is not None and db is not None and min(len(da),len(db))>=8:
            matches=[m for pair in cv2.BFMatcher().knnMatch(da,db,k=2)
                     if len(pair)==2 for m,n in [pair] if m.distance<.72*n.distance]
            if len(matches)>=12:
                pa=np.float32([ka[m.queryIdx].pt for m in matches])
                pb=np.float32([kb[m.trainIdx].pt for m in matches])
                _,mask=cv2.findFundamentalMat(pa,pb,cv2.FM_RANSAC,1.5,.99)
                if mask is not None:score=int(mask.sum())
        scores[a,b]=score
    groups=list(combinations(range(len(paths)),3))
    # Prefer groups connected on every edge, then total matching evidence.
    groups.sort(key=lambda group:(min(scores[pair] for pair in combinations(group,2)),
                                  sum(scores[pair] for pair in combinations(group,2))),reverse=True)
    return groups,scores


def multi_replay(paths, config, folder, progress):
    require(3<=len(paths)<=MAX_CLIPS,f"Choose 3–{MAX_CLIPS} recordings.")
    progress(f"Comparing overlap across {len(paths)} uploaded videos")
    groups,scores=rank_groups(paths,config.get('start',0))
    attempts=[]
    for number,group in enumerate(groups[:6],1):
        label=', '.join(str(i+1) for i in group)
        work=Path(folder)/f'group-{number}';work.mkdir()
        try:
            result=automatic_replay([paths[i] for i in group],config,work,
                                   lambda message:progress(f"Videos {label} · {message}"))
            report=json.loads((work/'automatic-report.json').read_text())
            report.update(uploadedVideos=len(paths),selectedVideoIndices=[i+1 for i in group],
                          selection='Overlap-ranked three-view reconstruction; other clips are not fused.',
                          previousAttempts=attempts)
            (Path(folder)/'automatic-report.json').write_text(json.dumps(report,indent=2),encoding='utf8')
            result['sourceSelection']={'uploaded':len(paths),'selected':[i+1 for i in group]}
            return result
        except ValueError as error:
            attempts.append({'videos':[i+1 for i in group],'reason':str(error)})
    raise ValueError(f"No reliable group found in {len(attempts)} attempts from {len(paths)} videos. "
                     +(attempts[-1]['reason'] if attempts else 'Add overlapping views.'))
