@echo off
title dev.bg Automation QA Job Tracker
cd /d "%~dp0"

:: Create a Desktop shortcut with the app icon on first run.
:: The shortcut starts run_hidden.pyw, which does the same as this file without a console window.
if not exist "%USERPROFILE%\Desktop\dev.bg Job Tracker.lnk" (
    if exist "%~dp0static\favicon.ico" (
        echo Creating Desktop shortcut...
        powershell -NoProfile -ExecutionPolicy Bypass -Command "$s = (New-Object -ComObject WScript.Shell).CreateShortcut('%USERPROFILE%\Desktop\dev.bg Job Tracker.lnk'); $s.TargetPath = '%~dp0run_hidden.pyw'; $s.WorkingDirectory = '%~dp0'; $s.IconLocation = '%~dp0static\favicon.ico'; $s.Save()"
    )
)

echo [1/3] Checking and installing required Python libraries...
python -m pip install flask beautifulsoup4 lxml playwright --quiet
if errorlevel 1 (
    echo [Error] Failed to install the Python libraries.
    echo Make sure Python is installed and added to PATH.
    pause
    exit /b 1
)

echo [2/3] Checking and installing the Playwright browser (Chromium)...
echo This is required for scraping LinkedIn and jobs.bg.
python -m playwright install chromium
if errorlevel 1 (
    echo [Error] Failed to install the Playwright Chromium browser.
    echo LinkedIn and jobs.bg scraping will not work until this is fixed.
    pause
    exit /b 1
)

echo [3/3] Starting the server...
echo Your browser will open automatically in a few seconds.
echo NOTE: the page shows the saved listings right away and then
echo refreshes dev.bg/LinkedIn/jobs.bg in the background.
echo To stop the server, use the Exit button on the page, close this window
echo or press CTRL+C.
echo -------------------------------------------------------------------
start "" cmd /c "timeout /t 4 /nobreak > nul & start http://127.0.0.1:5000"
python app.py
:: Keep the window open only when the server stopped with an error; after the
:: Exit button on the page it exits with code 0 and the window closes by itself.
if errorlevel 1 pause
