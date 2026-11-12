@echo off
rem --- Version ------------------------------------------------------------
rem chrono-thumbnails.bat 0.0.36
rem --- Version history ----------------------------------------------------
rem v0.0.36: Initial: starts Chrono Thumbnails on Windows from the project's virtual environment
rem
rem Starts Chrono Thumbnails from anywhere: chrono-thumbnails.bat
if not exist "%~dp0.venv\Scripts\chrono-thumbnails.exe" (
    echo Chrono Thumbnails is not installed in %~dp0.venv 1>&2
    exit /b 1
)
cd /d "%~dp0"
start "" ".venv\Scripts\chrono-thumbnails.exe" %*
