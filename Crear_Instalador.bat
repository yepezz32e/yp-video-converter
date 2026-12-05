@echo off
setlocal
cd /d "%~dp0"
set "ISCC="
for %%I in ("%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" "%ProgramFiles%\Inno Setup 6\ISCC.exe" "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe") do if exist "%%~I" set "ISCC=%%~I"
if not defined ISCC for /f "delims=" %%I in ('where ISCC.exe 2^>nul') do if not defined ISCC set "ISCC=%%I"
if not defined ISCC (
 echo Instala Inno Setup 6 desde https://jrsoftware.org/isdl.php
 echo Luego vuelve a ejecutar este archivo.
 pause
 exit /b 1
)
call Crear_EXE.bat silent
if errorlevel 1 exit /b 1
if not exist "dist\ffmpeg.exe" exit /b 1
if not exist "dist\ffprobe.exe" exit /b 1
"%ISCC%" Instalador.iss
if errorlevel 1 (
 echo No se pudo generar el instalador.
 pause
 exit /b 1
)
echo Instalador disponible en instalador\YP_Video_Converter_Setup.exe
pause
