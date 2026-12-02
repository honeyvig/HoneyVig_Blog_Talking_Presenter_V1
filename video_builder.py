"""Create a YouTube-ready narrated presenter video using Pillow + FFmpeg."""
from __future__ import annotations
import math, re, shutil, subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

W, H = 1920, 1080


def find_ffmpeg(configured: str = "") -> str:
    if configured and Path(configured).exists():
        return configured
    found = shutil.which("ffmpeg")
    if found:
        return found
    candidates = [r"C:\ffmpeg\bin\ffmpeg.exe", r"C:\Program Files\ffmpeg\bin\ffmpeg.exe"]
    for candidate in candidates:
        if Path(candidate).exists():
            return candidate
    raise FileNotFoundError("FFmpeg was not found. Install FFmpeg and add its bin folder to PATH, or set its full path in app settings.")


def _font(size: int, bold: bool = False):
    candidates = ([r"C:\Windows\Fonts\arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
                  if bold else [r"C:\Windows\Fonts\arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"])
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size=size)
        except Exception:
            pass
    return ImageFont.load_default()


def _wrap(draw, text, font, max_width):
    words = text.split()
    lines, current = [], ""
    for word in words:
        test = f"{current} {word}".strip()
        if draw.textbbox((0, 0), test, font=font)[2] <= max_width or not current:
            current = test
        else:
            lines.append(current); current = word
    if current: lines.append(current)
    return lines


def make_presenter_card(presenter_path: str, title: str, blog_name: str, output_path: str) -> str:
    src = Image.open(presenter_path).convert("RGB")
    # Darkened, blurred fill background built from portrait.
    ratio = max(W / src.width, H / src.height)
    bg = src.resize((int(src.width * ratio), int(src.height * ratio)), Image.Resampling.LANCZOS)
    left = (bg.width - W) // 2; top = (bg.height - H) // 2
    bg = bg.crop((left, top, left + W, top + H)).filter(ImageFilter.GaussianBlur(28))
    bg = ImageEnhance.Brightness(bg).enhance(0.28)
    canvas = bg.convert("RGBA")
    overlay = Image.new("RGBA", (W, H), (9, 17, 33, 155))
    canvas.alpha_composite(overlay)
    draw = ImageDraw.Draw(canvas)
    # Main panel.
    draw.rounded_rectangle((72, 78, 1848, 1002), radius=42, fill=(10, 18, 34, 215), outline=(255,255,255,35), width=2)
    # Presenter crop at right.
    crop = src.copy()
    crop_ratio = max(800 / crop.width, 820 / crop.height)
    crop = crop.resize((int(crop.width*crop_ratio), int(crop.height*crop_ratio)), Image.Resampling.LANCZOS)
    x0=(crop.width-800)//2; y0=(crop.height-820)//2
    crop=crop.crop((x0,y0,x0+800,y0+820)).convert("RGBA")
    mask=Image.new("L", crop.size, 0); md=ImageDraw.Draw(mask); md.rounded_rectangle((0,0,799,819), radius=34, fill=255)
    canvas.paste(crop, (970, 150), mask)
    draw=ImageDraw.Draw(canvas)
    draw.text((150, 180), blog_name[:48], font=_font(32, True), fill=(112, 210, 255, 255))
    title_font=_font(66, True)
    lines=_wrap(draw, title, title_font, 730)[:5]
    y=310
    for line in lines:
        draw.text((150,y), line, font=title_font, fill=(255,255,255,255), stroke_width=1, stroke_fill=(0,0,0,100))
        y += 86
    draw.rounded_rectangle((150, 790, 720, 875), radius=25, fill=(28, 107, 174, 235))
    draw.text((190, 810), "BLOG TUTORIAL", font=_font(36, True), fill=(255,255,255,255))
    draw.text((150, 925), "HoneyVig • Practical technology tutorials", font=_font(25), fill=(220,230,242,255))
    canvas.convert("RGB").save(output_path, quality=94)
    return output_path


def create_srt(text: str, duration: float, output_path: str, words_per_caption: int = 12) -> str:
    words = re.findall(r"\S+", text)
    if not words:
        raise ValueError("No narration text for subtitles.")
    chunks = [words[i:i+words_per_caption] for i in range(0, len(words), words_per_caption)]
    total_words = max(1, len(words))
    cursor = 0.0
    lines = []
    def stamp(seconds):
        ms = max(0, int(seconds * 1000))
        h, rem = divmod(ms, 3600000); m, rem = divmod(rem, 60000); s, milli = divmod(rem, 1000)
        return f"{h:02}:{m:02}:{s:02},{milli:03}"
    for idx, chunk in enumerate(chunks, 1):
        seg = duration * len(chunk) / total_words
        start = cursor; end = min(duration, cursor + seg)
        lines += [str(idx), f"{stamp(start)} --> {stamp(end)}", " ".join(chunk), ""]
        cursor = end
    Path(output_path).write_text("\n".join(lines), encoding="utf-8")
    return output_path


def probe_duration(ffmpeg: str, audio_path: str) -> float:
    ffprobe = str(Path(ffmpeg).with_name("ffprobe.exe" if Path(ffmpeg).suffix.lower()==".exe" else "ffprobe"))
    if not Path(ffprobe).exists():
        ffprobe = shutil.which("ffprobe") or "ffprobe"
    cmd=[ffprobe,"-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",audio_path]
    result=subprocess.run(cmd,capture_output=True,text=True,check=True)
    return max(1.0, float(result.stdout.strip()))


def render_video(presenter_path: str, audio_path: str, title: str, blog_name: str,
                 output_path: str, ffmpeg_path: str = "", subtitle_path: str = "") -> str:
    ffmpeg=find_ffmpeg(ffmpeg_path)
    card=Path(output_path).with_suffix(".presenter_card.jpg")
    make_presenter_card(presenter_path,title,blog_name,str(card))
    duration=probe_duration(ffmpeg,audio_path)
    cmd=[ffmpeg,"-y","-hide_banner","-loglevel","error","-loop","1","-framerate","30","-i",str(card),"-i",audio_path]
    if subtitle_path and Path(subtitle_path).exists():
        cmd += ["-i",subtitle_path,
                "-map","0:v:0","-map","1:a:0","-map","2:s:0",
                "-vf","zoompan=z='min(1.0+0.00008*on,1.05)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1920x1080:fps=30,format=yuv420p",
                "-c:v","libx264","-preset","medium","-tune","stillimage","-crf","21",
                "-c:a","aac","-b:a","192k","-c:s","mov_text","-metadata:s:s:0","language=eng",
                "-t",f"{duration:.3f}","-shortest",output_path]
    else:
        cmd += ["-map","0:v:0","-map","1:a:0","-vf","zoompan=z='min(1.0+0.00008*on,1.05)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1920x1080:fps=30,format=yuv420p",
                "-c:v","libx264","-preset","medium","-tune","stillimage","-crf","21",
                "-c:a","aac","-b:a","192k","-t",f"{duration:.3f}","-shortest",output_path]
    result=subprocess.run(cmd,capture_output=True,text=True)
    if result.returncode != 0:
        raise RuntimeError("FFmpeg render failed: " + (result.stderr[-2500:] if result.stderr else "Unknown FFmpeg error"))
    if not Path(output_path).exists() or Path(output_path).stat().st_size < 10000:
        raise RuntimeError("FFmpeg did not create a usable MP4 file.")
    return output_path
