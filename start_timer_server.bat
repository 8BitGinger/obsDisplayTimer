@echo off
title Podcast Timer Server

:: ─── CONFIGURATION ───────────────────────────────────────────────────────────
:: Update this path to wherever you saved timer_server.py
set SCRIPT_PATH=C:\Users\%USERNAME%\Documents\PodcastTimer\timer_server.py

:: If Python isn't in your PATH, set the full path here instead, e.g.:
:: set PYTHON=C:\Python311\python.exe
set PYTHON=python

:: ─── WAIT FOR OBS TO LAUNCH (optional delay in seconds) ──────────────────────
set DELAY=5

:: ─────────────────────────────────────────────────────────────────────────────
echo.
echo  ╔══════════════════════════════════════╗
echo  ║      Podcast Timer Server            ║
echo  ║      ws://localhost:8765             ║
echo  ╚══════════════════════════════════════╝
echo.
echo  Waiting %DELAY% seconds for OBS to initialize...
timeout /t %DELAY% /nobreak >nul

echo  Starting timer server...
echo  (Close this window to stop the server)
echo.

%PYTHON% "%SCRIPT_PATH%"

:: If the script crashes, pause so you can read the error
echo.
echo  [!] Server stopped or crashed. See error above.
pause
