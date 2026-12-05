@echo off
setlocal
cd /d "%~dp0"
set "PY_CMD="
py -3 -c "import sys; assert sys.version_info >= (3, 9)" >nul 2>&1
if not errorlevel 1 set "PY_CMD=py -3"
if not defined PY_CMD (
    python -c "import sys; assert sys.version_info >= (3, 9)" >nul 2>&1
    if not errorlevel 1 set "PY_CMD=python"
)
if not defined PY_CMD (
    echo Python 3.9 o superior no esta disponible.
    echo Instalalo desde https://www.python.org/downloads/windows/
    echo Cierra y vuelve a abrir esta ventana despues de instalarlo.
    pause
    exit /b 1
)
%PY_CMD% -m pip --version >nul 2>&1
if errorlevel 1 %PY_CMD% -m ensurepip --upgrade
%PY_CMD% -m pip install pyinstaller
if errorlevel 1 goto error
%PY_CMD% -m PyInstaller --noconfirm --clean --onefile --windowed --name YP_Video_Converter --icon assets\yp_logo.ico --add-data "assets;assets" yp_converter.py
if errorlevel 1 goto error
if exist ffmpeg.exe copy /y ffmpeg.exe dist\ >nul
if exist ffprobe.exe copy /y ffprobe.exe dist\ >nul
echo Ejecutable disponible en dist\YP_Video_Converter.exe
if /i not "%~1"=="silent" pause
exit /b 0
:error
echo No se pudo generar el ejecutable. Revisa el error anterior.
pause
exit /b 1
