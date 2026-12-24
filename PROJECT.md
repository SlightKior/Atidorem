# Atidorem 立项说明

- 产品名：Atidorem（Merodita 倒序去掉 m）
- 当前版本：v0.1.0
- 工作区：`D:\AprojectAtidorem`
- 前代：Merodita（保留在 `D:\SonnetAudio` 与 E 盘 Merodita 安装位置，不覆盖）

## 产品定位

Atidorem 是一个本地优先的耳机听感工作台：

1. 音乐模式：完整继承 Merodita，用源/目标耳机曲线补偿、分段目标、A/B、手动 PEQ、区间响度、Crossfeed、空间混响和预渲染来做深度耳机试听。
2. 媒体模式：在同一个应用入口打开 B 站网页或本地视频，用当前耳机曲线和实时空间效果听视频。

v0.1 的目标不是做万能浏览器，而是验证 **视频声音经过 Atidorem DSP 之后是否可用**，并把可回退的实验功能隔离在稳定音乐播放器之外。

## 版本目标（v0.1）

- [x] 新建独立 Atidorem 包和安装身份，不覆盖 Merodita。
- [x] 保留 Merodita 音乐功能、数据结构和设置（52 项测试）。
- [x] B 站公共视频可在 Atidorem Media 中播放，并能接管实际非静音音频。
- [x] 本地视频可在 Atidorem Media 中播放。
- [x] 视频效果：目标曲线 FIR、Crossfeed、空间混响、左右声道增益、音效总开关。
- [x] 全屏：主窗口 F11/全屏按钮；媒体窗口 F11/Esc、工具条和原生全屏。
- [x] 技术验证记录、安装版和便携版交付。
- [ ] 登录真实 B 站账号的端到端复核（需用户扫码，程序提供官方登录页）。
- [ ] 视频的整首自动等响度、手动 PEQ、区间响度。

## 技术路线

### 音乐模式（稳定链路，继承 Merodita）

整首音频解码 → 目标 FIR → 手动 EQ → Crossfeed/空间混响/声道 → K 加权响度匹配 → 播放。启动后台预热 DSP，预渲染相邻歌曲并使用内存 LRU 缓存。

### 媒体模式（实验链路）

独立 Atidorem Media 辅助进程 → pywebview / Edge WebView2 → 页面 `<video>` → `createMediaElementSource` → WebAudio 实时图 → 系统输出。页面内 WebAudio 处理保证与视频同源同步，避免系统回环采集。

曾尝试 Qt WebEngine，但 PySide6 构建缺少 H.264/AAC，B 站直接显示不支持；该路线已记录在 [docs/TECH_VALIDATION_V0.1.md](docs/TECH_VALIDATION_V0.1.md) 并放弃。

## 数据与命名

- 新应用文件夹：`%LOCALAPPDATA%\Atidorem`。
- 数据库：`atidorem.db`；首次启动时若为空，会从 `%LOCALAPPDATA%\Merodita` 做一次性导入，并重写数据库内的素材绝对路径。原 Merodita 数据不删除。
- 新安装 AppId 与 Merodita 分离，安装到 `E:\Atidorem` 不影响 `E:\Merodita`。
- 新程序图标沿用用户提供的角色图（圆角方形）。

## 后续路线

### v0.2

- 媒体窗口嵌入主窗口或提供统一标题栏；把入口从独立进程进一步整合。
- 视频手动 EQ、分段目标、音量/响度策略。
- 媒体窗口与主设置的实时联动。

### v0.3

- 优化 B 站页面适配和登录体验。
- 字幕、本地格式和播放列表。
- 实时效果的延迟/音画同步测试工具。

### 更长期

- 探索 WebView2 原生宿主嵌入 Qt、Windows 音频路由与更多流媒体适配。
- 在不改变音乐链路品质的前提下持续考虑更快的渲染和缓存。
