"""Extract a presenter frame from a video URL using yt-dlp + FFmpeg.
Only use a video you own or have permission to use. This does not download private videos."""
import argparse, subprocess, shutil, tempfile
from pathlib import Path
from PIL import Image

p=argparse.ArgumentParser()
p.add_argument("url", help="YouTube or direct video URL")
p.add_argument("--output", default="assets/presenter_from_reference.png")
p.add_argument("--time", default="00:00:05", help="Frame timestamp, e.g. 00:00:05")
a=p.parse_args()
ytdlp=shutil.which("yt-dlp")
ffmpeg=shutil.which("ffmpeg")
if not ytdlp: raise SystemExit("yt-dlp not found. Install with: python -m pip install yt-dlp")
if not ffmpeg: raise SystemExit("ffmpeg not found. Install FFmpeg and add it to PATH.")
with tempfile.TemporaryDirectory() as td:
    video=str(Path(td)/"reference.%(ext)s")
    subprocess.run([ytdlp,"--no-playlist","-f","bv*[height<=1080]/best[height<=1080]","-o",video,a.url],check=True)
    files=list(Path(td).glob("reference.*"))
    files=[x for x in files if x.suffix.lower() not in [".part", ".ytdl"]]
    if not files: raise SystemExit("Could not download a video stream from the supplied URL.")
    out=Path(a.output); out.parent.mkdir(parents=True,exist_ok=True)
    subprocess.run([ffmpeg,"-y","-ss",a.time,"-i",str(files[0]),"-frames:v","1",str(out)],check=True)
    with Image.open(out) as im:
        if im.width < 320 or im.height < 320: raise SystemExit("Extracted frame is too small; try another timestamp.")
print(f"Presenter frame saved: {out.resolve()}")
