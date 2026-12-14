import math, os, sys, subprocess, wave, functools
from math import sin, cos, pi
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
P=Path('tmp/media')
P.mkdir(parents=True,exist_ok=True)
navy='#0B1526';ink='#0E2034';mint='#C6FC72';blue='#69DFF9';white='#F5FAF8';gray='#B6C8DA';red='#FF886D'
W,H=1920,1080
fps=24
D=48
@functools.lru_cache(None)
def font(sz,b):
 return ImageFont.truetype('C:/Windows/Fonts/'+dict(b='segoeuib',r='segoeui',x='segoeuiz',m='consolab')[b]+'.ttf',sz)
def text(x,y,s,sz=35,col=white,b='b',a='lm'):
 d.text((x,y),s,font=font(sz,b),fill=col,anchor=a)
def line(p,c,w=3):d.line(p,fill=c,width=w,joint='curve')
def dot(pt,r,c):d.ellipse((pt[0]-r,pt[1]-r,pt[0]+r,pt[1]+r),c)
def ease(v):
 v=max(0,min(1,v));return v*v*(3-2*v)
def tween(t,a,b):return ease((t-a)/(b-a))
def mix(a,b,t):return a*(1-t)+b*t
def screen(x,y,z=0):
 u=x*cos(angle)-y*sin(angle);v=x*sin(angle)+y*cos(angle)
 r=scale*1850/(1850-v*sin(tilt)-z*cos(tilt))
 return (int(cx+u*r),int(cy+(v*cos(tilt)-z*sin(tilt))*r))
def poly(x,y,z,w,h,a=0):
 return [screen(x+u*cos(a)-v*sin(a),y+v*cos(a)+u*sin(a),z) for u,v in [(-w,-h),(w,-h),(w,h),(-w,h)]]
def solid(x,y,w,h,z,thick,top,edge,a=0):
 b=poly(x,y,z,w,h,a);p=poly(x,y,z+thick,w,h,a)
 for i in range(4):d.polygon([p[i-1],b[i-1],b[i],p[i]],edge)
 d.polygon(p,top)
def tag(x,y,n):
 d.polygon(poly(x,y,1,28,28),white)
 d.polygon(poly(x,y,1.1,23,23),ink)
 for i in range(4):
  for j in range(4):
   if (0x9b34+n*8473) >> (i*4+j)&1:d.polygon(poly(x+7.6*(i-1.5),y+7.6*(j-1.5),1.2,3.9,3.9),white)
def piece(x,y,k,rot=0,z=2,ghost=False):
 a=rot
 w=[49,49,154][k];col=[blue,mint,'#FFCA85'][k]
 if ghost:
  p=poly(x,y,z+6,w,49,a);line(p+[p[0]],col,5);return
 d.polygon(poly(x+3,y+6,z,w+2,51,a),'#0D1B2A')
 solid(x,y,w,49,z,8,col,['#29829C','#709D39','#B37534'][k],a)
 def v(u,v):return screen(x+u*cos(a)-v*sin(a),y+v*cos(a)+u*sin(a),z+11)
 d.polygon([v(-14,-29),v(0,-42),v(14,-29)],navy)
 if k==0:
  line([v(-17,23),v(0,-17),v(17,23)],navy,7);line([v(-9,8),v(9,8)],navy,6)
 elif k==1:
  line([v(-13,23),v(-13,-17),v(6,-17),v(15,-12),v(15,-3),v(5,2),v(-13,2),v(6,2),v(17,8),v(17,17),v(7,23),v(-13,23)],navy,6)
 else:
  for i in (-108,-83,83,108):line([v(i,-23),v(i,23)],navy,5)
def hand(x,y,press,t):
 # 21 joints in a bent pointing pose, fingertip fixed to the moving tile
 pts=[(9,226,71),(-48,193,54),(-85,163,37),(-108,139,22),(-130,123,14),(-19,116,55),(-8,62,47),(-2,28,30),(0,0,14),(23,111,69),(39,68,83),(48,57,55),(48,76,31),(60,122,66),(79,90,79),(84,84,54),(79,103,31),(88,143,55),(113,119,65),(115,111,43),(108,129,24)]
 r=.78;turn=-.14+.16*sin(t*1.8)
 def get(q):
  a,b,z=q
  return screen(x+r*(a*cos(turn)-b*sin(turn)),y+r*(a*sin(turn)+b*cos(turn)),z+press)
 vs=[get(q) for q in pts]
 paths=[[0,1,2,3,4],[0,5,6,7,8],[5,9,10,11,12],[9,13,14,15,16],[13,17,18,19,20],[17,0]]
 for w,col in [(12,'#18394E'),(5,white)]:
  for path in paths:line([vs[i] for i in path],col,w)
 for i,q in enumerate(vs):dot(q,9,ink);dot(q,6,mint if i in [4,8,12,16,20] else white)
 x,y=vs[8];rr=20+4*sin(5*t);d.ellipse((x-rr,y-rr,x+rr,y+rr),outline=white,width=3)
def backdrop():
 y,x=np.mgrid[:270,:480];glow=np.exp(-((x-345)**2+(y-110)**2)/16500)
 img=Image.fromarray((np.array([10,17,32])+glow[:,:,None]*np.array([12,30,38])).astype('uint8')).resize((W,H))
 dd=ImageDraw.Draw(img)
 for i in range(45):
  for j in range(19):
   if i>15:dd.ellipse((42*i,42*j+168,42*i+2,42*j+170),'#2B4657')
 return img
bg=backdrop()
scenes=[
(0,'GHOST',['Whose','left?'],'The instructor says “put A on the left.” Across the bench, you see the opposite.','TWO VIEWPOINTS'),
(5,'01   /   TEACH',['Show it','once.'],'An instructor moves A. On-device AI follows the hand while the camera reads the marked parts.','INSTRUCTOR VIEW'),
(11,'02   /   SAVE',['Send the','motion.'],'The lesson carries timed hand points and part positions. Workshop video stays out of the file.','LOCAL LESSON FILE'),
(16,'03   /   REPLAY',['Change','the view.'],'Four printed corners align the lesson to a second desk. Watch A travel to the other side of the screen.','LEARNER VIEW'),
(22,'04   /   PRACTISE',['Follow the','ghost.'],'The recorded hand shows the move on your own mat. Pause it. Replay it. Then try it yourself.','OFFLINE REPLAY'),
(28,'05   /   CHECK',['Right spot.','Wrong turn.'],'The camera checks identity, position and angle. A hidden marker pauses the check.','TURN A BY 180°'),
(34,'06   /   CORRECT',['Turn it.','Check again.'],'The learner fixes A. Only a stable match unlocks the next step.','CHECKING A'),
(39,'07   /   FIELD TEST',['Did it','help?'],'We’ll compare GHOST with a video lesson. Count wrong placements, requests for help and time to finish.','THREE-PIECE TRIAL'),
(45,'THREESIX',['GHOST'],'Record a skill once. Replay it on another workbench.','PRODUCTIVITY')]
def frame(t):
 global d,angle,cx,cy,scale,tilt
 img=bg.copy();d=ImageDraw.Draw(img)
 idx=max(i for i,v in enumerate(scenes) if t>=v[0])
 start,title,heading,body,caption=scenes[idx];s=t-start
 cx=1300;cy=493;tilt=.50+.07*sin(t*.9)
 angle=-.23+.055*sin(t*1.4)+pi*(tween(t,1.4,4.4)-tween(t,5,6.5)+tween(t,16.6,20.7)-tween(t,40,44.7))
 scale=1.10+.026*sin(.95*t)-.285*abs(sin(angle))
 if idx==5:scale+=.04*tween(t,28,29)
 if idx==6:scale+=.04*(1-tween(t,34,35.5))
 for j in [0,1]:
  solid(0,0,370,247,-15+j*10,10,'#1F374C' if j else '#0E1B31','#101C2C')
 for u in range(-300,301,50):line([screen(u,-213),screen(u,213)],'#2D495C',2)
 for v in range(-200,201,50):line([screen(-334,v),screen(334,v)],'#2D495C',2)
 for k,(u,v) in enumerate([(-320,-197),(320,-197),(320,197),(-320,197)]):tag(u,v,k)
 a=tween(t,6.6,9.1)-tween(t,20.9,21.9)+tween(t,26.6,28.7)
 b=tween(t,38.9,40.9);r=tween(t,41.1,43.2)
 a+=1-tween(t,4.35,5.3)
 x=mix(-225,-102,a);y=mix(131,-15,a)
 if t<28.8:
  piece(-102,-15,0,ghost=True)
  for j in range(14):
   q=j/14;dot(screen(mix(-225,-102,q),mix(131,-15,q),5),3,blue)
 piece(225-123*b,131-146*b,1);piece(0,131-260*r,2)
 turn=pi*(tween(t,26.2,27.9)-tween(t,34.4,36.2))
 piece(x,y,0,turn)
 if 6<t<10.9 or 22.1<t<26.65 or t>45:
  e=tween(t,22.7,25.2) if idx==4 else a
  xx=mix(-225,-102,e);yy=mix(131,-15,e)
  if idx==4:piece(xx,yy,0,ghost=True)
  hand(xx,yy+15,8+24*sin(e*pi),t)
 if 11<t<16:
  for j in range(4):
   k=-225+(j+.5)*123/4;v=131-(j+.5)*146/4
   if s>j*.35:dot(screen(k,v,12),7,white)
 if 28.8<t<36.4:
  phi=.5*sin(t*4)
  arc=[screen(x+80*cos(i*pi/32+phi),y+80*sin(i*pi/32+phi),22) for i in range(47)]
  line(arc,red,8)
  ex,ey=arc[-1];dx,dy=arc[-3];a0=math.atan2(ey-dy,ex-dx)
  d.polygon([(ex+16*cos(a0),ey+16*sin(a0)),(ex+14*sin(a0),ey-14*cos(a0)),(ex-14*sin(a0),ey+14*cos(a0))],red)
 if 36.6<t<39:
  caption='A VERIFIED   /   NEXT STEP'
  center=screen(-102,-15,32);xx,yy=center
  dot(center,44,mint);line([(xx-21,yy),(xx-6,yy+15),(xx+21,yy-14)],ink,9)
 line([(88,139),(1832,139)],'#33445B',2)
 text(85,82,'GHOST',50,white,'x')
 text(325,84,'THREESIX    /    PRODUCTIVITY',24,gray,'m')
 text(1831,84,'ROUND 1    /    CONCEPT ANIMATION',25,mint,'m','rm')
 ty=300+int(24*(1-tween(s,0,.45)))
 text(90,ty-60,title,31,mint,'m')
 for j,h in enumerate(heading):text(82,ty+61+j*119,h,111 if idx!=8 else 162,white if j==0 else (red if idx==5 else mint),'x')
 y0=ty+282 if len(heading)==2 else ty+217
 current=''
 for w in body.split()+[' ']:
  if d.textlength(current+' '+w,font=font(40,'r'))>626 or w==' ':
   text(90,y0,current,40,gray,'r');current='';y0+=56
  current=(current+' '+w).strip()
 text(1320,923,caption,29,red if idx==5 else mint,'m','mm')
 line([(90,995),(1828,995)],'#30435C',5);line([(90,995),(90+1738*t/D,995)],mint,5)
 return img
def music():
 sr=44100;music=np.zeros((D*sr,2))
 rng=np.random.default_rng(7)
 def hit(at,dur,mid,vol,pan=0,typ=0):
  start=int(at*sr);n=min(len(music)-start,int(sr*dur))
  if n<1:return
  x=np.arange(n)/sr;f=440*2**((mid-69)/12)
  if typ==1:sample=np.sin(2*pi*(48*x+2.5*(1-np.exp(-35*x))))*np.exp(-14*x)
  elif typ==2:sample=rng.normal(0,.3,n)*np.exp(-55*x)
  else:
   sample=(np.sin(2*pi*f*x)+.25*np.sin(4.001*pi*f*x)+.09*np.sin(6*pi*f*x))*np.exp(-4.3*x/dur)*np.minimum(x/.015,1)
  sample*=vol*np.minimum((n-np.arange(n))/.02/sr,1)
  music[start:start+n]+=sample[:,None]*np.array([1-pan,1+pan])
 for b in range(24):
  notes=[[50,57,60,64,67],[46,53,57,62,65],[41,48,55,60,64],[48,55,58,62,67]][b%4]
  at=b*2
  for i in range(4):hit(at,3.7,notes[i],.069,(i-1.5)*.2)
  for j in (0,3,5,7):
   if at>=44:break
   hit(at+j*.25,1.3,notes[(j+b)%4+1]+12,.065,-.22 if j==3 else .2)
  if 4<=at<44:
   for v in [0,1.25]:hit(at+v,.35,0,.17,0,1)
   for v in [.25,.75,1,1.75]:hit(at+v,.09,0,.037,.2,2)
 for at in (5,11,16,22,28,34,36.6,39,45):
  for j,m in enumerate(([74,69] if at==28 else [74,81,86])):hit(at+j*.11,1.45,m,.095)
 music[-2*sr:]*=np.linspace(1,0,2*sr)[:,None]
 music*=.79/np.max(np.abs(music))
 with wave.open(str(P/'sound.wav'),'w') as f:
  f.setparams((2,2,sr,0,'NONE','NONE'));f.writeframes((music*32765).astype('<i2').tobytes())
if __name__=='__main__':
 samples=[1,8.5,14,18.4,21,24.8,31,37.5,43.7,46]
 if 'test' in sys.argv:
  out=Image.new('RGB',(1000,1410))
  for i,t in enumerate(samples):
   im=frame(t);out.paste(im.resize((500,281)),(i%2*500,i//2*282))
   im.save(P/f's{t}.png')
  out.save(P/'proof.jpg',quality=94)
 else:
  music()
  proc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','24','-i','-','-i',str(P/'sound.wav'),'-c:v','libx264','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-threads','5','-c:a','aac','-b:a','160k','-movflags','+faststart','submission/GHOST-Concept.mp4'],stdin=subprocess.PIPE)
  for i in range(fps*D):proc.stdin.write(frame(i/fps).tobytes())
  proc.stdin.close();sys.exit(proc.wait())
