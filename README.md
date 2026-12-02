# HoneyVig Blog Talking Presenter (Windows)

This project reads posts from `https://honeyvig.blogspot.com/`, converts their text into speech, and renders a YouTube-ready presenter video with captions. It includes a fictional AI-generated male presenter portrait and an optional frame extractor for the YouTube reference URL supplied by the user.

## What it does

1. Fetches the latest Blogger posts from the public Atom/JSON feed, or loads a single post URL.
2. Lets you edit the text before speaking it.
3. Generates narration through Windows text-to-speech (`pyttsx3`) or accepts an uploaded WAV/MP3 recording.
4. Uses FFmpeg to create a 1920×1080 MP4 with a presenter portrait, blog title card, audio and selectable subtitle track.
5. Optionally runs a separately installed Wav2Lip model to animate the presenter's mouth against narration.
6. Exports MP4 and SRT caption files locally; this build does not automatically publish to YouTube.

## Install on C: drive

1. Extract the ZIP into `C:\HoneyVig_Blog_Talking_Presenter_V1`.
2. Install Python 3.10–3.12 recommended for broad compatibility. If your machine currently has Python 3.15, the basic Streamlit/FFmpeg mode may work, but older ML lip-sync dependencies may not support it.
3. Install FFmpeg and add its `bin` directory to PATH, or set the full `ffmpeg.exe` path in the app sidebar.
4. Double-click `run.bat`.
5. Browser opens the local Streamlit app (usually `http://localhost:8501`).

## Use it

- Click **Fetch latest HoneyVig posts** or paste a direct Blogger post URL.
- Select a post and click **Use selected post**.
- Review/edit the narration text (remove unrelated elements and check factual wording).
- Select a presenter image. The bundled image is a fictional, AI-generated male presenter. You can upload your own photo.
- Generate speech or upload an existing recording.
- Build MP4. The default FFmpeg mode makes a narrated presenter layout with captions; it does not make the portrait's mouth move.

## Use your supplied YouTube video as the presenter source

The project includes `extract_reference_frame.bat` and `tools/extract_reference_frame.py`. They attempt to retrieve your reference video using `yt-dlp` and extract a single still frame with FFmpeg. Run the BAT file or choose the reference-video option in the app. Only do this for a video you own or have permission to reuse. If downloading is unavailable or the video platform blocks retrieval, manually upload a permitted portrait image instead.

## Actual lip-sync (optional)

The **Actual lip-sync using my local Wav2Lip installation** mode is an adapter only. You must install Wav2Lip separately, obtain its model checkpoint through its official project instructions, and point the app to:

- Wav2Lip repository folder (containing `inference.py`)
- Python executable for the Wav2Lip environment
- Wav2Lip checkpoint file

Wav2Lip and its older PyTorch dependencies may require a separate Python 3.8–3.10 environment. Do not install unverified model checkpoints. The adapter reports an error if repository or checkpoint paths are missing.

## Preview

A short example MP4 is included in `examples/`. It demonstrates the narrator-plus-presenter card layout; it is not a lip-synced avatar.

## Output folder

- `output/narration.wav`
- `output/captions.srt`
- `output/honeyvig_tutorial.mp4`

The default FFmpeg mode embeds captions as a selectable subtitle track; the SRT is also available separately.

## Troubleshooting

- **Blogger feed blocked:** paste the article URL directly, or copy/paste its text into the narration editor.
- **No Windows voice:** upload an MP3/WAV narration. Check Windows Settings → Accessibility → Narrator / Speech or install a TTS voice in Language settings.
- **FFmpeg not found:** set full path to `ffmpeg.exe` in the sidebar (example `C:\ffmpeg\bin\ffmpeg.exe`).
- **pyttsx3 fails on Python 3.15:** try Python 3.11 or use uploaded narration audio.
- **Wav2Lip not configured:** use the narrated presenter layout, or configure a separate compatible Wav2Lip environment.

## Rights and transparency

The included presenter portrait is AI-generated and is not the person in the supplied YouTube URL. The video frame extractor is provided for the user's own / authorized source footage. Do not represent a synthetic presenter as a real person, and do not use another person's likeness or voice without permission. The standard FFmpeg render is a presenter card plus voiceover, not lip-sync. Genuine lip movement requires the optional Wav2Lip model or another licensed talking-avatar service.

## Test status

The Python modules are designed for syntax validation on the build host. Live Blogger feed access, Windows SAPI voices, Wav2Lip model inference and the user's YouTube download URL must be tested on the user's PC.
