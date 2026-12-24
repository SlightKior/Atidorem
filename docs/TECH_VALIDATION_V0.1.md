# Atidorem v0.1 技术验证记录

日期：2026-12-24
环境：Windows，PySide6 6.12.1 / Qt 6.14 Chromium，Microsoft Edge WebView2 Runtime 159.0.4402.78，Python 3.13。

> 历史记录：本文描述 v0.1 的独立媒体辅助窗口。v0.2 已把相同 WebView2 音频路径改为主窗口内的 CoreWebView2Controller 原生子窗口，独立窗口已移除；v0.2 设计见 [DESIGN_V0.2.md](DESIGN_V0.2.md)。

## 结论

Atidorem v0.1 的媒体路线可行，采用 **Edge WebView2 + 页面内 WebAudio**。音乐部分完整继承 Merodita 2.15 的离线渲染链路；媒体部分是独立的实时实验链路。

## 关键验证与决策

### 1. Qt WebEngine 被否决

实测 PySide6 自带的 Qt WebEngine：

- `MediaSource.isTypeSupported('video/mp4; codecs="avc1.42E01E, mp4a.40.2"')` 返回 `false`。
- 本地 H.264/AAC MP4 返回 `DEMUXER_ERROR_NO_SUPPORTED_STREAMS`。
- Bilibili 页面显示“您当前的浏览器不支持 HTML5 播放器”。
- Bilibili 页面 DOM 中没有可接管的 `<video>`。

原因是 PySide6 的 Chromium 构建没有 H.264/AAC 专有编解码器。因此 Atidorem v0.1 不把 Qt WebEngine 作为媒体后端，避免引入一个无法播放主流 B 站视频的浏览器窗口。

### 2. WebView2 + pywebview 可行

使用系统 Edge WebView2（pywebview 6.2.1）验证：

- Bilibili 公共视频页面加载成功并实际播放：`video.currentTime` 持续增长，`readyState=4`，无媒体错误。
- `createMediaElementSource(video)` 成功，`AudioContext.state=running`。
- 在 Bilibili 页面把视频取消静音后，WebAudio 图的输出 RMS 约为 0.052；未处理源 RMS 约为 0.044。说明确实拿到了非静音音频。
- 插入教室混响（26784 帧脉冲响应）和标准 Crossfeed 后，RMS 有明显变化，图保持运行。
- 本地 MP4（640×360，H.264/AAC）在 WebView2 中播放成功；打开仅有声道增益的图时 raw/output RMS 均约为 0.0886。
- 以当前 Merodita 数据中的源/目标曲线生成 32768 taps FIR，并加教室混响 IR，配置 JSON 约 1.92 MB；成功注入 Bilibili 页面，`hasTarget=true`、`context=running`，视频无错误。
- pywebview `Window.toggle_fullscreen()` 调用成功，进入/退出全屏状态可切换。

### 3. 实时音频路径

```
video element (Bilibili or local file)
  -> MediaElementAudioSourceNode
  -> optional target FIR ConvolverNode (peak-safe preamp)
  -> optional Crossfeed (Biquad low-pass + Delay + Gain matrix)
  -> optional room ConvolverNode dry/wet mix
  -> optional L/R gain matrix (balance + trim)
  -> destination
```

- 音频数据留在 Edge/Chromium 的 WebAudio 图内，不回到 Python，避免跨进程拷贝和额外延迟。
- 音频效果由 `atidorem/assets/media_web_audio.js` 执行，经 `window.evaluate_js` 注入页面；页面自身继续负责视频解码和渲染。
- 打开媒体窗口时由主程序生成 `media_viewer_config.json`，包含当前源/目标 FIR、Crossfeed 参数、混响 IR 和声道增益。
- 媒体窗口运行在独立辅助进程，避免实验性 WebView2 事件循环影响稳定音乐主窗口。主窗口的“音乐”和“视频”不会同时出声。

## v0.1 已实现

- 保留 Merodita 全部音乐、耳机曲线补偿、队列、Crossfeed、空间混响、预渲染、数据迁移和设置功能（52 项测试通过）。
- 主窗口顶部“视频”菜单：B 站、B 站登录、打开本地视频。
- Atidorem Media（WebView2）窗口：B 站正常登录页/播放、本地 MP4 等系统可解码视频。
- 媒体窗口工具条：本地视频、B 站、全屏 F11、实时音效开关、关闭。
- 主窗口 F11、标题栏全屏按钮；媒体窗口 F11/Esc 和 pywebview 全屏切换。
- 使用当前目标曲线 FIR、Crossfeed、空间混响、左右声道增益；支持音效总开关做原声/效果对比。

## v0.1 未实现 / 后续里程碑

- 视频路径的完整手动 PEQ、区间响度、整首 K 加权自动等响度匹配（实时路径需要单独设计）。
- 把媒体窗口嵌进同一 Qt 窗口：目前是独立进程窗口。要真正嵌入需要 WebView2 与 Qt 原生窗口合成层，风险和工作量较高。
- B 站账号登录的自动化验证：登录页可打开并持久化 WebView2 Profile，但本次没有使用真实账号完成扫码，因此只验证了未登录公共视频。
- DRM、付费、版权限制或平台策略不允许处理的内容不保证可接管音频。
- 媒体窗口与主程序设置实时同步（v0.1 在启动媒体窗口时读取一次当前配置）。

## 复现方式

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m atidorem
```

主界面点击“视频 > 打开 B 站浏览器”，在公共视频页面播放并确认底部工具条显示“音效: 开”。按 F11 可切换全屏。
