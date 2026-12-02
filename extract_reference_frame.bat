@echo off
cd /d "%~dp0"
python tools\extract_reference_frame.py "https://youtu.be/Z-MnbLpt2u4?si=mNRy--ogUR5SoZ5C" --output assets\presenter_from_reference.png --time 00:00:05
pause
