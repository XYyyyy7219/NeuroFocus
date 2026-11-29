"""Modeless, optional laboratory window owned by the 2D sky."""
from PySide6.QtCore import Qt, QTimer, QSignalBlocker
from .cosmos_catalog import Catalog, FORMS
from .cosmos_volume import Volume
from PySide6.QtWidgets import (QComboBox, QDialog, QHBoxLayout, QLabel, QPushButton,
                               QStackedWidget, QVBoxLayout)
from .cosmos_preview import CosmosView


class CosmosDialog(QDialog):
    def __init__(self, parent, rows=None, tags=None):
        super().__init__(parent)
        self.archive_mode = rows is not None
        self.catalog = None
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setWindowTitle("NeuroFocus · 三维星图预览")
        self.resize(1000,710)
        self.setMinimumSize(660,430)
        self.setStyleSheet("""
            QDialog {background:#0c121c;}
            QLabel {color:#afbac6;background:transparent;}
            QLabel#title {font-size:19px;font-weight:600;color:#e9dfcf;}
            QPushButton,QComboBox {background:#182330;color:#d8dfe4;border:1px solid #34404d;
                border-radius:5px;padding:4px 9px;min-height:21px;}
            QPushButton:hover {background:#24313e;}
            QComboBox QAbstractItemView {color:#dbe1e6;background:#1c2632;}
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        layout.setSpacing(0)
        header = QHBoxLayout()
        header.setContentsMargins(14,9,14,9)
        title = QLabel("三维星图")
        title.setObjectName("title")
        header.addWidget(title)
        self.scene = QComboBox()
        self.scene.setAccessibleName("学科视野" if self.archive_mode else "模拟场景")
        if not self.archive_mode:
            self.scene.addItems(["旋臂星系","恒星近景"])
        header.addWidget(self.scene)
        header.addStretch()
        self.quality = QComboBox()
        self.quality.setAccessibleName("预览画质")
        self.quality.addItems(["低画质","中画质","高画质"])
        self.quality.setCurrentIndex(1)
        header.addWidget(self.quality)
        self.reset = QPushButton("复位视角")
        header.addWidget(self.reset)
        self.back = QPushButton("返回二维")
        self.back.clicked.connect(self.close)
        header.addWidget(self.back)
        layout.addLayout(header)
        self.canvas = QStackedWidget()
        self.view = CosmosView()
        self.canvas.addWidget(self.view)
        self.error = QLabel()
        self.error.setWordWrap(True)
        self.error.setAlignment(Qt.AlignCenter)
        self.error.setTextFormat(Qt.PlainText)
        self.canvas.addWidget(self.error)
        layout.addWidget(self.canvas,1)
        footer = QHBoxLayout()
        footer.setContentsMargins(14,6,14,7)
        self.source = QLabel()
        footer.addWidget(self.source)
        footer.addStretch()
        footer.addWidget(QLabel("左拖旋转   右拖平移   滚轮缩放"))
        layout.addLayout(footer)
        self.scene.currentIndexChanged.connect(self.set_scene)
        self.quality.currentIndexChanged.connect(self.view.set_quality)
        self.reset.clicked.connect(self.view.home)
        self.view.failed.connect(self.show_failure, Qt.QueuedConnection)
        if self.archive_mode:
            self.refresh_archive(rows,tags)
        else:
            self.set_scene(0)

    def refresh_archive(self,rows,tags):
        if not self.archive_mode:
            return
        first = self.catalog is None or not self.catalog.stars
        old = self.scene.currentData()
        self.catalog = Catalog.project(rows,tags)
        with QSignalBlocker(self.scene):
            self.scene.clear()
            self.scene.addItem("宇宙全景",None)
            for key,g in sorted(self.catalog.galaxies.items()):
                self.scene.addItem(g.name+(" · 已归档" if g.archived else ""),key)
            self.scene.setCurrentIndex(max(0,self.scene.findData(old)) if old is not None else 0)
        self.load_volume(first or self.scene.currentData()!=old)

    def load_volume(self,reframe):
        key = self.scene.currentData()
        v = Volume.build(self.catalog,key)
        self.view.set_volume(v,reframe)
        origin = "隔离演示档案" if self.parent().property("fixture") else "学习档案"
        if not v.stars:
            self.source.setText(origin+" · 当前范围还没有学习活动")
        else:
            prefix = FORMS[self.catalog.galaxies[key].form] if key is not None else f"{len(self.catalog.galaxies)} 个学科"
            self.source.setText(f"{origin} · {prefix} · {len(v.stars):,} 次活动")
        self.view.setFocus()

    def set_scene(self, index):
        if self.archive_mode:
            self.load_volume(True)
            return
        self.view.set_scene(index == 1)
        self.source.setText("模拟星面 · 渲染实验" if index else "模拟星系 · 10,000 个测试星点")
        self.view.setFocus()

    def showEvent(self,event):
        super().showEvent(event)
        QTimer.singleShot(300,self,self.check_graphics)

    def check_graphics(self):
        if self.isVisible() and not self.isMinimized() and not self.view.isValid():
            self.show_failure("当前图形环境未能创建桌面 OpenGL 3.3 视口。")

    def show_failure(self,reason):
        self.canvas.setCurrentWidget(self.error)
        self.error.setText("此设备暂时无法显示三维预览。可点击“返回二维”继续查看学习星图。\n"+reason[:380])
        for control in (self.scene,self.reset,self.quality):
            control.setEnabled(False)
