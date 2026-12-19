"""Shared Wi-Fi lesson library. Run python processor/lesson_server.py."""
import argparse
import json
import re
import os
import sqlite3
import uuid
import math
import tempfile
import shutil
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path

from fastapi import FastAPI, Form, File, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
import uvicorn

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get("GHOST_LIBRARY_DIR", str(ROOT / "captures" / "library")))
DATA.mkdir(parents=True, exist_ok=True)
DB = DATA / "lessons.sqlite3"
pool = ThreadPoolExecutor(max_workers=1)
app = FastAPI(title="Ghost Wi-Fi library", docs_url=None, redoc_url=None)
app.add_middleware(CORSMiddleware, allow_origins=[
    "https://appassets.androidplatform.net", "http://127.0.0.1:4173",
    "http://localhost:4173"], allow_methods=["GET", "POST", "PUT"],
    allow_headers=["Authorization", "Content-Type"])


@contextmanager
def connect():
    connection = sqlite3.connect(DB, timeout=20)
    connection.row_factory = sqlite3.Row
    try:
        with connection:
            yield connection
    finally:
        connection.close()


with connect() as db:
    db.executescript("""
        CREATE TABLE IF NOT EXISTS creators (
            token TEXT PRIMARY KEY, name TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS lessons (
            id TEXT PRIMARY KEY, owner TEXT NOT NULL, title TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '', youtube TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL, error TEXT NOT NULL DEFAULT '',
            replay TEXT NOT NULL DEFAULT '', category TEXT NOT NULL DEFAULT 'Other',
            created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
        UPDATE lessons SET status='failed',
            error='The laptop restarted during processing. Upload the clips again.'
            WHERE status IN ('processing','queued','uploading');
    """)
    columns = {row[1] for row in db.execute("PRAGMA table_info(lessons)")}
    if "stage" not in columns:
        db.execute("ALTER TABLE lessons ADD COLUMN stage TEXT NOT NULL DEFAULT ''")


def creator(authorization):
    token = (authorization or "").removeprefix("Bearer ")
    with connect() as db:
        result = db.execute("SELECT * FROM creators WHERE token=?", (token,)).fetchone()
    if not result:
        raise HTTPException(401, "Set up your professional profile on this server.")
    return dict(result)


def get_lesson(key, authorization=None):
    with connect() as db:
        row = db.execute(
            "SELECT lessons.*, creators.name AS author FROM lessons JOIN creators "
            "ON creators.token=lessons.owner WHERE lessons.id=?", (key,)).fetchone()
    if not row:
        raise HTTPException(404, "This lesson could not be found.")
    result = dict(row)
    token = (authorization or "").removeprefix("Bearer ")
    if result["status"] != "published" and result["owner"] != token:
        raise HTTPException(404, "This lesson has not been published.")
    return result


def visible(row):
    return {key: value for key, value in row.items() if key not in ("owner", "replay")}


def youtube_url(value):
    value = value.strip()
    if not value:
        return ""
    match = re.fullmatch(
        r"https://(?:www\.)?(?:youtube\.com/watch\?v=|youtu\.be/)([A-Za-z0-9_-]{11})(?:[?&][^\s]*)?",
        value)
    if not match:
        raise HTTPException(422, "Enter a YouTube watch or youtu.be link.")
    return "https://www.youtube.com/watch?v=" + match[1]


@app.get("/api/health")
def health():
    import importlib.util
    return {"name": "Ghost Studio", "version": 2,
            "automaticAvailable": importlib.util.find_spec("pycolmap") is not None,
            "depthModelAvailable": (ROOT / "tmp/depth-small.onnx").exists()}


@app.post("/api/profile")
def profile(name: str = Form()):
    name = name.strip()
    if not 2 <= len(name) <= 60:
        raise HTTPException(422, "Use a name between 2 and 60 characters.")
    token = uuid.uuid4().hex + uuid.uuid4().hex
    with connect() as db:
        db.execute("INSERT INTO creators VALUES (?,?)", (token, name))
    return {"token": token, "name": name}


@app.get("/api/lessons")
def lessons():
    with connect() as db:
        rows = db.execute(
            "SELECT lessons.*, creators.name AS author FROM lessons JOIN creators "
            "ON creators.token=lessons.owner WHERE status='published' ORDER BY created DESC").fetchall()
    return [visible(dict(row)) for row in rows]


@app.get("/api/mine")
def mine(authorization: str | None = Header(default=None)):
    user = creator(authorization)
    with connect() as db:
        rows = db.execute("SELECT * FROM lessons WHERE owner=? ORDER BY created DESC",
                          (user["token"],)).fetchall()
    return [visible(dict(row)) | {"author": user["name"]} for row in rows]


@app.get("/api/lesson/{key}")
def lesson(key: str, authorization: str | None = Header(default=None)):
    return visible(get_lesson(key, authorization))


@app.post("/api/lessons")
def draft(title: str = Form(), description: str = Form(""), youtube: str = Form(""),
          category: str = Form("Other"), authorization: str | None = Header(default=None)):
    user = creator(authorization)
    title, description = title.strip(), description.strip()
    if not 3 <= len(title) <= 100 or len(description) > 2000:
        raise HTTPException(422, "Add a title of 3–100 characters and a description under 2,000.")
    if category not in ["Electronics", "Making", "Cooking", "Other"]:
        raise HTTPException(422, "Choose a lesson category.")
    key = uuid.uuid4().hex[:16]
    with connect() as db:
        db.execute(
            "INSERT INTO lessons(id,owner,title,description,youtube,status,category) VALUES(?,?,?,?,?,'draft',?)",
            (key, user["token"], title, description, youtube_url(youtube), category))
    return visible(get_lesson(key, authorization))


def owned(key, authorization):
    user = creator(authorization)
    row = get_lesson(key, authorization)
    if row["owner"] != user["token"]:
        raise HTTPException(403, "Only the professional who created this lesson can change it.")
    return row


def reserve(key, authorization):
    owned(key, authorization)
    with connect() as db:
        result = db.execute(
            "UPDATE lessons SET status='uploading',error='' WHERE id=? AND status IN ('draft','failed')",
            (key,))
    if result.rowcount != 1:
        raise HTTPException(409, "This lesson already has a replay or processing is in progress.")
    folder = DATA / key
    folder.mkdir(exist_ok=True)
    return folder


def fail(key, message):
    with connect() as db:
        db.execute("UPDATE lessons SET status='failed',stage='',error=? WHERE id=?", (message[:400], key))


def save_upload(upload, target, limit=440 * 1024**2):
    with target.open("wb") as stream:
        while block := upload.file.read(1024**2):
            if stream.tell() + len(block) > limit:
                raise ValueError("Keep each file below 440 MB.")
            stream.write(block)
    if not target.stat().st_size:
        raise ValueError("The selected file is empty.")


def ready(key, path):
    with connect() as db:
        db.execute("UPDATE lessons SET status='ready',stage='',replay=?,error='' WHERE id=?", (str(path), key))


def progress(key, message):
    with connect() as db:
        db.execute("UPDATE lessons SET stage=? WHERE id=?", (message, key))


@app.post("/api/lesson/{key}/example")
def example(key: str, sample: str = Form(), authorization: str | None = Header(default=None)):
    if sample not in ["soldering", "packing", "kitchen"]:
        raise HTTPException(422, "Choose one of the example replays.")
    reserve(key, authorization)
    ready(key, ROOT / "website" / "demos" / (sample + ".html"))
    return visible(get_lesson(key, authorization))


@app.post("/api/lesson/{key}/replay")
def import_replay(key: str, replay: UploadFile, authorization: str | None = Header(default=None)):
    folder = reserve(key, authorization)
    try:
        source = folder / "import.html"
        save_upload(replay, source)
        text = source.read_text(encoding="utf-8-sig")
        match = re.search(r'<script id="clip" type="application/json">(.*?)</script>', text, re.S)
        if not match:
            raise ValueError("Choose a textured replay exported by Ghost Studio.")
        data = json.loads(match[1])
        if not isinstance(data, dict) or data.get("format") not in ["ghost-video-preview-1", "ghost-multiview-1"]:
            raise ValueError("This Ghost replay format is unsupported.")
        if not isinstance(data.get("frames"), list) or not 1 <= len(data["frames"]) <= 2700:
            raise ValueError("The replay contains an invalid frame sequence.")
        from surface import export_html
        output = folder / "replay.html"
        output.write_text(export_html(data), encoding="utf8")
        source.unlink()
        ready(key, output)
    except (ValueError, KeyError, OSError, TypeError) as error:
        fail(key, str(error))
        raise HTTPException(422, str(error)[:400]) from error
    return visible(get_lesson(key, authorization))


def process(key, paths, config, folder):
    try:
        with connect() as db:
            db.execute("UPDATE lessons SET status='processing' WHERE id=?", (key,))
        from surface import make_replay, export_html
        if config.get("mode") == "automatic":
            from automatic import automatic_replay
            with tempfile.TemporaryDirectory(prefix="automatic-",dir=folder) as workspace:
                if len(paths)>3:
                    from multiclip import multi_replay
                    result = multi_replay(paths,config,Path(workspace),lambda message:progress(key,message))
                else:
                    result = automatic_replay(paths,config,Path(workspace),lambda message:progress(key,message))
                shutil.copyfile(Path(workspace)/"automatic-report.json",folder/"automatic-report.json")
        elif len(paths) == 3:
            from multiview import phone_replay
            result = phone_replay(paths, config["views"], float(config["start"]),
                                  float(config["duration"]), int(config["fps"]))
        else:
            result = make_replay(paths, config["views"], config.get("aligned") is True,
                                 float(config["start"]), float(config["duration"]),
                                 fps=int(config["fps"]), refine=config.get("refine") is True)
        output = folder / "replay.html"
        output.write_text(export_html(result), encoding="utf8")
        ready(key, output)
    except Exception as error:
        fail(key, str(error) or "Processing failed. Check calibration, timing and camera overlap.")
    finally:
        for path in paths:
            path.unlink(missing_ok=True)


@app.post("/api/lesson/{key}/videos")
def videos(key: str, a: UploadFile, b: UploadFile, details: str = Form(),
           c: UploadFile | None = None, authorization: str | None = Header(default=None)):
    try:
        if len(details) > 16384:
            raise ValueError("The settings file is too large.")
        config = json.loads(details)
        if not isinstance(config,dict):
            raise ValueError("Invalid upload settings.")
        if config.get("mode") == "automatic":
            if not c:
                raise ValueError("Add all three recordings for automatic reconstruction.")
            if config.get("scene") not in ("moving","static"):
                raise ValueError("Choose a moving tutorial or a still scene.")
        elif len(config["views"]) != (3 if c else 2):
            raise ValueError("Provide settings for each camera.")
        if not 0 < float(config["duration"]) <= 30 or not math.isfinite(float(config["start"])) or not 0 <= float(config["start"]) < 90:
            raise ValueError("Choose a duration up to 30 seconds and a start at or after zero.")
        if int(config["fps"]) not in [12, 24, 30]:
            raise ValueError("Choose 12, 24 or 30 samples per second.")
        if c and config.get("aligned"):
            raise ValueError("Three phones require calibration profiles.")
    except (ValueError, TypeError, KeyError, OverflowError) as error:
        raise HTTPException(422, str(error)) from error
    folder = reserve(key, authorization)
    paths = []
    try:
        for index, upload in enumerate([a, b] + ([c] if c else [])):
            path = folder / f"camera-{index}.mp4"
            paths.append(path)
            save_upload(upload, path)
        with connect() as db:
            db.execute("UPDATE lessons SET status='queued' WHERE id=?", (key,))
        pool.submit(process, key, paths, config, folder)
    except Exception as error:
        for path in paths:
            path.unlink(missing_ok=True)
        fail(key, str(error))
        raise HTTPException(422, str(error)[:400]) from error
    return {"id": key, "status": "queued"}


@app.post("/api/lesson/{key}/multi-videos")
def multi_videos(key: str, recordings: list[UploadFile] = File(), details: str = Form(),
                 authorization: str | None = Header(default=None)):
    from multiclip import MAX_CLIPS, MAX_TOTAL_BYTES
    owned(key,authorization)
    try:
        if not 3<=len(recordings)<=MAX_CLIPS:
            raise ValueError(f"Select 3–{MAX_CLIPS} videos per lesson.")
        if len(details)>16384:raise ValueError('Upload settings are too large.')
        config=json.loads(details)
        if not isinstance(config,dict) or config.get('scene') not in ('moving','static'):
            raise ValueError('Choose a moving tutorial or still scene.')
        start,duration=float(config.get('start',0)),float(config.get('duration',10))
        fps=int(config.get('fps',12))
        if not math.isfinite(start) or not 0<=start<90 or not 0<duration<=30 or fps not in (12,24,30):
            raise ValueError('Choose a valid start, duration up to 30 seconds and 12, 24 or 30 fps.')
        config={'mode':'automatic','scene':config['scene'],'start':start,'duration':duration,'fps':fps}
        if sum(upload.size or 0 for upload in recordings)>MAX_TOTAL_BYTES:
            raise ValueError('Keep the combined upload below 2 GB.')
    except (ValueError,TypeError,OverflowError) as error:
        raise HTTPException(422,str(error)) from error
    folder=reserve(key,authorization)
    paths=[];total=0
    try:
        for index,upload in enumerate(recordings):
            path=folder/f'camera-{index}.mp4';paths.append(path)
            save_upload(upload,path,limit=min(440*1024**2,MAX_TOTAL_BYTES-total))
            total+=path.stat().st_size
        with connect() as db:
            db.execute("UPDATE lessons SET status='queued',stage=? WHERE id=?",
                       (f'{len(paths)} videos uploaded',key))
        pool.submit(process,key,paths,config,folder)
    except Exception as error:
        for path in paths:path.unlink(missing_ok=True)
        fail(key,str(error))
        raise HTTPException(422,str(error)[:400]) from error
    return {'id':key,'status':'queued','uploadedVideos':len(paths)}


@app.post("/api/lesson/{key}/publish")
def publish(key: str, authorization: str | None = Header(default=None)):
    owned(key, authorization)
    with connect() as db:
        result = db.execute("UPDATE lessons SET status='published' WHERE id=? AND status='ready'", (key,))
    if result.rowcount != 1:
        raise HTTPException(409, "Preview a completed replay before publishing.")
    return visible(get_lesson(key, authorization))


@app.get("/replay/{key}")
def replay(key: str, access: str = ""):
    row = get_lesson(key, "Bearer " + access)
    if row["status"] not in ["ready", "published"]:
        raise HTTPException(409, "The replay is still processing.")
    return FileResponse(row["replay"], headers={"Cache-Control": "no-store"})


@app.get("/lesson/{key}")
def link(key: str):
    get_lesson(key)
    return FileResponse(ROOT / "website" / "app" / "index.html")


app.mount("/app", StaticFiles(directory=ROOT / "website" / "app", html=True), name="application")
app.mount("/assets", StaticFiles(directory=ROOT / "website" / "assets"), name="assets")
app.mount("/demos", StaticFiles(directory=ROOT / "website" / "demos"), name="examples")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8188)
    args = parser.parse_args()
    print(f"Ghost Wi-Fi backend on port {args.port}. Open /app/ on a connected phone.", flush=True)
    uvicorn.run(app, host="0.0.0.0", port=args.port)
