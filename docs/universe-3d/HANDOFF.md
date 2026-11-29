# 交接

当前分支 feature/learning-universe-3d，二维基线 8f3bf03。A 于 2026-11-30 获批。02 已通过，提交 559928c。03a–b 提交 da468a4，03c 工程检查点主题为 `U3-03c Verify visual scales and motion against isolated archives`。当前暂停点为 B 视觉验收。

最近验证包含全部 95 项回归（54.421 秒）、6 档原生隔离档案、跨尺度截图、32 帧动态及计时并行，读数位于 [phase-03.json](screenshots/phase-03.json)。截图修订涉及 cosmos_catalog、cosmos_dialog、cosmos_preview、cosmos_shaders 和 cosmos_stellar_gl，复测入口为 tools/cosmos_visual_acceptance.py。

恢复时先看 ACCEPTANCE.md 和用户对 B 的明确反馈。若要求修改，留在 03c 并重做受影响的实机证据。若明确批准，进入 04a，先验证跨层镜头保存与返回到同一档案活动。D 盘正式版和预览分别运行。
