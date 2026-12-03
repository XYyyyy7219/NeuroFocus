# 交接

2026-12-03，用户以“正式发布”批准节点 C。A、B、C 均已通过。正式版本为 Windows 3.0.0，GitHub 标签为 `windows-v3.0.0`。发布包沿用验收过的可执行文件和运行库，更新包内中文指南。

- 分支 `feature/learning-universe-3d`，二维正式基线 `8f3bf03`，RC2 程序源码 `5581998`。文档提交主题为 `U3-07C Submit the verified Windows RC2 for final acceptance`。
- 本机便携 ZIP 及解压后的程序位于 `D:\NeuroFocus\Candidates\Learning-Universe-3.0-RC2`。ZIP 解压后的全部 217 个文件已与构建目录逐文件校验。RC2 实机自检在该目录的 EXE 上运行，所有学习记录来自临时库。
- 最近全量测试 101/101（545.528 秒）。[最终工程报告](reports/phase-07.md)含真实截图、SHA-256、数据保护、运行时测量、故障注入方式和覆盖边界。[验收表](ACCEPTANCE.md)记录人工状态。
- 归档属于此次验收的 RC2 输出在 `docs/universe-3d/screenshots/phase-07-*` 及 `07-frozen-*.jpg`，本机自检全套输出在 `build/gate07-rc2-frozen`。RC1 仅供回溯。
- 发布恢复时先核对 D 盘正式程序哈希、公开标签、Release 附件 SHA-256 和 main 提交。工作区原有 `tools/Untitled-1.c` 应继续保留。
