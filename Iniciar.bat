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
%PY_CMD% yp_converter.py
if errorlevel 1 pause
