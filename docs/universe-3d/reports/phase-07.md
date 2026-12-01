# Phase 07 · Windows RC2 最终工程验收

2026-12-01。工程验证通过，提交节点 C 等待用户试用。候选程序源码为 `5581998`，分支为 `feature/learning-universe-3d`。D 盘正式安装、现有用户档案和候选程序各自独立。

## 打开候选版

本机双击 `D:\NeuroFocus\Candidates\Learning-Universe-3.0-RC2\NeuroFocus\NeuroFocus.exe`。同一候选目录中的 `NeuroFocus-Windows-x64-3.0-RC2.zip` 可完整解压到其他可写目录。首次使用空档案时，任选标签开始专注并结束一段学习，再从「学习档案 → 学习星图 → ··· → 三维学习宇宙」查看。也可在旧程序退出后将原 `data` 的一份备份复制到候选程序旁。[快速开始](../../distribution/快速开始.md) · [使用说明](../../../使用说明.md)

## 本次验证

| 验证对象 | 方法与结果 |
| --- | --- |
| 自动化回归 | RC2 的 `build.ps1` 在 PyInstaller 打包前执行 101 项测试，全部通过，用时 545.528 秒。 |
| D 盘便携包 | 在独立目录压缩再解压，217 个文件逐一与构建目录比较 SHA-256，全部一致。便携包 44,763,518 字节。已检查包中没有用户数据库、设置、私有文案或原著 TXT。 |
| 冻结版自检 | 清除外部 Python、Qt 插件路径，PATH 只保留 Windows 系统路径。从 D 盘解压目录运行 `NeuroFocus.exe --smoke-test`，以临时库启动真实窗口并正常退出。19 项活动、28,921,288 毫秒实际学习时长与档案逐项核对。专注模式、托盘、标签、日历、日志、文学文案、三维和二维均通过自检。 |
| 三维显示 | Windows 11、Intel Iris Xe、OpenGL 3.3.0（32.0.101.6790）。实际绘制低中高三档、导出纯净视野 PNG。窗口最小化时零帧，恢复后 550 毫秒检查期内绘制 12 帧。 |
| 旧档案兼容 | 用 2.3 基线 `8f3bf03` 创建有日志、已归档标签的临时库，跨越 2024-02-29 午夜。新版保留两条分日活动，共 40,000 毫秒；打开前后的完整 SQL 转储及设置文件字节一致。SQLite 完整性通过。 |
| 并行运行 | 修复恢复重绘后的源码版在 1,000 项临时档案上开启星面和星云动态。五分钟实测经过 300.005 秒，实际专注 290.005 秒、微休息 10.000 秒；约一分钟最小化，两段采样均为零帧，恢复后三个约 30 秒区间各绘制 597、592、595 帧。工作集中位数 338.1 MiB。 |
| GPU 采样 | 同次运行的六个 Windows 性能样本中，测试进程最忙 GPU 引擎为 5%–10%；共享显存约 199 MiB，集显专用显存计数为零。 |

RC2 ZIP 的 SHA-256 为 `47db42d1c29e621fc52972e86c602e1c99ec4b076533c661a7047370071e6ece`。EXE 的 SHA-256 为 `1bf31b2a8ea6ee5d917f72c50cdecee05804b6dc92aa7e61907791b88476a68e`。[包清单与校验值](../screenshots/phase-07-package.json) · [冻结版读数](../screenshots/phase-07-frozen.json) · [兼容性](../screenshots/phase-07-upgrade.json) · [五分钟采样](../screenshots/phase-07-soak.json) · [GPU 采样](../screenshots/phase-07-gpu.json)

## 视觉修订与覆盖边界

实机延长测试发现恢复后动画定时器可能已启动，但三维视口没有继续出帧。实现现已在最小化时跳过绘制，恢复时请求窗口与视口重绘。RC1 自检截图还暴露了浅色主题下故障说明对比度偏低的问题。RC2 改用深底亮字，只留下诊断和返回按钮。最终解压版模拟了图形上下文不可用，实际点击后回到原二维星图。[RC2 恒星与学习日志](../screenshots/07-frozen-observation.jpg) · [RC2 故障页](../screenshots/07-frozen-fallback.jpg)

三维硬件覆盖一台 Iris Xe Windows 11 电脑；故障路径通过注入诊断验证。长时稳定性的证据为上述五分钟连续运行。六档规模、三档画质、更多实机视角与动态演示在前序报告中。[画质与性能矩阵](phase-06.md) · [历史演化](phase-05.md) · [空间探索](phase-04.md) · [恒星与星系图集](phase-03.md) · [27 节需求对照](requirements-audit.md)

## 复现

在装有项目构建依赖的 Windows 环境，从仓库根目录运行以下命令。自检使用临时档案，结果输出到指定目录。

```powershell
.\build.ps1 -Destination dist/review -BuildDirectory build/review-pack
$report = Join-Path (Get-Location) 'build/review-smoke'
$app = Start-Process -Wait -PassThru -FilePath '.\dist\review\NeuroFocus\NeuroFocus.exe' -ArgumentList @('--smoke-test', ('"' + $report + '"'))
$app.ExitCode
Get-Content -Encoding utf8 (Join-Path $report 'smoke.json')
```

关键提交包括日志与回退审查 `e98ca67`、旧档案验证 `22d75c2`、窗口恢复修复 `e3b2f38` 及故障页修订 `5581998`。交付文档与证据的提交主题为 `U3-07C Submit the verified Windows RC2 for final acceptance`。正式发布按节点 C 的明确批准执行。
