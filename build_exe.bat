@echo off
cd /d "%~dp0"

rem PyInstaller's --onedir COLLECT step deletes and recreates the whole
rem dist\Channel3\ folder on every build, which would wipe config.json (and
rem the Jellyfin credentials in it). Back it up and restore it after.
if exist "%~dp0dist\Channel3\config.json" (
    copy /y "%~dp0dist\Channel3\config.json" "%~dp0config.json.rebuild-backup" >nul
)

"%~dp0venv\Scripts\pyinstaller.exe" --noconfirm --name "Channel3" --onedir --windowed ^
  --add-binary "%~dp0lib\libmpv-2.dll;lib" ^
  --add-binary "%~dp0lib\yt-dlp.exe;lib" ^
  --add-binary "%~dp0lib\VCR_OSD_MONO.ttf;lib" ^
  --add-binary "%~dp0lib\app_icon.ico;lib" ^
  --add-binary "%~dp0lib\scanline.glsl;lib" ^
  --icon "%~dp0lib\app_icon.ico" ^
  --collect-all feedparser ^
  --collect-all certifi ^
  --distpath "%~dp0dist" ^
  --workpath "%~dp0build" ^
  --specpath "%~dp0." ^
  "%~dp0run.py"

if exist "%~dp0config.json.rebuild-backup" (
    move /y "%~dp0config.json.rebuild-backup" "%~dp0dist\Channel3\config.json" >nul
    echo Restored config.json into the new build.
)

echo.
echo Build complete: dist\Channel3\Channel3.exe
rem Skip the pause on CI (GitHub Actions sets CI=true) -- there's no one
rem there to press a key, and it would otherwise hang the job.
if not defined CI pause
