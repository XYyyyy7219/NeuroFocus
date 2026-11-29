# 开发进度

二维基线 8f3bf03；独立分支 feature/learning-universe-3d。

| 阶段 | 状态 | 最近验证 |
| --- | --- | --- |
| 00 | 工程验收通过 | [阶段报告](reports/phase-00.md)，基线 86/86，通过原生上下文测试 |
| 01 | 01c 工程通过，等待 A | 89/89；原生输入、最终帧图、回退、计时与质量测量完成 |
| 02 | 待 A | — |
| 03 | 待 02 | — |
| 04 | 待 B | — |
| 05 | 待 04 | — |
| 06 | 待 05 | — |
| 07 | 待 06 | — |

## 小任务记录

- 01c：接入二维菜单和隔离启动器，模拟返回及重新打开；中档交互 54.4 次交换/秒，原始数字位于 screenshots/phase-01.json。核球侧视和星面已看图。源代码与证据提交主题 U3-01c Integrate the isolated Windows preview and verify camera interaction。
- 00a：保留原文、阶段表、验收门和恢复协议。提交 cd6c245。
- 00b–c：完成源码研究、后端评估与基线测试，提交 ae948ad。
- 01a–b：neurofocus/cosmos_scene.py、cosmos_preview.py、cosmos_shaders.py 实现模拟体积分布、轨道镜头、GPU 缓冲和星面着色。实测修正 PySide 标量 uniform 绑定；据首轮截图增加旋臂间较疏的散布并让外缘渐隐。提交 bd9e3be 时一项测试使用了本机绑定不支持的矩阵乘向量写法；其余两项通过。01c 改用 Qt 的 map 后重跑，三项均通过。
