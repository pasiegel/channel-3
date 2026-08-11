#!/usr/bin/env bash
# Builds the macOS build via PyInstaller. Mirrors build_exe.bat's structure,
# with platform differences:
#   - No bundled libmpv -- relies on the system package (see README's Mac
#     prerequisites: `brew install mpv`), found by python-mpv the same way
#     as on Linux.
#   - yt-dlp's macOS standalone binary is fetched fresh here (see
#     build_linux.sh for why this isn't checked into lib/).
#   - --windowed on macOS makes PyInstaller produce a proper Channel3.app
#     bundle (not just a raw onedir folder) -- that's PyInstaller's normal
#     behavior for GUI apps on this platform, not something built here.
#     There's no lib/app_icon.icns yet, so the app runs with Tk's/no dock
#     icon rather than a custom one; the in-app titlebar icon still uses
#     app_icon.ico via Pillow (see App._apply_icon in app/main.py).
#   - The build is unsigned -- first launch will need macOS Gatekeeper
#     bypassed (right-click > Open, or `xattr -cr Channel3.app`). See
#     README.
#
# NOT tested on an actual Mac as of writing -- this dev environment is
# Windows-only. Verify via the GitHub Actions macOS runner (or by hand)
# before trusting a release built from this script.
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -f lib/yt-dlp_macos ]; then
    echo "Fetching yt-dlp (macOS) into lib/..."
    curl -L -o lib/yt-dlp_macos "https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp_macos"
    chmod +x lib/yt-dlp_macos
fi

# PyInstaller's onedir COLLECT step deletes and recreates dist/Channel3.app/
# on every build, which would wipe config.json -- back it up and restore it
# after, same as build_exe.bat does for the Windows build.
if [ -f "dist/Channel3.app/Contents/MacOS/config.json" ]; then
    cp "dist/Channel3.app/Contents/MacOS/config.json" config.json.rebuild-backup
fi

venv/bin/pyinstaller --noconfirm --name Channel3 --onedir --windowed \
  --add-binary "lib/yt-dlp_macos:lib" \
  --add-binary "lib/VCR_OSD_MONO.ttf:lib" \
  --add-binary "lib/app_icon.ico:lib" \
  --add-binary "lib/scanline.glsl:lib" \
  --collect-all feedparser \
  --collect-all certifi \
  --distpath dist \
  --workpath build \
  --specpath . \
  run.py

if [ -f config.json.rebuild-backup ]; then
    mv config.json.rebuild-backup "dist/Channel3.app/Contents/MacOS/config.json"
    echo "Restored config.json into the new build."
fi

echo
echo "Build complete: dist/Channel3.app"
