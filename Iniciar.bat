@echo off
setlocal
cd /d "%~dp0"
set "VENV=%CD%\.venv"
if not exist "%VENV%\Scripts\python.exe" (
  where py >nul 2>&1
  if not errorlevel 1 py -3.13 -m venv "%VENV%"
  if not exist "%VENV%\Scripts\python.exe" python -m venv "%VENV%"
)
if not exist "%VENV%\Scripts\python.exe" (
  echo No se encontro Python compatible. Instala Python 3.13 de 64 bits.
  pause
  exit /b 1
)
"%VENV%\Scripts\python.exe" -c "import pygame, numpy, sounddevice" >nul 2>&1
if errorlevel 1 (
  if exist "%CD%\wheels" (
    "%VENV%\Scripts\python.exe" -m pip install --no-index --find-links "%CD%\wheels" -r requirements.txt
    if errorlevel 1 "%VENV%\Scripts\python.exe" -m pip install -r requirements.txt
  ) else (
    "%VENV%\Scripts\python.exe" -m pip install -r requirements.txt
  )
)
if errorlevel 1 (
  echo No se pudieron preparar las dependencias.
  pause
  exit /b 1
)
"%VENV%\Scripts\python.exe" main.py %*
if errorlevel 1 pause
endlocal
