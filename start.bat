@echo off
cd /d "%~dp0"
if not exist "venv\Scripts\activate.bat" (
    echo Virtual environment not found. Creating venv and installing dependencies...
    python -m venv venv
    call "venv\Scripts\activate.bat"
    pip install -r requirements.txt
) else (
    call "venv\Scripts\activate.bat"
)
start "" "http://127.0.0.1:5001"
python fast_app.py
pause
