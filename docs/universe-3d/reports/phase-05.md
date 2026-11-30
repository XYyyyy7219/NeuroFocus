# Phase 05 · 档案日期与宇宙演化

阶段实现 b6bfc29。实机验收提交主题 `U3-05c Verify historical playback against the focus ledger`。三维窗口的日期、学科筛选与二维档案共用同一批活动和截止日期。播放步长可选 1、7、30 天，也可拖动或输入日期。已生成的星位和表面随日期复用。俯视采用 7° 窄视场并补偿镜头距离，切回透视保留观察中心和尺度。学科配色使用标签颜色，默认保留自然恒星配色。视图菜单提供筛选、画面 PNG 及原有 CSV/JSON 导出。观测面板可进入对应日期的学习日历或时间轴。

实机使用 Intel Iris Xe 原生 OpenGL 和 1,200 项临时档案。2023-03-04、2024-06-15、2025-09-28 三个截面的活动数分别为 2、600、1,200。有效时长分别为 1,500,000、1,401,120,000、2,805,000,000 毫秒，逐项对照 SQLite。检查了实际播放、按日定位、返回最新、配色和视角往返、进入正确日期的日历。图像复核可见六科标签与位置随时间保持对应。SQLite 完整性 ok，三维专项 13/13。

[早期](../screenshots/05-early.jpg) · [中期](../screenshots/05-middle.jpg) · [最近档案](../screenshots/05-latest.jpg) · [学科色俯视图](../screenshots/05-subject-map.jpg) · [机器读数](../screenshots/phase-05.json)

改动位于 cosmos_evolution、cosmos_catalog、cosmos_dialog、cosmos_scene、cosmos_preview、cosmos_selection、cosmos_volume、cosmos_shaders、archive_ui、observatory。执行 `python tools/cosmos_evolution_acceptance.py --output build/gate-05` 可复测。日期按档案现有本地自然日，日内多条活动在同一日期出现。下一阶段测量六档规模与三档画质，优先改善镜头变动后的首次拾取延迟。
