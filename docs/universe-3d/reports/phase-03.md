# Phase 03 · 恒星近景与星系视觉验收 B

2026-11-30 提交人工验收。此阶段把天体表面、日冕与星系尘埃接入 Phase 02 的真实档案映射。材质提交 `da468a4`，画面修订、实机证据和回归入口提交 `1c2cc76`。

## 在桌面上查看

运行 [预览启动器](../../../tools/preview-cosmos.cmd)。默认演示用临时 SQLite 库生成 1,800 项活动。先看全景，选择左上角的学科，拖动旋转，右键平移，滚轮调整距离。点击“观测恒星”查看一项活动，点击“下一颗”可对照其他活动的表面与记录。“星面动态”可开关。开发版从普通星图入口读取当前档案筛选；此处所有验收图片均取自隔离库。

| 要观察的内容 | 原生画面 |
| --- | --- |
| 一万个活动的全景与六种学科形态 | [全景](../screenshots/03-universe.jpg) · [六种形态](../screenshots/03-forms.jpg) |
| 同一螺旋星系的厚度与旋臂 | [正视](../screenshots/03-spiral-face.jpg) · [侧视](../screenshots/03-spiral-edge.jpg) · [斜视](../screenshots/03-spiral-oblique.jpg) |
| 同一恒星由点源到光球、边缘和日冕 | [远景](../screenshots/03-far.jpg) · [中景](../screenshots/03-mid.jpg) · [近景](../screenshots/03-near.jpg) · [光球](../screenshots/03-photosphere.jpg) |
| 稀疏档案和动态 | [空档案](../screenshots/03-sparse-0.jpg) · [1 项](../screenshots/03-sparse-1.jpg) · [10 项](../screenshots/03-sparse-10.jpg) · [32 帧实机演示（APNG）](../screenshots/03-stellar-motion.png) |

## 实现及看图修订

- `cosmos_stellar_gl.py` 和 `cosmos_shaders.py` 在同一条原生 OpenGL 路径绘制点源、可辨识的圆面、颗粒、暗斑和日冕。屏幕投影半径控制过渡，档案种子固定每颗星的表面。背景尘埃独立于活动计数。
- 初版近景中，邻星投影和大光晕遮住目标。调整了星体尺度、邻星在观测近景中的可见度、单星初始取景和星名位置。复拍使用相同活动键，四幅图的视距依次为星体半径的 750、38、8.4 和 3.9 倍。
- `cosmos_preview.py` 和 `cosmos_dialog.py` 负责视口、观测对象及动态开关。最小化暂停动画。标签名和活动标题走纯文本显示。交互回归在 `tests/test_cosmos_integration.py`，规模、动画、计时对照和渲染证据来自 `tools/cosmos_visual_acceptance.py`。

## 本机验证

Windows 11，Intel Iris Xe，OpenGL 3.3.0（32.0.101.6790），系统缩放 150%，帧缓冲 1500 × 944。分别打开 0、1、10、100、1,000、10,000 项档案，逐档检查实际星数、视口有效性及 OpenGL 错误。一万项档案的有效学习时长与源数据一致，为 23,398,920,000 毫秒。终态 SQLite 完整性检查为 ok。[原始读数](../screenshots/phase-03.json)

| 一万项档案，高画质 | 每帧中位数 | P95 | 进程 CPU 等效核数 |
| --- | ---: | ---: | ---: |
| 全景 | 2.301 ms | 4.632 ms | 0.15 |
| 光球近景 | 3.587 ms | 6.105 ms | 0.45 |

每个视点连续测量 36 次绘制及 GPU 同步完成耗时。这个指标不含桌面合成与显示器刷新。录制期间整个进程工作集抽样为 496.1 MiB，包含主窗口、档案和留存的截图帧；独立显存、常驻空闲内存和长时运行成本留至 Phase 06。录制的前半段固定相机，用来检查着色动态本身。关掉动态后连续采图一致，最小化时动画定时器停止。开启动态并连续拖动时，独立时钟经过 1,505.18 ms，同一进程的专注计时记录 1,502 ms。

全量回归 95/95 通过，用时 54.421 秒。此结果只涵盖该 Windows 和显卡驱动组合。用项目 Python 环境从仓库根目录复测：

```powershell
python -m unittest discover -s tests -v
python tools/cosmos_visual_acceptance.py --output build/gate-b-review
```

## 下一步

等待用户决定是否接受目前的恒星表面、光晕、星系结构和稀疏档案表现。B 获批后从 04a 开始，进一步实现跨层镜头恢复、任意恒星的拾取与搜索、独立观测和日志详情。本阶段为本地预览，正式 Windows 发布在后续阶段验收。
