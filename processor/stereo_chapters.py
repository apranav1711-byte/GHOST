"""Generate independent short Ghost chapters from a rectified side-by-side video."""
import argparse, subprocess, tempfile, json
from pathlib import Path
from surface import make_replay, export_html
from automatic import clip_duration
import cv2

def build(source, destination, credit):
    cv2.setNumThreads(4)
    destination.mkdir(exist_ok=True, parents=True)
    duration = clip_duration(source)
    chapters = []
    with tempfile.TemporaryDirectory() as work:
        for start in range(0, max(1,int(duration)), 10):
            length = min(10, duration-start) if duration-start >= 11 else duration-start
            paths = [Path(work)/f'{i}.mp4' for i in range(2)]
            subprocess.run(['ffmpeg','-v','error','-y','-ss',str(start),'-t',str(length),'-i',str(source),
                '-filter_complex','[0:v]crop=iw/2:ih:0:0,scale=960:-2[l];[0:v]crop=iw/2:ih:iw/2:0,scale=960:-2[r]',
                *[v for label,path in zip(['[l]','[r]'],paths) for v in
                  ['-map',label,'-c:v','libx264','-preset','veryfast','-crf','14',str(path)]]],check=True)
            data = make_replay(paths,[{},{}],aligned=True,duration=length,fps=12,refine=True,credit=credit)
            name=f'part-{start:02}.html'
            (destination/name).write_text(export_html(data),encoding='utf8')
            chapters.append(dict(file=name,start=start,frames=len(data['frames']),supported=data['supported'],
                                 last=data['frames'][-1]['ms'],coverage=round(sum(f['coverage'] for f in data['frames'])/len(data['frames']),3)))
            print(chapters[-1],flush=True)
            (destination/'chapters.json').write_text(json.dumps(chapters,indent=2))
            del data
    (destination/'index.html').write_bytes(Path(__file__).with_name('chapters.html').read_bytes())

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('destination',type=Path)
    parser.add_argument('--credit',required=True)
    args=parser.parse_args()
    build(args.source,args.destination,args.credit)
