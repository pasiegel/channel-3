#!/usr/bin/env bash
# Builds the Linux onedir binary via PyInstaller. Mirrors build_exe.bat's
# structure, with two platform differences:
#   - No bundled libmpv -- Linux relies on the system package (see README's
#     Linux prerequisites: `apt install libmpv2` / `dnf install mpv-libs`
#     / etc.), found by python-mpv via ctypes.util.find_library() same as
#     any other Linux shared library.
#   - yt-dlp's Linux standalone binary is fetched fresh here rather than
#     checked into lib/ (lib/yt-dlp.exe is Windows-only; keeping a second
#     platform binary in the repo isn't worth it when it's one curl call).
#
# NOT tested on an actual Linux machine as of writing -- this dev environment
# is Windows-only. Verify via the GitHub Actions Linux runner (or by hand)
# before trusting a release built from this script.
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -f lib/yt-dlp ]; then
    echo "Fetching yt-dlp (Linux) into lib/..."
    curl -L -o lib/yt-dlp "https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp"
    chmod +x lib/yt-dlp
fi

# PyInstaller's onedir COLLECT step deletes and recreates dist/Channel3/ on
# every build, which would wipe config.json -- back it up and restore it
# after, same as build_exe.bat does for the Windows build.
if [ -f dist/Channel3/config.json ]; then
    cp dist/Channel3/config.json config.json.rebuild-backup
fi

venv/bin/pyinstaller --noconfirm --name Channel3 --onedir --windowed \
  --add-binary "lib/yt-dlp:lib" \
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
    mv config.json.rebuild-backup dist/Channel3/config.json
    echo "Restored config.json into the new build."
fi

echo
echo "Build complete: dist/Channel3/Channel3"
