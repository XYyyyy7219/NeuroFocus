# NeuroFocus

中文离线专注计时器。默认一轮为 90 分钟，学习期间每隔随机 3～5 分钟休息 10 秒。专注周期结束后转入 20 分钟长休息，下一轮由使用者开始。程序不会预告下次微休息的时间。

## Windows 3.0.0 · 学习宇宙

从「学习档案 → 学习星图 → ··· → 三维学习宇宙」进入。一个学科是一座星系，填写相同主题的活动会聚成星团。每颗数据恒星关联一项有效学习活动，可以双击打开日志，或沿时间轴回到过去某天的星空。程序在本地读取原学习档案。原生 OpenGL 视口按需打开，原二维入口继续可用。[中文操作指南](使用说明.md#三维学习宇宙) · [最终验收](docs/universe-3d/reports/phase-07.md) · [源码调研](docs/universe-3d/research/source-review.md)

解压完整的 Windows 便携包，运行目录内的 `NeuroFocus.exe`。[下载 Windows 3.0.0](https://github.com/XYyyyy7219/NeuroFocus/releases/tag/windows-v3.0.0)

## 平台和功能

Windows 版可在同一轮专注中切换学习标签。打开「学习统计 → 标签分布」即可按日期查看各标签的实际学习时长、占比、日均与趋势，点击图表可以追溯学习记录。老版本数据首次打开时自动归入「未分类」。

Windows 的「学习统计 → 学习日历」可按标签回顾最近 3、6、12 个月、自然年或自选区间。点击日期查看学习片段、科目比例和关联周期的休息情况。色阶阈值可调整并自动保存。详见[使用说明](使用说明.md)、[调研报告](docs/research/study-calendar-research.md)和[设计决策](docs/design/study-calendar-design.md)。

Windows 1.3 的「学习档案」提供日周时间轴、可补写的本地学习日志与分层星图。点击一次学习，就能回看当时的有效片段、写下次接续的位置，或在星图里找到这段经历。[学习档案使用说明](使用说明.md) · [星图方案对比](docs/design/learning-universe-design.md) · [Physics Atlas 源码分析](docs/research/physics-atlas-analysis.md)

Windows 1.4 的学习星图以全窗画布展示按学科聚集的活动。可直接搜索主题或日志、聚焦单次活动，用 F11 全屏或开启低负载模式。[实机截图](docs/screenshots/sky-design/sky-112.png) · [三个视觉原型与源码研究](docs/research/immersive-sky.md)

Windows 2.1 的「学习星图」可以从学科星系进入主题，再点一颗恒星回看具体学习活动。靠近时能看见光球纹理，右侧同时呈现学习时长、周期策略与日志。按 Esc 可回到此前的星团视野，F9 可收起界面。[观测实机图](docs/screenshots/deep-sky/observation.png) · [一万条活动总览](docs/screenshots/deep-sky/overview-10000.png) · [设计说明](docs/design/deep-sky-2.1.md) · [性能实测](docs/deep-sky-performance.md)

Windows 2.2 在专注页与学习星图中加入文学文案。内置《九州缥缈录Ⅰ：蛮荒》的 28 条人工索引和 8 则署名 NeuroFocus 的原创示例。在「偏好设置 → 文学文案 → 管理文案库」可以选取本地摘录、收藏或导入更多作品。[首页实机图](docs/screenshots/literature/home-light.png) · [星图实机图](docs/screenshots/literature/sky.png) · [后续卷导入格式](docs/literature.md)

Windows 2.3 加入 Focus Engine 2.0。点表盘上方的模式名称，可选择随机微休息、番茄工作法、连续专注、自由正向计时，或保存多个自定义方案。在「学习统计 → 专注模式」可按日期比较各模式的实际学习时长与使用轮数。[模式选择实机图](docs/screenshots/focus-engine/mode-selector.png) · [Flowtime 实机图](docs/screenshots/focus-engine/flowtime.png) · [设计与数据口径](docs/design/focus-engine-v2.md) · [源码调研](docs/research/focus-mode-research.md) · [测试报告](docs/testing/focus-engine-test-report.md)

[历史版本 Windows 2.3](https://github.com/XYyyyy7219/NeuroFocus/releases/tag/windows-v2.3.0)。解压到可写目录，双击 `NeuroFocus.exe`。升级前正常退出程序，备份原目录的 `data` 文件夹，将新版程序和运行库解压到原目录。

Windows 11 x64 版支持托盘、悬浮小窗、置顶、可试听提示音和通知。Android 8.0 及以上版本提供适合触屏的界面和前台计时。两端各自在本地保存设置和学习记录，可按日、周、月查看实际专注时长，并导出 CSV。

| 文件或目录 | 内容 |
| --- | --- |
| [使用说明](使用说明.md) | 开始学习、收起窗口、统计、备份与导出 |
| [项目架构](ARCHITECTURE.md) | 计时、日历归属、本地存储与平台差异 |
| [测试结果](TEST-RESULTS.md) | 测试范围、实际结果和待验证项 |

## 从源码运行 Windows 版

在 Windows x64 安装 Python 3.14，从仓库根目录运行下列 PowerShell 命令。测试使用 Python 3.14.5。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\.venv\Scripts\python.exe NeuroFocus.py
```

仅从源码运行时可使用 `requirements.txt`。源码启动的设置和数据库保存在入口文件旁边的 `data` 目录。

## 自动化测试与打包

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\build.ps1 -Python .\.venv\Scripts\python.exe
& .\dist\NeuroFocus\NeuroFocus.exe
```

脚本先执行全部单元测试，成功后生成自包含的 Windows 程序目录。运行时将 EXE 和 `_internal` 保存在同一个可写目录。主程序还提供 `--smoke-test <目录>`，使用独立临时数据库验证原生界面并写出截图、CSV 和 smoke.json。测试会短暂打开窗口后自行退出。

## 安卓构建

手机端使用本地 WebView 显示界面，Java 前台服务负责计时与声音。构建需要 JDK 21、Android SDK Platform 35、Build Tools 35.0.0 和 Python 3。源码中的 PowerShell 脚本直接调用官方 SDK 工具，无需 Gradle 或在线服务。下面示例中的 SDK 路径适用于标准 Android SDK 目录结构。

```powershell
.\android\build.ps1 -PlatformJar 'D:\Android\Sdk\platforms\android-35\android.jar' -BuildTools 'D:\Android\Sdk\build-tools\35.0.0' -Jdk 'C:\Program Files\Java\jdk-21'
```

脚本默认生成 `android/NeuroFocus-Android.apk`。用于测试安装的签名密钥保存在构建目录的 `local-test.p12`。保留同一签名密钥可覆盖安装并保留数据。

## 技术选型

Windows 界面使用 PySide6 Essentials。Qt Widgets 提供高分屏绘制、原生窗口事件、系统托盘和可访问名称，自绘表盘和其他控件可以使用一致的字体与颜色。目录式打包方便在便携目录中加载运行库。SQLite、CSV、时钟和声音合成均使用 Python 标准库。

Qt/PySide6 版本为 6.12.0，PyInstaller 为 6.22.3。上游组件说明见 [Qt for Python](https://doc.qt.io/qtforpython-6/)、[PySide 源代码](https://code.qt.io/cgit/pyside/pyside-setup.git/) 与 [PyInstaller](https://pyinstaller.org/)。
