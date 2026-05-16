@echo off
title YT Downloader - Build
color 0A

echo.
echo ===================================
echo   YT Downloader - Auto Build
echo ===================================
echo.

:: Python 3.12 (uv/Astral) - stable, PyInstaller-compatible
set PY312=C:\Users\Anastasia\AppData\Roaming\uv\python\cpython-3.12.11-windows-x86_64-none\python.exe

if not exist "%PY312%" (
    echo [ERROR] Python 3.12 not found at:
    echo   %PY312%
    echo Install via: winget install astral-sh.uv  then  uv python install 3.12
    pause & exit /b 1
)
echo [OK] Python 3.12 found.

:: Install dependencies
echo.
echo [1/5] Installing dependencies...
"%PY312%" -m pip install customtkinter yt-dlp Pillow pyinstaller --quiet --break-system-packages
if errorlevel 1 ( echo [ERROR] pip install failed. & pause & exit /b 1 )
echo [OK] Dependencies installed.

:: Generate icon
echo.
echo [2/5] Creating icon...
"%PY312%" create_icon.py
if errorlevel 1 ( echo [WARNING] Icon creation failed, continuing without icon. )

:: Set icon flag
set ICON_FLAG=
if exist "assets\icon.ico" set ICON_FLAG=--icon=assets\icon.ico

:: Build to Temp folder to bypass antivirus lock on project folder
set TEMP_DIST=%TEMP%\ytdl_dist
set TEMP_BUILD=%TEMP%\ytdl_build

echo.
echo [3/5] Building EXE with PyInstaller (Python 3.12)...
echo       Output: %TEMP_DIST%

"%PY312%" -m PyInstaller ^
    --name "YT Downloader" ^
    --windowed ^
    --noconfirm ^
    %ICON_FLAG% ^
    --add-data "assets;assets" ^
    --hidden-import customtkinter ^
    --hidden-import PIL ^
    --hidden-import yt_dlp ^
    --distpath "%TEMP_DIST%" ^
    --workpath "%TEMP_BUILD%" ^
    main.py

if errorlevel 1 (
    echo [ERROR] PyInstaller failed.
    pause & exit /b 1
)

:: Copy result to project dist\
echo.
echo [4/5] Copying EXE to dist\...
if exist "dist" rmdir /s /q "dist"
xcopy /e /i /q "%TEMP_DIST%\YT Downloader" "dist\YT Downloader\"
if errorlevel 1 ( echo [ERROR] Copy failed. & pause & exit /b 1 )
echo [OK] EXE ready at: dist\YT Downloader\YT Downloader.exe

:: Inno Setup
echo.
echo [5/5] Checking Inno Setup...
set INNO=
if exist "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" set INNO=C:\Program Files (x86)\Inno Setup 6\ISCC.exe
if exist "C:\Program Files\Inno Setup 6\ISCC.exe"       set INNO=C:\Program Files\Inno Setup 6\ISCC.exe

if "%INNO%"=="" (
    echo [!] Inno Setup not found - installer not created.
    echo     Download from: https://jrsoftware.org/isdl.php
    echo     Then run: ISCC.exe installer.iss
) else (
    echo Compiling installer...
    "%INNO%" installer.iss
    if errorlevel 1 (
        echo [ERROR] Inno Setup failed. Add the Output\ folder to antivirus exclusions.
    ) else (
        echo.
        echo ===================================
        echo  Installer: Output\YTDownloader_Setup.exe
        echo ===================================
    )
)

echo.
echo Done! Launch: dist\YT Downloader\YT Downloader.exe
pause
