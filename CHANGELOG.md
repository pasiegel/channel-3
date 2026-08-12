# Changelog

All notable changes to this project are documented here. Format loosely
follows [Keep a Changelog](https://keepachangelog.com/).

## [Unreleased]

### Added
- The on-screen keyboard (previously only in IPTV/Jellyfin library search)
  now also drives every settings text-entry dialog -- Jellyfin Server URL/
  Username/Password, IPTV Playlist Source, Weather City, YouTube Channel
  Feed URL/Name -- instead of a plain text box that needed a physical
  keyboard. It gained a digits row, a `. : / - _ @` symbols row (for URLs
  and paths), and a SHIFT key for letter case; physical typing still works
  too and preserves exact case (unlike the search screens, which
  intentionally uppercase typed input to match the retro all-caps look).

### Fixed
- Channel 3 crashed instantly on startup, with no visible error, on any
  Linux system where libmpv isn't discoverable via the system package
  manager -- notably Steam Deck's SteamOS, which has none available by
  default. Now shows a dialog explaining how to install it (with
  SteamOS-specific steps) instead of a bare traceback with no console to
  see it on.

## [0.0.3] - 2026-08-11

### Fixed
- The Windows build's bundled `lib/libmpv-2.dll` was the ~1KB Git LFS
  pointer file instead of the real ~114MB binary in the 0.0.2 release --
  `actions/checkout`'s `lfs: true` had reverted back to commented-out
  (a fix applied directly once before, but never carried back into the
  dev project this repo gets synced from, so a later sync silently
  undid it). Re-applied in the dev project itself this time, not just
  the repo clone, so it can't be lost the same way again.

## [0.0.2] - 2026-08-11

### Added
- `.gitattributes` normalizing line endings (`text=auto eol=lf`) across
  platforms and CI runners, and marking binary assets (`.ico`, `.ttf`,
  `.exe`) as binary so they're never touched by that normalization.
- This changelog.

### Fixed
- The CI release job only triggered on `v`-prefixed tags (`v1.0.0`), but
  this project's actual tags are the bare `X.Y.Z` form (e.g. `0.0.1`) --
  it would never have fired. Now triggers on any tag push
  (`github.ref_type == 'tag'`), regardless of naming convention.
- Removed the `paths:` filter from the build workflow's push trigger --
  GitHub applies `paths:` filtering to tag pushes too, which could have
  silently skipped a release build for a tag pushed on a commit that
  didn't happen to touch a tracked path (e.g. re-tagging an
  already-pushed commit). Every push now always triggers a build.

## [0.0.1] - 2026-08-11

Initial release.

### Added
- Local Files, YouTube (RSS), IPTV, Weather, and Jellyfin modules, in a
  retro VCR-OSD-styled Tkinter UI driven by mpv, with the bundled
  "VCR OSD Mono" font.
- CRT scanline effects: a menu overlay (Windows only) and a real GLSL
  shader applied to actual video playback via mpv (all platforms),
  independently toggleable.
- Startup color-bars-and-tone test pattern.
- On-screen A-Z keyboard for search screens, usable alongside physical
  keyboard typing.
- Aspect/crop cycling: original / stretch / 4:3 / 4:3 crop (zoom+crop,
  no distortion) / 16:9.
- Audio and subtitle track cycling.
- IPTV channel-number entry and Up/Down channel-surfing.
- Jellyfin real server-side library search.
- Resume/loop playback for local files.
- Jellyfin password encrypted at rest via Windows DPAPI (plaintext with
  an in-app warning on Linux/Mac, which don't have a DPAPI equivalent).
- F12 in-app screenshot capture, saved to a `screenshots/` folder next to
  the app.
- Text Size setting (SMALL/MEDIUM/LARGE/EXTRA LARGE); Fullscreen
  additionally auto-scales text relative to actual screen resolution
  (a "10-foot UI" boost on top of the manual preset).
- Cross-platform support: Linux and macOS builds alongside Windows (with
  documented platform-specific limitations -- see README's Platform
  support table).
- GitHub Actions CI building all three platforms on every push, with
  tag-triggered releases.

### Fixed
- Several crashes where a caught exception's message was referenced
  inside a callback deferred via `self.after(...)` (e.g. Jellyfin login
  failures, IPTV playlist load errors) -- Python unbinds an
  `except ... as e` name as soon as the block exits, so referencing `e`
  from a callback that runs later raised `NameError` instead of showing
  the actual error.
