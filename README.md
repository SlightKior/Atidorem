# Atidorem

Atidorem v0.2 是 Merodita 的继任项目：保留 Merodita 的本地音乐、耳机频响补偿、队列、Crossfeed、空间混响和预渲染能力，并把 **B 站浏览器、本地视频和实时音频处理** 整合进同一个主窗口。名字来自 Merodita 倒序去掉 m。

0.2 重新设计为主窗口内的“音乐 / B站”双模式：没有独立媒体窗口。默认开启“星云紫”主题，B 站为默认首页，音乐模式只需点击顶部“音乐”。音乐模式仍用经过验证的整首离线渲染；视频模式是在主窗口内嵌 WebView2 中的实时 WebAudio 链路。两条链路共用 Atidorem 的耳机曲线、FIR 与混响脉冲响应。

![Atidorem 主界面](docs/preview.png)

> 截图展示 0.2 的统一主窗口：星云紫主题、音乐 / B站模式标签、内嵌 B 站页面和实时音效状态。截图中的公开视频、头像、封面和广告属于 B 站及其权利人；仅用于展示浏览器与耳机工作台的集成效果。

## 下载

Windows 10/11 x64 的安装包、单文件便携版和校验值见 [GitHub Releases](https://github.com/SlightKior/Atidorem/releases)：

- `AtidoremSetup-0.2.0.exe`：安装版，当前用户安装，不需要管理员权限
- `AtidoremPortable-0.2.0.exe`：单文件便携版，不需要安装
- `SHA256SUMS.txt` 与 `THIRD_PARTY_NOTICES.txt`：校验值和第三方许可

发行文件目前未做代码签名，Windows SmartScreen 可能提示“未知发布者”。

## 功能

- 本地音乐库、独立的当前播放队列、歌单、喜欢和搜索
- 左侧栏可在“歌曲库”和“当前播放队列”之间切换
- 歌曲库和队列都支持按添加时间、歌手、歌曲名、播放次数、专辑排序
- 右键歌曲可分别选择“立即播放”“下一首播放（插队）”“添加到队列末尾”
- 顶部 Crossfeed：关闭、轻柔、标准、较强和手动参数
- 顶部空间混响：教室、浴室、大平层、极简客厅、山洞、教堂、天台、录音室、音乐厅、演唱会现场，干湿比默认 18%
- Crossfeed 和空间混响按钮是带左侧状态圆点的矩形，圆点可点击切换开关；关闭时透明底、灰色点，开启时蓝色底、绿色点
- 没有歌曲封面时使用可替换的默认封面（设置里的“默认封面”页）
- 应用图标和快捷方式图标使用 Atidorem 角色图的圆角方形版本
- 后台预热 DSP 模块，并按设置预渲染上一首/下一首；支持 0 到 3 首、0 表示不预加载，结果放入内存 LRU 缓存
- 设置中的声道平衡和左右耳独立 -12 到 +12 dB 微调
- 顺序、列表循环、单曲循环、随机播放
- AutoEQ 预载曲线库和 AutoEQ 在线目录
- 耳机曲线、耳机照片、专辑封面和 AutoEQ 四个素材页签
- 时间轴分段目标：不同区间可以使用不同目标耳机或原声
- FIR 频响补偿和 A/B 原声对比
- ITU-R BS.1770 K 加权门控积分响度匹配
- 右侧 16 段手动 PEQ：增益、Q、预增益和滤波类型
- 右侧“区间响度”：按开始/结束时间叠加 -18 到 +18 dB 手动响度
- 时间轴撤销/重做
- 9 套配色、字体大小、滚轮行为设置
- 28 个可自定义快捷键
- 关闭窗口时直接退出，或隐藏到系统托盘继续播放
- 无边框紫色界面：顶部品牌图标、“音乐 / B站”模式标签、内嵌浏览器工具条；普通窗口轻微圆角，最大化时恢复标准矩形
- 视频直接整合在主窗口中：B 站、登录、本地视频、地址栏、后退/前进、实时音效开关、状态和全屏
- 音乐主窗口和 B 站页面的全屏均是同一个窗口：F11 或标题栏全屏按钮，全屏时隐藏顶栏和浏览器工具条

## Atidorem v0.2 主界面与 B 站

- 顶部“音乐 / B站”是同一个窗口的两个页面，默认进入 B站页面。点“音乐”回到原有完整音乐工作台。
- B 站和本地视频在主窗口内部由 WebView2 原生子窗口显示，不再是独立进程或额外窗口。登录使用官方网页，账号状态保存在本地 WebView2 用户目录。
- 浏览器工具条含：后退、前进、刷新、地址栏、B站、登录、本地视频、音效开关、音频状态、全屏。
- 切到 B站时自动暂停音乐；切到音乐时自动暂停视频，避免两个播放器同时出声。
- 视频音效使用当前音乐设置里的源/目标耳机曲线、Crossfeed、空间混响、左右平衡和左右耳微调。
- B 站视频音效直接在网页的 WebAudio 图里处理，不经过系统回环录音；`<video>` 与 WebAudio 同属一个 Edge 页面。
- 普通窗口按 F11 或点全屏按钮进入全屏，再次 F11 或 Esc 退出；全屏时隐藏顶栏和浏览器工具条，B 站播放器自带的全屏请求也会被接受。
- 默认主题为“星云紫”。旧版默认海蓝设置会在 0.2 首次启动时一次性迁移为紫色；其他用户自选主题保留。

### v0.2 视频限制

- 视频音效是实时近似：目标曲线 FIR 和房间 IR 与音乐模式同源，但视频模式暂不包含完整的手动 PEQ、区间响度和整首 K 加权自动等响度匹配。
- 为避免目标 FIR 造成削波，视频模式按 FIR 峰值加了一个只衰减不放大的安全预增益；因此视频目标补偿的绝对音量不等同于音乐模式的自动匹配结果。
- B 站账号登录需要用户在官方登录页扫码/输入；Atidorem 不读取密码，也不需要额外登录接口。
- Qt WebEngine 在 PySide6 的 Chromium 构建中不支持 H.264/AAC，无法播放常见 B 站视频，所以主窗口内嵌的是系统 WebView2（Edge）。系统需安装 Microsoft Edge WebView2 Runtime（Windows 11 通常已自带）。
- 内嵌 WebView2 是原生 HWND，DPI 缩放/窗口移动由主窗口同步；v0.2 已在 150% 缩放环境验证。

技术验证记录见 [docs/TECH_VALIDATION_V0.1.md](docs/TECH_VALIDATION_V0.1.md)，立项和路线见 [PROJECT.md](PROJECT.md)。

## 队列与播放

- “歌曲库”保留当前歌单、喜欢和搜索结果视图；搜索或切歌单不会清空正在播放的队列。
- “当前播放队列”显示明确的待播顺序；在这个模式下切换排序会直接重排队列。
- 双击歌曲或选择“立即播放”会用当前歌曲库视图重建队列，并从所选歌曲开始播放。
- “下一首播放（插队）”只把歌曲插到当前歌曲之后；“添加到队列末尾”只追加到最后。
- 随机播放模式下，插队和末尾添加也会相应调整随机顺序。
- 播放次数会在真正开始播放时写入 SQLite，可用于“播放次数”排序。

## 流畅切歌与预渲染

- 启动时后台线程预热 `scipy.signal`、`scipy.fft` 等 DSP 模块，第一次切歌不再承担导入开销。
- 当前歌曲准备好后，后台按当前曲线、手动 EQ、区间响度、Crossfeed、空间混响和声道设置预渲染队列中的上一首、下一首。
- “设置 > 预渲染”可分别设置预渲染上一首/下一首的数量，范围 0 到 3 首，两边都设为 0 即不预加载；默认各 1 首。
- 预渲染结果放在内存 LRU 缓存中；预渲染数量越多，占用的内存越多，每首约 100 MB。
- 只缓存原声侧母带及其响度、混响等重复结果，复用计算不改变采样率、FIR、重采样、K 加权响度或卷积算法，音质与未优化路径一致。

## 空间混响与默认封面

- 顶部“空间混响”提供 10 种空间预设：教室、浴室、大平层、极简客厅、山洞、教堂、天台、录音室、音乐厅、演唱会现场，也可以关闭。
- “干湿比”滑块中，干（Dry）是原声，湿（Wet）是空间混响声；默认 18%，建议 15% 到 20%。
- 混响使用合成脉冲响应卷积，在自动等响度匹配之前同时作用于补偿声和原声。
- 没有封面的歌曲会自动使用 `%LOCALAPPDATA%\Atidorem\default_cover.png`；设置里的“默认封面”页可以预览、更换或恢复内置图片。

## Crossfeed 与声道

- 顶部两个效果按钮共用同一种外观：矩形框内左边是可点击的状态圆点，右边是名称。点圆点切换开启/关闭，点名称打开参数窗口；关闭时背景透明、圆点灰色，开启时背景蓝色、圆点绿色。
- 空间混响的关闭项显示为“无”；关闭后再用圆点开启会恢复上次使用的空间。

- 顶部 Crossfeed 按钮提供轻柔、标准、较强预设和手动选项，手动可调交叉电平、延迟和低通截止。
- Crossfeed 在自动等响度匹配之前同时作用于补偿声和原声；A/B 两个版本都经过相同处理。
- 设置的“声道”页提供左右平衡（-100% 到 +100%）和左右耳独立微调（-12 到 +12 dB）。
- 声道设置会持久保存，并随 Crossfeed 一起参与渲染和峰值保护。

## 界面与设计

- 主试听区从左到右是专辑封面、源耳机和目标耳机。
- 源耳机和目标耳机各由上下两个等宽矩形组成：上方是耳机图片，没有图片时显示耳机名称；下方是以 1 kHz 归零的频响曲线。
- 右侧边栏包含耳机选择、时间段编辑、区间响度、输出设备、手动 EQ 和素材入口。
- 播放控制使用图标按钮，时间轴不同颜色代表不同目标耳机，灰色代表原声。
- 左侧每首歌的爱心在行首，点击即可喜欢或取消喜欢。
- 鼠标悬停歌曲约 2.5 秒会显示封面、标题、歌手和专辑。

## 响度与均衡

- 补偿后的音频按 ITU-R BS.1770 的 K 加权、400 毫秒分块、75% 重叠和门控积分响度测量，并与未处理原声比较，把增益差应用到处理后的声音。
- 手动 EQ 叠加在频响补偿之后、自动等响度匹配之前。
- 手动区间响度叠加在自动等响度匹配之后，只影响指定区间，其他区间保持原来的自动匹配结果。
- 区间响度的边界沿用“段落淡化”的时长做平滑过渡。
- 最后应用统一的峰值保护；A/B 原声始终不加手动 EQ 和手动区间响度。
- 区间响度按歌曲保存在场景中，并参与时间轴撤销/重做。

## 运行

需要 Windows 10/11 x64 和 Python 3.13。

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m atidorem
```

也可以双击 `run.bat` 创建环境并启动，或双击 `Atidorem.bat` 使用现有环境。

## 数据位置

- 源码运行：默认使用项目目录下的 `data`。
- 安装版和独立运行时：默认使用 `%LOCALAPPDATA%\Atidorem`。
- 数据目录包含数据库、设置、曲线、照片、封面、日志和备份。
- 更新程序不会删除用户数据。自动备份位于数据目录的 `backups`。

## AutoEQ

`atidorem/assets/autoeq` 内置了 AutoEQ 的 475 条头戴式过耳曲线及目录，数据来自 [AutoEQ](https://github.com/jaakkopasanen/AutoEq)，使用 MIT License。完整声明见 [THIRD_PARTY_NOTICES.txt](THIRD_PARTY_NOTICES.txt) 和 `LICENSES/`。

## 测试

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

当前 52 项测试覆盖曲线解析、DSP、Crossfeed、空间混响、默认封面、声道微调、预渲染键、内存缓存、渲染缓存、自动响度、手动 PEQ、区间响度、播放次数、SQLite 持久化、旧版数据迁移、时间轴、快捷键、主题、AutoEQ 目录和视频 WebAudio 配置。

## 打包

```powershell
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --windowed --name Atidorem `
  --icon "atidorem\assets\icon.ico" --add-data "atidorem\assets;atidorem\assets" `
  --collect-all soundfile --collect-all sounddevice `
  --exclude-module mutagen --exclude-module pytest --exclude-module _pytest --exclude-module setuptools `
  launch_atidorem.py
```

单文件便携版把 `--windowed` 换成 `--onefile --windowed --name AtidoremPortable`。Windows 安装器使用 Inno Setup 6 编译 `packaging/AtidoremInstaller.iss`。

## 目录结构

```text
atidorem/                 应用代码与内置资源
  ui/                   PySide6 界面
  assets/               AutoEQ 数据与应用图标
  loudness.py           BS.1770 积分响度
  manual_eq.py          16 段 PEQ
  timeline.py           时间段与区间响度操作
  rendering.py          FIR、混音、响度匹配与峰值保护
tests/                  52 项自动化测试
  fixtures/             两条公开 AutoEQ 测试曲线
scripts/                演示数据和 AutoEQ 目录生成脚本
packaging/              Inno Setup 安装器脚本
docs/preview.png        使用 HD 660S2 和 HD 490 Pro 实物图的主界面预览
LICENSES/               第三方许可证全文
```

## 第三方许可

- Qt / PySide6 / shiboken6：LGPL-3.0-only
- libsndfile：LGPL-2.1
- PyInstaller：GPL-2.0 加 bootloader exception
- AutoEQ、tinytag、sounddevice 等：MIT
- NumPy、SciPy、soundfile：BSD
- Pillow：HPND
- Python：PSF

应用源码和原创美术暂未声明单独的开源许可证。第三方组件按各自许可证分发。
