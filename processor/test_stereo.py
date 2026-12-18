"""End-to-end tests with compressed video, known geometry and injected keypoints."""
import sys
from pathlib import Path

import pytest
from geometry import Camera, timing, triangulate, BOARD
from pipeline import reconstruct, calibrate, cv2, np, av
from sample import movement

K = np.array([[1210.,0.,640.],[0.,1210.,360.],[0.,0.,1.]])
PROFILE = dict(K=K.tolist(),dist=[0.]*5,size=[1280,720])
DICT = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)


def camera(angle):
    r = np.deg2rad(angle)
    R = np.array([[1.,0.,0.],[0.,-np.cos(r),-np.sin(r)],[0.,np.sin(r),-np.cos(r)]])
    return Camera(K,np.zeros(5),R,np.array([0,0,520])-R@np.array([148.5,105,0]),1280)


def stamp(image, pixels, texture):
    size = texture.shape
    H = cv2.getPerspectiveTransform(np.float32([[0,0],[size[1],0],[size[1],size[0]],[0,size[0]]]),
                                    np.float32(pixels))
    cv2.warpPerspective(texture,H,(1280,720),dst=image,borderMode=cv2.BORDER_TRANSPARENT)


def make_clip(path,cam,offset,photo=None):
    base = np.full((720,1280,3),245,np.uint8)
    for i,p in enumerate(BOARD.reshape(4,4,3)):
        tag = cv2.aruco.generateImageMarker(DICT,i,120)
        stamp(base,cam.project(p),cv2.cvtColor(tag,cv2.COLOR_GRAY2BGR))
    for i,(x,y) in enumerate([(55,59),(242,59),(148.5,59)]):
        tag = cv2.aruco.generateImageMarker(DICT,10+i,120)
        pts = np.array([[x-12,y+12,0],[x+12,y+12,0],[x+12,y-12,0],[x-12,y-12,0]])
        stamp(base,cam.project(pts),cv2.cvtColor(tag,cv2.COLOR_GRAY2BGR))
    with av.open(str(path),'w') as output:
        stream = output.add_stream("libx264",rate=30)
        stream.width,stream.height,stream.pix_fmt=1280,720,"yuv420p"
        stream.options={"preset":"ultrafast","crf":"14"}
        for i in range(85+offset):
            n = i-offset
            image=base.copy()
            image[18:70,18:70] = 240 if n in (*range(5,13),*range(35,43),*range(70,78)) else 0
            if photo is not None:
                z=25+20*np.sin(n/10)
                stamp(image,cam.project(np.array([[62,156,z],[230,156,z],[230,64,z],[62,64,z]])),photo)
            for pkt in stream.encode(av.VideoFrame.from_ndarray(image,format="bgr24")):
                output.mux(pkt)
        for pkt in stream.encode():
            output.mux(pkt)


def test_checkerboard(tmp_path):
    path = tmp_path/"check.mp4"
    rng = np.random.default_rng(40)
    board = (np.indices((7,10)).sum(0)%2*255).astype('uint8')
    board = cv2.resize(board,(1000,700),interpolation=cv2.INTER_NEAREST)
    corners = np.float64([[-100,-70,0],[100,-70,0],[100,70,0],[-100,70,0]])
    with av.open(str(path),'w') as out:
        stream = out.add_stream("libx264",rate=2)
        stream.width,stream.height,stream.pix_fmt=1280,720,"yuv420p"
        for _ in range(45):
            pose = rng.uniform(-.45,.45,3)
            shift = rng.uniform([-90,-30,540],[90,30,660])
            pixels = cv2.projectPoints(corners,pose,shift,K,np.zeros(5))[0]
            img = np.full((720,1280),255,np.uint8)
            stamp(img,pixels,board)
            for pkt in stream.encode(av.VideoFrame.from_ndarray(img,format='gray')):
                out.mux(pkt)
        for pkt in stream.encode():
            out.mux(pkt)
    profile = calibrate(path)
    assert abs(profile['K'][0][0] - 1210)<25
    assert profile['rms']<1


def test_timing():
    assert timing([1,5,10],[1.5,5.5,10.5])==pytest.approx((1,.5,0))
    with pytest.raises(ValueError):
        timing([1,5,10],[1,5.15,10])
    with pytest.raises(ValueError):
        timing([1,5,10],[1,5,11])


def test_geometry():
    a,b = camera(-5),camera(34)
    xyz = np.array([[x,110,z] for x in (60,148,240) for z in (0,40,80)])
    p,q = a.project(xyz),b.project(xyz)
    measured,valid,_ = triangulate(a,b,p,q)
    assert valid.all() and np.allclose(measured,xyz)
    assert not triangulate(a,a,p,p)[1].any()
    assert not triangulate(a,b,p,q+[40,0])[1].any()


def test_video(tmp_path):
    setups = [(camera(-5),0),(camera(34),6)]
    paths = [tmp_path/'a.mp4',tmp_path/'b.mp4']
    for path,(cam,offset) in zip(paths,setups):
        make_clip(path,cam,offset)

    class Detector:
        def __init__(self):
            self.cam,self.offset = setups.pop(0)

        def __call__(self,t,frame):
            points,_ = movement(t-self.offset/30)
            if not points[0] or 1.18<t-self.offset/30<1.22:
                return None
            return self.cam.project(np.array(points))
        def close(self):
            pass

    result = reconstruct(paths,[PROFILE]*2,[dict(patch=[.034,.06])]*2,Detector)
    errors = []
    for record in result['frames']:
        joint=record['j'][8]
        if abs(record["ms"]-1033)<4:
            assert joint is None
        if joint:
            true=movement(record["ms"]/1000+5/30)[0][8]
            errors.append(abs(joint[2]-true[2]))
    print("Injected joint frames",len(errors),"median height error mm",np.median(errors))
    assert len(errors)>45 and np.median(errors)<3
    assert result["frames"][0]["p"][10][:2]==pytest.approx([55,59],abs=1)


if __name__=="__main__":
    from studio import player
    photo=cv2.imread(sys.argv[1])[285:475,180:510]
    paths=[Path("tmp/view-a.mp4"),Path("tmp/view-b.mp4")]
    for p,angle,offset in zip(paths,(-10,12),(0,6)):
        make_clip(p,camera(angle),offset,photo)
    result=reconstruct(paths,[PROFILE]*2,[dict(patch=[.034,.06])]*2)
    result["source"]="Synthetic stereo test · projected hand photograph"
    Path("output").mkdir(exist_ok=True)
    Path("output/GHOST-Stereo-Test.html").write_text(player(result),encoding="utf8")
    print(result['quality'])
