# 面向三维升级的源码复查

2026-11-29 从固定提交读取下列上游源码与许可证，并核对本地 Physics Atlas 组件。沿用[二维观测研究](../../research/immersive-sky.md)的点源和 Bloom 分析，把本次复查集中在真实透视、球面纹理、空间厚度和调度。没有复制上游源码或素材。

| 快照与文件 | 读到的具体实现 | 决策与限制 |
| --- | --- | --- |
| Physics Atlas 本机 `src/scripts/lecture-outline-graph.ts`，SHA-256 b852a57c9d02d988ea07e4f1f4f25fa9f415938afe02b4bac22777b2fb403bce；`src/components/LectureOutlineGraph.astro` | arrange 初排，relayout 可预跑一百个力学步；fit 根据工具栏保留屏幕边距；update 沿 parent 链保留祖先，invalidate 合并绘制请求。Astro 把选中状态与按钮文字绑定 | 沿用交互反馈与按需绘制。其平面力布局在新增活动时会整体移动。这里采用固定坐标，不导入其脚本。未向 Atlas 写文件。该工作副本以源码指纹定位。[站点](https://physics-atlas.netlify.app/mechanics/) |
| [Three.js · OrbitControls](https://github.com/mrdoob/three.js/blob/ec673e424405242249dc4b3e72a9a1eb78a1036b/examples/jsm/controls/OrbitControls.js)，MIT；同提交的 [TSL galaxy](https://github.com/mrdoob/three.js/blob/ec673e424405242249dc4b3e72a9a1eb78a1036b/examples/webgpu_tsl_galaxy.html) | OrbitControls 在球坐标更新时约束极角，按观察距离、半视角和视口高度换算平移。TSL 示例以半径控制分支角和随机三维位移，用实例局部坐标控制亮度 | 采用观察中心与屏幕平移基向量。输入只改变镜头矩阵。示例让时间参与恒星角度，不适合用来编码稳定学习位置 |
| [Celestia · GalaxyRenderer](https://github.com/CelestiaProject/Celestia/blob/451d4afd0834aa54600c9892c6775c79f7338a0c/src/celrender/galaxyrenderer.cpp)，[眼睛点扩散](https://github.com/CelestiaProject/Celestia/blob/451d4afd0834aa54600c9892c6775c79f7338a0c/shaders/psfstarglow_frag.glsl)，GPL-2.0，后者文件允许更高版本 | getRenderInfo 用距离与像素角尺度计算可见细节，按几何体大小限制绘制点数；bindTextures 延迟共享纹理；光晕用屏幕像素径向衰减并裁掉不可见片元 | 后续 LOD 应由屏幕投影尺度决定。学习时长没有与物理星等一一对应的含义 |
| [Stellarium · StelSkyDrawer](https://github.com/Stellarium/stellarium/blob/4fb7ca7096edc1a5386d61fd3a3fb0af1785efb0/src/core/StelSkyDrawer.cpp)，COPYING 为 GPL-2.0 | drawPointSource 将每个点源的六个顶点追加到共享阵列，批量写 VBO 并一次绘制三角形；大光晕另行处理 | 同类几何共享缓冲。原型小亮点用 GL_POINTS，近景用解析球面，不受硬件最大点宽限制 |
| [3D Force Graph](https://github.com/vasturiano/3d-force-graph/blob/73c58f450e4c1c374d0fa3674df89832d01a5d64/src/3d-force-graph.js)，MIT | zoomToFit 用图包围盒交给相机；pauseAnimation 取消帧请求；_animationCycle 同时推进布局与场景；hoverDuringDrag(false) 分离拖动和命中 | 将拖动操作和活动选择分开处理。无需持续运行模拟求解器 |
| [Procedural Galaxy · Galaxy._build](https://github.com/syakubson/procedural-galaxy/blob/03cbf44dca9b0e8b864d0f11ff613f72689f7c0d/src/galaxy.js)，[starSurfaceShader](https://github.com/syakubson/procedural-galaxy/blob/03cbf44dca9b0e8b864d0f11ff613f72689f7c0d/src/shaders/starSurfaceShader.js) | 一个 BufferGeometry 装磁盘和核球，盘面法向有独立散布。注释称对数旋臂，但实际角度线性依赖半径。星面用球面方向采样噪声，视线控制临边昏暗；最终外壳输出主要取决于 Fresnel 和缓慢脉动 | 不按索引分配真实星位。试做独立的三维厚盘和球面连续纹理。该提交的根 LICENSE 路径未提供许可，未复用实现、媒体或着色器 |

## 自身项目

`history.activities` 已将有实际学习时长的片段按日期、会话、标签形成档案活动。学习标签有持久 ID；主题通常只有可编辑标题。Phase 02 需明确改题、补录和布局种子的语义。`universe.layout_slots` 当前先遍历全部活动再为显示子集分槽，能稳定日期筛选，但按遍历顺序分配不保证历史插入后的坐标。三维不能继续采用此键到坐标的算法。`Observatory` 已有列表、搜索、日期回放、详情和二维返回；`Sky`、`stellar` 的二维视口和纹理继续保留。[现有可复查的性能基线](../../deep-sky-performance.md)
