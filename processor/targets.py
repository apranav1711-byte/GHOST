"""Optional regeneration with reportlab, in millimetres."""
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.units import mm
from pathlib import Path

pdf = Canvas(str(Path(__file__).resolve().parents[1]/'lab/GHOST-Stereo.pdf'), pagesize=(297*mm,210*mm))
pdf.setTitle("GHOST | Camera calibration and timing")


def text(x,y,string,size=11):
    pdf.setFont("Helvetica",size)
    pdf.drawString(x*mm,y*mm,string)


def rect(x,y,w,h):
    pdf.rect(x*mm,y*mm,w*mm,h*mm,stroke=0,fill=1)


for i in range(10):
    for j in range(7):
        if (i+j)%2==0:
            rect(48.5+i*20,35+j*20,20,20)
text(48.5,190,"GHOST    /    Camera calibration",17)
text(48.5,19,"Print actual size on matte A4. Each square must measure 20 mm. Keep the sheet flat.")
text(48.5,12,"Use the full board in a separate video for each phone. Tilt slowly and keep all edges visible.",9)
pdf.showPage()
text(20,180,"GHOST    /    Timing card",21)
text(20,167,"Cut out both squares. Keep the white square fixed beside the mat, visible from both phones.")
text(20,159,"Cover it with the black square. Slide the cover away and back three times during the take.")
text(20,151,"Hold each colour for half a second. Keep fingers and shadows away from the centre of the patch.")
rect(20,59,75,75)
pdf.setDash(3,3)
pdf.rect(117*mm,59*mm,75*mm,75*mm)
pdf.setDash()
text(20,49,"Sliding cover")
text(117,49,"Stationary patch")
text(207,120,"1   Before the action",12)
text(207,103,"2   In a break midway",12)
text(207,86,"3   After the action",12)
rect(20,25,100,.25)
for x in (20,120):
    rect(x,23,.3,4)
text(20,17,"Verify 100 mm after printing",10)
pdf.save()
