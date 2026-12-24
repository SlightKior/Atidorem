# Atidorem Changelog

## v0.1.0 — 2026-12-24

- Fork and rebrand Merodita as Atidorem, with a separate app identity and data folder.
- Preserve the complete Merodita music feature set and carry over its 52-test suite.
- One-time import from `%LOCALAPPDATA%\Merodita` into `%LOCALAPPDATA%\Atidorem`.
- Add a Video menu to launch Atidorem Media for Bilibili and local video.
- Atidorem Media uses system Edge WebView2 / pywebview because PySide6 Qt WebEngine cannot decode H.264/AAC.
- Real-time video WebAudio chain: target-curve FIR with peak-safe preamp, Crossfeed, room reverb, channel balance and L/R trim.
- Media control bar with local video, Bilibili, F11 fullscreen, audio effect toggle and close.
- F11 fullscreen in the music main window, window control button, and fullscreen in Atidorem Media.
- New purple Atidorem artwork as application and shortcut icon.
- Technical validation and product plan in `docs/TECH_VALIDATION_V0.1.md` and `PROJECT.md`.
