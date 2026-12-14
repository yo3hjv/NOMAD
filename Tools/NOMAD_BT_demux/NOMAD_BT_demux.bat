@echo off
title NOMAD BT Demux (VARA over Bluetooth)
cd /d "%~dp0"
set "PY="
where py >nul 2>nul && set "PY=py -3"
if "%PY%"=="" where python >nul 2>nul && set "PY=python"
if "%PY%"=="" (
    echo [ERROR] Python 3 is not installed or not in PATH.
    pause
    exit /b 1
)
%PY% "%~dp0NOMAD_BT_demux.py" %*
if errorlevel 1 pause
