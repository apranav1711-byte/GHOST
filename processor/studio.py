"""Local two-video workbench. Start from the repository root with python processor/studio.py."""
import json
from pathlib import Path
import tempfile
from threading import Lock
from contextlib import contextmanager

from fastapi import FastAPI, UploadFile, Form, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware
import uvicorn

from pipeline import ROOT, calibrate, reconstruct
from sample import demo
from surface import make_replay, export_html

app = FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
app.add_middleware(TrustedHostMiddleware,allowed_hosts=['localhost','127.0.0.1'])
busy = Lock()


@app.middleware("http")
async def local_only(request,call_next):
    if request.method=="POST" and request.headers.get("x-ghost")!="studio":
        return HTMLResponse("Use the local studio.",403)
    if int(request.headers.get('content-length','0'))>1400*1024**2:
        return HTMLResponse("Upload too large.",413)
    result=await call_next(request)
    result.headers['Cache-Control']='no-store'
    return result


def player(data):
    payload=json.dumps(data,separators=(',',':'),allow_nan=False).replace('<',r'\u003c')
    return (ROOT/'player.html').read_text(encoding='utf8').replace('__MOTION__',payload)


@contextmanager
def workspace():
    if not busy.acquire(blocking=False):
        raise HTTPException(409,"Already processing a clip. Wait for it to finish.")
    try:
        with tempfile.TemporaryDirectory(prefix="ghost-") as folder:
            yield Path(folder)
    except HTTPException:
        raise
    except (KeyError,TypeError,IndexError) as e:
        raise HTTPException(422,"Invalid profile or timing selection.") from e
    except (ValueError,RuntimeError,OSError) as e:
        raise HTTPException(422,str(e)[:280]) from e
    except Exception as e:
        raise HTTPException(422,"Cannot process these files. Check the profiles and video format.") from e
    finally:
        busy.release()


def clip(upload,path,mb):
    with path.open("wb") as dest:
        while block:=upload.file.read(1024*1024):
            if dest.tell()+len(block)>mb*1024**2:
                raise HTTPException(413,f"Keep each video below {mb} MiB.")
            dest.write(block)
    return path


@app.get("/")
def home():
    enabled=(ROOT.parent/"tmp"/"depth-small.onnx").exists()
    html=(ROOT/"studio.html").read_text(encoding="utf8")
    return HTMLResponse(html.replace("__REFINE__", "checked" if enabled else "disabled"))


@app.get("/examples/{scene}")
def example(scene:str):
    examples={"hands":"GHOST-Hands-Three.html","hands-two":"GHOST-Hands-Two.html","three":"GHOST-Three.html","two":"GHOST-Two.html","packing":"GHOST-Packing.html","kitchen":"GHOST-Kitchen.html"}
    if scene not in examples:
        raise HTTPException(404)
    path=ROOT.parent/"output"/examples[scene]
    if not path.is_file():
        raise HTTPException(404,"Example unavailable on this computer.")
    return FileResponse(path)


@app.get("/demo")
def preview():
    path=ROOT.parent/"output"/"GHOST-Electronics.html"
    if path.exists():
        return FileResponse(path)
    return HTMLResponse("The electronics demo has not been generated locally. Open Studio to process your own recordings.",404)


@app.get("/skeleton")
def skeleton():
    return HTMLResponse(player(demo()))


@app.get("/kit/{name}")
def kit(name:str):
    if name not in ("Stereo","Print-Kit"):
        raise HTTPException(404)
    return FileResponse(ROOT.parent/"lab"/f"GHOST-{name}.pdf")


@app.post("/calibrate")
def measure(video:UploadFile):
    with workspace() as folder:
        return calibrate(clip(video,folder/"board.mp4",400))


@app.post("/check")
def preflight(video:UploadFile,details:str=Form("{}")):
    from preflight import check
    with workspace() as folder:
        if len(details)>16384:
            raise HTTPException(422,"Invalid profile size.")
        config=json.loads(details)
        return check(clip(video,folder/"check.mp4",440),config.get("profile"),config.get("patch"))


@app.post("/process")
def process(a:UploadFile,b:UploadFile,details:str=Form()):
    with workspace() as folder:
        if len(details)>16384:
            raise HTTPException(422,"Invalid profile size.")
        config=json.loads(details)
        if len(config)!=2:
            raise HTTPException(422,"Both views are required.")
        files=[clip(a,folder/"a.mp4",100),clip(b,folder/"b.mp4",100)]
        result=reconstruct(files,[item["profile"] for item in config],config)
        return HTMLResponse(player(result))


@app.post("/video")
def process_video(a:UploadFile,b:UploadFile,details:str=Form(),c:UploadFile | None=None):
    with workspace() as folder:
        if len(details)>16384:
            raise HTTPException(422,"Invalid profile size.")
        config=json.loads(details)
        if not isinstance(config,dict) or len(config.get("views",[]))!=(3 if c else 2):
            raise HTTPException(422,"Provide both camera views.")
        files=[clip(a,folder/"a.mp4",440),clip(b,folder/"b.mp4",440)]
        if c is not None:
            from multiview import phone_replay
            files.append(clip(c,folder/"c.mp4",440))
            return HTMLResponse(export_html(phone_replay(files,config["views"],
                float(config["start"]),float(config["duration"]),int(config.get("fps",24)))))
        result=make_replay(files,config["views"],config.get("aligned") is True,
                           float(config["start"]),float(config["duration"]),fps=int(config.get("fps",12)),
                           refine=config.get("refine") is True)
        return HTMLResponse(export_html(result))


if __name__=="__main__":
    uvicorn.run(app,host="127.0.0.1",port=8173)
