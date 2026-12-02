@echo off
setlocal
cd /d "%~dp0"
echo ================================================
echo HoneyVig Blog Talking Presenter
 echo Project: %CD%
echo ================================================
where python >nul 2>nul
if errorlevel 1 (
  echo Python was not found. Install Python 3.10 or newer and retry.
  pause
  exit /b 1
)
python -m pip install -r requirements.txt
if errorlevel 1 (
  echo Dependency installation failed. Check the messages above.
  pause
  exit /b 1
)
where ffmpeg >nul 2>nul
if errorlevel 1 echo NOTE: FFmpeg is not on PATH. Set its full path in the app sidebar.
python -m streamlit run app.py
pause
