"""Generate the GHOST bench kit at true size and verify the printed codes."""
from pathlib import Path

import cv2
import numpy as np
import pymupdf
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas

out = Path("lab")
out.mkdir(exist_ok=True)
dest = out / "GHOST-Print-Kit.pdf"
pdf = Canvas(str(dest), pagesize=(297*mm, 210*mm))
pdf.setTitle("GHOST | Bench kit v1")
pdf.setAuthor("Team ThreeSix")
dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
ink = "#0B1526"
anchors = [(22,22),(275,22),(275,188),(22,188)]
parts = [(55,151,36,"A"),(242,151,36,"B"),(148.5,151,116,"Deck")]


def rect(x, y, w, h, fill, stroke=0):
    pdf.setFillColor(HexColor(fill))
    pdf.rect(x*mm, (210-y-h)*mm, w*mm, h*mm, fill=1, stroke=stroke)


def label(x, y, value, size=10):
    pdf.setFillColor(HexColor(ink))
    pdf.setFont("Helvetica-Bold", size)
    pdf.drawCentredString(x*mm, (210-y)*mm, value)


def marker(x, y, side, code):
    cells = cv2.aruco.generateImageMarker(dictionary, code, 6)
    rect(x-side/2, y-side/2, side, side, "#000000")
    for row,col in np.argwhere(cells == 255):
        rect(x+(col-3)*side/6, y+(row-3)*side/6, side/6, side/6, "#FFFFFF")


def ruler():
    rect(98.5,189,100,0.25,ink)
    for x in (98.5,198.5):
        rect(x-0.12,187,0.24,4,ink)
    label(148.5,196,"100 mm   /   Print A4 landscape at actual size",9)


def mat(test=False):
    for code,(x,y) in enumerate(anchors):
        marker(x,y,26,code)
    label(148.5,17,"GHOST   /   " + ("ALIGNMENT CHECK" if test else "TEACH + LEARN"),15)
    if test:
        for x in (65,148.5,232):
            for y in (53,105,157):
                rect(x-5,y-0.1,10,0.2,ink)
                rect(x-0.1,y-5,0.2,10,ink)
    else:
        pdf.setLineWidth(0.55)
        pdf.setStrokeColor(HexColor("#70889C"))
        for x,y,w,name in parts:
            rect(x-w/2,y-18,w,36,"#F1F4F7",1)
            label(x,y+1,name,13)
        label(148.5,181,"Place the three pieces in the matching docks. Keep all four corners visible.",9)
    ruler()


def tiles():
    for i,(x,y,w,name) in enumerate(parts):
        pdf.setStrokeColor(HexColor(ink))
        pdf.setLineWidth(0.5)
        rect(x-w/2,y-18,w,36,["#69DFF9","#C6FC72","#FFCA85"][i],1)
        rect(x-16,y-16,32,32,"#FFFFFF")
        marker(x,y,24,10+i)
        label(x,y+17.7,name,5)
        rect(x-3,y-17.6,6,1,ink)

mat()
pdf.showPage()
label(148.5,25,"GHOST   /   CUT OUT THESE THREE PARTS",16)
label(148.5,49,"1   Print the first two sheets twice, once for each desk. Check the ruler before cutting.")
label(148.5,62,"2   Cut the outer rectangles on this page only. Keep the coloured borders and white margins.")
label(148.5,75,"3   Start with the short black bar on each part pointing toward the title of the mat.")
label(148.5,88,"4   Use the third page separately to check alignment at the nine crosses.")
tiles()
ruler()
pdf.showPage()
mat(test=True)
pdf.showPage()
pdf.save()

with pymupdf.open(dest) as doc:
    detector = cv2.aruco.ArucoDetector(dictionary)
    pages = []
    for i,page in enumerate(doc):
        pix = page.get_pixmap(matrix=pymupdf.Matrix(2,2), colorspace=pymupdf.csGRAY)
        a = np.frombuffer(pix.samples,np.uint8).reshape(pix.height,pix.width)
        pages.append(a)
        boxes,ids,_ = detector.detectMarkers(a)
        expected = {10,11,12} if i == 1 else {0,1,2,3}
        assert ids is not None and set(ids.flatten()) == expected
        for box,code in zip(boxes,ids.flatten()):
            xy = box.mean(axis=1).flatten() / (2*mm)
            want = parts[code-10][:2] if i == 1 else anchors[code]
            assert np.linalg.norm(xy-want) < 0.5, (xy,want)
    assembled = pages[0].copy()
    for x,y,w,_ in parts:
        ix = slice(round((x-w/2)*mm*2), round((x+w/2)*mm*2))
        iy = slice(round((y-18)*mm*2), round((y+18)*mm*2))
        assembled[iy,ix] = pages[1][iy,ix]
    for r in range(4):
        boxes,ids,_ = detector.detectMarkers(np.ascontiguousarray(np.rot90(assembled,r)))
        assert ids is not None and sorted(ids.flatten()) == [0,1,2,3,10,11,12]
    fixture = Path('app/src/androidTest/assets')
    fixture.mkdir(parents=True,exist_ok=True)
    assert cv2.imwrite(str(fixture/'bench.png'),cv2.resize(assembled,(960,679)))
print('Three sheets checked. Seven unique markers detected at all four rotations.')
