@echo off
setlocal
cd /d "%~dp0.."
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" tools\cosmos_preview.py
) else (
    if exist "D:\NeuroFocus\build-work\builddeps\PySide6\QtOpenGLWidgets.pyd" set "PYTHONPATH=D:\NeuroFocus\build-work\builddeps;%PYTHONPATH%"
    python tools\cosmos_preview.py
)
if errorlevel 1 pause
