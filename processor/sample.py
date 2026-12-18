"""Illustrative motion for the player, deliberately independent from camera import."""
from math import sin, pi
from pipeline import BONES


def movement(t):
    # Three slow placements. Finger approaches the edge of each tile from below.
    starts = [[55,59,0],[242,59,0],[148.5,59,0]]
    ends = [[108.5,116,0],[188.5,116,180],[148.5,162,0]]
    i = min(2,int(t/3))
    f = t/3-i
    amount = max(0,min(1,(f-.25)*2))
    amount = amount*amount*(3-2*amount)
    pose = [s+amount*(e-s) for s,e in zip(starts[i],ends[i])]
    pieces = {k+10:[*p,"demo"] for k,p in enumerate(ends[:i]+[pose]+starts[i+1:])}
    x,y,_ = pose
    if t<.45 or f>.92:
        return [None]*21,pieces
    lift = 64*max(0,1-min(f,.92-f)/.17)
    arch = sin(amount*pi)*7
    hand = [[16,-140,34],[-11,-110,30],[-30,-90,22],[-42,-70,17],[-49,-58,11],
            [0,-66,29],[0,-35,23],[0,-16,10],[0,0,2],
            [21,-65,32],[23,-31,32],[25,-11,20],[26,4,12],
            [42,-70,30],[46,-39,31],[47,-20,21],[48,-6,13],
            [60,-81,24],[68,-58,25],[71,-44,18],[72,-33,13]]
    return [[u+x,v+y-18,w+lift+arch*min(1,-v/50)] for u,v,w in hand],pieces


def demo():
    frames = []
    for i in range(270):
        hand,pieces = movement(i/30)
        frames.append(dict(ms=round(i*1000/30),j=hand,p=pieces))
    return dict(format="ghost-stereo-preview-1",source="Synthetic demo",bones=BONES,
                frames=frames,quality={})
