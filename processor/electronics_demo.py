"""Rebuild the optional Humyn Labs electronics example from its local preview MP4."""
import argparse
from pathlib import Path
import subprocess
import tempfile

from surface import ROOT, make_replay, export_html

CREDIT = ("Humyn Labs · APAC Egocentric Stereo (Labeled) · Soldering earphone speaker · "
          "CC BY 4.0 · Excerpt, cropped, transcoded and reconstructed")


def build(source, refine=False):
    with tempfile.TemporaryDirectory(prefix="ghost-example-") as workspace:
        paths = [Path(workspace)/f"{name}.mp4" for name in ("a", "b")]
        command = ["ffmpeg", "-v", "error", "-ss", "2", "-t", "4", "-i", str(source),
                   "-filter_complex", "[0:v]crop=iw/2:ih:0:0[a];[0:v]crop=iw/2:ih:iw/2:0[b]"]
        for name, path in zip(("a", "b"), paths):
            command += ["-map", f"[{name}]", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "0", str(path)]
        subprocess.run(command, check=True)
        sample = make_replay(paths, [{}, {}], aligned=True, credit=CREDIT, fps=30, refine=refine)
    output = ROOT.parent/"output"/"GHOST-Electronics.html"
    output.parent.mkdir(exist_ok=True)
    output.write_text(export_html(sample), encoding="utf8")
    n = len(sample["frames"])
    average = sum(frame["coverage"] for frame in sample["frames"])/n
    print(f"{output} · {sample['supported']}/{n} frames with depth · {average:.1%} mean matches")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Side-by-side preview or original stereo MP4")
    parser.add_argument("--refine", action="store_true", help="Use local DirectML depth refinement")
    args=parser.parse_args()
    build(args.source,args.refine)
