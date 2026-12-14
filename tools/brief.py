from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor as C
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit,ImageReader
from PIL import Image
from pathlib import Path
from pypdf import PdfReader
import subprocess
for n,s in [('r',''),('b','b'),('x','z'),('m','')]:fm.registerFont(TTFont(n,'C:/Windows/Fonts/'+('segoeui'+s if n!='m' else 'consolab')+'.ttf'))
navy='#0B1526';lime='#C6FC72';aqua='#69DFF9';white='#FAFCF9';teal='#07625E';gray='#B6C8DA';dark='#41556A'
f='submission/GHOST-ThreeSix.pdf'
c=Canvas(f,pagesize=(600,840));c.setAuthor('Team ThreeSix');c.setTitle('GHOST | Hands-on training from the learner’s viewpoint')
def box(x,y,w,h,col):
 c.setFillColor(C(col));c.rect(x,840-y-h,w,h,fill=1,stroke=0)
def t(x,y,s,size=13,col=navy,face='r'):
 assert x+fm.stringWidth(s,face,size)<580,s
 c.setFillColor(C(col));c.setFont(face,size);c.drawString(x,840-y,s)
def p(y,s,x=38,w=520,z=13,h=18,col=navy):
 for row in simpleSplit(s,'r',z,w):t(x,y,row,z,col);y+=h
 return y
def page(n,size):
 box(0,0,600,840,white);box(0,0,600,size,navy)
 t(38,36,'THREESIX   /   PRODUCTIVITY',11,lime,'m');t(419,36,'ROUND 1    /    0'+str(n)+' OF 02',10,white,'m')
 box(38,50,524,1,'#374B60')
 box(38,790,524,1,'#C5D4D2');t(38,813,'GHOST    /    PROJECT PROPOSAL',10,teal,'m');t(405,813,'VISUALS ARE ILLUSTRATIONS',10,dark,'m')
def fig(n,x,y,w):
 im=Image.open('tmp/media/s'+str(n)+'.png').crop((765,144,1909,880));c.drawImage(ImageReader(im),x,840-y-w*736/1144,w,w*736/1144)
page(1,412)
t(34,129,'GHOST',81,white,'x')
t(39,164,'Replay a hands-on lesson from your side of the bench.',18,white,'b')
for j,(n,text) in enumerate([(8.5,'01   INSTRUCTOR    /    A ON THE LEFT'),(24.8,'02   TRAINEE    /    A ON THE RIGHT')]):
 x=38+268*j;fig(n,x,189,256);t(x,380,text,10,lime,'m')
t(38,458,'“Put A on the left.” Whose left?',26,navy,'b')
p(490,'At a vocational training bench, a trainee can copy the instructor’s movement exactly and still turn a part the wrong way. A replay shows the original angle again. The instructor has to step in and explain the same move from the other side.')
t(38,582,'A lesson that moves with the learner',20,teal,'b')
p(611,'GHOST will place a moving outline of the instructor’s hand over the learner’s own mat. The trainee can pause it, move around the bench and try the step. The phone will check the actual part before the lesson advances.')
box(38,681,524,84,lime)
t(54,705,'THE PRODUCTIVITY TEST',11,navy,'m')
p(728,'Can one instructor teach more benches without repeatedly stopping to correct the same placement?',54,488,13,18)
c.showPage()
page(2,338)
t(36,102,'Right spot. Wrong turn.',34,white,'x')
for j,(n,text) in enumerate([(31,'01   A FACES THE WRONG WAY'),(37.5,'02   CORRECTED AND HELD STEADY')]):
 x=38+268*j;fig(n,x,121,256);t(x,308,text,10,lime,'m')
t(38,382,'What the two phones will do',23,navy,'b')
y=417
for label,body in [('RECORD','On phone A, on-device AI tracks 21 hand points as the instructor moves a part. The instructor confirms each step. A lesson file stores timed points and part positions without the workshop video.'),('REPLAY','Four printed markers align the recording to a second mat. Phone B redraws the hand from its own viewpoint. After transfer, the trainee can practise offline.'),('CHECK','A marker on each part reveals its identity, position and angle. A reversed part gets a turn arrow. If a marker disappears, the phone waits for a clear view.')]:
 t(38,y,label,12,teal,'m');y=p(y,body,126,436,12.6,17.2)+23
print('flow',y)
t(38,640,'The judge sets the order',20,teal,'b')
p(669,'We’ll build a flat, three-piece bridge layout. A judge will choose the first support. We’ll record that choice, replay the move from the opposite side and deliberately turn the piece backwards.',z=12.5,h=17)
p(736,'For a small pilot, learners will try matched layouts with GHOST and a video, alternating which comes first. We’ll count wrong placements, calls for help and time to finish.',z=12.5,h=17)
c.showPage();c.save()
assert len(PdfReader(f).pages)==2
subprocess.run(['pdftoppm','-scale-to','720','-png',f,'tmp/media/doc'],check=True)
im=Image.new('RGB',(1034,720))
for i in range(2):im.paste(Image.open(f'tmp/media/doc-{i+1}.png'),(i*519,0))
im.save('tmp/media/doc.png')

