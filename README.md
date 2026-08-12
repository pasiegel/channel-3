# Channel 3

A Windows/Linux/Mac media frontend inspired by
[anthonycaccese/240-MP](https://github.com/anthonycaccese/240-MP) — a
VCR-styled media player for CRT displays and Raspberry Pi. This is a
from-scratch Python/Tkinter rewrite covering a focused subset of that
app's modules, driven by [mpv](https://mpv.io/) for playback, with a
retro on-screen UI, CRT scanline filters, and a startup color-bar test
pattern.

The name's a nod to the channel you'd flip a TV to for a hooked-up VCR.
See [CHANGELOG.md](CHANGELOG.md) for what's new in each release.

<p align="center">
  <img src="docs/screenshots/main-menu.png" width="49%" alt="Channel 3 main menu">
  <img src="docs/screenshots/player.png" width="49%" alt="Channel 3 video player">
</p>

## Features

- **Local Files** — browse folders of video/audio files and
  `.m3u`/`.m3u8` playlists, with resume-playback and loop support
- **YouTube** — subscribe to channels via their RSS feed, play videos
  through mpv (no browser needed)
- **IPTV** — load an M3U playlist (URL or local file), channel-number
  entry and Up/Down channel-surfing like a TV remote, name search
- **Jellyfin** — browse your server's libraries, real server-side search
- **Weather** — current conditions via the free Open-Meteo API
- Retro CRT look: VCR OSD Mono font, scanline filters (UI and video,
  independently toggleable), a startup color-bars-and-tone test pattern
- On-screen A-Z keyboard for search (remote/gamepad friendly), or just
  type on a physical keyboard — both work interchangeably
- **F12** takes an in-app screenshot at any time (see [Controls](#controls))

## Screenshots

<p align="center">
  <img src="docs/screenshots/settings.png" width="49%" alt="Settings menu">
  <img src="docs/screenshots/settings-player.png" width="49%" alt="Player settings">
</p>

## Platform support

| | Windows | Linux | macOS |
|---|---|---|---|
| Core playback (mpv) | ✅ | ✅ | ✅ |
| Local Files / YouTube / IPTV / Weather / Jellyfin | ✅ | ✅ | ✅ |
| Video Scanlines (mpv shader) | ✅ | ✅ | ✅ |
| UI Scanlines (menu overlay) | ✅ | ❌ | ❌ |
| Jellyfin password encrypted at rest | ✅ (DPAPI) | ❌ (plaintext) | ❌ (plaintext) |
| Private bundled font (no system install needed) | ✅ | ❌ (system font) | ❌ (system font) |
| Startup test-pattern tone | ✅ | ❌ (bars only, silent) | ❌ (bars only, silent) |

The Linux/Mac gaps above come from Windows-only APIs the original
implementation leans on (DPAPI, `AddFontResourceEx`, Tk's
`-transparentcolor` window attribute, `winsound`) that don't have a
built-in cross-platform equivalent. None of them block core functionality
— see [Known limitations](#known-limitations) for specifics.

**⚠️ Jellyfin password on Linux/Mac:** without DPAPI, the password is
stored as **plaintext** in `config.json` on those platforms (still
DPAPI-encrypted on Windows). The app shows an in-app warning the first
time you save one. See [Known limitations](#known-limitations).

**Linux/Mac builds are new and not yet verified on real hardware** — see
[Building from source](#building-from-source) and
[CI / automated builds](#ci--automated-builds) below.

## Running it

**Windows (recommended path):** double-click `Launch.bat`, or run
`dist\Channel3\Channel3.exe` directly. That folder is self-contained —
copy it anywhere (a USB stick, another PC) and it runs without Python
installed.

**Linux:** run `dist/Channel3/Channel3` from a built `dist/Channel3/`
folder (see [Building from source](#building-from-source)). Requires
`libmpv` installed system-wide (`sudo apt install libmpv2` on
Debian/Ubuntu, `sudo dnf install mpv-libs` on Fedora, or your distro's
equivalent). If libmpv can't be found, the app now shows a dialog
explaining how to install it instead of crashing on launch.

**Steam Deck / SteamOS:** SteamOS has no package manager available by
default, so `mpv` isn't there out of the box and needs installing by hand
from Desktop Mode:
```
sudo steamos-readonly disable
sudo pacman -Sy mpv
sudo steamos-readonly enable
```
Re-enabling `steamos-readonly` afterward keeps the OS eligible for normal
SteamOS updates. Not yet tested on real Steam Deck hardware.

**macOS:** open `dist/Channel3.app` (see
[Building from source](#building-from-source)). Requires `mpv` installed
via Homebrew (`brew install mpv`). The build is unsigned, so the first
launch needs Gatekeeper bypassed: right-click the app → **Open**, or run
`xattr -cr Channel3.app` in Terminal first.

On launch you'll briefly see a color-bars-and-tone test pattern (a nod to
old broadcast sign-on screens, and to the "Channel 3" name) before the
main menu — press any key to skip it early, or just wait a few seconds.

## Building from source

All platforms need Python 3.12+ and, outside Windows, a system-installed
`mpv`/`libmpv`.

```bash
python -m venv venv
```

**Windows** (needs `lib\libmpv-2.dll` — see note below):
```bat
venv\Scripts\pip install -r requirements.txt pyinstaller
venv\Scripts\python run.py          rem run from source
build_exe.bat                       rem build dist\Channel3\Channel3.exe
```

`lib\libmpv-2.dll` isn't in this repo — at ~114MB it's over GitHub's
100MB file-size limit, and there's no single stable "latest" download URL
for it the way there is for yt-dlp. Download a 64-bit dev build from
[sourceforge.net/projects/mpv-player-windows](https://sourceforge.net/projects/mpv-player-windows/files/)
(look under the `libmpv/` folder for the newest `mpv-dev-x86_64-*.7z` and
extract `libmpv-2.dll` from it) and place it at `lib\libmpv-2.dll` before
running from source or building on Windows.

**Linux** (needs `libmpv2`/`mpv-libs` installed via your package manager first):
```bash
venv/bin/pip install -r requirements.txt pyinstaller
venv/bin/python run.py              # run from source
./build_linux.sh                    # build dist/Channel3/Channel3
```

**macOS** (needs `brew install mpv` first):
```bash
venv/bin/pip install -r requirements.txt pyinstaller
venv/bin/python run.py              # run from source
./build_mac.sh                      # build dist/Channel3.app
```

Each build script bundles `lib/VCR_OSD_MONO.ttf`, `lib/app_icon.ico`, and
`lib/scanline.glsl` into the output, and downloads/bundles the
platform-appropriate standalone `yt-dlp` binary. Windows additionally
bundles `lib/libmpv-2.dll`, since Linux/Mac instead rely on a
system-installed mpv library. Builds are `--onedir` (a folder), not
`--onefile` — the folder is portable and starts instantly, at the cost
of being a folder rather than a single file to copy around; on macOS
`--onedir` + `--windowed` produces a proper `Channel3.app` bundle.

To test a build non-interactively, run it with `MP240_SMOKE_TEST=1` set
(cycles every screen and exits) or `MP240_SMOKE_TEST_DEEP=1` plus
`MP240_TEST_VIDEO=<path>` and `MP240_TEST_CITY=<name>` (also exercises
real mpv playback and a real weather API call — useful for catching
packaging issues like a missing library or missing certifi bundle that
screen construction alone wouldn't catch).

## CI / automated builds

`.github/workflows/build.yml` builds all three platforms on every push to
`main`, on every pull request, and by hand via the Actions tab — each
platform's build is uploaded as a workflow artifact (not a public
release, just attached to that workflow run — see below for that).
`lib/libmpv-2.dll` is checked into the repo via Git LFS, and the
Windows leg's `actions/checkout` step uses `lfs: true` to pull the real
file rather than a small LFS pointer.

**Cutting a release:** push a tag matching `v*` (e.g. `v1.0.0`) —
that additionally zips each platform's build and publishes them to a new
GitHub Release (auto-generated release notes from the commits since the
last tag). This is a separate `release` job gated on
`startsWith(github.ref, 'refs/tags/v')`, with its own `contents: write`
permission (needed for `softprops/action-gh-release` to actually create
the release — GitHub's default token permissions are read-only otherwise
and this step would fail with a 403). `commit_and_push.ps1` can create
and push the tag for you as part of a normal commit — see below.

## Controls

- Menus/lists: **↑ / ↓** move selection, **Enter** select, **Esc** back
- Settings screens: **↑ / ↓** move between rows, **◄ / ►** change a `<VALUE>`
  toggle (wraps around), **Enter** activate a row (open a sub-screen, or
  advance a toggle same as ►), **Esc** back
- In the player: **Space** pause/play, **←/→** seek 5s, **+/-** volume
  (top-row or numpad), **Esc** stop and go back. The `[STATE] TITLE` bar
  shows briefly on play/pause/resume, then fades out on its own instead of
  staying on screen.
- **While playing an IPTV channel specifically**, **↑/↓** switch to the
  next/previous channel by number (wraps around at the ends) instead of
  controlling volume — like a TV remote's CH+/CH-. This only applies to
  IPTV; Up/Down do nothing during Local Files/YouTube/Jellyfin playback.
- **A** cycles audio tracks (skips mpv's built-in OSC button, which can be
  hard to hit reliably at some window sizes) — the overlay shows the new
  track, e.g. `[AUDIO] 2/2 COMMENTARY`. **C** cycles aspect/stretch mode:
  original → stretch-to-fill-window → 4:3 → 4:3 crop → 16:9 → back to
  original, resetting to original on every new video/channel. (mpv's own
  OSC has no crop tool at all — that was custom-built in the original app
  — so this is a from-scratch equivalent using mpv's
  `video-aspect-override`.) **4:3 crop** is different from plain **4:3**:
  plain 4:3 stretches/letterboxes the picture to fit a 4:3 frame (may
  distort or add bars), while 4:3 crop keeps the source's true proportions
  and instead zooms in and crops off the left/right edges until what's
  left fills a 4:3 frame — no stretching, at the cost of losing the
  cropped-off sides (via mpv's `video-zoom`).
  **S** cycles subtitle tracks, including an OFF state in the cycle
  (unlike Audio, "no subtitles" is a normal thing to want): OFF → track 1
  → track 2 → ... → OFF.
- **Search screens (IPTV / Jellyfin)** — you can either navigate the
  on-screen A-Z keyboard with arrow keys + Enter, *or* just type on a
  physical keyboard (letters, digits, space, Backspace all work directly)
  — whichever's easier. Both work at the same time.
- **F12** takes a screenshot of the current window — menus, settings, or
  the player (including whatever mpv is actually showing, aspect/crop mode
  and all) — and saves it as a timestamped PNG in a `screenshots\` folder
  next to the exe (created on first use). A brief `SCREENSHOT SAVED`
  notice confirms it. Handy for pulling documentation images straight out
  of the app instead of using an external screenshot tool.

## Configuring modules

Open **Settings** from the main menu — it's a category list (Local Files /
YouTube / IPTV / Weather / Jellyfin / Player / Updates), each opening its
own screen of settings rows. Toggle-style settings (like Loop/Resume
Playback) apply and save immediately when changed with ◄/►/Enter — there's
no separate Save step. Rows that show free text (a folder list, feed list,
city, server URL, etc.) open a themed sub-screen or text-entry popup when
you press Enter on them. The text-entry popup uses the same on-screen
keyboard as the search screens (letters, digits, `. : / - _ @`, arrow
keys + Enter, or just type on a physical keyboard) — remote/gamepad
friendly for every settings field, not just search.

- **Local Files** — **Media Folders** (add/remove folders to browse; video/
  audio files and `.m3u`/`.m3u8` playlists), **Loop Playback** (ON/OFF),
  **Resume Playback** (ASK/ON/OFF — see below)
- **YouTube** — **Channel Feeds**, format:
  `https://www.youtube.com/feeds/videos.xml?channel_id=UC...`
  (find a channel's ID by viewing the channel page source, or via services like commentpicker's channel-id lookup)
- **IPTV** — **Playlist Source** (a playlist URL or local `.m3u`/`.m3u8` path).
  Channels are numbered from each entry's `tvg-chno` if present, else
  auto-assigned; type a channel number while browsing to jump to it.
  Select **[ SEARCH CHANNELS ]** at the top of the list to filter by name
  using an on-screen A-Z keyboard (arrow keys move, Enter types, ► DONE
  applies, Esc cancels) — no physical keyboard needed, remote/gamepad
  friendly like the rest of the app.
- **Weather** — **City** (uses free Open-Meteo APIs, no key needed)
- **Jellyfin** — **Server URL**, **Username**, **Password**. From the
  Jellyfin screen itself, select **[ SEARCH LIBRARY ]** at the top of
  Libraries to search your whole server by name (same on-screen keyboard
  as IPTV) — this is a real server-side search (`searchTerm`, filtered to
  video item types for speed), not just filtering what's already loaded.
- **Player** — **Fullscreen** (ON/OFF), **UI Scanlines** (ON/OFF, Windows
  only — see [Platform support](#platform-support)) — a CRT-scanline
  overlay across the app's own menus, **Video Scanlines** (ON/OFF) — a
  real GLSL shader applied to actual video playback via mpv, works on all
  platforms. The two are independent and use completely different
  mechanisms (see Notes below) since Tkinter can't render on top of mpv's
  video output or vice versa. **Text Size** (SMALL/MEDIUM/LARGE/EXTRA
  LARGE) scales all of the app's own UI text (menus, settings, dialogs,
  the on-screen keyboard, etc.) — **changing it needs an app restart to
  take effect** (a toast confirms this when you change it), since every
  screen's widgets are only ever built once and reused for the rest of
  the app's life. **In Fullscreen**, text additionally auto-scales
  relative to your actual screen resolution (a "10-foot UI" — legible
  from across a room on a TV, not just sized for reading a foot away like
  a desktop window), stacked on top of whatever Text Size you picked; it
  never shrinks below the windowed size, and is capped well short of
  overflowing any row. This also means toggling **Fullscreen** applies
  the window-size change immediately, but text won't rescale to match
  until you restart (its own toast says so when you flip it).
- **Updates** — shows the bundled **yt-dlp** version and a **Check For
  Updates** row. Checks GitHub's latest yt-dlp release; if newer, asks to
  confirm before downloading and replacing the bundled binary in place —
  no app restart needed, since mpv shells out to it fresh on every use.

Settings are saved to `config.json` in this folder (created on first save).

**Resume Playback:** for local video/audio files (not playlists, YouTube,
or Jellyfin), position is saved every few seconds and on exit. Reopening a
file with a saved position behaves per the **Resume Playback** setting:
`ASK` prompts (Enter=resume, Esc=start over), `ON` always resumes silently,
`OFF` never does. A file's saved position clears once it plays to the end.

**Jellyfin password storage:** on Windows, the password is encrypted at
rest with Windows DPAPI (tied to your Windows login — the encrypted value
in `config.json` is useless if copied to another PC or user account). On
Linux/Mac, there's no built-in DPAPI equivalent, so the password is stored
as **plaintext** instead (the app shows a one-time in-app warning when you
save one on those platforms). Either way it's encryption, not hashing:
Jellyfin's login API needs the real password to authenticate, so it has to
be reversible. The password field in Settings is always blank when you
open the screen (even if one's saved) — leave it blank and hit Save to
keep the existing password, or type a new one to replace it. Configs saved
before this feature existed (plaintext password) are auto-migrated to
encrypted form (Windows) the next time the app starts.

## YouTube playback

Video playback for YouTube (and any non-direct-file URL) is handled by mpv's
built-in `ytdl_hook`, which shells out to a program named `yt-dlp` on PATH.

- **In a built app:** a standalone `yt-dlp` binary for the target platform
  (a real self-contained executable, downloaded from yt-dlp's GitHub
  releases — not the pip package, which is just a thin wrapper that
  depends on the venv) is bundled into `lib/` at build time.
- **Running from source:** the pip-installed `yt-dlp` package in
  `venv`'s Scripts/bin folder is used instead.

If YouTube playback ever stops working, it's almost always because
yt-dlp's extractor needs updating. From source:
`venv/bin/pip install -U yt-dlp` (or `venv\Scripts\pip` on Windows). For a
built app, use **Settings → Updates → Check For Updates**, or manually
download a fresh binary for your platform from
`https://github.com/yt-dlp/yt-dlp/releases/latest` (`yt-dlp.exe` on
Windows, `yt-dlp` on Linux, `yt-dlp_macos` on Mac) over the one in `lib/`
and rebuild (or drop it straight into the built app's `lib/` folder to
patch an existing build in place).

## Project layout

```
run.py                  entry point
build_exe.bat            builds the Windows exe via PyInstaller
build_linux.sh            builds the Linux binary via PyInstaller
build_mac.sh               builds the macOS .app via PyInstaller
Launch.bat                runs the built Windows exe
Run-From-Source.bat        runs from source via the venv (Windows)
.github/workflows/build.yml  CI: builds all 3 platforms, publishes releases on tags
app/
  main.py                App shell / screen manager / smoke-test modes
  config.py               JSON-backed settings (config.json)
  crypto.py                Password-at-rest encryption (DPAPI on Windows,
                            plaintext elsewhere -- see Notes)
  paths.py                 Frozen-vs-dev path resolution (BASE_DIR, LIB_DIR)
  theme.py                Retro color palette + cross-platform font
                            fallback chain + color lerp
  ui.py                   Screen base classes (RetroListScreen)
  settings_ui.py            SettingsRowScreen base (the <VALUE> toggle-row UI)
  dialogs.py                Themed modal popups: ask_text, ask_confirm, ask_resume
  player.py                mpv-embedded playback view + resume/loop/OSC theming
  mpv_bootstrap.py         Puts lib/ on PATH before `import mpv`
  font_bootstrap.py         Loads lib/VCR_OSD_MONO.ttf privately (Windows only)
  updater.py                Checks/installs yt-dlp updates from GitHub releases
  keyboard_ui.py             OnScreenKeyboard: letters/digits/symbols grid used by search screens and every settings text-entry dialog
  scanlines.py               ScanlineOverlay: transparent-window CRT effect (Windows only)
  screenshot.py               F12 screenshot capture (all platforms)
  modules/
    local_files.py, youtube.py, iptv.py, weather.py, jellyfin.py, settings.py,
    test_pattern.py
lib/
  libmpv-2.dll             Bundled libmpv (Windows only -- Linux/Mac use
                            the system-installed library instead)
  yt-dlp*                   Standalone yt-dlp binary for the current platform
                            (see YouTube section) -- kept up to date via
                            Settings > Updates
  VCR_OSD_MONO.ttf          The original app's authentic font
  app_icon.ico               Window icon (all platforms, via Pillow -- see Notes)
  scanline.glsl               Original mpv shader for Video Scanlines
docs/
  screenshots/               Screenshots used in this README
venv/                     Python virtual environment
dist/                     Built output (Channel3/ on Windows/Linux,
                            Channel3.app on Mac) -- self-contained, portable
```

## Known limitations

- Not a pixel-accurate clone of the original QML/C++ app — this is a
  from-scratch Python rewrite covering a subset of its modules
  (no Plex, Emby, NFC reader, or Ambient mode yet).
- The authentic **VCR OSD Mono** font is bundled (`lib/VCR_OSD_MONO.ttf`).
  On Windows it's loaded privately at startup via `AddFontResourceEx` (no
  manual font install needed, and it doesn't affect any other app on the
  system). Linux/Mac don't have a stdlib equivalent for a private,
  process-scoped font install, so on those platforms the app falls back to
  whatever monospace font is actually installed (tries Consolas → Menlo →
  DejaVu Sans Mono → Courier New → Tk's built-in `TkFixedFont`, in that
  order) unless you happen to have VCR OSD Mono installed system-wide
  yourself.
- mpv's own on-screen controller (play/pause/seek bar/audio-track buttons,
  shown on mouse movement over the video) is retinted toward the app's
  blue/cyan palette via mpv script-opts, but its layout is mpv's own —
  it isn't a pixel-match for the original's playback overlay.
- Jellyfin playback uses direct-stream URLs (no transcoding negotiation),
  so it works best for formats your system's mpv build can already decode
  natively. Jellyfin items aren't currently resume-tracked (only Local
  Files are).
- On Linux, the app depends on a system-installed `libmpv` (see
  [Running it](#running-it)) rather than bundling its own like the Windows
  build does — Linux shared-library portability across distros is fragile
  enough that bundling isn't worth the risk yet. This is a real problem on
  immutable/no-package-manager distros like Steam Deck's SteamOS, which
  needs a manual one-time `pacman` install (see above). If libmpv still
  can't be found, the app shows a diagnostic dialog instead of crashing.
- **UI Scanlines** are a borderless, always-on-top, click-through Toplevel
  window using Tk's Windows-only `-transparentcolor` attribute so the real
  menu content shows through underneath — there's no portable Tk
  equivalent for true colorkey window transparency on X11/Aqua, so this
  effect is **Windows only**; the Settings row shows "(Windows Only)" and
  is a no-op elsewhere. It tracks the main window's position/size and is
  automatically hidden during video playback (video gets Video Scanlines
  instead, a real effect on the actual pixels via mpv, which works
  everywhere).
- **Video Scanlines** load `lib/scanline.glsl` — an original shader (not a
  third-party one) using mpv's `glsl-shaders` hook format, darkening every
  other output row. It's a live-settable mpv property, so toggling the
  setting takes effect on your next play — no app restart needed. This
  works identically on all three platforms since it's entirely mpv's own
  rendering, not a Tkinter effect.
- **App icon** is set via Tk's `iconphoto()` (the one icon-setting API
  that behaves the same on Windows/Linux/Mac), fed a `PhotoImage` that
  Pillow decodes directly from the bundled `.ico` at startup — no separate
  per-platform icon asset needed. On macOS this sets the window's own
  icon but not necessarily the Dock icon, since Dock icons normally come
  from a bundle's `Info.plist`/`.icns`, which this project doesn't
  currently generate.
- The exe/binary is built `--onedir` (a folder), not `--onefile`.
  libmpv-2.dll alone is ~120MB on Windows, so a onefile build would have
  to re-extract it on every launch — onedir just runs it in place, so
  `dist\Channel3\` is ~165MB on Windows but starts instantly. Copy the
  whole `dist\Channel3\` folder together; `Channel3.exe` alone won't run
  without `_internal\`. Linux/Mac builds are smaller since they don't
  bundle libmpv.
- When running a built app, `config.json` is written next to the
  executable (inside `Channel3.app/Contents/MacOS/` on Mac, matching how
  `sys.executable` resolves there), so settings persist across rebuilds as
  long as you don't delete that file. On Mac this means writing into the
  app bundle itself, which won't work if the app is installed somewhere
  requiring elevated permissions to modify (e.g. `/Applications` without
  running as an admin) — a known rough edge inherited from carrying the
  same "config lives next to the binary" design across all three
  platforms rather than special-casing Mac's usual
  `~/Library/Application Support/` convention.
- **macOS builds are unsigned** (no Apple Developer account/notarization
  set up) — Gatekeeper will block the first launch. See
  [Running it](#running-it) for the bypass.
