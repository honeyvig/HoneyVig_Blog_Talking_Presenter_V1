from __future__ import annotations
import json, os, re, subprocess, sys
from pathlib import Path
import streamlit as st
from blog_reader import fetch_posts, fetch_post_url
from speech import synthesize, list_voices
from video_builder import render_video, create_srt, probe_duration, find_ffmpeg
from wav2lip_adapter import run_wav2lip

ROOT=Path(__file__).resolve().parent
ASSETS=ROOT/"assets"; OUTPUT=ROOT/"output"; ASSETS.mkdir(exist_ok=True); OUTPUT.mkdir(exist_ok=True)
DEFAULT_BLOG="https://honeyvig.blogspot.com/"
DEFAULT_REFERENCE="https://youtu.be/Z-MnbLpt2u4?si=mNRy--ogUR5SoZ5C"
CFG=ROOT/"config.json"
DEFAULT_CONFIG={"blog_url":DEFAULT_BLOG,"ffmpeg_path":"","reference_video_url":DEFAULT_REFERENCE,
 "wav2lip_repo":"","wav2lip_python":"python","wav2lip_checkpoint":""}
if CFG.exists():
    try: config={**DEFAULT_CONFIG,**json.loads(CFG.read_text(encoding="utf-8"))}
    except Exception: config=DEFAULT_CONFIG.copy()
else: config=DEFAULT_CONFIG.copy()

st.set_page_config(page_title="HoneyVig Talking Presenter",page_icon="🎙️",layout="wide")
st.title("🎙️ HoneyVig Blog Talking Presenter")
st.caption("Fetch a HoneyVig post → create narration → produce a presenter video with captions. Optional Wav2Lip integration is available for real lip-sync.")
st.info("The included default portrait is an AI-generated fictional presenter. You can replace it with your own photo or a video frame you own or have permission to use.")

with st.sidebar:
    st.header("Project settings")
    blog_url=st.text_input("Blogger address",config["blog_url"])
    ffmpeg_path=st.text_input("FFmpeg path (optional)",config["ffmpeg_path"],placeholder=r"C:\ffmpeg\bin\ffmpeg.exe")
    st.caption("If FFmpeg is on PATH, leave this blank.")
    if st.button("Save settings"):
        config.update(blog_url=blog_url,ffmpeg_path=ffmpeg_path)
        CFG.write_text(json.dumps(config,indent=2),encoding="utf-8")
        st.success("Settings saved.")

if "posts" not in st.session_state: st.session_state.posts=[]
if "selected_text" not in st.session_state: st.session_state.selected_text=""
if "selected_title" not in st.session_state: st.session_state.selected_title=""

st.subheader("1 · Choose a blog post")
col1,col2=st.columns([2,1])
with col1:
    if st.button("Fetch latest HoneyVig posts",type="primary"):
        try:
            st.session_state.posts=fetch_posts(blog_url,limit=80)
            st.success(f"Loaded {len(st.session_state.posts)} posts.")
        except Exception as e: st.error(f"Could not load Blogger feed: {e}")
with col2:
    direct_url=st.text_input("Or paste a single post URL",placeholder="https://honeyvig.blogspot.com/2026/...")
    if st.button("Load this URL"):
        try:
            post=fetch_post_url(direct_url)
            st.session_state.posts=[post]
            st.session_state.selected_title=post["title"]
            st.session_state.selected_text=post["text"]
            st.success("Post loaded.")
        except Exception as e: st.error(f"Could not read post: {e}")

if st.session_state.posts:
    labels=[f"{p['title']}  ·  {p.get('published','')[:10]}" for p in st.session_state.posts]
    selected=st.selectbox("Select article",range(len(labels)),format_func=lambda i:labels[i])
    if st.button("Use selected post"):
        p=st.session_state.posts[selected]
        st.session_state.selected_title=p["title"]
        st.session_state.selected_text=p["text"]
        st.success("Article text loaded into the editor.")

st.subheader("2 · Prepare narration")
title=st.text_input("Tutorial video title",st.session_state.selected_title or "HoneyVig Tutorial")
blog_name=st.text_input("Channel / blog label","HoneyVig")
text=st.text_area("Text to be spoken (editable)",st.session_state.selected_text,height=300,placeholder="Load a blog post above or paste tutorial text here.")
st.caption(f"{len(text.split())} words · Check the text and remove navigation, ads or unrelated content before generating speech.")

st.subheader("3 · Choose the male presenter")
choice=st.radio("Presenter image source",["Included AI-generated male presenter","Upload my own presenter image","Use a frame extracted from my reference video"],horizontal=False)
presenter_path=ASSETS/"default_male_presenter.png"
if choice=="Upload my own presenter image":
    upload=st.file_uploader("Upload JPG / PNG / WEBP photo",type=["jpg","jpeg","png","webp"])
    if upload:
        presenter_path=OUTPUT/"uploaded_presenter.png"; presenter_path.write_bytes(upload.getvalue())
elif choice=="Use a frame extracted from my reference video":
    st.write("Extract a clear, front-facing frame from your own video or one you are authorized to use.")
    reference_url=st.text_input("Video URL",config["reference_video_url"])
    frame_time=st.text_input("Frame timestamp","00:00:05")
    if st.button("Extract presenter frame"):
        try:
            cmd=[sys.executable,str(ROOT/"tools"/"extract_reference_frame.py"),reference_url,"--output",str(ASSETS/"presenter_from_reference.png"),"--time",frame_time]
            result=subprocess.run(cmd,cwd=str(ROOT),capture_output=True,text=True)
            if result.returncode: st.error(result.stderr[-2500:] or result.stdout[-2500:])
            else:
                presenter_path=ASSETS/"presenter_from_reference.png"; st.success("Presenter frame extracted. Select this source again to use it.")
        except Exception as e: st.error(str(e))
    if (ASSETS/"presenter_from_reference.png").exists(): presenter_path=ASSETS/"presenter_from_reference.png"
if Path(presenter_path).exists(): st.image(str(presenter_path),caption=f"Selected presenter: {Path(presenter_path).name}",width=240)
else: st.warning("Select or upload a valid presenter image.")

st.subheader("4 · Generate the voice")
voice_mode=st.radio("Narration source",["Create narration with Windows text-to-speech","Upload an existing voice recording"],horizontal=False)
audio_path=None
if voice_mode.startswith("Create"):
    rate=st.slider("Speaking speed",110,220,165)
    voice_index=None
    try:
        voices=list_voices()
        if voices:
            voice_labels=[f"{v['name']} · voice {v['index']}" for v in voices]
            vi=st.selectbox("Windows voice",range(len(voices)),format_func=lambda i:voice_labels[i])
            voice_index=voices[vi]["index"]
    except Exception as e: st.warning(f"Could not enumerate Windows voices: {e}. The default Windows voice will be attempted.")
    if st.button("Generate narration audio",disabled=not bool(text.strip())):
        try:
            audio_path=OUTPUT/"narration.wav"
            synthesize(text,str(audio_path),voice_index=voice_index,rate=rate)
            st.session_state.audio_path=str(audio_path)
            st.success("Narration created.")
        except Exception as e: st.error(f"Text-to-speech failed: {e}")
else:
    audio_upload=st.file_uploader("Upload narration audio",type=["wav","mp3","m4a"])
    if audio_upload:
        ext=Path(audio_upload.name).suffix.lower() or ".wav"
        audio_path=OUTPUT/f"narration{ext}"; audio_path.write_bytes(audio_upload.getvalue())
        st.session_state.audio_path=str(audio_path); st.success("Audio uploaded.")
if st.session_state.get("audio_path") and Path(st.session_state.audio_path).exists():
    audio_path=Path(st.session_state.audio_path)
    st.audio(str(audio_path))

st.subheader("5 · Render presenter video")
mode=st.radio("Presenter animation",["Narrated presenter layout (FFmpeg)","Actual lip-sync using my local Wav2Lip installation"],help="The FFmpeg mode shows the presenter portrait with voice and captions; it does not animate the mouth. Wav2Lip is optional and must be installed separately.")
subtitle_words=st.slider("Words per subtitle caption",6,18,12)
if mode.startswith("Actual"):
    with st.expander("Wav2Lip configuration"):
        repo=st.text_input("Wav2Lip repository folder",config["wav2lip_repo"],placeholder=r"C:\Wav2Lip")
        wav_python=st.text_input("Python executable for Wav2Lip",config["wav2lip_python"],placeholder=r"C:\Wav2LipEnv\Scripts\python.exe")
        checkpoint=st.text_input("Wav2Lip checkpoint file",config["wav2lip_checkpoint"],placeholder=r"C:\Wav2Lip\checkpoints\wav2lip_gan.pth")
        if st.button("Save Wav2Lip settings"):
            config.update(wav2lip_repo=repo,wav2lip_python=wav_python,wav2lip_checkpoint=checkpoint)
            CFG.write_text(json.dumps(config,indent=2),encoding="utf-8"); st.success("Wav2Lip settings saved.")

if st.button("Build MP4 tutorial",type="primary",disabled=not (text.strip() and st.session_state.get("audio_path") and Path(presenter_path).exists())):
    try:
        audio_path=Path(st.session_state.audio_path)
        ff=find_ffmpeg(ffmpeg_path)
        duration=probe_duration(ff,str(audio_path))
        srt=OUTPUT/"captions.srt"; create_srt(text,duration,str(srt),subtitle_words)
        if mode.startswith("Actual"):
            output=OUTPUT/"honeyvig_talking_presenter_lipsync.mp4"
            run_wav2lip(config.get("wav2lip_repo", ""),config.get("wav2lip_python","python"),config.get("wav2lip_checkpoint",""),str(presenter_path),str(audio_path),str(output))
            # Embed captions in the Wav2Lip output as a selectable subtitle track.
            final=OUTPUT/"honeyvig_tutorial.mp4"
            cmd=[ff,"-y","-i",str(output),"-i",str(srt),"-map","0:v:0","-map","0:a?","-map","1:s:0","-c:v","copy","-c:a","copy","-c:s","mov_text",str(final)]
            r=subprocess.run(cmd,capture_output=True,text=True)
            if r.returncode: raise RuntimeError("Could not attach subtitles: "+r.stderr[-1500:])
        else:
            final=OUTPUT/"honeyvig_tutorial.mp4"
            render_video(str(presenter_path),str(audio_path),title,blog_name,str(final),ffmpeg_path,str(srt))
        st.session_state.video_path=str(final)
        st.success("Tutorial video rendered successfully.")
    except Exception as e: st.error(str(e))

if st.session_state.get("video_path") and Path(st.session_state.video_path).exists():
    video=Path(st.session_state.video_path)
    st.video(str(video))
    st.download_button("Download MP4 tutorial",data=video.read_bytes(),file_name=video.name,mime="video/mp4")
    srt=OUTPUT/"captions.srt"
    if srt.exists(): st.download_button("Download subtitles (.srt)",data=srt.read_bytes(),file_name="captions.srt",mime="text/plain")

with st.expander("About the provided YouTube reference"):
    st.write("The project stores your supplied reference URL as a default. The optional frame extractor runs on your PC using yt-dlp and FFmpeg. Use only your own video or footage you have permission to reuse. If the URL cannot be downloaded, upload a presenter photo instead.")
    st.code(DEFAULT_REFERENCE)
