# Atidorem Changelog

## v0.2.0 — 2026-12-24

- 主界面重构：顶部品牌图标、“音乐 / B站”模式标签；默认进入 B站页面，音乐页面一键切换。
- B 站和本地视频嵌入主窗口的原生 WebView2 控件，不再启动独立媒体窗口或辅助进程。
- 内嵌浏览器工具条：后退、前进、刷新、地址栏、B站、登录、本地视频、实时音效开关、状态、全屏。
- 全屏隐藏顶栏和浏览器工具条，F11/Esc 和页面内按键桥接可退出；保留原生窗口控制和圆角/最大化行为。
- 默认主题改为“星云紫”，海蓝旧默认一次性迁移为紫色；音乐界面、侧栏、效果按钮、素材库和对话框同步换色。
- 音乐/视频模式互斥播放，切换时暂停另一个播放器。
- v0.1 的独立 Atidorem Media 方案标记为历史；pywebview 仅用于加载 WebView2 SDK 的 .NET 程序集。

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
