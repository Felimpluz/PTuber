@echo off
setlocal
cd /d "%~dp0"
call Iniciar.bat --list-devices
if not exist ".venv\Scripts\python.exe" exit /b 1
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements-palabras.txt
if errorlevel 1 goto fail
".venv\Scripts\python.exe" tools\setup_words.py
if errorlevel 1 goto fail
echo Reconocimiento local listo. Abre Prueba-Palabras.bat.
pause
exit /b 0
:fail
echo No se pudo preparar el reconocimiento.
pause
exit /b 1
