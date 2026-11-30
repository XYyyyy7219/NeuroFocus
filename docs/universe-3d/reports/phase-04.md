# Phase 04 · 空间探索和恒星档案

B 通过后，04a 在 `184a7a9` 建立四层导航和镜头返回。04b/c 的实现与证据提交主题为 `U3-04bc Verify star picking, archive search and journal observation`。

从全景选择学科，再从主题选择器或画布标注进入星团。单击恒星显示摘要，双击或选中后按 F 进入观测。Ctrl+F 可查学科、主题、日期、模式和日志。恒星观测展示原档案的学习时长、周期参数和日志，支持补记以及打开当日时间轴。F9 隐藏非必要控件，F11 切换全屏。Esc 先退出纯净观测，再逐层返回。Home 回全景。镜头允许拖拽、滚轮或键盘中断，继承已有低动态设置。

空间拾取只索引可见档案恒星，使用当前镜头和窗口逻辑像素建二维网格。标签在投影后避让，背景尘埃不参加拾取。搜索保留活动稳定键。日志读写、草稿和时间轴复用现有学习档案。主要文件为 cosmos_dialog、cosmos_preview、cosmos_scene、cosmos_volume、cosmos_selection、cosmos_search、observatory 和 test_cosmos_explore。

Windows 原生 Qt / Intel Iris Xe（OpenGL 3.3.0），10,000 项临时档案。实测 426 个检索匹配，按“广义坐标”更新结果用时 69.83 ms；首次拾取含建索引 106.803 ms，同一相机下 400 次拾取均值 0.0095 ms。实际测试了单双击、三次逐级返回、动画中断、日志读取、纯净观测及数据库完整性。另用自动化测试覆盖主题消失、日志为空、档案刷新及时间轴定位。规模与其他设备会影响这些读数。第一次拾取的延迟记入 06 的优化范围。

[主题星团](../screenshots/04-topic.jpg) · [恒星和日志](../screenshots/04-journal.jpg) · [纯净观测](../screenshots/04-clean.jpg) · [机器读数](../screenshots/phase-04.json)

阶段全量回归 98/98 通过，用时 272.213 秒。复测入口为 `python tools/cosmos_explore_acceptance.py --output build/gate-04` 和 `python -m unittest discover -s tests -p "test_cosmos*.py"`。下一阶段接入历史演化、显示模式和业务入口。
