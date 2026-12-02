"""Optional Wav2Lip adapter. Requires a separately installed Wav2Lip repo and checkpoint."""
from pathlib import Path
import subprocess


def run_wav2lip(repo_dir: str, python_exe: str, checkpoint: str,
                face_path: str, audio_path: str, output_path: str) -> str:
    repo = Path(repo_dir).expanduser().resolve()
    inference = repo / "inference.py"
    ckpt = Path(checkpoint).expanduser().resolve()
    if not inference.exists():
        raise FileNotFoundError(f"Wav2Lip inference.py not found: {inference}")
    if not ckpt.exists():
        raise FileNotFoundError(f"Wav2Lip checkpoint not found: {ckpt}")
    cmd=[python_exe,"inference.py","--checkpoint_path",str(ckpt),"--face",str(Path(face_path).resolve()),
         "--audio",str(Path(audio_path).resolve()),"--outfile",str(Path(output_path).resolve())]
    result=subprocess.run(cmd,cwd=str(repo),capture_output=True,text=True)
    if result.returncode != 0:
        raise RuntimeError("Wav2Lip failed:\n" + (result.stderr[-3000:] or result.stdout[-3000:]))
    if not Path(output_path).exists():
        raise RuntimeError("Wav2Lip finished without producing the expected MP4.")
    return output_path
