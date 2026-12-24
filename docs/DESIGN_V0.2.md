# Atidorem v0.2 设计与验证记录

## 目标

- B 站和本地视频进入主窗口，不再出现独立 Atidorem Media 窗口。
- 重新设计导航与布局：顶部品牌图标、音乐 / B站模式标签、统一浏览器工具条。
- 默认主题从海蓝改为星云紫，并保持音乐页面可读、可操作。
- 保留 Merodita 的全部音乐、DSP、队列、设置、预渲染和数据导入能力。
- 保留全屏：同一个窗口全屏、快捷键、页面内视频全屏和退出。

## 内嵌 WebView2 的实现

`atidorem/ui/webview2.py` 使用 `CoreWebView2Environment.CreateAsync()` 和
`CoreWebView2Environment.CreateCoreWebView2ControllerAsync(parentHwnd)`：

1. `WebView2View` 是一个 Qt 原生窗口控件（`WA_NativeWindow`），从其 `winId()` 拿到 HWND。
2. CoreWebView2Controller 直接把 WebView2 渲染成该 HWND 的子窗口，Qt 的 `QStackedWidget` 切换“音乐 / B站”页面。
3. Qt 的 resizeEvent 同步 `controller.Bounds`（以控件逻辑尺寸计算）。
4. 不启动 `webview.start()`、不创建 WinForms Form、不启动第二个 Atidorem 进程。
5. pywebview 仍作为依赖保留，仅用于加载 WebView2 .NET SDK 程序集和 WebView2Loader.dll。

`atidorem/ui/media_page.py` 提供内嵌浏览器工具栏：后退、前进、刷新、地址栏、B站、登录、本地视频、音效开关、音频状态和全屏。页面状态通过 `ExecuteScriptAsync` 轮询并显示在工具条中。

## 实时音效

打开页面时通过 `AddScriptToExecuteOnDocumentCreatedAsync` 在文档创建前安装
`assets/media_web_audio.js` 与当前配置。当前配置包含：

- 源/目标耳机的目标 FIR（32768 taps 量级）与峰值安全预衰减
- Crossfeed 参数（近似 WebAudio biquad + delay + gain matrix）
- 空间混响双通道 IR 与干湿比
- 左右声道增益 / 平衡

直接在当前页面中执行 `createMediaElementSource(video)`，音频始终停留在 Edge 的 WebAudio 图内，与视频同步。音乐模式仍然使用原 Merodita 的整首离线渲染；只有视频页使用实时通道。顶部 Crossfeed / 空间混响 / 声道变更会重新写入当前视频页面配置。

## 全屏

- 音乐主窗口与视频页共用同一个主窗口。
- 标题栏全屏按钮或 F11 进入全屏。
- 全屏隐藏顶部导航栏和浏览器工具条，WebView 占满客户区。
- 页面内键盘监听 F11/Esc，通过 WebMessage 发给 Qt 主窗口；因此焦点在 B 站 WebView 里也能切换/退出。
- B 站视频自身进入 fullscreen 时，通过 `ContainsFullScreenElement` 轮询同步为整个 Atidorem 窗口全屏。
- 退出全屏恢复普通/最大化窗口和所有工具条。

## 紫色主题

- `DEFAULT_THEME = "purple"`，显示名为“星云紫（默认）”；其他 8 个主题保留。
- 对已有设置：只把旧默认 `blue` 一次性迁移为 `purple`；已经选择的其他主题保留。
- Qt 样式表通过角色色板替换，同一套紫色同时覆盖音乐库、播放区、素材库、对话框、媒体工具条和模式标签。

## 实测

- 源与目标曲线生成的目标 FIR + 教室混响配置约 1.92 MB，正常注入内嵌 B 站页面。
- B 站公共视频在内嵌 WebView2 中播放，`video.currentTime` 前进，`readyState=4`，`AudioContext.state=running`。
- B 站取消静音后，WebAudio raw RMS 约 0.067，经过目标 FIR + 混响处理后约 0.021；说明实际非静音音频进入效果图，而不是仅创建了空图。
- `AtidoremAudio.describe()` 返回 `attached=true`、`hasTarget=true`、`hasReverb=true`、`error=""`。
- 页面内 WebMessage 可切换全屏：窗口全屏时顶栏/工具条隐藏，第二次切换恢复；Esc 消息可退出全屏。
- 本地 MP4 进入同一个内嵌页面，目标 FIR + 混响实时图正常运行。
- 音乐模式切换：`QStackedWidget` 切回音乐页面，B 站页面音视频暂停；切回 B 站时保持原页面/工具状态。
- Qt 150% 缩放环境下，内嵌 HWND 的边界和可见内容由主窗口布局同步。
