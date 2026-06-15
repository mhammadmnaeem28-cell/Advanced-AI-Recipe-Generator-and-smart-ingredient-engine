@echo off
REM Always run from this folder (avoids cd recipe_finder when you are already in recipe_finder)
cd /d "%~dp0"
python -m pip install -r requirements.txt
where python >nul 2>&1 || (echo Python not found. Install Python and add it to PATH. & pause & exit /b 1)
dir /b "images\*.jpg" >nul 2>&1
if errorlevel 1 (
    echo Downloading recipe photos from Wikimedia Commons ^(one-time^)...
    python download_recipe_images.py
    if errorlevel 1 echo.
    if errorlevel 1 echo Warning: Some photos could not be downloaded ^(firewall/VPN/proxy^). The app will still start.
)
python main.py
if errorlevel 1 pause
