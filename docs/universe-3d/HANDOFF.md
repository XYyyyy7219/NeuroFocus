# 交接

A、B 均已批准。分支 feature/learning-universe-3d，二维基线 8f3bf03。上个恢复点 340bbec。04a 恢复时五小时和周额度分别剩余 99%、60%，既有三维测试 9/9。工作树原有未跟踪的 tools/Untitled-1.c 应继续保留。

当前 04a 已实现全景、学科、显式主题和恒星导航，停靠镜头按范围保存，Esc 逐层恢复，Home 回到全景，过渡可中断。主要修改 cosmos_scene、cosmos_preview、cosmos_volume、cosmos_dialog，新增 tests/test_cosmos_explore.py。三维专项 11/11，含四层往返和主题失效回退。提交主题 `U3-04a Restore camera poses across archive depths`。

04a 提交 184a7a9。04b/c 已完成鼠标与键盘选星、日志搜索、独立恒星观测、日志补记、纯净视图及跳转。三维专项 12/12，一万项原生检查通过，证据见[探索阶段报告](reports/phase-04.md)。当前检查点主题 `U3-04bc Verify star picking, archive search and journal observation`。04 实现与验收提交 906e489，全量 98/98 通过。05 已接入共享日期截止、1/7/30 天播放速度、学科和日期筛选、俯视地图、学科配色、日历、导出。演化按同一档案的活动键取星体，期间免于重新生成布局。三维专项 13/13。检查点 `U3-05ab Share dated archive playback and mapped viewpoints`。05 实现 b6bfc29。三个日期分别为 2、600、1,200 星，与独立 SQL 一致。[阶段报告](reports/phase-05.md)和 phase-05.json 记录原生结果。提交主题 `U3-05c Verify historical playback against the focus ledger`。05 实机证据提交 670eceb。06a 以视野内空间分块延迟计算拾取，复测 10,000 项首次拾取 6.453 ms。原生版按 66% / 85% / 100% 分辨率绘制，三档动态频率和细节分别调整，新增的画质选项独立于专注计时配置。提交主题 `U3-06a Bound framebuffer and picking costs by quality and visibility`。06b/c 工具 tools/cosmos_performance.py 已启动，检查 build/cosmos-06-native.log、build/cosmos-06-regression.log 和截图目录 phase-06.json 是否完成全部六档与并行测量。六档矩阵和两分钟并行计时已完成，99/99 全量通过（308.657 秒）。见[06 报告](reports/phase-06.md)。06a 提交 ebd75a0，实机证据提交主题 `U3-06c Record native quality matrix and concurrent timer measurements`。

07a 从 70ce91e 恢复，起始额度五小时 99%、周 46%。补齐可辨识星面的日志弧光、星云独立开关、纯净观测的图形故障返回。三维专项 15/15 通过。NeuroFocus.py 隔离冒烟实测源码原生三档、日志、图像导出和故障控件。检查点提交主题 `U3-07a Audit journal indicators, motion controls and desktop fallback`。07b 使用 build.ps1 打包；检查 build/gate07-package.log 和 dist/universe-3.0-rc1。实际运行 EXE --smoke-test，核对临时旧库兼容，检查候选包内容与校验和、完善最终文档。D 盘正式安装与公开发布等 C 认可。未跟踪的 tools/Untitled-1.c 继续保留。
